"""Stateless, read-only daily alternatives for the desktop teaching editor."""
from contextlib import contextmanager
from dataclasses import asdict, replace
from datetime import timedelta
from decimal import Decimal
from hashlib import sha256
import json
import sqlite3
from time import monotonic

from pydantic import ValidationError

from app.clinical.laboratory import stamp
from app.clinical.menu_sodium import SodiumExercise
from app.database import usda
from app.database.catalog import read_catalog
from app.engine.daily import analyze_day
from app.engine.menu_search import Rule, SearchControl
from app.engine.optimization import FIELDS, parse
from app.engine.targets import Target
from app.services import (
    desktop_week, menu_carbs, menu_choices, menu_gaps, menu_limits, menu_review, menu_sodium, workspace,
)
from app.services.desktop_plan import build_entries, target_decimal, target_rows
from app.services.menu_builder import Food, Pattern, resolve_slots
from app.services.menu_daily import UNITS
from app.services.menu_preview import (
    Request, content_comparison, preference_summary, preview, ranked_pool, ranking_reason,
)
from app.services.menu_week import check_repeat_limit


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
    "Tahinli kahvaltı": (
        (("170189", "Kavrulmuş susam tahini", (20, 30)),),
        (("169640", "Bal", (15,)), ("174665", "Kuru incir", (30,))),
        (("172688", "Tam buğday ekmeği", (64,)),),
        (("170872", "Az yağlı süt", (200,)), ("171284", "Tam yağlı sade yoğurt", (150,))),
    ),
    "Bulgur salatası": (
        (("173757", "Tuzsuz haşlanmış nohut", (120,)),
         ("172421", "Tuzsuz haşlanmış mercimek", (120,))),
        (("170287", "Pişmiş bulgur", (150, 200)),),
        (("170108", "Çiğ tatlı kırmızı biber", (60,)),),
        (("170416", "Taze maydanoz", (10,)),),
        (("167747", "Çiğ limon suyu", (15,)),),
        (("171413", "Zeytinyağı", (10,)),),
    ),
    "Balık ve roka": (
        (("173718", "Pişmiş gökkuşağı alabalığı", (120, 160)),
         ("173694", "Pişmiş levrek (çeşitli türler)", (120, 160))),
        (("170440", "Tuzsuz haşlanmış kabuksuz patates", (150, 200)),),
        (("169387", "Çiğ roka", (50,)),),
        (("170000", "Çiğ soğan", (25,)),),
        (("167747", "Çiğ limon suyu", (15,)),),
        (("171413", "Zeytinyağı", (10,)),),
    ),
    "Meyve ve kuruyemiş": (
        (("169118", "Çiğ armut", (150,)), ("169097", "Çiğ portakal", (150,)),
         ("174665", "Kuru incir", (30,))),
        (("170567", "Badem", (20,)), ("170581", "Fındık", (20,))),
    ),
    "Yoğurtlu salata": (
        (("171284", "Tam yağlı sade yoğurt", (150,)),),
        (("168409", "Kabuklu salatalık", (100,)), ("170393", "Çiğ havuç", (80,))),
        (("169230", "Çiğ sarımsak", (3,)),),
        (("172233", "Taze dereotu", (5,)), ("173475", "Taze yeşil nane", (5,))),
    ),
}
LABELS = {fdc: label for groups in GROUPS.values() for group in groups for fdc, label, _ in group}
VERSION = "editor-v7"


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


def _goals(data, priority):
    if not isinstance(data, dict) or data.keys() != UNITS.keys():
        raise ValueError("Enerji ve üç makro hedefini gir.")
    targets, rules = {}, []
    for code, unit in UNITS.items():
        fields = data[code]
        if not isinstance(fields, dict) or fields.keys() != {"low", "high", "required"}:
            raise ValueError(f"{FIELDS[code][0]} hedef alanlarını kontrol et.")
        low = parse(fields["low"])
        high = low if fields["high"] == "" else parse(fields["high"])
        if low > high or type(fields["required"]) is not bool:
            raise ValueError(f"{FIELDS[code][0]} hedef aralığını ve zorunluluğunu kontrol et.")
        targets[code] = Target(code, unit, low, high)
        # Even a ranking-only nutrient must have complete data.
        required = fields["required"]
        rules.append(Rule(f"{code}:low", code, unit, ">=", low if required else Decimal(0)))
        if required:
            rules.append(Rule(f"{code}:high", code, unit, "<=", high))
    # Keep rule evaluation and failure reports independent of ranking priority.
    return tuple(targets[code] for code in priority), tuple(rules)


@contextmanager
def _on_date(day):
    try:
        yield
    except ValueError as exc:
        if day is None:
            raise
        raise ValueError(f"{day} · {exc}") from exc


def _daily_settings(scenario, start, weekly):
    priority = scenario.get("targetOrder", list(UNITS))
    if (not isinstance(priority, list) or len(priority) != len(UNITS)
            or not all(isinstance(code, str) for code in priority) or set(priority) != UNITS.keys()):
        raise ValueError("Hedef önceliği için enerji, protein, toplam KH ve yağı birer kez sırala.")
    base = _goals(scenario["targets"], priority)
    if not weekly:
        if "dayTargets" in scenario or "maxRepeats" in scenario:
            raise ValueError("Tarihe özel hedefler ve tekrar sınırı yalnız haftalık aramada kullanılabilir.")
        return {None: base}
    check_repeat_limit(scenario.get("maxRepeats", 4))
    if start.toordinal() + 6 > start.max.toordinal():
        raise ValueError("Başlangıç tarihinden itibaren yedi gün seçilebilmeli.")
    dates = [(start + timedelta(days=i)).isoformat() for i in range(7)]
    overrides = scenario.get("dayTargets", {})
    if not isinstance(overrides, dict) or overrides.keys() - set(dates):
        raise ValueError("Tarihe özel hedefler seçilen haftanın içinde olmalı.")
    settings = {}
    for day in dates:
        with _on_date(day):
            goals = base
            if day in overrides:
                changes = overrides[day]
                if not isinstance(changes, dict) or not changes or changes.keys() - UNITS.keys():
                    raise ValueError("Tarihe özel hedef ögelerini kontrol et.")
                goals = _goals({**scenario["targets"], **changes}, priority)
            settings[day] = goals
    return settings


def _sodium(fields, client, case, day, age):
    required = {"client", "case", "date", "scope", "eligible", "exclusions", "saltConfirmed",
                "saltG", "upperMg", "sign", "source", "approved"}
    if not isinstance(fields, dict) or fields.keys() != required:
        raise ValueError("Günlük sodyum sınırını ve beyanları kontrol et.")
    exercise = SodiumExercise(
        client=fields["client"], case=fields["case"], day=stamp(fields["date"]), age=age,
        scope=fields["scope"], eligible=fields["eligible"], exclusions_reviewed=fields["exclusions"],
        matched=fields["approved"], approved=fields["approved"], source=fields["source"],
        standard_salt=fields["saltConfirmed"], outside_only=fields["saltConfirmed"],
        extra_salt_g=fields["saltG"], upper_mg=fields["upperMg"], sign=fields["sign"])
    return menu_sodium.prepare(exercise, client=client, case=case, day=day)


def _sodium_fields(scenario, weekly, settings):
    if "sodium" in scenario:
        if weekly or "weekSodium" in scenario:
            raise ValueError("Tek günlük sodyum beyanı yalnız tek günlük aramada kullanılabilir.")
        return {None: scenario["sodium"]}
    if "weekSodium" not in scenario:
        return {}
    fields = scenario["weekSodium"]
    if not weekly or not isinstance(fields, dict) or fields.keys() - settings.keys():
        raise ValueError("Sodyum beyanları yalnız seçilen haftanın yedi tarihine ait olmalı.")
    for day in settings:
        if day not in fields:
            raise ValueError(f"{day} · Günlük sodyum beyanı eksik.")
    return fields


def _sodium_limit(check):
    limits = check.budget
    return dict(source=check.exercise.source, sign=limits.sign,
                upperMg=target_decimal(limits.upper_mg), outsideMg=target_decimal(limits.outside_mg),
                foodLimitMg=target_decimal(limits.food_limit_mg))


def _resolve(payload, control):
    scenario = payload["scenario"]
    if scenario.get("reviewed") is not True:
        raise ValueError("Kurgusal hedefleri, içerikleri ve miktarları doğrula.")
    start = stamp(payload["date"])
    meals = payload["meals"]
    common = menu_limits.meal_rules(scenario["mealLimits"], meals) if "mealLimits" in scenario else ()
    weekly = payload["action"].startswith("menu_week")
    settings = _daily_settings(scenario, start, weekly)
    client, case = payload.get("client"), payload.get("case")
    declarations = _sodium_fields(scenario, weekly, settings)
    week_carbs = menu_carbs.weekly_fields(scenario, weekly, settings)
    if weekly and "type2Carbs" in scenario:
        raise ValueError("Tip 2 KH denemesi bu beyanla yalnız tek günde kullanılabilir.")
    carbs = "type2Carbs" in scenario or bool(week_carbs)
    if carbs and declarations:
        if scenario.get("combinedApproved") is not True:
            raise ValueError("Sodyum ve toplam KH için birlikte denemeyi onayla veya ayrı aramalar yap.")
    elif "combinedApproved" in scenario:
        raise ValueError("Birlikte deneme için hem sodyum hem toplam KH beyanı gerekli.")
    scoped = {}
    for day, (_, rules) in settings.items():
        with _on_date(day):
            scoped[day] = (menu_carbs.dated_limits(common, week_carbs[day]["limits"], meals)
                           if week_carbs else common)
            menu_limits.check_bounds(rules, scoped[day], meals)
    sodium = {}
    if carbs or declarations:
        saved, age = workspace.records_with_age(client, case)
        for day, (targets, rules) in settings.items():
            with _on_date(day):
                plan_day = stamp(day) if weekly else start
                if carbs:
                    fields = ({k: v for k, v in week_carbs[day].items() if k != "limits"}
                              if week_carbs else scenario["type2Carbs"])
                    menu_carbs.validate(fields, client=client, case=case, day=plan_day,
                                        age=age, meals=meals, rules=rules + scoped[day])
                if declarations:
                    check = _sodium(declarations[day], client, case, plan_day, age)
                    sodium[day] = check
                    settings[day] = targets, (*rules, check.rule)
    else:
        saved = workspace.records(client, case) if client is not None or case is not None else ()
    with read_catalog() as db:
        db.execute("BEGIN")
        patterns, locked, replacements, measures = _patterns(db, payload["meals"], scenario["slots"])
        excluded = menu_choices.food_codes(db, scenario.get("excluded", []))
        preferred = menu_choices.food_codes(db, scenario.get("preferred", []))
        if preferred & excluded:
            raise ValueError("Aynı besini tercih ve dışlama listelerine birlikte ekleyemezsin.")
        wanted = scenario.get("preferredMeals", {})
        if not isinstance(wanted, dict) or not wanted.keys() <= preferred or any(
                type(meal) is not int or not 1 <= meal <= len(meals) for meal in wanted.values()):
            raise ValueError("Tercih edilen besini ve öğün sırasını kontrol et.")
        fixed = build_entries(db, locked.values(), saved)
        if fixed:
            day = analyze_day(fixed)
            nutrients = {n.code: n.value for n in day.nutrients}
            positions = ", ".join(str(i+1) for i in locked)
            values = {i+1: {n.code: n.value.complete_amount for n in meal.nutrients}
                      for i, meal in zip(locked, day.meals, strict=True)}
            for date, (_, rules) in settings.items():
                with _on_date(date):
                    for rule in rules:
                        value = nutrients.get(rule.code)
                        name = FIELDS[rule.code][0]
                        if value is None or value.complete_amount is None:
                            detail = menu_gaps.locked_detail(locked, fixed, replacements, rule)
                            raise ValueError(f"Kilitli öğünlerde {name} verisi eksik. {detail}")
                        if rule.code == "na" and (value.amount > rule.limit or
                                                  (rule.sign == "<" and value.amount == rule.limit)):
                            raise ValueError(f"Kilitli öğünler ({positions}) ve plan dışı tuz sodyum sınırıyla "
                                             f"çelişiyor. Besinlerden {target_decimal(value.amount)} mg, "
                                             f"gereken {rule.sign} {target_decimal(rule.limit)} mg.")
                        if rule.sign == "<=" and value.amount > rule.limit:
                            raise ValueError(f"Kilitli öğünler ({positions}) {name} üst sınırını aşıyor. "
                                             f"{target_decimal(value.amount)} > {rule.limit} {rule.unit}.")
                    menu_limits.check_bounds(rules, scoped[date], meals, values, replacements)
        choices = resolve_slots(db, patterns.values())
        names = {}
        if weekly:
            names = desktop_week.ingredient_names(db, (e for slot in (*choices, fixed) for e in slot))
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
    preferred_keys = frozenset(key for key in allowed if key[0] in preferred)
    # A valid catalog preference may have no available option in these slots.
    available = {code for code, _ in preferred_keys}
    preferred_meals = tuple(sorted((code, meal) for code, meal in wanted.items() if code in available))
    requests = {date: Request(client or "session", case or "session", " ".join(usda.SOURCE), VERSION,
                              slots, rules + scoped[date], frozenset(allowed - denied), denied, targets,
                              preferred=preferred_keys, diversify=not weekly, preferred_meals=preferred_meals)
                for date, (targets, rules) in settings.items()}
    return requests, locked.keys() - replacements.keys(), replacements, items.values(), measures, names, sodium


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
    matched, locations, _ = preference_summary(candidate, request)
    return dict(meals=meals, totals=totals, matched=matched, preferenceLocations=locations)


def _stats(result, combined):
    stats = dict(checked=result.checked, distinct=result.distinct, incomplete=result.incomplete,
                 violations=result.violations, failures=dict(result.failures))
    # Several excluded ingredients can reject the same option.
    excluded = [set() for _ in result.request.slots]
    for issue in result.rejected:
        excluded[issue.meal - 1].add(issue.option)
    rows = [dict(total=len(slot), excluded=len(removed))
            for slot, removed in zip(result.request.slots, excluded, strict=True)]
    if result.checked:
        for row, summary in zip(rows, result.meal_options, strict=True):
            row.update(asdict(summary.counts), distinct=summary.distinct)
    stats["mealOptions"] = rows
    if combined and result.checked:
        groups = dict(result.failure_groups)
        stats["breakdown"] = dict(
            passed=result.checked - result.incomplete - result.violations,
            sodiumOnly=groups.pop(("na",), 0),
            carbsOnly=groups.pop(("carb_total",), 0),
            both=groups.pop(("carb_total", "na"), 0),
            other=sum(groups.values()),
        )
    return stats


def _generate(payload):
    weekly = payload["action"].startswith("menu_week")
    saving = payload["action"] == "menu_week_save"
    if saving and (payload.get("confirmed") is not True or not payload.get("client") or not payload.get("case")):
        raise ValueError("Haftayı kaydetmek için v3 danışanı ve açık onay gerekli.")
    applying = payload["action"] in ("menu_apply", "menu_week_apply")
    if applying and (payload.get("confirmed") is not True or type(payload.get("index")) is not int):
        raise ValueError("Alternatif seçimi ve açık onay gerekli.")
    control = SearchControl(deadline=monotonic() + 10)
    requests, locked, replacements, items, measures, names, sodium = _resolve(payload, control)
    cache, results = {}, {}
    for date, request in requests.items():
        key = request.targets, request.rules
        if key not in cache:
            cache[key] = (ranked_pool if weekly else preview)(request, control=control)
        results[date] = cache[key]
        if not cache[key].candidates:
            break
    # For an empty search explain the first failing day only.
    failed = next((d for d, result in results.items() if not result.candidates), None)
    result = results[failed] if failed else next(iter(results.values()))
    request = result.request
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

    week_carbs = payload["scenario"].get("weekType2Carbs")

    def render(candidate, daily=request, date=None):
        row = _alternative(candidate, locked, replacements, payload["meals"], daily, measures)
        if "type2Carbs" in payload["scenario"] or week_carbs:
            with _on_date(date):
                row["carbs"] = menu_carbs.distribution(candidate, daily.rules)
                if week_carbs:
                    row["carbSource"] = week_carbs[date]["source"].strip()
                    row["carbBounds"] = menu_carbs.displayed_limits(daily.rules, row["meals"])
        if sodium:
            # Identical food bounds may share a pool even when outside salt differs.
            # Check the selected portions against the original declaration for this date.
            with _on_date(date):
                check = sodium[date]
                food = candidate.amounts[daily.rules.index(check.rule)]
                total = check.total(food)
                row["sodium"] = dict(foodMg=_mg(food), totalMg=_mg(total),
                                     exactFood=str(food), exactTotal=str(total))
                if weekly:
                    row["sodiumLimit"] = _sodium_limit(check)
        first = results[date].candidates[0]
        row["review"] = menu_review.selection(daily, candidate, first, sodium[date] if sodium else None,
                                             "carbs" in row)
        if candidate is not first:
            reason = ranking_reason(first, candidate, daily)
            if weekly:
                # The other rows are different dates, not competing alternatives.
                row["review"]["againstDailyFirst"] = reason
            else:
                row["rankReason"] = reason
        return row

    # The Python process is short-lived. Check all inputs, including unselected
    # catalog items, across calls. The digest is a change detector, not authority.
    state = [VERSION, request.client, request.case, payload["date"], payload["meals"], payload["scenario"],
             [asdict(item) for item in items]]

    def digest(output):
        return sha256(json.dumps([*state, output], sort_keys=True, default=str).encode()).hexdigest()

    combined = payload["scenario"].get("combinedApproved") is True
    stats = dict(removed=len(removed), reasons=sorted(reasons), **_stats(result, combined))
    direct = applying or saving or payload["action"] in ("menu_week_purchase", "menu_week_options")
    if result.incomplete and not direct:
        stats["missingSources"] = menu_gaps.sources(result, removed, LABELS, control)
    if failed:
        if payload["action"] != "menu_week":
            raise ValueError(f"{failed} için aday kalmadı. Haftayı yeniden oluştur.")
        stats["failedDate"] = failed
    elif weekly:
        week = desktop_week.generate(payload, results, render, digest, names, LABELS, control)
        if "weekConflict" in week and "candidates" not in week:
            return week
        if len(cache) > 1:
            stats["dailyStats"] = {d: _stats(r, combined) for d, r in results.items()}
        return week if direct else dict(week, **stats)
    candidates = [render(c) for c in result.candidates]
    if not weekly:
        for row, candidate in zip(candidates, result.candidates, strict=True):
            row["diversity"] = content_comparison(candidate, result.candidates[0])
    if sodium:
        stats["sodium"] = _sodium_limit(sodium[failed])
    if "type2Carbs" in payload["scenario"]:
        stats["carbSource"] = payload["scenario"]["type2Carbs"]["source"].strip()
    if week_carbs and failed:
        stats["carbSource"] = week_carbs[failed]["source"].strip()
    groups = stats.get("breakdown")
    if not candidates and groups and not groups["passed"] and groups["sodiumOnly"] and groups["carbsOnly"]:
        stats["profileConflict"] = menu_review.conflict(result, sodium[failed])
        overlaps = menu_review.carb_overlaps(result)
        if overlaps:
            stats["carbOverlaps"] = overlaps
    if not candidates and "carbSource" in stats:
        target = next(t for t in request.targets if t.code == "carb_total")
        stats["carbTarget"] = dict(low=target_decimal(target.low), high=target_decimal(target.high))
        stats["carbBounds"] = menu_carbs.displayed_limits(request.rules, payload["meals"])
    stats["ranges"] = []
    if not candidates and result.checked and not applying:
        stats.update(menu_limits.failed_options(result, removed, LABELS, replacements, control))
    token = digest(candidates)
    control.check()
    if applying:
        if token != payload.get("token") or not 0 <= payload["index"] < len(candidates):
            raise ValueError("Önizleme veya katalog değişti. Adayları yeniden oluştur.")
        return {"meals": candidates[payload["index"]]["meals"]}
    return dict(token=token, candidates=candidates, **stats,
                **menu_limits.failed_intervals(request.rules, result))


def _mg(value):
    if 0 < value * 10000 < 1:
        return "<0.0001"
    text = format(value, ".4f").rstrip("0").rstrip(".")
    return text if Decimal(text) == value else "≈" + text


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
    except ValidationError:
        return {"error": "Menü veya kayıt bilgileri doğrulanamadı."}
    except ValueError as exc:
        return {"error": str(exc)}
    except (KeyError, IndexError, TypeError, AttributeError, ArithmeticError, OSError, sqlite3.Error):
        return {"error": "Katalog, öğün veya hedef bilgilerini kontrol et."}
