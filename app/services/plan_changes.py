"""Read-only comparison of saved meal lines within a single plan series."""
from collections import Counter, defaultdict


def portions(entries):
    groups = defaultdict(Counter)
    occurrences = Counter()
    for meal in entries:
        key = meal.name, meal.at
        occurrences[key] += 1
        for line in meal.lines:
            groups[(*key, occurrences[key], line.item)][line.grams] += 1
    return groups


def changes(before, after):
    old, new = portions(before), portions(after)
    result = []
    for key in dict.fromkeys((*old, *new)):
        name, at, occurrence, item = key
        removed = list((old[key] - new[key]).elements())
        added = list((new[key] - old[key]).elements())
        # Only infer a portion change when the remaining pair is unambiguous.
        if len(removed) == len(added) == 1:
            pairs = [(removed[0], added[0])]
        else:
            pairs = [(g, None) for g in removed] + [(None, g) for g in added]
        label = item.label.removesuffix(f" • FDC {item.fdc}") if item.fdc else item.label
        for left, right in pairs:
            result.append(dict(meal=name, at=at, occurrence=occurrence, food=label,
                               fdc=item.fdc, recipe=item.recipe_id, revision=item.recipe_revision,
                               before=None if left is None else str(left),
                               after=None if right is None else str(right)))
    return result


def previous_changes(rows, selected):
    previous = next((r for r in rows if r.series == selected.series
                     and r.revision == selected.revision - 1 and r.content.kind == "plan"), None)
    if previous is None:
        raise ValueError("Bu planın önceki sürümü bulunamadı.")
    return changes(previous.content.entries, selected.content.entries)
