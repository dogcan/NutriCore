"""Trace missing menu contributions using the items resolved for this preview."""


def _missing(item, required):
    values = {n.code: n.value for n in item.nutrients}
    for code, unit in required.items():
        value = values.get(code)
        if value is not None and value.complete_amount is not None:
            continue
        ingredients = []
        if item.recipe_id and value is not None and value.size == len(item.ingredients):
            ingredients = [dict(position=p, fdc=item.ingredients[p - 1][0]) for p in value.gaps]
        yield dict(code=code, unit=unit, ingredients=ingredients)


def locked_detail(locked, fixed, replacements, rule):
    for i, entry in zip(locked, fixed, strict=True):
        for j, line in enumerate(entry.lines):
            item = line.item
            gap = next(_missing(item, {rule.code: rule.unit}), None)
            if gap is None:
                continue
            # The fixed entry omits the line being replaced.
            row = j + 1 + int(i in replacements and j >= replacements[i])
            source = f"FDC {item.fdc}" if item.fdc else f"Tarif {item.recipe_id} v{item.recipe_revision}"
            if gap["ingredients"]:
                first = gap["ingredients"][0]
                source += f" · {first['position']}. malzeme · FDC {first['fdc']}"
            return f"İlk eksik katkı · {i+1}. öğün · {row}. satır · {source}."
    return "Kilitli satırların veri kapsamını kontrol et."


def sources(result, removed, labels, control):
    """Count each source per line once per surviving combination, across portions."""
    rows = []
    for meal, slot in enumerate(result.request.slots, 1):
        required = {r.code: r.unit for r in result.request.rules if r.meal in (None, meal)}
        cache, groups = {}, {}
        kept = 0
        for option, entry in enumerate(slot, 1):
            control.check()
            if (meal, option) in removed:
                continue
            kept += 1
            for pos, line in enumerate(entry.lines, 1):
                item = line.item
                # The slot builder shares one resolved item across its portions.
                key = id(item)
                if key not in cache:
                    cache[key] = list(_missing(item, required))
                if not cache[key]:
                    continue
                if (pos, key) not in groups:
                    name = labels.get(item.fdc, item.label.removesuffix(f" • FDC {item.fdc}"))
                    if item.recipe_id:
                        name = item.label.removesuffix(f" • {item.source}")
                    groups[pos, key] = dict(meal=meal, line=pos, name=name, fdc=item.fdc,
                                            recipe=item.recipe_id, revision=item.recipe_revision,
                                            nutrients=cache[key], count=0)
                groups[pos, key]["count"] += 1
        # Every kept option pairs with all kept options in the other meals.
        for row in groups.values():
            row["count"] *= result.checked // kept
            rows.append(row)
    return rows
