from copy import deepcopy
from fractions import Fraction
import json
import shutil

import pytest

from app.database import catalog, clients, portions, recipes, usda
from app.services.case_view import example
from app.services.desktop import respond


@pytest.fixture(scope="module")
def source(tmp_path_factory):
    root = tmp_path_factory.mktemp("desktop_menu")
    usda.import_usda(root)
    portions.ingest(root)
    with catalog.catalog(root) as db:
        recipes.setup(db)
        recipes.save(db, recipes.soup(db))
    return root / "foods.sqlite3"


@pytest.fixture
def data(source, tmp_path, monkeypatch):
    monkeypatch.setattr(catalog, "ROOT", tmp_path)
    shutil.copyfile(source, tmp_path / "foods.sqlite3")
    options = respond({"action": "menu_options"})
    meals, slots = [], []
    for name, at in (("Kahvaltı", "08:00"), ("Öğle", "12:30"), ("Akşam", "19:00")):
        meals.append(dict(name=name, at=at, lines=[]))
        slots.append(dict(kind=name, choices=[r["key"] for g in options[name] for r in g]))
    targets = {code: dict(low=lo, high=hi, required=False) for code, lo, hi in (
        ("energy", "1750", ""), ("protein", "80", "90"), ("carb_total", "220", "225"), ("fat", "55", "60"))}
    return dict(action="menu_preview", date="2026-12-30", meals=meals,
                scenario=dict(reviewed=True, slots=slots, targets=targets))


def apply(data, result, **patch):
    return respond({**data, "action": "menu_apply", "confirmed": True, "token": result["token"],
                    "index": 0, **patch})


def week_request(data):
    data["action"] = "menu_week"
    data["scenario"]["mainMeal"] = 2
    return data


def week_action(data, week, index, **patch):
    return respond({**data, "action": "menu_week_apply", "confirmed": True, "token": week["token"],
                    "selection": week["selection"], "index": index, **patch})


@pytest.fixture
def saved_week_input(data):
    client, case = clients.save_versioned(example())
    owner = dict(client=client, case=case)
    data.update(owner)
    week_request(data)
    only_meal(data, [dict(PEAR, fdc=code) for code in
                     ("169118", "171688", "171477", "173718", "173757", "170457", "168409", "171284")],
              [dict(SOUP, low="1", high="1")])
    data["scenario"]["mainMeal"] = 0
    initial = respond(data)
    week = week_action(data, initial, 2, action="menu_week_renew")
    assert initial["selection"] != week["selection"]
    save = dict(data, action="menu_week_save", confirmed=True, title="Hafta A",
                token=week["token"], selection=week["selection"])
    return owner, week, save


def test_week_purchase_uses_exact_total_and_rechecks_basis_and_selection(data, tmp_path):
    dated_input(data)
    week = respond(data)
    pear = next(r for r in week["shopping"] if r["fdc"] == "169118")
    assert pear["grams"] == "100"
    basis = dict(fdc=pear["fdc"], source=pear["source"], net="80", raw="100,00", package="125",
                 evidence="  Deneme tartımı  ")
    query = dict(data, action="menu_week_purchase", token=week["token"], selection=week["selection"],
                 shopping=[], grams="9000", packages=72)
    path = tmp_path / "foods.sqlite3"
    before = path.read_bytes()
    for package, count in (("125,0001", "1"), ("125", "1"), ("124.9999", "2"), ("", None)):
        answer = respond(dict(query, basis=dict(basis, package=package)))
        assert answer["grams"] == "100" and answer["rawGrams"] == "125"
        assert answer["rawDisplay"] == "125.00" and answer["packages"] == count
        assert answer["evidence"] == "Deneme tartımı" and answer["raw"] == "100"
    tiny = respond(dict(query, basis=dict(basis, net="100", raw="0.0001", package="0.0001")))
    assert tiny["rawGrams"] == "1/10000" and tiny["rawDisplay"] == "<0.01" and tiny["packages"] == "1"
    for patch in (dict(evidence=" "), dict(evidence="a\nb"), dict(evidence="x"*161),
                  dict(fdc="9999999"), dict(source=pear["source"]+" X"), dict(net="0"), dict(raw="-1"),
                  dict(net="1e1"), dict(package="0"), dict(package="1.00001"), dict(package=True),
                  dict(raw="Infinity"), dict(net=None), dict(grams="1")):
        assert "error" in respond(dict(query, basis=dict(basis, **patch)))
    for invalid in (None, {}, [], [basis, basis]):
        assert "error" in respond(dict(query, basis=invalid))
    assert "error" in respond(dict(query, basis=basis, token="old"))
    assert path.read_bytes() == before and not (tmp_path / "clients.sqlite3").exists()
    with catalog.catalog() as db:
        db.execute("UPDATE foods SET name='Changed' WHERE external_id='169118'")
    assert "değişti" in respond(dict(query, basis=basis))["error"]


def test_package_price_uses_whole_packs_exact_cents_and_explicit_evidence(data):
    dated_input(data)
    week = respond(data)
    pear = next(r for r in week["shopping"] if r["fdc"] == "169118")
    basis = dict(fdc=pear["fdc"], source=pear["source"], net="80", raw="100", package="124.9999",
                 evidence="Kurgusal tartım")
    query = dict(data, action="menu_week_purchase", token=week["token"], selection=week["selection"],
                 packages=1, totalCents="1")

    def calculate(**patch):
        return respond(dict(query, basis=dict(basis, **patch)))

    assert "price" not in calculate()
    price = dict(amount="12,05", currency="TRY", region=" İzmir ", date="2028-02-29", source=" Etiket ")
    assert calculate(price=price)["price"] == dict(unitCents="1205", totalCents="2410", currency="TRY",
                                                  region="İzmir", date="2028-02-29", source="Etiket")
    for amount, cents in (("0", "0"), ("0.01", "1"), ("2,3", "230"), ("12", "1200")):
        assert calculate(price=dict(price, amount=amount), package="125")["price"]["totalCents"] == cents
    large = calculate(package="0.0001", price=dict(price, amount="999999999.99"))
    assert large["price"]["totalCents"] == str(1250000 * 99999999999)
    assert "error" in calculate(price=price, package="")
    for invalid in (None, False, [], {}, dict(price, currency="USD"), dict(price, date="2026-02-29"),
                    dict(price, source=" "), dict(price, region="a\nb"), dict(price, region="x"*101),
                    dict(price, totalCents="0"), {k: v for k, v in price.items() if k != "source"}):
        assert "error" in calculate(price=invalid)
    for invalid in ("", "1,001", "1.", "-1", "1e2", "1 000", "1000000000", True, None, 1.2):
        assert "error" in calculate(price=dict(price, amount=invalid))


@pytest.mark.windows_profile
def test_week_purchase_recomputes_recipe_contributions_offline_without_writing(saved_week_input, tmp_path):
    owner, week, save = saved_week_input
    salt = next(r for r in week["shopping"] if r["fdc"] == "173468")
    basis = dict(fdc=salt["fdc"], source=salt["source"], net="3", raw="4", package="7,7777",
                 evidence="Kurgusal örnek ve ambalaj")
    preview = respond(dict(save, action="menu_week_purchase", basis=basis))
    assert preview["grams"] == "35/6" and preview["rawGrams"] == "70/9"
    assert preview["rawDisplay"] == "≈7.78" and preview["packages"] == "2"
    priced = dict(basis, price=dict(amount="4,99", currency="TRY", date="2026-12-31",
                                    region="Ankara", source="Kurgusal raf etiketi"))
    priced_preview = respond(dict(save, action="menu_week_purchase", basis=priced))
    assert respond(dict(owner, action="plan_list")) == []
    saved = respond(save)
    (tmp_path / "foods.sqlite3").rename(tmp_path / "offline.sqlite3")
    query = dict(owner, action="plan_week_purchase", id=saved["id"], basis=basis, grams="0")
    db = tmp_path / "clients.sqlite3"
    before = db.read_bytes()
    assert respond(query) == preview
    offline = respond(dict(query, basis=priced))
    assert offline == priced_preview
    assert offline["price"]["totalCents"] == "998"
    assert "error" in respond(dict(query, basis=dict(basis, source="Başka hazırlama")))
    assert "error" in respond(dict(query, id="unknown"))
    assert "evidence" not in str(respond(dict(owner, action="plan_week", id=saved["id"])))
    assert db.read_bytes() == before and not (tmp_path / "foods.sqlite3").exists()
    other, case = clients.save_versioned(example())
    assert "error" in respond(dict(query, client=other, case=case))
    clients.revise(owner["client"], owner["case"], example())
    assert "error" in respond(query)


@pytest.mark.windows_profile
def test_week_save_reopens_seven_snapshots_and_shopping_without_catalog(saved_week_input, tmp_path, monkeypatch):
    owner, week, save = saved_week_input
    draft = respond(dict(owner, action="plan_save", title="Taslak", kind="draft",
                         date=save["date"], meals=save["meals"], confirmed=True))
    backups = []
    monkeypatch.setattr("app.services.local_backups.after_save", lambda: backups.append(True))
    result = respond(dict(save, candidates=[], shopping=[], clearDraft=draft["id"]))
    assert result["created"] and respond(save) == dict(result, created=False)
    assert backups == [True]
    rows = respond(dict(owner, action="plan_list"))
    assert len(rows) == 8 and rows[-1]["id"] == draft["id"]
    plans = rows[:-1]
    assert all(r["week"] == result["id"] and r["version"] == 1 for r in plans)
    assert len({r["series"] for r in plans}) == 7
    assert len({r["created"] for r in plans}) == 1
    assert b"Hafta A" not in (tmp_path / "clients.sqlite3").read_bytes()
    # A new process can open all meals, target comparisons and recipe contributions offline.
    (tmp_path / "foods.sqlite3").rename(tmp_path / "offline.sqlite3")
    request = dict(owner, action="plan_week", id=result["id"])
    stored = respond(request)
    assert len(stored["days"]) == 7
    for old, day in zip(week["candidates"], stored["days"], strict=True):
        assert day["date"] == old["date"]
        assert day["totals"] == {r["code"]: r["value"] for r in old["totals"]}
        opened = respond(dict(owner, action="plan_open", id=day["id"]))
        check = respond(dict(owner, action="plan", meals=opened["meals"], targetSource=day["id"]))
        assert [r["difference"] for r in check["targets"]] == [r["difference"] for r in old["totals"]]
    assert [(x["fdc"], x["grams"], x["parts"]) for x in stored["shopping"]] == [
        (x["fdc"], x["grams"], x["parts"]) for x in week["shopping"]]
    opened["meals"][0]["lines"][0]["grams"] = "50"
    revision = respond(dict(owner, action="plan_save", base=opened["id"], source=opened["id"],
                            date=opened["date"], title="Değişiklik", meals=opened["meals"], confirmed=True))
    assert revision["version"] == 2 and respond(request) == stored
    assert not (tmp_path / "foods.sqlite3").exists()
    other, case = clients.save_versioned(example())
    assert "error" in respond(dict(request, client=other, case=case))
    latest = clients.revise(owner["client"], owner["case"], example())
    assert "error" in respond(request)
    assert respond(dict(request, case=latest)) == stored


@pytest.mark.windows_profile
def test_week_save_rolls_back_after_four_inserts_and_backs_up_once(saved_week_input, monkeypatch):
    from app.services import workspace
    owner, _, save = saved_week_input
    original = workspace.insert
    inserted = []
    def interrupted(db, client, row):
        original(db, client, row)
        inserted.append(row)
        if len(inserted) == 4:
            raise OSError("simulated failure")
    def backup():
        assert len(workspace.records(owner["client"], owner["case"])) == 7
        raise OSError("simulated backup failure")
    monkeypatch.setattr(workspace, "insert", interrupted)
    monkeypatch.setattr("app.services.local_backups.after_save", backup)
    assert "error" in respond(save)
    assert len(inserted) == 4 and respond(dict(owner, action="plan_list")) == []
    monkeypatch.setattr(workspace, "insert", original)
    result = respond(save)
    assert result["created"] and "backupWarning" in result
    assert len(respond(dict(owner, action="plan_list"))) == 7


@pytest.mark.windows_profile
def test_week_save_validates_consent_owner_and_catalog_before_writing(saved_week_input):
    owner, _, save = saved_week_input
    for patch in (dict(confirmed=1), dict(confirmed=False), dict(title=" "), dict(title="a"*101),
                  dict(client=None, case=None), dict(token="old"), dict(selection=[]),
                  dict(date="2027-01-10")):
        assert "error" in respond(dict(save, **patch))
    with catalog.catalog() as db:
        db.execute("UPDATE recipes SET revision=2 WHERE id=1")
    assert "error" in respond(save)
    assert respond(dict(owner, action="plan_list")) == []


@pytest.mark.windows_profile
def test_missing_member_is_never_replaced_by_another_week(saved_week_input):
    owner, _, save = saved_week_input
    first = respond(save)["id"]
    second = respond(dict(save, title="Hafta B"))["id"]
    rows = respond(dict(owner, action="plan_list"))
    missing = [r for r in rows if r["week"] == first][3]
    with clients.database(writable=True) as db:
        db.execute("DELETE FROM workspace_records WHERE id=?", (missing["id"],))
    assert "error" in respond(dict(owner, action="plan_week", id=first))
    assert len(respond(dict(owner, action="plan_week", id=second))["days"]) == 7
    assert sum("week" in r for r in respond(dict(owner, action="plan_list"))) == 7


@pytest.mark.windows_profile
def test_week_rechecks_case_under_write_lock_and_rolls_back_timeout(saved_week_input, monkeypatch):
    from app.services import workspace
    from app.engine import menu_search
    owner, _, save = saved_week_input
    insert = workspace.insert
    progress = []
    def delayed(db, key, row):
        insert(db, key, row)
        progress.append(row.id)
    with monkeypatch.context() as patch:
        patch.setattr(workspace, "insert", delayed)
        patch.setattr("app.services.desktop_menu.monotonic", lambda: 0)
        patch.setattr(menu_search, "monotonic", lambda: 10 if len(progress) == 7 else 0)
        assert "süresi doldu" in respond(save)["error"]
    assert len(progress) == 7 and respond(dict(owner, action="plan_list")) == []
    store = workspace.store_week
    def concurrent(*args):
        clients.revise(owner["client"], owner["case"], example())
        return store(*args)
    monkeypatch.setattr(workspace, "store_week", concurrent)
    assert "sürümü değişti" in respond(save)["error"]
    _, latest, _ = clients.entries()[0]
    assert respond(dict(owner, case=latest, action="plan_list")) == []


@pytest.mark.windows_profile
def test_week_survives_single_client_restore_with_new_record_ids(saved_week_input):
    owner, _, save = saved_week_input
    first = respond(save)["id"]
    before = respond(dict(owner, action="plan_week", id=first))
    restored = clients.restore_history(clients.backup(owner["client"]))
    token, = [case for client, case, _ in clients.entries() if client == restored]
    other = dict(client=restored, case=token)
    rows = respond(dict(other, action="plan_list"))
    group, = {r["week"] for r in rows}
    assert first != group and "error" in respond(dict(other, action="plan_week", id=first))
    after = respond(dict(other, action="plan_week", id=group))
    assert {day.pop("id") for day in before["days"]}.isdisjoint(day.pop("id") for day in after["days"])
    assert before == after


def dated_input(data):
    week_request(data)
    only_meal(data, [dict(PEAR, fdc=code, high="150", step="50") for code in
                     ("169118", "171688", "171477", "173718", "173757", "170457", "168409", "171284")])
    scenario = data["scenario"]
    scenario.update(mainMeal=0, maxRepeats=1, dayTargets={
        "2026-12-31": {"energy": dict(low="57", high="", required=True)},
        "2027-01-02": {"protein": dict(low="3,3", high="12", required=False)},
        "2027-01-05": {"protein": dict(low="3.30", high="12", required=False)},
    })
    return scenario


def test_week_uses_one_pool_per_effective_setting_and_rechecks_every_day(data, monkeypatch):
    from app.services import desktop_menu
    scenario = dated_input(data)
    calls = []
    original = desktop_menu.ranked_pool
    def counted(request, *, control):
        calls.append(control)
        return original(request, control=control)
    monkeypatch.setattr(desktop_menu, "ranked_pool", counted)
    week = respond(data)
    assert len(calls) == 3 and all(c is calls[0] for c in calls)
    days = week["candidates"]
    assert len({d["meals"][0]["lines"][0]["fdc"] for d in days}) == 7
    assert week["dailyStats"]["2026-12-31"]["distinct"] == 1
    assert week["dailyStats"]["2027-01-01"]["distinct"] == 8
    assert days[1]["meals"][0]["lines"][0]["grams"] == "100"
    assert days[1]["totals"][0]["value"] == "57" and days[1]["totals"][0]["difference"] == "0"
    assert [d["totals"][1]["low"] for d in days] == ["80", "80", "80", "3.3", "80", "80", "3.3"]
    assert week_action(data, week, 1) == dict(date="2026-12-31", meals=days[1]["meals"])
    attempt = week_action(data, week, 1, action="menu_week_renew")
    assert attempt["token"] == week["token"]
    assert "2026-12-31 · Kahvaltı" in attempt["notice"] and "mevcut menü dışında" in attempt["notice"]
    assert "sabitleyip" not in attempt["notice"]
    changed = week_action(data, week, 3, action="menu_week_renew")
    assert changed["candidates"][:3] + changed["candidates"][4:] == days[:3] + days[4:]
    assert changed["shopping"] != week["shopping"] and changed["candidates"][3]["totals"][1]["low"] == "3.3"
    scenario["maxRepeats"] = 2
    assert "error" in week_action(data, week, 0)
    scenario["maxRepeats"] = 1
    scenario["dayTargets"]["2027-01-05"]["protein"]["high"] = "13"
    assert "error" in week_action(data, week, 0, action="menu_week_renew")


def test_multi_day_renewal_keeps_exact_held_dates_and_requires_every_other_date_to_change(data):
    scenario = dated_input(data)
    week = respond(data)
    days = week["candidates"]
    rotate = dict(data, action="menu_week_rotate", selection=week["selection"], token=week["token"])
    # December 31 can only use a 100 g pear. No partial update when it must change.
    attempt = respond(dict(rotate, heldDates=[]))
    assert "2026-12-31 · Kahvaltı" in attempt["notice"] and "sabitleyip" in attempt["notice"]
    assert "korundu" in attempt.pop("notice") and attempt == week
    held = ["2026-12-31", "2027-01-03", "2027-01-05"]
    updated = respond(dict(rotate, heldDates=held))
    assert updated == respond(dict(rotate, heldDates=held[::-1]))
    assert updated["token"] != week["token"] and "4 gün" in updated["notice"]
    foods = []
    for d, (old, new) in enumerate(zip(days, updated["candidates"], strict=True)):
        if old["date"] in held:
            assert new == old
        else:
            assert new["meals"][0]["lines"][0]["fdc"] != old["meals"][0]["lines"][0]["fdc"]
        foods.append(new["meals"][0]["lines"][0]["fdc"])
        assert old["date"] == new["date"] and new["totals"][1]["low"] == old["totals"][1]["low"]
    assert len(set(foods)) == 7
    parts = {r["parts"][0]["date"]: r["fdc"] for r in updated["shopping"]}
    assert [parts[d["date"]] for d in days] == foods
    assert week_action(data, updated, 3)["meals"] == updated["candidates"][3]["meals"]
    assert "error" in week_action(data, updated, 1, action="menu_week_renew", heldDates=held)
    for invalid in (None, held[0], [True], [{}], [*held, held[0]], ["2027-01-06"], [d["date"] for d in days]):
        assert "error" in respond(dict(rotate, heldDates=invalid))
    scenario["maxRepeats"] = 2
    assert "error" in respond(dict(rotate, heldDates=held))


@pytest.mark.windows_profile
def test_shared_week_rotates_selected_dates_rechecks_and_saves_exact_changed_plans(saved_week_input):
    owner, week, save = saved_week_input
    days = week["candidates"]
    hold = [d["date"] for d in days[1:6]]
    rotated = respond(dict(save, action="menu_week_rotate", heldDates=hold))
    assert rotated["candidates"][1:6] == days[1:6]
    assert all(rotated["candidates"][i] != days[i] for i in (0, 6))
    assert respond(dict(owner, action="plan_list")) == []
    assert "error" in respond(dict(save, token=rotated["token"]))
    saved = respond(dict(save, token=rotated["token"], selection=rotated["selection"]))
    archived = respond(dict(owner, action="plan_week", id=saved["id"]))
    for day, current in zip(archived["days"], rotated["candidates"], strict=True):
        assert day["totals"] == {r["code"]: r["value"] for r in current["totals"]}


def test_week_failing_date_reports_only_its_bounds_and_never_returns_partial_days(data):
    scenario = dated_input(data)
    week = respond(data)
    scenario["dayTargets"]["2027-01-03"] = {"energy": dict(low="9999", high="", required=True)}
    failure = respond(data)
    assert failure["failedDate"] == "2027-01-03" and failure["candidates"] == []
    assert failure["ranges"][0]["limit"] == "9999" and failure["failures"] == {"energy:low": 16}
    assert "shopping" not in failure and "selection" not in failure
    assert "2027-01-03" in week_action(data, week, 1)["error"]
    scenario["mealLimits"] = [energy(high="9000")]
    assert "2027-01-03" in respond(data)["error"]
    scenario["dayTargets"]["2027-01-03"]["energy"]["low"] = "85,5"
    conflict = respond(data)
    assert set(conflict) == {"error"}
    assert "tekrar" in conflict["error"]  # Same pear at two different weights.
    assert "2026-12-31, 2027-01-03 · Kahvaltı" in conflict["error"]
    assert "2 farklı içerik gerekli" in conflict["error"] and "toplam 1 farklı içerik" in conflict["error"]


def test_week_reports_the_controlled_meal_and_capacity_without_relaxing_rules(data):
    scenario = week_request(data)["scenario"]
    scenario.update(mainMeal=2, maxRepeats=2)
    original = deepcopy(data)
    failure = respond(data)
    assert set(failure) == {"error"}
    assert "Hafta geneli · Akşam" in failure["error"]
    assert "üst sınırı 2 gün" in failure["error"] and "en fazla 6" in failure["error"]
    assert data == original
    scenario.update(mainMeal=0, maxRepeats=4)
    assert "2026-12-30, 2026-12-31 · Kahvaltı" in respond(data)["error"]
    scenario["mainMeal"] = 2
    assert len(respond(data)["candidates"]) == 7


def test_dated_limits_validate_fixed_meals_and_ignore_replaced_common_bounds(data):
    scenario = dated_input(data)
    data["meals"].append(dict(name="Ek", at="10:00", lines=[dict(fdc="169118", grams="100")]))
    scenario["slots"].append(dict(kind="locked"))
    scenario["targets"]["energy"].update(low="1", required=True)
    dates = ["2026-12-30", "2026-12-31", *(f"2027-01-0{i}" for i in range(1, 6))]
    scenario["dayTargets"] = {d: {"energy": dict(low="1", high="900", required=True)} for d in dates}
    assert len(respond(data)["candidates"]) == 7
    del scenario["dayTargets"]["2027-01-04"]
    error = respond(data)["error"]
    assert "2027-01-04" in error and "Kilitli" in error


def test_week_rejects_malformed_dates_targets_and_repeat_limits_before_opening_catalog(data, monkeypatch):
    monkeypatch.setattr("app.services.desktop_menu.read_catalog", lambda: pytest.fail("unexpected read"))
    scenario = dated_input(data)
    for limit in (False, True, -1, 0, 5, 1.0, "2", None):
        assert "tekrar" in respond(dict(data, scenario=dict(scenario, maxRepeats=limit)))["error"]
    assert "error" in respond(dict(data, action="menu_preview"))
    assert "yedi gün" in respond(dict(data, date="9999-12-29"))["error"]
    for overrides in ([], None, {"2027-01-06": {}}, {"2027-1-1": {}},
                      {"2027-01-01": {}}, {"2027-01-01": {"sodium": {}}},
                      {"2027-01-01": {"energy": dict(low="1", required=True)}},
                      {"2027-01-01": {"energy": dict(low="1", high="", required=1)}}):
        assert "error" in respond(dict(data, scenario=dict(scenario, dayTargets=overrides)))


@pytest.mark.windows_profile
def test_dated_week_keeps_its_own_targets_offline_and_rejects_legacy_mixed_groups(data, tmp_path):
    from app.services import workspace
    scenario = dated_input(data)
    client, case = clients.save_versioned(example())
    data.update(client=client, case=case)
    week = respond(data)
    save = dict(data, action="menu_week_save", confirmed=True, title="Özel hafta",
                token=week["token"], selection=week["selection"])
    stale = deepcopy(save)
    stale["scenario"]["dayTargets"]["2027-01-05"]["protein"]["low"] = "3"
    assert "error" in respond(stale) and not workspace.records(client, case)
    result = respond(save)
    assert result["created"] and respond(save) == dict(result, created=False)
    (tmp_path / "foods.sqlite3").rename(tmp_path / "offline.sqlite3")
    stored = respond(dict(action="plan_week", client=client, case=case, id=result["id"]))
    for day, candidate in zip(stored["days"], week["candidates"], strict=True):
        assert day["date"] == candidate["date"]
        assert day["targets"] == {t["code"]: dict(low=t["low"], high=t["high"]) for t in candidate["totals"]}
    assert stored["days"][1]["targets"]["energy"]["low"] == scenario["dayTargets"]["2026-12-31"]["energy"]["low"]
    rows = workspace.records(client, case)
    legacy = [r.model_copy(update={"content": r.content.model_copy(update={
        "note": r.content.note.split(" · Tarihe özel")[0]})}) for r in rows]
    assert not list(workspace.weeks(legacy))
    assert not (tmp_path / "foods.sqlite3").exists()


def test_desktop_week_and_renewal_keep_dates_limits_totals_and_other_days(data, tmp_path):
    path = tmp_path / "foods.sqlite3"
    before = path.read_bytes()
    week_request(data)
    data["scenario"]["mealLimits"] = [energy("380", "550"), {}, {}]
    data["scenario"]["targets"]["energy"].update(low="1300", high="2000", required=True)
    week = respond(data)
    assert week["checked"] == 1536 and week["distinct"] == 12
    assert week == respond(json.loads(json.dumps(data, sort_keys=True)))
    days = week["candidates"]
    assert [d["date"] for d in days] == ["2026-12-30", "2026-12-31", "2027-01-01",
                                        "2027-01-02", "2027-01-03", "2027-01-04", "2027-01-05"]
    renewed = week_action(data, week, 6, action="menu_week_renew")
    assert renewed["candidates"][:6] == days[:6]
    assert renewed["candidates"][6] != days[6] and renewed["shopping"] != week["shopping"]
    for result in (week, renewed):
        signatures, expected = [], {}
        for day in result["candidates"]:
            meals = day["meals"]
            signatures.append(tuple(frozenset(r["fdc"] for r in m["lines"]) for m in meals))
            assert 380 <= Fraction(meals[0]["amounts"]["energy"]) <= 550
            assert 1300 <= Fraction(day["totals"][0]["value"]) <= 2000
            for meal in meals:
                for row in meal["lines"]:
                    code = row["fdc"]
                    expected[code] = expected.get(code, 0) + Fraction(row["grams"])
        assert len(set(signatures)) == 7
        mains = [d["meals"][2]["lines"][0]["fdc"] for d in result["candidates"]]
        assert all(a != b for a, b in zip(mains, mains[1:]))
        assert {r["fdc"]: Fraction(r["grams"]) for r in result["shopping"]} == expected
        for row in result["shopping"]:
            assert sum(Fraction(c["grams"]) for c in row["parts"]) == Fraction(row["grams"])
    selected = renewed["candidates"][6]
    assert week_action(data, renewed, 6) == dict(date=selected["date"], meals=selected["meals"])
    assert path.read_bytes() == before


def test_week_rejects_invalid_or_stale_selection_and_catalog_changes(data):
    week = respond(week_request(data))
    for patch in (dict(confirmed=1), dict(selection=None), dict(selection=[0]*7),
                  dict(selection=[True, *week["selection"][1:]]), dict(date="2027-01-01"),
                  dict(token=""), dict(selection=week["selection"][::-1])):
        assert "error" in week_action(data, week, 3, **patch)
    for index in (-1, True, 7):
        assert "error" in week_action(data, week, index, action="menu_week_renew")
    with catalog.catalog() as db:
        db.execute("UPDATE foods SET name='Changed' WHERE external_id='171477'")
    for action in ("menu_week_renew", "menu_week_apply"):
        assert "değişti" in week_action(data, week, 0, action=action)["error"]


def test_week_explains_impossible_rotation_or_insufficient_pool(data):
    week_request(data)
    data["scenario"]["mainMeal"] = 0  # All breakfasts start with eggs.
    assert "art arda" in respond(data)["error"]
    data["scenario"]["mainMeal"] = 2
    data["scenario"]["excluded"] = ["171477"]
    assert "7 farklı" in respond(data)["error"]
    data["scenario"]["targets"]["energy"].update(low="1", required=True)
    result = respond(data)
    assert not result["candidates"] and result["ranges"] and "shopping" not in result


def test_week_preserves_locked_recipe_expands_exact_ingredients_and_rechecks_version(data):
    week_request(data)
    data["meals"].insert(1, dict(name="Ek", at="10:00", lines=[dict(recipe=1, revision=1, grams="275")]))
    data["scenario"]["slots"].insert(1, dict(kind="locked"))
    data["scenario"]["mainMeal"] = 3
    week = respond(data)
    assert all(day["meals"][1]["locked"] for day in week["candidates"])
    salt = next(r for r in week["shopping"] if r["fdc"] == "173468")
    assert Fraction(salt["grams"]) == 7 * Fraction(5, 6) and salt["display"] == "≈5.83"
    assert len(salt["parts"]) == 7 and all(
        p["recipe"] == p["revision"] == p["line"] == 1 and p["meal"] == "Ek" for p in salt["parts"])
    with catalog.catalog() as db:
        db.execute("UPDATE recipes SET revision=2 WHERE id=1")
    assert "Tarif sürümü" in week_action(data, week, 2)["error"]


def test_week_renewal_without_alternative_keeps_the_week_and_token(data):
    week_request(data)
    # Seven single-food dinners, with two amounts each. Fourteen amounts still give seven identities.
    only_meal(data, [dict(PEAR, fdc=code, high="150", step="50") for code in
                     ("169118", "171688", "171477", "173718", "173757", "170457", "168409")])
    data["scenario"]["mainMeal"] = 0
    week = respond(data)
    assert week["checked"] == 14 and week["distinct"] == 7
    attempt = week_action(data, week, 3, action="menu_week_renew")
    assert "7 farklı içerik gerekli" in attempt["notice"] and "toplam 6 farklı içerik" in attempt["notice"]
    assert "korundu" in attempt.pop("notice")
    assert attempt == week
    for invalid in (-1, True, 1, "0"):
        data["scenario"]["mainMeal"] = invalid
        assert "error" in respond(data)
    data["scenario"]["mainMeal"] = 0
    assert "error" in respond(dict(data, date="9999-12-26"))


def test_tiny_weekly_amount_is_not_shown_as_zero(data):
    week_request(data)
    data["scenario"]["slots"][0]["extra"] = [[], [], [], [], [dict(PEAR, low="0,0001")]]
    week = respond(data)
    pear = next(r for r in week["shopping"] if r["fdc"] == PEAR["fdc"])
    assert pear["display"] == "<0.01" and Fraction(pear["grams"]) == Fraction(7, 10000)


@pytest.mark.windows_profile
def test_week_cannot_cross_case_or_revision(data):
    client, case = clients.save_versioned(example())
    data.update(client=client, case=case)
    week = respond(week_request(data))
    other, revision = clients.save_versioned(example())
    assert "error" in week_action(data, week, 0, client=other, case=revision)
    clients.revise(client, case, example())
    assert "sürümü değişti" in week_action(data, week, 0, action="menu_week_renew")["error"]


def test_generate_recheck_and_editor_roundtrip_check_raw_amounts(data, tmp_path):
    path = tmp_path / "foods.sqlite3"
    before = path.read_bytes()
    result = respond(data)
    assert result == respond(json.loads(json.dumps(data, sort_keys=True)))
    assert (result["checked"], result["distinct"], len(result["candidates"])) == (1536, 12, 3)
    assert [c["totals"][0]["value"] for c in result["candidates"]] == ["1746.82", "1745.82", "1743.82"]
    with catalog.read_catalog() as db:
        for i, candidate in enumerate(result["candidates"]):
            meals = apply(data, result, index=i, totals=[], candidates=[])["meals"]
            assert meals == candidate["meals"]
            day = respond(dict(action="plan", meals=meals))
            amounts = {row["code"]: row["value"] for row in day["nutrients"]}
            for total in candidate["totals"]:
                expected = Fraction(0)
                for meal in meals:
                    for line in meal["lines"]:
                        amount, = db.execute("""SELECT n.amount FROM food_nutrients n
                            JOIN foods f ON f.id=n.food_id WHERE f.external_id=? AND n.nutrient_code=?""",
                            (line["fdc"], total["code"])).fetchone()
                        expected += Fraction(str(amount)) * Fraction(line["grams"]) / 100
                assert Fraction(total["value"]) == Fraction(amounts[total["code"]]) == expected
    assert list(tmp_path.iterdir()) == [path] and path.read_bytes() == before


def test_confirm_requires_exact_inputs_and_checks_even_unselected_food(data):
    result = respond(data)
    for fields in (dict(confirmed=1), dict(index=True), dict(index=-1), dict(index=3),
                   dict(token=""), dict(date="2026-12-31")):
        assert "error" in apply(data, result, **fields)
    changed = deepcopy(data)
    changed["scenario"]["targets"]["energy"]["low"] = "1750,01"
    assert "değişti" in apply(changed, result)["error"]
    with catalog.catalog() as db:
        # None of the three displayed days uses chicken, but it was eligible.
        db.execute("""UPDATE foods SET name='Changed' WHERE external_id='171477'""")
    assert "değişti" in apply(data, result)["error"]


def test_lock_keeps_recipe_and_explains_conflict(data):
    data["meals"][1]["lines"] = [dict(recipe=1, revision=1, grams="275,00")]
    data["scenario"]["slots"][1] = dict(kind="locked")
    result = respond(data)
    assert result["checked"] == 8 * 24
    meals = apply(data, result)["meals"]
    assert meals[1]["locked"] and meals[1]["lines"][0]["recipe"] == 1
    assert meals[1]["lines"][0]["grams"] == "275,00"
    assert "nutrients" in respond(dict(action="plan", meals=meals))
    limit = data["scenario"]["targets"]["energy"]
    limit.update(low="1", required=True)
    assert "Kilitli öğünler (2)" in respond(data)["error"]
    limit.update(low="1750", required=False)
    with catalog.catalog() as db:
        db.execute("UPDATE recipes SET revision=2 WHERE id=1")
    assert "Tarif sürümü" in apply(data, result)["error"]


def test_binding_endpoints_and_no_silent_relaxation(data):
    target = data["scenario"]["targets"]["energy"]
    target.update(low="1746,82", required=True)
    result = respond(data)
    assert result["distinct"] == 1
    assert result["candidates"][0]["totals"][0]["difference"] == "0"
    target.update(low="1746,8201")
    result = respond(data)
    assert not result["candidates"] and result["violations"] == 1536
    assert "error" in apply(data, result)
    target.update(low="1750", required=False)
    with catalog.catalog() as db:
        db.execute("""DELETE FROM food_nutrients WHERE nutrient_code='fat'
                      AND food_id=(SELECT id FROM foods WHERE external_id='173424')""")
    result = respond(data)
    assert result["incomplete"] == 1536 and not result["candidates"]


def test_bad_inputs_and_no_catalog_creation(data, tmp_path, monkeypatch):
    empty = tmp_path / "empty"
    monkeypatch.setattr(catalog, "ROOT", empty)
    assert "Menü 23" in respond(data)["error"]
    for patch in (dict(reviewed=1), dict(slots=[]), dict(targets={}),
                  dict(slots=[{"kind":"locked"}]*3), dict(slots=[{"kind":"Öğle","choices":["x"]}]*3)):
        scenario = {**data["scenario"], **patch}
        assert "error" in respond(dict(data, scenario=scenario))
    assert not empty.exists()


@pytest.mark.windows_profile
def test_owner_change_and_separate_save_preserve_snapshot(data):
    client, case = clients.save_versioned(example())
    owner = dict(client=client, case=case)
    data.update(owner)
    initial = respond(data)
    rows = apply(data, initial)["meals"]
    assert not respond(dict(action="plan_list", **owner))
    saved = respond(dict(action="plan_save", **owner, date=data["date"], title="Örnek",
                         meals=rows, confirmed=True))
    opened = respond(dict(action="plan_open", **owner, id=saved["id"]))
    data["meals"][0] = opened["meals"][0]
    data["scenario"]["slots"][0] = dict(kind="locked")
    result = respond(data)
    locked = apply(data, result)["meals"][0]
    assert locked["lines"] == opened["meals"][0]["lines"]
    other, revision = clients.save_versioned(example())
    assert "error" in apply(data, result, client=other, case=revision)
    clients.revise(client, case, example())
    assert "sürümü değişti" in apply(data, result)["error"]


SOUP = dict(recipe=1, revision=1, low="0,5", high="1,5", step="0,5", unit="porsiyon")
PEAR = dict(fdc="169118", low="100", unit="g")


def only_meal(data, *groups):
    data["meals"] = data["meals"][:1]
    data["scenario"]["slots"] = [dict(kind="custom", extra=list(groups))]


def energy(low="", high=""):
    return {"energy": dict(low=low, high=high)}


def test_conflicting_meal_bounds_stop_before_catalog_access(data, monkeypatch):
    def unexpected():
        pytest.fail("catalog opened despite conflicting bounds")
    monkeypatch.setattr("app.services.desktop_menu.read_catalog", unexpected)
    scenario = data["scenario"]
    scenario["targets"]["energy"].update(low="1700", high="1800", required=True)
    scenario["mealLimits"] = [energy("600"), energy("700"), energy("500,0001")]
    error = respond(data)["error"]
    assert "1800.0001 > 1800 kcal" in error and "Kahvaltı 600" in error
    scenario["mealLimits"] = [energy("", "400"), energy("", "600"), energy("", "699,9999")]
    assert "1699.9999 < 1700 kcal" in respond(data)["error"]


@pytest.mark.parametrize("bad", [None, [], [None], [{"sugar": {}}], [{"energy": {}}],
                                energy("20"), [energy("5", "4")], [energy("-1")],
                                [energy("0,00001")], [energy("NaN")], [energy("", False)]])
def test_invalid_meal_limits_are_not_silently_ignored(data, bad):
    only_meal(data, [PEAR])
    data["scenario"]["mealLimits"] = bad
    assert "error" in respond(data)


def test_binding_meal_endpoints_confirm_and_invalidate_prior_approval(data):
    only_meal(data, [dict(PEAR, low="50", high="150", step="50")])
    scenario = data["scenario"]
    # FDC 169118 contains 57 kcal/100 g. The nonbinding daily target remains 1750.
    scenario["mealLimits"] = [energy("57", "57")]
    result = respond(data)
    assert result["checked"] == 3 and result["violations"] == 2
    assert result["failures"] == {"energy:low:1": 1, "energy:high:1": 1}
    meal = apply(data, result)["meals"][0]
    assert meal["amounts"] == {"energy": "57"} and meal["lines"][0]["grams"] == "100"
    scenario["mealLimits"] = [energy("56", "58")]
    assert "değişti" in apply(data, result)["error"]
    scenario["targets"]["energy"].update(low="57", required=True)
    scenario["mealLimits"] = [energy("57", "57")]
    assert respond(data)["distinct"] == 1


def test_unbounded_meal_and_locked_values_are_scoped(data):
    data["meals"][1]["lines"] = [dict(fdc="169118", grams="100")]
    scenario = data["scenario"]
    scenario["slots"][1] = dict(kind="locked")
    scenario["targets"]["energy"].update(low="1000", high="3000", required=True)
    scenario["mealLimits"] = [energy("", "700"), energy("57", "57"), {}]
    result = respond(data)
    assert result["candidates"] and result["candidates"][0]["meals"][1]["amounts"]["energy"] == "57"
    scenario["mealLimits"][1] = energy("58")
    assert "Kilitli satırlar" in respond(data)["error"]
    scenario["mealLimits"] = [energy("1500"), {}, energy("1500")]
    assert "3057 > 3000 kcal" in respond(data)["error"]
    scenario["mealLimits"] = [energy("", "400"), {}, energy("", "500")]
    assert "957 < 1000 kcal" in respond(data)["error"]


def test_replacing_one_line_preserves_partial_lock_without_capping_meal(data):
    only_meal(data, [PEAR])
    data["meals"][0]["lines"] = [dict(fdc="169118", grams="100"), dict(fdc="171688", grams="50")]
    scenario = data["scenario"]
    scenario["slots"][0].update(kind="replace", row=1)
    scenario["mealLimits"] = [energy("114", "114")]
    scenario["targets"]["energy"].update(low="114", required=True)
    assert respond(data)["candidates"][0]["meals"][0]["amounts"] == {"energy": "114"}
    scenario["targets"]["energy"].update(required=False)
    scenario["mealLimits"] = [energy("", "56")]
    assert "57 > 56 kcal" in respond(data)["error"]


def test_range_explanation_ignores_exclusions_and_does_not_invent_zero(data):
    only_meal(data, [dict(PEAR, high="150", step="50"), dict(fdc="171688", unit="g", low="10")])
    scenario = data["scenario"]
    scenario["excluded"] = ["171688"]
    scenario["mealLimits"] = [energy("", "0")]
    result = respond(data)
    assert not result["candidates"] and result["removed"] == 1
    assert result["ranges"] == [dict(meal=1, code="energy", unit="kcal", low="57", high="85.5",
                                     sign="<=", limit="0")]
    scenario["mealLimits"] = [{}]
    scenario["targets"]["energy"].update(low="90", required=True)
    assert respond(data)["ranges"] == [dict(meal=None, code="energy", unit="kcal", low="57",
                                             high="85.5", sign=">=", limit="90")]
    with catalog.catalog() as db:
        db.execute("""DELETE FROM food_nutrients WHERE nutrient_code='energy'
                      AND food_id=(SELECT id FROM foods WHERE external_id='169118')""")
    result = respond(data)
    assert result["incomplete"] == 2 and not result["ranges"]


def test_no_false_impossibility_inside_discrete_range_and_no_change_for_empty_limits(data):
    only_meal(data, [dict(PEAR, high="150", step="50")])
    before = respond(data)
    data["scenario"]["mealLimits"] = [energy()]
    assert respond(data)["candidates"] == before["candidates"]
    data["scenario"]["mealLimits"] = [energy("60", "61")]
    result = respond(data)
    assert not result["candidates"] and not result["ranges"] and result["violations"] == 2
    assert not result["separate"]
    assert result["gaps"] == [dict(meal=1, code="energy", unit="kcal", low="60", high="61", below=1, above=1)]


def test_joint_constraints_are_distinguished_from_skipped_portions_and_missing_data(data):
    only_meal(data, [dict(PEAR, high="150", step="50")])
    scenario = data["scenario"]
    scenario["targets"]["energy"].update(low="57", required=True)
    scenario["mealLimits"] = [{"protein": dict(low="0,5", high="")}]
    # The 100 g pear supplies 57 kcal and 0.36 g, the 150 g pear 85.5 kcal and 0.54 g.
    result = respond(data)
    assert result["separate"] and not result["gaps"] and not result["ranges"]
    assert result["violations"] == 2
    scenario["mealLimits"] = [{}]
    scenario["targets"]["energy"].update(low="60")
    result = respond(data)
    assert result["gaps"] == [dict(meal=None, code="energy", unit="kcal", low="60", high="60",
                                   below=1, above=1)]
    with catalog.catalog() as db:
        db.execute("""DELETE FROM food_nutrients WHERE nutrient_code='fat'
                      AND food_id=(SELECT id FROM foods WHERE external_id='169118')""")
    result = respond(data)
    assert result["incomplete"] == 2 and not result.get("gaps") and not result.get("separate")


@pytest.mark.parametrize("code", ["protein", "carb_total", "fat"])
def test_macro_limits_use_per_meal_values_and_daily_sums(data, code):
    data["meals"] = data["meals"][:2]
    scenario = data["scenario"]
    scenario["slots"] = [dict(kind="custom", extra=[[PEAR]]) for _ in range(2)]
    with catalog.read_catalog() as db:
        amount, = db.execute("""SELECT n.amount FROM food_nutrients n JOIN foods f ON f.id=n.food_id
            WHERE f.external_id='169118' AND n.nutrient_code=?""", (code,)).fetchone()
    scenario["mealLimits"] = [{code: dict(low=str(amount), high=str(amount))}, {}]
    scenario["targets"][code].update(low="99", high="", required=True)
    result = respond(data)
    assert result["ranges"][0]["meal"] is None
    assert Fraction(result["ranges"][0]["high"]) == 2 * Fraction(str(amount))
    scenario["targets"][code].update(required=False)
    candidate = respond(data)["candidates"][0]
    assert Fraction(candidate["meals"][0]["amounts"][code]) == Fraction(str(amount))
    assert "amounts" not in candidate["meals"][1]
    scenario["mealLimits"][0][code].update(low="", high="0")
    assert respond(data)["failures"] == {f"{code}:high:1": 1}


def bread_slice():
    rows = respond(dict(action="menu_search", term="172688"))
    bread = next(r for r in rows if r.get("fdc") == "172688")
    measure = next(m for m in bread["measures"] if "91108" in m["label"])
    assert measure["grams"] == "32"
    assert (measure["provider"], measure["release"]) == usda.SOURCE
    return dict(fdc="172688", unit="measure", measure=measure, low="1")


def test_slice_boundary_and_half_slice_step_use_final_grams(data):
    # SR Legacy 172688: 252 kcal/100 g. One 91108 slice is 32 g = 80.64 kcal.
    choice = bread_slice()
    only_meal(data, [choice])
    energy = data["scenario"]["targets"]["energy"]
    energy.update(low="1", high="80,6399", required=True)
    rejected = respond(data)
    assert not rejected["candidates"] and rejected["violations"] == 1
    energy.update(high="80,64")
    choice.update(low="0,5", high="1,5", step="0,5")
    result = respond(data)
    assert result["checked"] == 3 and result["violations"] == 1
    energy.update(low="80,64")
    exact = respond(data)
    assert exact["violations"] == 2
    meal = apply(data, exact)["meals"][0]
    assert meal["measures"] == {"0": dict(choice["measure"], count="1")}
    assert meal["lines"][0]["grams"] == "32"
    assert exact["candidates"][0]["totals"][0]["value"] == "80.64"
    assert "error" in apply(data, result)


def test_measure_change_even_in_unselected_option_requires_reselection(data):
    choice = bread_slice()
    only_meal(data, [choice, PEAR])
    data["scenario"]["targets"]["energy"].update(low="1", high="60", required=True)
    before = respond(data)
    assert before["candidates"][0]["meals"][0]["lines"][0]["fdc"] == "169118"
    with catalog.catalog() as db:
        db.execute("UPDATE portions SET grams=31 WHERE label=?", (choice["measure"]["label"],))
    assert "ölçü değişti" in apply(data, before)["error"]


def test_registered_measure_must_match_food_amount_and_source(data):
    choice = bread_slice()
    for patch in (dict(fdc="169118"), dict(measure=dict(choice["measure"], grams="33")),
                  dict(measure=dict(choice["measure"], release="other")), dict(measure=None), dict(unit="g")):
        only_meal(data, [dict(choice, **patch)])
        assert "error" in respond(data)
    only_meal(data, [choice, dict(fdc="172688", low="32", unit="g")])
    assert "tekrarlı" in respond(data)["error"]


def test_local_multi_piece_measure_scales_whole_label_and_keeps_row_index(data):
    with catalog.catalog() as db:
        portions.add_local(db, portions.food(db, "169118")[0], "2 parça", "45,1234")
    pear = next(r for r in respond(dict(action="menu_search", term="169118")) if r.get("fdc") == "169118")
    measure = next(m for m in pear["measures"] if "2 parça" in m["label"])
    assert (measure["provider"], measure["release"]) == portions.LOCAL
    choice = dict(fdc="169118", unit="measure", measure=measure, low="0,25")
    only_meal(data, [choice])
    assert "dört ondalıklı" in respond(data)["error"]
    choice["low"] = "1,5"
    data["meals"][0]["lines"] = [dict(fdc="171688", grams="50"), dict(fdc="171284", grams="100")]
    data["scenario"]["slots"][0].update(kind="replace", row=1)
    result = respond(data)
    meal = apply(data, result)["meals"][0]
    assert meal["measures"] == {"1": dict(measure, count="1.5")}
    assert [line["grams"] for line in meal["lines"]] == ["50", "67.6851"]


def test_without_measures_search_still_supports_net_grams(data):
    with catalog.catalog() as db:
        db.execute("DELETE FROM portions WHERE food_id=?", (portions.food(db, "169118")[0],))
    pear = next(r for r in respond(dict(action="menu_search", term="169118")) if r.get("fdc") == "169118")
    assert pear["measures"] == []
    only_meal(data, [PEAR])
    assert respond(data)["checked"] == 1


def test_catalog_lookup_recipe_identity_and_full_yield(data):
    rows = respond(dict(action="menu_search", term="mercimek"))
    soup = next(r for r in rows if r.get("recipe") == 1)
    assert (soup["revision"], soup["servings"], soup["final"]) == (1, 6, "1650")
    assert [r["fdc"] for r in soup["ingredients"]] == ["172420", "170000", "170393", "171413", "173468", "174158"]
    assert sum(int(r["grams"]) for r in soup["ingredients"]) == 1905
    assert any(r.get("fdc") == "169118" for r in respond(dict(action="menu_search", term="169118")))
    with catalog.read_catalog() as db:
        assert db.execute("SELECT count(*) FROM foods").fetchone()[0] == 7793


def test_custom_groups_recipe_portions_and_decimal_food_range_against_raw_sql(data):
    only_meal(data, [SOUP], [dict(PEAR, low="100,25", high="100,75", step="0,25")])
    result = respond(data)
    assert (result["checked"], result["distinct"]) == (9, 1)
    meals = apply(data, result)["meals"]
    soup, pear = meals[0]["lines"]
    assert (soup["recipe"], soup["revision"], soup["grams"]) == (1, 1, "412.5")
    assert pear["fdc"] == "169118" and pear["grams"] == "100.75"
    report = respond(dict(action="plan", meals=meals))
    with catalog.read_catalog() as db:
        for total in result["candidates"][0]["totals"]:
            code = total["code"]
            batch = sum(Fraction(g)*Fraction(str(amount))/100 for g, amount in db.execute("""
                SELECT i.net_g,n.amount FROM recipe_items i JOIN food_nutrients n ON i.food_id=n.food_id
                WHERE i.recipe_id=1 AND n.nutrient_code=?""", (code,)))
            amount, = db.execute("""SELECT n.amount FROM foods f JOIN food_nutrients n ON n.food_id=f.id
                                    WHERE f.external_id='169118' AND n.nutrient_code=?""", (code,)).fetchone()
            expected = batch / 4 + Fraction("100.75") * Fraction(str(amount)) / 100
            assert Fraction(total["value"]) == expected
            assert Fraction(next(n["value"] for n in report["nutrients"] if n["code"] == code)) == expected
    with catalog.catalog() as db:
        db.execute("UPDATE recipes SET revision=2 WHERE id=1")
    assert "Tarif sürümü" in apply(data, result)["error"]


def test_fractional_yield_never_rounded_into_editor(data):
    with catalog.catalog() as db:
        db.execute("UPDATE recipes SET final_g='1000',servings=3 WHERE id=1")
    only_meal(data, [dict(SOUP, low="1", high="", step="")])
    assert "tam çevrilemiyor" in respond(data)["error"]
    only_meal(data, [dict(recipe=1, revision=1, low="333,3333", unit="g")])
    assert apply(data, respond(data))["meals"][0]["lines"][0]["grams"] == "333.3333"


@pytest.mark.parametrize("patch", [
    dict(low="0"), dict(high="80"), dict(high="101", step="0.3"), dict(high="105"),
    dict(high="100000", step="0,0001"), dict(unit="porsiyon"), dict(fdc="missing"),
    dict(recipe=1, revision=1), dict(low="100.00001"), dict(step=False),
])
def test_custom_range_and_identity_reject_invalid_choices(data, patch):
    only_meal(data, [dict(PEAR, **patch)])
    assert "error" in respond(data)


def test_extend_and_replace_preset_group_without_dropping_a_component(data):
    slot = data["scenario"]["slots"][0]
    slot["extra"] = [[PEAR]]
    assert respond(data)["checked"] == 12 * 8 * 24
    slot["choices"] = [k for k in slot["choices"] if not k.startswith("173424:")]
    assert respond(data)["checked"] == 4 * 8 * 24
    slot["extra"] = [[]]
    assert "her gruptan" in respond(data)["error"]


def test_ingredient_exclusion_and_empty_pool_are_explained(data):
    only_meal(data, [SOUP, PEAR])
    first = respond(data)
    data["scenario"]["excluded"] = ["173468", "172420"]
    result = respond(data)
    assert result["checked"] == 1 and result["removed"] == 3
    assert len(result["reasons"]) == 2
    assert any("Mercimek" in r and "FDC 173468" in r for r in result["reasons"])
    assert apply(data, result)["meals"][0]["lines"][0]["fdc"] == "169118"
    assert "değişti" in apply(data, first)["error"]
    data["scenario"]["excluded"].append("169118")
    empty = respond(data)
    assert empty["removed"] == 4 and empty["checked"] == 0 and not empty["candidates"]
    assert "error" in apply(data, empty)


def test_preference_breaks_target_ties_once_and_never_overrides_binding_goal(data):
    only_meal(data, [PEAR, SOUP])
    for target in data["scenario"]["targets"].values():
        target.update(low="0.001", high="9000")
    assert respond(data)["candidates"][0]["meals"][0]["lines"][0]["fdc"] == "169118"
    data["scenario"]["preferred"] = ["173468"]
    chosen = respond(data)["candidates"][0]
    assert chosen["matched"] == ["173468"] and chosen["meals"][0]["lines"][0]["recipe"] == 1
    data["scenario"]["targets"]["energy"].update(high="60", required=True)
    assert respond(data)["candidates"][0]["matched"] == []
    data["scenario"]["excluded"] = ["173468"]
    assert "birlikte" in respond(data)["error"]


def test_single_row_replacement_guards_other_lines_and_locked_ingredient(data):
    data["meals"][1]["lines"] = [dict(recipe=1, revision=1, grams="275,00"),
                                   dict(fdc="170457", grams="50"), dict(fdc="171284", grams="125")]
    slot = dict(kind="replace", row=1, extra=[[PEAR]])
    data["scenario"]["slots"][1] = slot
    result = respond(data)
    assert result["checked"] == 8 * 24
    meal = apply(data, result)["meals"][1]
    assert meal["changedRow"] == 1
    assert [r["grams"] for r in meal["lines"]] == ["275,00", "100", "125"]
    assert meal["lines"][1]["fdc"] == "169118"
    data["scenario"]["excluded"] = ["173468"]
    assert "Kilitli satır" in respond(data)["error"]
    for bad in (True, -1, 3):
        slot["row"] = bad
        assert "satırı" in respond(data)["error"]


def test_turkish_inspired_templates(data):
    groups = respond(dict(action="menu_options"))
    names = ("Peynirli kahvaltı", "Bakliyat ve tahıl", "Piyaz ve salata")
    data["scenario"]["slots"] = [dict(kind=name, choices=[r["key"] for g in groups[name] for r in g])
                                 for name in names]
    result = respond(data)
    assert (result["checked"], result["distinct"], result["incomplete"]) == (2048, 32, 0)
    assert [c["totals"][0]["value"] for c in result["candidates"]] == ["1584.12", "1579.12", "1578.32"]


@pytest.mark.windows_profile
def test_single_replacement_preserves_historical_recipe_across_save_and_reopen(data):
    client, case = clients.save_versioned(example())
    owner = dict(client=client, case=case)
    only_meal(data, [SOUP], [PEAR])
    data.update(owner)
    meals = apply(data, respond(data))["meals"]
    save = dict(action="plan_save", **owner, date=data["date"], title="Örnek", confirmed=True)
    original = respond(dict(save, meals=meals))
    assert original["meals"][0]["lines"][0]["grams"] == "412.5"
    with catalog.catalog() as db:
        db.execute("UPDATE recipes SET revision=2,final_g='1200' WHERE id=1")
    data["meals"] = original["meals"]
    data["scenario"]["slots"] = [dict(kind="replace", row=1, extra=[[dict(fdc="171688", low="75", unit="g")]])]
    result = respond(data)
    changed = apply(data, result)["meals"]
    assert changed[0]["lines"][0] == original["meals"][0]["lines"][0]
    assert changed[0]["lines"][1]["fdc"] == "171688"
    updated = respond(dict(save, meals=changed))
    reopened = respond(dict(action="plan_open", **owner, id=updated["id"]))
    assert reopened["meals"][0]["lines"][0]["snapshot"]["recipeRevision"] == 1
    day = respond(dict(action="plan", **owner, meals=reopened["meals"]))
    for row in result["candidates"][0]["totals"]:
        assert Fraction(row["value"]) == Fraction(next(n["value"] for n in day["nutrients"] if n["code"] == row["code"]))
