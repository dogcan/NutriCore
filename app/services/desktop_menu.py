"""Stateless, read-only daily alternatives for the desktop teaching editor."""
from dataclasses import asdict, replace
from decimal import Decimal
from hashlib import sha256
import json
import sqlite3
from time import monotonic

from app.clinical.laboratory import stamp
from app.database import usda
from app.database.catalog import read_catalog
from app.engine.daily import analyze_day
from app.engine.menu_search import Rule, SearchControl
from app.engine.optimization import FIELDS, parse
from app.engine.targets import Target
from app.services import menu_choices, menu_limits, workspace
from app.services.desktop_plan import build_entries, target_decimal, target_rows
from app.services.menu_builder import Food, Pattern, resolve_slots
from app.services.menu_daily import UNITS
from app.services.menu_preview import Request, preferred_codes, preview


# Each group supplies one line. Amounts are fictional net grams in the catalog state.
GROUPS = {
    "Kahvaltı": (
        (("173424", "Haşlanmış yumurta", (50, 100)),),
        (("172688", "Tam buğday ekmeği", (64, 96)),),
        (("170457", "Çiğ domates", (100,)), ("168409", "Kabuklu salatalık", (100,))),
        (("170187", "Ceviz içi", (20,)),),
    ),
    "Öğle": (
        (("173757", "Tuzsuz haşlanmış nohut", (150, 200)), ("171477", "Fırında tavuk göğsü", (100, 125))),
        (("170287", "Pişmiş bulgur", (150, 200)),),
        (("171284", "Tam yağlı sade yoğurt", (150,)),),
    ),
    "Akşam": (
        (("173718", "Pişmiş gökkuşağı alabalığı", (100, 125)), ("171477", "Fırında tavuk göğsü", (100, 125)),
         ("173757", "Tuzsuz haşlanmış nohut", (150, 200))),
        (("168878", "Pişmiş uzun taneli pirinç", (150, 200)),),
        (("171688", "Kabuklu elma", (150,)),),
        (("171413", "Zeytinyağı", (10, 15)),),
    ),
    "Ara öğün": (
        (("170872", "Az yağlı süt", (200,)), ("171284", "Tam yağlı sade yoğurt", (150,))),
        (("173944", "Muz", (80,)), ("173941", "Kuru kayısı", (30,))),
    ),
    "Peynirli kahvaltı": (
        (("173420", "Feta peyniri", (30, 50)),),
        (("169096", "Salamura yeşil zeytin", (20,)), ("169094", "Konserve olgun zeytin", (20,))),
        (("172688", "Tam buğday ekmeği", (64, 96)),),
        (("170457", "Çiğ domates", (100,)),),
        (("170427", "Çiğ tatlı yeşil biber", (50,)), ("168409", "Kabuklu salatalık", (100,))),
    ),
    "Bakliyat ve tahıl": (
        (("175203", "Tuzsuz haşlanmış beyaz fasulye", (150, 200)),
         ("173757", "Tuzsuz haşlanmış nohut", (150, 200))),
        (("170287", "Pişmiş bulgur", (150, 200)), ("168878", "Pişmiş uzun taneli pirinç", (150, 200))),
        (("171284", "Tam yağlı sade yoğurt", (150,)),),
        (("171413", "Zeytinyağı", (10,)),),
    ),
    "Piyaz ve salata": (
        (("175203", "Tuzsuz haşlanmış beyaz fasulye", (120, 160)),
         ("172421", "Tuzsuz haşlanmış mercimek", (120, 160))),
        (("170000", "Çiğ soğan", (25,)),),
        (("170416", "Taze maydanoz", (5,)),),
        (("170457", "Çiğ domates", (60,)),),
        (("167747", "Çiğ limon suyu", (10,)),),
        (("171413", "Zeytinyağı", (10, 15)),),
    ),
}
LABELS = {fdc: label for groups in GROUPS.values() for group in groups for fdc, label, _ in group}
VERSION = "editor-v3"


def options():
    return {kind: [[dict(key=f"{fdc}:{g}", name=label, fdc=fdc, grams=str(g))
                    for fdc, label, amounts in group for g in amounts] for group in groups]
            for kind, groups in GROUPS.items()}


def _patterns(db, meals, slots):
    if not isinstance(meals, list) or not meals or not isinstance(slots, list) or len(slots) != len(meals):
        raise ValueError("Her öğün için bir seçim yap.")
    available = options()
    patterns, locked, replacements, measures = {}, {}, {}, {}
    for i, (meal, slot) in enumerate(zip(meals, slots)):
        if not meal["at"]:
            raise ValueError(f"{i+1}. öğünün saatini gir.")
        kind = slot["kind"]
        if kind == "locked":
            if not meal["lines"]:
                raise ValueError("Boş öğün kilitlenemez.")
            locked[i] = meal
            continue
        keys = slot.get("choices", [])
        groups = [] if kind in ("custom", "replace") else available.get(kind)
        if (groups is None or not isinstance(keys, list) or len(set(keys)) != len(keys)
                or set(keys) - {row["key"] for group in groups for row in group}):
            raise ValueError("Öğün seçeneklerini yeniden yükle.")
        extra = slot.get("extra", [])
        if not isinstance(extra, list) or any(not isinstance(g, list) for g in extra):
            raise ValueError("Geçersiz katalog grubu.")
        if kind == "replace":
            pos = slot["row"]
            lines = meal["lines"]
            if type(pos) is not int or not 0 <= pos < len(lines) or len(extra) != 1:
                raise ValueError("Değiştirilecek satırı ve tek alternatif grubunu seç.")
            replacements[i] = pos
            if len(lines) > 1:
                locked[i] = dict(meal, lines=lines[:pos] + lines[pos+1:])
        components = []
        for j in range(max(len(groups), len(extra))):
            defaults = (Food(r["fdc"], (Decimal(r["grams"]),))
                        for r in (groups[j] if j < len(groups) else []) if r["key"] in keys)
            component, notes = menu_choices.component(db, defaults, extra[j] if j < len(extra) else [])
            components.append(component)
            if notes:
                measures[i, replacements.get(i, j)] = notes
        if not components or not all(components):
            raise ValueError(f"{i+1}. öğünde her gruptan en az bir seçenek bırak.")
        patterns[i] = Pattern(meal["name"], meal["at"], tuple(components))
    if not patterns:
        raise ValueError("En az bir öğünün kilidini aç.")
    return patterns, locked, replacements, measures


def _goals(data):
    if not isinstance(data, dict) or data.keys() != UNITS.keys():
        raise ValueError("Enerji ve üç makro hedefini gir.")
    targets, rules = [], []
    for code, unit in UNITS.items():
        fields = data[code]
        low = parse(fields["low"])
        high = low if fields["high"] == "" else parse(fields["high"])
        if low > high or type(fields["required"]) is not bool:
            raise ValueError(f"{FIELDS[code][0]} hedef aralığını ve zorunluluğunu kontrol et.")
        targets.append(Target(code, unit, low, high))
        # Even a ranking-only nutrient must have complete data.
        required = fields["required"]
        rules.append(Rule(f"{code}:low", code, unit, ">=", low if required else Decimal(0)))
        if required:
            rules.append(Rule(f"{code}:high", code, unit, "<=", high))
    return tuple(targets), tuple(rules)


def _resolve(payload, control):
    scenario = payload["scenario"]
    if scenario.get("reviewed") is not True:
        raise ValueError("Kurgusal hedefleri, içerikleri ve miktarları doğrula.")
    stamp(payload["date"])
    targets, rules = _goals(scenario["targets"])
    meals = payload["meals"]
    scoped = menu_limits.meal_rules(scenario["mealLimits"], meals) if "mealLimits" in scenario else ()
    menu_limits.check_bounds(rules, scoped, meals)
    client, case = payload.get("client"), payload.get("case")
    saved = workspace.records(client, case) if client is not None or case is not None else ()
    with read_catalog() as db:
        db.execute("BEGIN")
        patterns, locked, replacements, measures = _patterns(db, payload["meals"], scenario["slots"])
        excluded = menu_choices.food_codes(db, scenario.get("excluded", []))
        preferred = menu_choices.food_codes(db, scenario.get("preferred", []))
        if preferred & excluded:
            raise ValueError("Aynı besini tercih ve dışlama listelerine birlikte ekleyemezsin.")
        fixed = build_entries(db, locked.values(), saved)
        if fixed:
            day = analyze_day(fixed)
            nutrients = {n.code: n.value for n in day.nutrients}
            positions = ", ".join(str(i+1) for i in locked)
            for rule in rules:
                value = nutrients.get(rule.code)
                name = FIELDS[rule.code][0]
                if value is None or value.complete_amount is None:
                    raise ValueError(f"Kilitli öğünlerde {name} verisi eksik. Öğün sırası {positions}.")
                if rule.sign == "<=" and value.amount > rule.limit:
                    raise ValueError(f"Kilitli öğünler ({positions}) {name} üst sınırını aşıyor. "
                                     f"{target_decimal(value.amount)} > {rule.limit} {rule.unit}.")
            values = {i+1: {n.code: n.value.complete_amount for n in meal.nutrients}
                      for i, meal in zip(locked, day.meals, strict=True)}
            menu_limits.check_bounds(rules, scoped, meals, values, replacements)
        choices = resolve_slots(db, patterns.values())
    control.check()
    pools = dict(zip(patterns, choices, strict=True))
    for i, entry in zip(locked, fixed, strict=True):
        if i in replacements:
            pos = replacements[i]
            pools[i] = tuple(replace(entry, lines=entry.lines[:pos] + option.lines + entry.lines[pos:])
                             for option in pools[i])
        else:
            pools[i] = (entry,)
    slots = tuple(pools[i] for i in range(len(pools)))
    # Only the explicitly reviewed options and fixed lines participate. This
    # review does not establish allergen safety or any disease-specific rule.
    items = {id(line.item): line.item for slot in slots for e in slot for line in e.lines}
    allowed = set()
    for item in items.values():
        if item.fdc:
            allowed.add((item.fdc, item.source))
        else:
            allowed.update((code, source) for code, source, _ in item.ingredients)
    denied = frozenset(key for key in allowed if key[0] in excluded)
    request = Request(client or "session", case or "session", " ".join(usda.SOURCE), VERSION,
                      slots, rules + scoped, frozenset(allowed - denied), denied, targets,
                      preferred=frozenset(key for key in allowed if key[0] in preferred))
    return request, locked.keys() - replacements.keys(), replacements, items.values(), measures


def _alternative(candidate, locked, replacements, original, request, measures):
    meals = []
    for i, entry in enumerate(candidate.entries):
        lines = []
        for j, line in enumerate(entry.lines):
            item = line.item
            if i in locked or (i in replacements and j != replacements[i]):
                old = original[i]["lines"][j]
                row = {k: old[k] for k in ("fdc", "recipe", "revision", "snapshot", "grams") if k in old}
                lines.append(dict(row, name=item.label, original=item.source))
            elif item.fdc:
                lines.append(dict(fdc=item.fdc, name=LABELS.get(item.fdc, item.label), original=item.label,
                                  grams=target_decimal(line.grams)))
            else:
                lines.append(dict(recipe=item.recipe_id, revision=item.recipe_revision,
                                  name=item.label, original=item.source, grams=target_decimal(line.grams)))
        meal = dict(name=entry.name, at=entry.at, locked=i in locked, lines=lines)
        for j, line in enumerate(entry.lines):
            note = measures.get((i, j), {}).get((line.item.fdc, line.grams))
            if note:
                meal.setdefault("measures", {})[str(j)] = note
        if i in replacements:
            meal["changedRow"] = replacements[i]
        meals.append(meal)
    day = analyze_day(candidate.entries)
    for rule in request.rules:
        if rule.meal:
            nutrients = day.meals[rule.meal - 1].nutrients
            value = next(n.value.complete_amount for n in nutrients if n.code == rule.code)
            meals[rule.meal - 1].setdefault("amounts", {})[rule.code] = target_decimal(value)
    values = {n.code: n.value.complete_amount for n in day.nutrients}
    totals = target_rows(day, request.targets)
    for row in totals:
        row["value"] = target_decimal(values[row["code"]])
    return dict(meals=meals, totals=totals, matched=preferred_codes(candidate, request.preferred))


def _generate(payload):
    applying = payload["action"] == "menu_apply"
    if applying and (payload.get("confirmed") is not True or type(payload.get("index")) is not int):
        raise ValueError("Alternatif seçimi ve açık onay gerekli.")
    control = SearchControl(deadline=monotonic() + 10)
    request, locked, replacements, items, measures = _resolve(payload, control)
    result = preview(request, control=control)
    removed, reasons = set(), set()
    for issue in result.rejected:
        if issue.reason != "excluded":
            raise ValueError("Kilitli öğün veya seçeneklerin kaynak bilgileri eksik.")
        i, j = issue.meal - 1, issue.line - 1
        entry = request.slots[i][issue.option - 1]
        item = entry.lines[j].item
        detail = f"{entry.name} · {issue.line}. satır · {item.label} → FDC {issue.ingredient[0]}"
        if i in locked or (i in replacements and j != replacements[i]):
            raise ValueError(f"Kilitli satır dışlanan besini içeriyor. {detail}")
        removed.add((issue.meal, issue.option))
        reasons.add(detail)
    candidates = [_alternative(c, locked, replacements, payload["meals"], request, measures)
                  for c in result.candidates]
    ranges = (menu_limits.available_ranges(request, removed, control)
              if not candidates and result.checked and not applying else [])
    # The Python process is short-lived. Check all inputs, including unselected
    # catalog items, across calls. The digest is a change detector, not authority.
    state = [VERSION, request.client, request.case, payload["date"], payload["meals"], payload["scenario"],
             [asdict(item) for item in items], candidates]
    token = sha256(json.dumps(state, sort_keys=True, default=str).encode()).hexdigest()
    control.check()
    if applying:
        if token != payload.get("token") or not 0 <= payload["index"] < len(candidates):
            raise ValueError("Önizleme veya katalog değişti. Adayları yeniden oluştur.")
        return {"meals": candidates[payload["index"]]["meals"]}
    return dict(token=token, candidates=candidates, checked=result.checked, distinct=result.distinct,
                removed=len(removed), reasons=sorted(reasons), ranges=ranges,
                incomplete=result.incomplete, violations=result.violations, failures=dict(result.failures))


def handle(payload):
    if payload["action"] == "menu_options":
        return options()
    try:
        if payload["action"] == "menu_search":
            with read_catalog() as db:
                db.execute("BEGIN")
                return menu_choices.search_choices(db, payload["term"])
        return _generate(payload)
    except TimeoutError:
        return {"error": "Arama süresi doldu. Seçenekleri azaltıp yeniden dene."}
    except ValueError as exc:
        return {"error": str(exc)}
    except (KeyError, IndexError, TypeError, AttributeError, ArithmeticError, OSError, sqlite3.Error):
        return {"error": "Katalog, öğün veya hedef bilgilerini kontrol et."}
