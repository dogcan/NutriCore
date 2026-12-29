"""Review a finite teaching catalog against explicit ingredient decisions.

Keys are (food identifier, source) pairs, never inferred from food labels.
These decisions do not establish allergen or cross-contact safety.
"""
from dataclasses import dataclass

from app.engine.daily import Entry


@dataclass(frozen=True)
class Rejection:
    meal: int
    option: int
    line: int
    reason: str
    ingredient: tuple[str, str] | None = None


@dataclass(frozen=True)
class CatalogReview:
    slots: tuple[tuple[Entry, ...], ...]
    rejected: tuple[Rejection, ...]


def _issues(item, allowed, excluded):
    if not item.source.strip() or bool(item.fdc) == (item.recipe_id is not None):
        yield "source", None
        return
    if item.fdc:
        if item.ingredients or item.recipe_revision is not None:
            yield "source", None
            return
        keys = [(item.fdc, item.source)]
    else:
        if not item.ingredients or any(type(x) is not int or x < 1
                                       for x in (item.recipe_id, item.recipe_revision)):
            yield "recipe", None
            return
        keys = []
        for code, source, grams in item.ingredients:
            if not grams.is_finite() or grams <= 0:
                yield "quantity", (code, source)
                continue
            keys.append((code, source))
    for key in keys:
        if not all(isinstance(part, str) and part.strip() for part in key):
            yield "source", key
        elif key in excluded:
            yield "excluded", key
        elif key not in allowed:
            yield "unknown", key


def review(slots, *, allowed, excluded):
    """Preserve empty slots so an exhausted pool cannot silently drop a meal."""
    allowed, excluded = frozenset(allowed), frozenset(excluded)
    if allowed & excluded:
        raise ValueError("Aynı kaynak hem izinli hem dışlanmış.")
    kept, rejected = [], []
    for i, options in enumerate(slots, 1):
        accepted = []
        for j, entry in enumerate(options, 1):
            issues = [Rejection(i, j, k, reason, key)
                      for k, line in enumerate(entry.lines, 1)
                      for reason, key in _issues(line.item, allowed, excluded)]
            if issues:
                rejected.extend(issues)
            else:
                accepted.append(entry)
        kept.append(tuple(accepted))
    return CatalogReview(tuple(kept), tuple(rejected))
