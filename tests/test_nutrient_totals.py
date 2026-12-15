from decimal import Decimal as D

import pytest

from app.database.catalog import catalog, totals
from app.database.recipes import Recipe, analysis
from app.engine.integrated import integrated
from app.engine.nutrient_totals import total


def test_partial_and_strict_results(tmp_path):
    items = ((3, D(100)), (2, D(50)), (1, D(50)), (2, D(100)))
    recipe = Recipe("Test", items, D(300), 1)
    with catalog(tmp_path, True) as db:
        assert totals(db, items, "na") == (None, [2, 2])
        strict = {row[0]: row[3:] for row in analysis(db, recipe)}
        assert strict["na"] == (None, [2, 4])
        rows = {row[0]: row[3] for row in integrated(db, recipe, ["0"] * 4)}
        assert rows["na"].amount == 120
        assert rows["na"].complete_amount is None
        assert rows["na"].gaps == (2, 4)
        assert rows["na"].coverage == 50
        assert rows["protein"].complete_amount == strict["protein"][0][0] == D("55.5")
        assert rows["ca"].amount is None


@pytest.mark.parametrize("count,queries", [(1, 3), (100, 3), (501, 5)])
def test_batch_read(tmp_path, count, queries):
    recipe = Recipe("Test", ((1, D(1)),) * count, D(count), 1)
    with catalog(tmp_path, True) as db:
        sql = []
        db.set_trace_callback(sql.append)
        rows = list(integrated(db, recipe, ["0"] * count))
        assert len(sql) == queries
        assert next(row[3] for row in rows if row[0] == "protein").amount == D(count) / 5


@pytest.mark.parametrize("values", [[], [D("-1")], [D("NaN")], [D("Infinity")]])
def test_invalid_contributions(values):
    with pytest.raises(ValueError):
        total(values)
