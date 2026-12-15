"""Discrete search on explicitly allowed portions. No clinical targets or food selection."""
from dataclasses import replace
from decimal import Decimal as D
from itertools import product
from math import prod
import re

from app.engine.daily import analyze_day
from app.engine.meal import Line

FIELDS = {"energy": ("Enerji", "kcal"), "protein": ("Protein", "g"),
          "carb_total": ("Toplam KH", "g"), "fat": ("Yağ", "g"),
          "na": ("Sodyum", "mg"), "fiber": ("Lif", "g")}
MAX_COMBINATIONS = 25000


def parse(raw):
    if not isinstance(raw, str) or not re.fullmatch(r"[0-9]{1,6}([.,][0-9]{1,4})?", raw):
        raise ValueError("En fazla dört ondalıklı pozitif sayı gir.")
    value = D(raw.replace(",", "."))
    if not value:
        raise ValueError("Hedef ve gramlar pozitif olmalı.")
    return value


def targets(data):
    if not isinstance(data, dict) or data.get("confirmed") is not True:
        raise ValueError("Kurgusal hedefleri, besinleri ve izin verilen miktarları doğrula.")
    raw = data.get("targets")
    if not isinstance(raw, dict) or raw.keys() - FIELDS.keys():
        raise ValueError("Hedef ögelerini kontrol et.")
    goals = {k:parse(v) for k,v in raw.items() if v != ""}
    if not goals.keys() - {"na","fiber"}:
        raise ValueError("En az bir enerji veya makro hedefi gir.")
    return goals


def options(line, raw):
    if not isinstance(raw, str) or len(raw) > 240:
        raise ValueError("Gram seçeneklerini boşlukla ayır. Satır başına en çok 240 karakter gir.")
    amounts = sorted({parse(s) for s in raw.split()} - {line.grams})
    return [line] + [Line(line.item, g) for g in amounts]


def amounts(nutrients, goals):
    by_code = {n.code: n for n in nutrients}
    result = {}
    for code in goals:
        n = by_code.get(code)
        name, unit = FIELDS[code]
        if n is None or n.unit != unit or n.value.complete_amount is None:
            raise ValueError(f"{name} ({unit}) eksik veya birim hatalı. Hedef için tüm satırlar gerekli.")
        result[code] = n.value.complete_amount
    return result


def feasible(values, goals):
    return (("na" not in goals or values["na"] <= goals["na"]) and
            ("fiber" not in goals or values["fiber"] >= goals["fiber"]))


def loss(values, goals):
    return sum(((values[k]-v)/v)**2 for k,v in goals.items() if k not in ("na","fiber"))


def optimize(entries, data):
    goals = targets(data)
    before = analyze_day(entries)
    base = amounts(before.nutrients, goals)
    lines = [line for entry in entries for line in entry.lines]
    allowed = data.get("allowed")
    if not isinstance(allowed, list) or len(allowed) != len(lines):
        raise ValueError("Her satır için gram seçeneklerini kontrol et.")
    choices = {}
    for i, (line, raw) in enumerate(zip(lines, allowed, strict=True)):
        variants = options(line, raw)
        if len(variants) > 1:
            choices[i] = variants
    if not choices:
        raise ValueError("En az bir satıra mevcut miktardan farklı bir gram seçeneği gir.")
    count = prod(map(len, choices.values()))
    if count > MAX_COMBINATIONS:
        raise ValueError("En fazla 25.000 kombinasyon denenir. Gram seçeneklerini azalt.")
    # Each variant is scaled with the same gram/serving logic as a normal meal.
    pools = []
    for variants in choices.values():
        old = amounts(variants[0].contributions(), goals)
        pool = []
        for line in variants:
            new = amounts(line.contributions(), goals)
            pool.append((line, {k:new[k]-old[k] for k in goals}))
        pools.append(pool)
    best, selected = None, {}
    for trial in product(*pools):
        values = base.copy()
        changes = {}
        for index, (line, delta) in zip(choices, trial, strict=True):
            if line is not lines[index]:
                changes[index] = line
                for k in goals:
                    values[k] += delta[k]
        if not feasible(values, goals):
            continue
        rank = (loss(values, goals), len(changes), sum(abs(v.grams-lines[i].grams) for i,v in changes.items()))
        if best is None or rank < best:
            best, selected = rank, changes
    if best is None:
        raise ValueError("Verilen sınırları sağlayan kombinasyon yok. Plan değişmedi.")
    # Recalculate the actual selected plan before presenting it.
    new_lines = iter(selected.get(i, line) for i,line in enumerate(lines))
    plan = tuple(replace(e, lines=tuple(next(new_lines) for _ in e.lines)) for e in entries)
    after = analyze_day(plan)
    final = amounts(after.nutrients, goals)
    if not feasible(final, goals):
        raise ValueError("Sınır doğrulanamadı. Plan değişmedi.")
    if feasible(base, goals) and loss(final, goals) >= loss(base, goals):
        return tuple(entries), before, before, goals, count
    return plan, before, after, goals, count
