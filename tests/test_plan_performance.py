"""Repeatable catalog workload. Timing is diagnostic, never a pass threshold."""
import json
from decimal import Decimal
from statistics import median
from time import perf_counter

from app.database import catalog
from app.database.usda import SOURCE
from app.services.desktop import respond


def distinct_plan(root):
    with catalog.catalog(root) as db:
        db.execute("INSERT INTO sources VALUES(1,?,?, 'test', NULL)", SOURCE)
        for i in range(1, 201):
            db.execute("INSERT INTO foods VALUES(?,1,?,?,'raw')", (i, str(i), f"Test {i}"))
            for code, value in (("energy", i), ("na", 0), ("protein", 1)):
                if code == "protein" and i % 20 == 0:
                    continue
                db.execute("INSERT INTO food_nutrients VALUES(?,?,?,'reported',1,'synthetic')",
                           (i, code, value))
    return dict(action="plan", meals=[
        dict(name=f"Öğün {m + 1}", at=f"{8 + m:02}:00",
             lines=[dict(fdc=str(m * 20 + i), grams="10") for i in range(1, 21)])
        for m in range(10)])


def test_distinct_catalog_plan(tmp_path, monkeypatch):
    monkeypatch.setattr(catalog, "ROOT", tmp_path)
    payload = distinct_plan(tmp_path)
    times = []
    for _ in range(5):
        start = perf_counter()
        encoded = json.dumps(respond(payload), ensure_ascii=False, allow_nan=False)
        times.append((perf_counter() - start) * 1000)
        result = json.loads(encoded)
        assert "error" not in result, result
        assert len(result["meals"]) == 10
        for m, rows in enumerate(result["meals"]):
            nutrients = {row["code"]: row for row in rows}
            assert Decimal(nutrients["energy"]["value"]) == 21 + 40 * m
            assert Decimal(nutrients["protein"]["value"]) == Decimal("1.9")
            assert nutrients["protein"]["gaps"]
        day = {row["code"]: row for row in result["nutrients"]}
        assert Decimal(day["energy"]["value"]) == 2010
        assert Decimal(day["protein"]["value"]) == 19 and day["protein"]["gaps"]
        assert Decimal(day["na"]["value"]) == 0 and not day["na"]["gaps"]
        assert day["fat"]["value"] is None and day["fat"]["gaps"]
    print(f"200 foods (ms): median={median(times):.1f}, min={min(times):.1f}, max={max(times):.1f}")
