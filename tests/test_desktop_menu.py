from copy import deepcopy
from datetime import date, timedelta
from fractions import Fraction
from itertools import permutations, product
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


@pytest.fixture
def carb_week(data):
    scenario = dated_input(data)
    client, case = clients.save_versioned(example())
    data.update(client=client, case=case)
    options = scenario["slots"][0]["extra"][0]
    with catalog.catalog() as db:
        for i, item in enumerate(options, 1):
            item.pop("high")
            item.pop("step")
            db.execute("""UPDATE food_nutrients SET amount=? WHERE nutrient_code='carb_total'
                          AND food_id=(SELECT id FROM foods WHERE external_id=?)""", (i*10, item["fdc"]))
    data["meals"].append(dict(name="Sabit", at="15:00", lines=[dict(fdc=options[2]["fdc"], grams="100")]))
    scenario["slots"].append(dict(kind="locked"))
    scenario["targets"]["carb_total"].update(low="1", high="120", required=True)
    scenario["dayTargets"] = {}
    scenario["mealLimits"] = [dict(carb_total=dict(low="8", high="80")), dict(carb_total=dict(low="30", high=""))]
    start = date.fromisoformat(data["date"])
    fields = scenario["weekType2Carbs"] = {}
    for i in range(7):
        day = (start + timedelta(days=i)).isoformat()
        fields[day] = dict(client=client, case=case, date=day, scope=True, matched=True, approved=True,
                           source=f" Kart {i} ", profile="T2", code="carb_total", unit="g",
                           schedule=[dict(name=m["name"], at=m["at"]) for m in data["meals"]],
                           limits=[dict(low="", high=""), dict(low="", high="")])
    return data


@pytest.mark.windows_profile
def test_week_type2_separate_meal_bounds_and_exact_shares_follow_dates(carb_week, monkeypatch):
    from app.services import desktop_menu
    scenario = carb_week["scenario"]
    fields = scenario["weekType2Carbs"]
    first, second, *rest = fields
    fields[first]["limits"][0].update(low="10", high="15")
    fields[second]["limits"][0].update(low="20", high="20")
    fields[rest[-1]]["limits"][0].update(low="0", high="90")
    calls = []
    ranked = desktop_menu.ranked_pool

    def count(request, *, control):
        calls.append(request)
        return ranked(request, control=control)

    monkeypatch.setattr(desktop_menu, "ranked_pool", count)
    week = respond(carb_week)
    assert len(calls) == 3
    assert [c["carbs"]["meals"][0]["percent"] for c in week["candidates"][:2]] == ["25", "40"]
    assert week["candidates"][-1]["carbBounds"][0] == dict(low="8", high="80")
    rotated = week_action(carb_week, week, 0, action="menu_week_rotate", heldDates=[first, second])
    assert rotated["selection"][:2] == week["selection"][:2]
    assert all(i != j for i, j in zip(rotated["selection"][2:], week["selection"][2:]))
    renewed = week_action(carb_week, rotated, 4, action="menu_week_renew")
    assert renewed["selection"][4] != rotated["selection"][4]
    options = scenario["slots"][0]["extra"][0]
    amounts = {item["fdc"]: i*10 for i, item in enumerate(options, 1)}
    for result in (week, rotated, renewed):
        for i, (day, row) in enumerate(zip(fields, result["candidates"], strict=True)):
            assert (row["date"], row["carbSource"]) == (day, f"Kart {i}")
            amount = amounts[row["meals"][0]["lines"][0]["fdc"]]
            assert row["carbs"]["exactGrams"] == str(amount + 30)
            assert Fraction(row["carbs"]["meals"][0]["exactPercent"]) == Fraction(100*amount, amount+30)
    assert week_action(carb_week, renewed, 1) == dict(date=second, meals=renewed["candidates"][1]["meals"])


@pytest.mark.windows_profile
def test_week_type2_failing_last_date_never_returns_a_partial_week(carb_week):
    scenario = carb_week["scenario"]
    last = "2027-01-05"
    limit = scenario["weekType2Carbs"][last]["limits"][0]
    limit["high"] = "10"
    week = respond(carb_week)
    assert week["candidates"][-1]["carbs"]["exactGrams"] == "40"
    limit["high"] = "9,9999"
    failed = respond(carb_week)
    assert failed["failedDate"] == last and not failed["candidates"] and failed["carbSource"] == "Kart 6"
    assert failed["failures"]["carb_total:high:1"] == 8
    assert "shopping" not in failed and "selection" not in failed
    assert last in week_action(carb_week, week, 0)["error"]
    limit["high"] = "10"
    with catalog.catalog() as db:
        db.execute("""DELETE FROM food_nutrients WHERE nutrient_code='carb_total'
                      AND food_id=(SELECT id FROM foods WHERE external_id='169118')""")
    missing = respond(carb_week)
    assert missing["failedDate"] == last and missing["incomplete"] == 1
    source, = missing["missingSources"]
    assert (source["meal"], source["line"], source["fdc"], source["count"]) == (1, 1, "169118", 1)
    assert source["nutrients"] == [dict(code="carb_total", unit="g", ingredients=[])]


@pytest.mark.windows_profile
def test_week_type2_checks_each_declaration_and_intersection_before_catalog(carb_week, monkeypatch):
    monkeypatch.setattr("app.services.desktop_menu.read_catalog", lambda: pytest.fail("catalog opened"))
    scenario = carb_week["scenario"]
    fields = scenario["weekType2Carbs"]
    last = "2027-01-05"
    for invalid in (None, [], {}, {**fields, "2027-01-06": fields[last]}):
        assert "error" in respond(dict(carb_week, scenario=dict(scenario, weekType2Carbs=invalid)))
    for change in (dict(source=""), dict(scope=False), dict(date="2027-01-04"), dict(unit="mg"),
                   dict(approved=False), dict(schedule=[]), dict(limits=None), dict(limits=[{}])):
        invalid = {**fields, last: dict(fields[last], **change)}
        assert last in respond(dict(carb_week, scenario=dict(scenario, weekType2Carbs=invalid)))["error"]
    assert "ayrı" in respond(dict(carb_week, scenario=dict(scenario, weekSodium=dict.fromkeys(fields))))["error"]
    assert "error" in respond(dict(carb_week, action="menu_preview", scenario=dict(
        targets=scenario["targets"], reviewed=True, slots=scenario["slots"], weekType2Carbs=fields)))
    scenario["dayTargets"][last] = dict(carb_total=dict(low="50", high="60", required=False))
    assert last in respond(carb_week)["error"]
    scenario["dayTargets"].clear()
    fields[last]["limits"][0]["high"] = "7"
    error = respond(carb_week)["error"]
    assert last in error and "8 > 7 g" in error
    fields[last]["limits"][0]["high"] = ""
    scenario["mealLimits"][0] = {}
    assert "1. öğün" in respond(carb_week)["error"]


@pytest.mark.windows_profile
def test_week_type2_lock_and_day_target_are_checked_on_their_own_date(carb_week):
    scenario = carb_week["scenario"]
    day = "2027-01-03"
    fields = scenario["weekType2Carbs"][day]
    fields["limits"][1]["low"] = "30.0001"
    error = respond(carb_week)["error"]
    assert day in error and "Kilitli satırlar" in error
    fields["limits"][1]["low"] = "30"
    scenario["dayTargets"][day] = dict(carb_total=dict(low="50", high="", required=True))
    fields["limits"][0]["low"] = "20.0001"
    error = respond(carb_week)["error"]
    assert day in error and "50.0001 > 50 g" in error


@pytest.mark.windows_profile
def test_week_type2_rechecks_all_dates_and_archives_only_daily_comparison_targets(carb_week):
    scenario = carb_week["scenario"]
    day = "2027-01-05"
    fields = scenario["weekType2Carbs"][day]
    scenario["dayTargets"][day] = dict(carb_total=dict(low="50", high="", required=True))
    week = respond(carb_week)
    fields["limits"][0]["low"] = "10"
    assert "değişti" in week_action(carb_week, week, 0)["error"]
    fields["limits"][0]["low"] = ""
    fields["source"] = "Başka kart"
    for action in ("menu_week_apply", "menu_week_renew", "menu_week_rotate", "menu_week_save", "menu_week_purchase"):
        assert "değişti" in week_action(carb_week, week, 0, action=action, title="Deneme")["error"]
    owner = dict(client=carb_week["client"], case=carb_week["case"])
    assert respond(dict(owner, action="plan_list")) == []
    fresh = respond(carb_week)
    assert fresh["shopping"] == week["shopping"]
    saved = week_action(carb_week, fresh, 0, action="menu_week_save", title="Deneme")
    archived = respond(dict(owner, action="plan_week", id=saved["id"]))
    assert len(archived["days"]) == 7
    assert archived["days"][-1]["targets"]["carb_total"] == dict(low="50", high="50")
    assert archived["days"][0]["targets"]["carb_total"] == dict(low="1", high="120")
    assert archived["days"][-1]["totals"]["carb_total"] == "50"
    for key in ("Başka kart", "carbBounds", "weekType2Carbs", "carbSource"):
        assert key not in json.dumps(archived, ensure_ascii=False)
    clients.revise(owner["client"], owner["case"], example())
    assert "sürümü değişti" in week_action(carb_week, fresh, 0)["error"]


@pytest.fixture
def sodium_week(data):
    scenario = dated_input(data)
    client, case = clients.save_versioned(example())
    data.update(client=client, case=case)
    start = date.fromisoformat(data["date"])
    declarations = {}
    for i in range(7):
        day = (start + timedelta(days=i)).isoformat()
        # Same effective food bound for all seven dates, seven distinct declarations.
        declarations[day] = dict(client=client, case=case, date=day, scope=True, eligible=True,
                                 exclusions=True, saltConfirmed=True, approved=True, source=f"Kart {i}",
                                 saltG=str(i / 4), upperMg=str(1000 + 100 * i), sign="<")
    scenario["weekSodium"] = declarations
    return data


@pytest.mark.windows_profile
def test_week_sodium_checks_original_dates_even_for_shared_pools(sodium_week, monkeypatch):
    from app.services import desktop_menu
    data = sodium_week
    scenario = data["scenario"]
    scenario.pop("dayTargets")
    calls = []
    ranked = desktop_menu.ranked_pool

    def count(request, *, control):
        calls.append(request)
        return ranked(request, control=control)

    monkeypatch.setattr(desktop_menu, "ranked_pool", count)
    week = respond(data)
    assert len(calls) == 1 and len(week["candidates"]) == 7
    dates = list(scenario["weekSodium"])
    rotated = week_action(data, week, 0, action="menu_week_rotate", heldDates=[dates[0]])
    assert rotated["candidates"][0] == week["candidates"][0]
    assert all(week["selection"][i] != rotated["selection"][i] for i in range(1, 7))
    renewed = week_action(data, rotated, 2, action="menu_week_renew")
    assert renewed["selection"][2] != rotated["selection"][2]
    with catalog.read_catalog() as db:
        for result in (week, rotated, renewed):
            for i, row in enumerate(result["candidates"]):
                assert row["date"] == dates[i]
                assert row["sodiumLimit"] == dict(sign="<", source=f"Kart {i}", outsideMg=str(i*100),
                                                   upperMg=str(1000+i*100), foodLimitMg="1000")
                line, = row["meals"][0]["lines"]
                per100, = db.execute("""SELECT amount FROM food_nutrients JOIN foods ON foods.id=food_id
                                        WHERE external_id=? AND nutrient_code='na'""", (line["fdc"],)).fetchone()
                food = Fraction(str(per100))*Fraction(line["grams"])/100
                assert Fraction(row["sodium"]["exactFood"]) == food
                assert Fraction(row["sodium"]["exactTotal"]) == food + i*100 < 1000 + i*100
                check, = [r for r in row["review"]["checks"] if r["code"] == "na"]
                assert check["limit"] == str(1000 + i*100)
                assert Fraction(check["value"]) == food + i*100
                assert Fraction(check["gap"]) == 1000 - food
    assert week_action(data, renewed, 2) == dict(date=dates[2], meals=renewed["candidates"][2]["meals"])


@pytest.mark.windows_profile
def test_week_sodium_rejects_one_day_at_equality_and_never_averages(sodium_week):
    data = sodium_week
    day = "2026-12-31"
    fields = data["scenario"]["weekSodium"][day]
    with catalog.catalog() as db:
        # The date-specific energy target requires exactly 100 g of pear.
        db.execute("""UPDATE food_nutrients SET amount=10 WHERE nutrient_code='na'
                      AND food_id=(SELECT id FROM foods WHERE external_id='169118')""")
    fields.update(upperMg="110", sign="<=")
    week = respond(data)
    assert week["candidates"][1]["sodium"]["exactTotal"] == "110"
    assert week["dailyStats"][day]["distinct"] == 1
    fields["sign"] = "<"
    failed = respond(data)
    assert failed["failedDate"] == day and not failed["candidates"] and failed["failures"]["ht:food-na"]
    assert failed["sodium"] == dict(source="Kart 1", sign="<", outsideMg="100", upperMg="110", foodLimitMg="10")
    assert "selection" not in failed and "shopping" not in failed
    assert day in week_action(data, week, 4)["error"]
    fields["sign"] = "<="
    with catalog.catalog() as db:
        db.execute("""DELETE FROM food_nutrients WHERE nutrient_code='na'
                      AND food_id=(SELECT id FROM foods WHERE external_id='169118')""")
    missing = respond(data)
    assert missing["failedDate"] == day and missing["failures"]["eksik:gün:na"] == 2


@pytest.mark.windows_profile
def test_week_sodium_requires_seven_matching_declarations_before_catalog_read(sodium_week, monkeypatch):
    data = sodium_week
    monkeypatch.setattr("app.services.desktop_menu.read_catalog", lambda: pytest.fail("catalog opened"))
    scenario = data["scenario"]
    declarations = scenario["weekSodium"]
    last = "2027-01-05"
    for invalid in (None, [], {}, {**declarations, "2027-01-06": declarations[last]}):
        assert "error" in respond(dict(data, scenario=dict(scenario, weekSodium=invalid)))
    assert "error" in respond(dict(data, action="menu_preview", scenario=dict(
        targets=scenario["targets"], reviewed=True, slots=scenario["slots"], weekSodium=declarations)))
    assert "error" in respond(dict(data, scenario=dict(scenario, sodium=declarations[last])))
    assert "v3" in respond(dict(data, client=None, case=None))["error"]
    good = declarations.pop(last)
    assert last in respond(data)["error"]
    for change in (dict(client="other"), dict(case="old"), dict(date="2027-01-04"), dict(source=""),
                   dict(saltG=""), dict(saltG="4"), dict(saltConfirmed=1), dict(approved=False),
                   dict(scope=False), dict(sign=">"), dict(upperMg="0"), dict(age=45)):
        declarations[last] = dict(good, **change)
        assert last in respond(data)["error"], change


@pytest.mark.windows_profile
def test_week_sodium_revalidates_unselected_days_and_excludes_declarations_from_storage(sodium_week):
    data = sodium_week
    week = respond(data)
    owner = dict(client=data["client"], case=data["case"])
    fields = data["scenario"]["weekSodium"]["2027-01-05"]
    fields.update(source="Başka kart", saltG="1.75", upperMg="1700")
    for action in ("menu_week_apply", "menu_week_renew", "menu_week_rotate", "menu_week_save", "menu_week_purchase"):
        assert "değişti" in week_action(data, week, 0, action=action, title="Deneme")["error"]
    assert respond(dict(owner, action="plan_list")) == []
    fresh = respond(data)
    assert fresh["selection"] == week["selection"] and fresh["shopping"] == week["shopping"]
    pear = next(r for r in fresh["shopping"] if r["fdc"] == PEAR["fdc"])
    basis = dict(fdc=pear["fdc"], source=pear["source"], net="100", raw="100", package="", evidence="Deneme")
    purchase = week_action(data, fresh, 0, action="menu_week_purchase", basis=basis)
    assert purchase["grams"] == pear["grams"]
    saved = week_action(data, fresh, 0, action="menu_week_save", title="Deneme")
    archived = respond(dict(owner, action="plan_week", id=saved["id"]))
    assert len(archived["days"]) == 7
    assert "sodium" not in json.dumps(archived) and "Başka kart" not in json.dumps(archived, ensure_ascii=False)
    assert all("na" not in day["targets"] for day in archived["days"])
    clients.revise(data["client"], data["case"], example())
    assert "sürümü değişti" in week_action(data, fresh, 0)["error"]


@pytest.mark.windows_profile
def test_week_sodium_locks_report_the_affected_date(sodium_week):
    data = sodium_week
    data["meals"].append(dict(name="Sabit", at="16:00", lines=[dict(fdc="169118", grams="100")]))
    data["scenario"]["slots"].append(dict(kind="locked"))
    with catalog.catalog() as db:
        db.execute("""UPDATE food_nutrients SET amount=10 WHERE nutrient_code='na'
                      AND food_id=(SELECT id FROM foods WHERE external_id='169118')""")
    data["scenario"]["weekSodium"]["2027-01-03"].update(upperMg="410")
    assert "2027-01-03 · Kilitli öğünler (2)" in respond(data)["error"]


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
    assert week["dailyStats"]["2026-12-31"]["mealOptions"] == [
        dict(total=16, excluded=0, missing=0, outside=0, unmatched=15, usable=1, distinct=1)]
    assert week["dailyStats"]["2027-01-01"]["mealOptions"] == [
        dict(total=16, excluded=0, missing=0, outside=0, unmatched=0, usable=16, distinct=8)]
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


def test_week_explanation_counts_distinct_contents_before_any_day_is_selected(data):
    week_request(data)["scenario"]["maxRepeats"] = 2
    assert set(respond(dict(data, explainWeek=1))) == {"error"}
    result = respond(dict(data, explainWeek=True))
    assert set(result) == {"weekConflict"}
    issue = result["weekConflict"]
    assert issue["kind"] == "limit" and issue["ceiling"] == 6 and issue["distinct"] == 12
    assert len(issue["days"]) == 7 and all(d["distinct"] == 12 and not d["fixed"] for d in issue["days"])
    dates = [d["date"] for d in issue["days"]]
    assert len({r["fdc"] for r in issue["mains"]}) == 3 and issue["omitted"] == 0
    assert all(r["dates"] == dates and r["distinct"] == 4 and r["ceiling"] == 2 for r in issue["mains"])
    data["scenario"]["maxRepeats"] = 3
    assert respond(dict(data, explainWeek=True)) == respond(data)


def test_week_explanation_identifies_locked_recipe_and_only_adjacent_pair(data):
    week_request(data)
    data["meals"].insert(0, dict(name="Ek", at="07:00", lines=[dict(recipe=1, revision=1, grams="275")]))
    data["scenario"]["slots"].insert(0, dict(kind="locked"))
    data["scenario"]["mainMeal"] = 0
    issue = respond(dict(data, explainWeek=True))["weekConflict"]
    assert issue["kind"] == "adjacent" and issue["ceiling"] == 1
    row, = issue["mains"]
    assert row["recipe"] == row["revision"] == 1 and row["name"] and "fdc" not in row
    assert row["dates"] == ["2026-12-30", "2026-12-31"] and row["distinct"] == 12


def test_week_explanation_deduplicates_portions_and_preserves_previous_week_on_failure(data):
    scenario = dated_input(data)
    data["explainWeek"] = True
    week = respond(data)
    for action in ("menu_week_renew", "menu_week_rotate"):
        failed = week_action(data, week, 1, action=action)
        issue = failed.pop("weekConflict")
        assert issue["days"] == [dict(date="2026-12-31", distinct=0, fixed=False)]
        assert issue["kind"] == "empty" and issue["mains"] == [] and issue["ceiling"] == 0
        assert "korundu" in failed.pop("notice") and failed == week
    assert "error" in week_action(data, week, 1, action="menu_week_renew", token="stale")
    scenario["dayTargets"]["2027-01-03"] = {"energy": dict(low="85,5", high="", required=True)}
    issue = respond(data)["weekConflict"]
    assert issue["kind"] == "content" and issue["distinct"] == issue["ceiling"] == 1
    row, = issue["mains"]
    assert row["fdc"] == "169118" and row["dates"] == ["2026-12-31", "2027-01-03"]
    scenario["dayTargets"]["2027-01-03"]["energy"]["low"] = "9999"
    failure = respond(data)
    assert "weekConflict" not in failure and failure["failedDate"] == "2027-01-03"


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
    assert all("diversity" not in day for day in days)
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


def test_week_options_are_ranked_read_only_and_bound_to_date_week_and_catalog(data, tmp_path):
    week_request(data)
    only_meal(data, [dict(PEAR, fdc=code) for code in (
        "169118", "171688", "171477", "173718", "173757", "170457", "168409", "171284",
        "173424", "170187", "170287")])
    data["scenario"].update(mainMeal=0, targetOrder=["protein", "carb_total", "fat", "energy"])
    path = tmp_path / "foods.sqlite3"
    before = path.read_bytes()
    week = respond(data)
    original = deepcopy(week)
    options = week_action(data, week, 3, action="menu_week_options")
    assert options == week_action(data, week, 3, action="menu_week_options")
    assert week == original and options["currentRank"] == week["selection"][3] + 1
    assert options["date"] == "2027-01-02"
    assert options["counts"] == dict(used=6, adjacent=0, limit=0, available=4)
    assert [row["rank"] for row in options["alternatives"]] == [8, 9, 10]
    auto = week_action(data, week, 3, action="menu_week_renew")
    assert options["alternatives"][0]["candidate"] == auto["candidates"][3]
    choice = options["alternatives"][1]
    pick = dict(action="menu_week_pick", option=choice["key"])
    selected = week_action(data, week, 3, **pick, heldDates=["2027-01-03"], candidates=[], shopping=[])
    assert selected["candidates"][3] == choice["candidate"]
    assert selected["selection"][3] == 8 and selected["shopping"] != week["shopping"]
    for i in (0, 1, 2, 4, 5, 6):
        assert selected["candidates"][i] == week["candidates"][i]
    assert week_action(data, selected, 3)["meals"] == choice["candidate"]["meals"]
    for day in (2, True, -1, 7):
        assert "error" in week_action(data, week, day, **pick)
    for key in (None, True, 9, choice, "old"):
        assert "error" in week_action(data, week, 3, action="menu_week_pick", option=key)
    assert "error" in week_action(data, auto, 3, **pick)
    for action in ("menu_week_options", "menu_week_pick"):
        assert "error" in week_action(data, week, 3, action=action, heldDates=[options["date"]])
    assert path.read_bytes() == before
    with catalog.catalog() as db:
        db.execute("UPDATE foods SET name='New' WHERE external_id='169118'")
    assert "değişti" in week_action(data, week, 3, **pick)["error"]


def test_week_option_shopping_recomputes_removed_and_added_items_without_carrying_prices(data, tmp_path):
    dated_input(data)
    week = respond(data)
    old = week["candidates"][3]["meals"][0]["lines"][0]["fdc"]
    current = next(row for row in week["shopping"] if row["fdc"] == old)
    price = dict(amount="12,05", currency="TRY", date="2027-01-01", region="Ankara", source="Etiket")
    basis = dict(fdc=old, source=current["source"], net="80", raw="100", package="125",
                 evidence="Deneme", price=price)
    path = tmp_path / "foods.sqlite3"
    before = path.read_bytes()

    def options(bases):
        return week_action(data, week, 3, action="menu_week_options", bases=bases, shopping=[], deltaCents="1")

    for invalid in (None, {}, [None], [basis, basis], [dict(basis, source="Different")],
                    [dict(basis, price=dict(price, amount="-1"))], [dict(basis, packages=12)]):
        assert "error" in options(invalid)
    choice, = options([basis])["alternatives"]
    impact = choice["impact"]
    assert len(impact["changes"]) == 2 and impact["missing"] == 1 and impact["deltaCents"] is None
    removed = next(r for r in impact["changes"] if r["fdc"] == old)
    added = next(r for r in impact["changes"] if r["fdc"] != old)
    assert removed["after"] is None and not removed["increase"]
    assert removed["grams"] == removed["before"]["grams"] == current["grams"]
    assert Fraction(removed["before"]["rawGrams"]) == Fraction(current["grams"]) * 5 / 4
    assert int(removed["deltaCents"]) == -1205 * int(removed["before"]["packages"])
    assert added["before"] is None and added["increase"] and "deltaCents" not in added
    assert "packages" not in added["after"] and "rawGrams" not in added["after"]
    no_price, = options([])["alternatives"]
    assert no_price["candidate"] == choice["candidate"] and no_price["rank"] == choice["rank"]
    assert no_price["impact"]["missing"] == 2
    pick = dict(action="menu_week_pick", option=choice["key"])
    for changed in ([], [dict(basis, price=dict(price, amount="0"))], [dict(basis, evidence="Yeni")]):
        assert "error" in week_action(data, week, 3, **pick, bases=changed)
    updated = week_action(data, week, 3, **pick, bases=[basis], impact={})
    assert updated["candidates"][3] == choice["candidate"]
    assert "Deneme" not in json.dumps(updated) and "impact" not in updated
    assert path.read_bytes() == before


def test_week_option_changes_equal_actual_shopping_totals_for_each_selection(data):
    week_request(data)
    week = respond(data)
    def amounts(rows):
        return {(r["fdc"], r["source"]): Fraction(r["grams"]) for r in rows}

    original = amounts(week["shopping"])
    options = week_action(data, week, 6, action="menu_week_options")
    assert options["alternatives"]
    for choice in options["alternatives"]:
        selected = week_action(data, week, 6, action="menu_week_pick", option=choice["key"])
        updated = amounts(selected["shopping"])
        expected = {key: updated.get(key, 0) - original.get(key, 0) for key in original.keys() | updated.keys()
                    if updated.get(key) != original.get(key)}
        changes = choice["impact"]["changes"]
        assert len(changes) == len(expected)
        assert {(r["fdc"], r["source"]): Fraction(r["grams"]) * (1 if r["increase"] else -1)
                for r in changes} == expected


def test_projected_week_cost_uses_full_verified_list_and_exact_package_counts(data):
    from math import ceil

    week_request(data)
    data.update(date="2027-01-01")
    data["scenario"].update(targetOrder=["protein", "energy", "carb_total", "fat"],
                            dayTargets={"2027-01-07": {"protein": dict(low="83", high="90", required=False)}})
    week = respond(data)
    price = dict(amount="12,05", currency="TRY", date="2027-01-01", region="Ankara", source="Etiket")
    bases = [dict(fdc=row["fdc"], source=row["source"], net="80", raw="100", package="100",
                  price=price, evidence="Ölçüm") for row in week["shopping"]]

    def check(rows, cost):
        keys = {(b["fdc"], b["source"]) for b in bases}
        known = [r for r in rows if (r["fdc"], r["source"]) in keys]
        expected = sum(ceil(Fraction(r["grams"]) / 80) * 1205 for r in known)
        assert cost["count"] == len(rows) and cost["knownCents"] == str(expected)
        assert cost["totalCents"] == (str(expected) if len(known) == len(rows) else None)
        assert cost["missing"] == [{k: row[k] for k in ("fdc", "name", "source")} for row in rows if row not in known]

    result = week_action(data, week, 6, action="menu_week_options", bases=bases, currentCost={}, budget="0")
    check(week["shopping"], result["currentCost"])
    assert len(result["alternatives"]) == 3
    for option in result["alternatives"]:
        updated = week_action(data, week, 6, action="menu_week_pick", bases=bases,
                              option=option["key"], cost={"totalCents": "0"})
        check(updated["shopping"], option["cost"])
        if option["cost"]["totalCents"] is not None:
            assert (int(option["cost"]["totalCents"]) - int(result["currentCost"]["totalCents"])
                    == int(option["impact"]["deltaCents"]))
        assert "currentCost" not in updated and "cost" not in updated


def test_new_ingredient_is_missing_even_if_all_existing_products_are_free(data):
    dated_input(data)
    week = respond(data)
    price = dict(amount="0", currency="TRY", date="2027-01-01", region="Ankara", source="Etiket")
    bases = [dict(fdc=r["fdc"], source=r["source"], net="1", raw="1", package="1",
                  price=price, evidence="Tartım") for r in week["shopping"]]
    result = week_action(data, week, 3, action="menu_week_options", bases=bases)
    assert result["currentCost"] == dict(count=7, knownCents="0", totalCents="0", missing=[])
    option, = result["alternatives"]
    missing, = option["cost"]["missing"]
    assert missing["fdc"] == option["candidate"]["meals"][0]["lines"][0]["fdc"]
    assert option["cost"]["knownCents"] == "0" and option["cost"]["totalCents"] is None


def test_extra_purchase_is_scoped_to_displayed_options_and_rechecked_on_pick(data, tmp_path):
    codes = ("169118", "171688", "171477", "173718", "173757", "170457", "168409", "171284",
             "173424", "170187", "170287")
    week_request(data)
    only_meal(data, [dict(PEAR, fdc=code) for code in codes])
    data["scenario"].update(mainMeal=0, maxRepeats=1)
    path = tmp_path / "foods.sqlite3"
    initial = path.read_bytes()
    week = respond(data)
    price = dict(amount="0", currency="TRY", date="2027-01-01", region="Ankara", source="Etiket")
    bases = [dict(fdc=r["fdc"], source=r["source"], net="1", raw="1", package="100",
                  price=price, evidence="Tartım") for r in week["shopping"]]

    def options(extra):
        return week_action(data, week, 3, action="menu_week_options", bases=bases, extraBases=extra)

    original = options([])
    added = [row["cost"]["missing"][0] for row in original["alternatives"]]
    assert len(added) == 3 and original["counts"]["available"] == 4
    hidden, = set(codes) - {r["fdc"] for r in [*bases, *added]}
    measure = dict(fdc=added[1]["fdc"], source=added[1]["source"], net="80", raw="100",
                   package="100", evidence="Yeni ürün")
    priced = dict(measure, price=dict(price, amount="12,05"))
    for bad in (None, {}, [None], [bases[0]], [priced, priced], [dict(priced, fdc=hidden)],
                [dict(priced, source="Başka hazırlama")], [dict(priced, package="")],
                [dict(priced, price=dict(price, amount="-1"))], [dict(priced, packages="1")]):
        rejected = options(bad)
        assert rejected["error"] and rejected["code"] == "MENU_MEASUREMENT"
    assert "error" in week_action(data, week, 3, action="menu_week_options", bases=[priced])
    assert "error" in week_action(data, week, 3, action="menu_week_purchase", basis=priced)
    partial = options([measure])["alternatives"][1]
    assert partial["cost"]["missing"] == [dict(added[1], packages="2")]
    assert partial["cost"]["totalCents"] is partial["impact"]["deltaCents"] is None
    result = options([priced])
    assert result == options([priced]) and result["currentCost"] == original["currentCost"]
    for i, row in enumerate(result["alternatives"]):
        previous = original["alternatives"][i]
        assert (row["rank"], row["candidate"]) == (previous["rank"], previous["candidate"])
        if i != 1:
            assert row["cost"] == previous["cost"] and row["impact"] == previous["impact"]
    option = result["alternatives"][1]
    assert option["cost"] == dict(count=7, knownCents="2410", totalCents="2410", missing=[])
    assert option["impact"]["deltaCents"] == "2410"
    new, = (r for r in option["impact"]["changes"] if not r["before"])
    assert new["after"]["rawGrams"] == "125" and new["after"]["packages"] == "2"
    pick = dict(action="menu_week_pick", option=option["key"], bases=bases)
    for changed in ([], [measure], [dict(priced, evidence="Yeni ölçüm")], [dict(priced, price=price)]):
        assert "error" in week_action(data, week, 3, **pick, extraBases=changed)
    selected = week_action(data, week, 3, **pick, extraBases=[priced])
    assert selected["candidates"][3] == option["candidate"]
    assert "Yeni ürün" not in json.dumps(selected, ensure_ascii=False)
    actual = week_action(data, selected, 3, action="menu_week_purchase", basis=priced)
    assert actual["price"]["totalCents"] == option["cost"]["totalCents"]
    assert path.read_bytes() == initial


def test_swap_recomputes_both_portions_shopping_and_prices_and_rejects_stale_inputs(data, tmp_path):
    scenario = dated_input(data)
    scenario["slots"][0]["extra"][0].pop()  # Seven contents with two portions each.
    scenario["dayTargets"] = {data["date"]: {"energy": dict(low="1", high="", required=False)}}
    path = tmp_path / "foods.sqlite3"
    before = path.read_bytes()
    week = respond(data)
    days = week["candidates"]
    dates = [d["date"] for d in days]
    held = [dates[2], dates[5]]
    price = dict(amount="1", currency="TRY", date="2027-01-01", region="Ankara", source="Etiket")
    bases = [dict(fdc=r["fdc"], source=r["source"], raw="100", net="100", package="100",
                  evidence="Deneme", price=dict(price, amount=str(i))) for i, r in enumerate(week["shopping"], 1)]
    args = dict(action="menu_week_options", bases=bases, heldDates=held)
    legacy = week_action(data, week, 0, **args)
    assert "swaps" not in legacy and "blocked" not in legacy
    result = week_action(data, week, 0, **args, explainWeek=True)
    assert result["counts"] == legacy["counts"] == dict(used=6, adjacent=0, limit=0, available=0)
    assert result["alternatives"] == [] and result["swapCount"] == 4 and len(result["swaps"]) == 3
    blocked = result["blocked"]
    assert {b["used"] for b in blocked} == set(dates[1:])
    neighbour, = [b for b in blocked if b["adjacent"]]
    assert neighbour["adjacent"] == neighbour["limit"] == [neighbour["used"]] == [dates[1]]
    assert result["meal"] == "Kahvaltı" and neighbour["count"] == 1
    assert all(b["line"]["grams"] == "100" for b in blocked)
    assert all(b["changes"] == [dict(meal="Kahvaltı", row=1, line=b["line"])] for b in blocked)
    assert {b["used"] for b in blocked if b["exchange"] == "held"} == set(held)
    assert sum(b["exchange"] == "available" for b in blocked) == 4
    assert [s["rank"] for s in result["swaps"]] == [b["rank"] for b in blocked if b["used"] not in held][:3]

    def line(row):
        return row["meals"][0]["lines"][0]

    for choice in result["swaps"]:
        target, partner = choice["candidate"], choice["partner"]["candidate"]
        j = dates.index(partner["date"])
        assert j and partner["date"] not in held
        assert line(target)["fdc"] == line(days[j])["fdc"] and line(target)["grams"] == "100"
        assert line(partner)["fdc"] == line(days[0])["fdc"] and line(partner)["grams"] == "150"
        assert target["totals"][0]["low"] == "1" and partner["totals"][0]["low"] == "1750"
        changes = choice["impact"]["changes"]
        assert len(changes) == 2 and all(c["grams"] == "50" for c in changes)
        costs = {r["fdc"]: int(r["price"]["amount"])*100 for r in bases}
        delta = costs[line(partner)["fdc"]] - costs[line(target)["fdc"]]
        assert int(choice["impact"]["deltaCents"]) == delta
        assert int(choice["cost"]["totalCents"]) == int(result["currentCost"]["totalCents"])+delta
        pick = dict(action="menu_week_pick", option=choice["key"], swapDate=dates[j], bases=bases, heldDates=held)
        changed = week_action(data, week, 0, **pick)
        assert changed["candidates"] == [target]+[partner if i == j else days[i] for i in range(1,7)]
        assert changed["selection"][j] == choice["partner"]["rank"]-1
        assert week_action(data, changed, j)["meals"] == partner["meals"]
        assert {r["fdc"]: r["grams"] for r in changed["shopping"]} == {
            line(d)["fdc"]: line(d)["grams"] for d in changed["candidates"]}
    assert "error" in week_action(data, changed, 0, **pick)
    for patch in (dict(heldDates=[]), dict(heldDates=[dates[j]]), dict(bases=[]), dict(option="invalid"),
                  dict(swapDate=dates[0]), dict(swapDate=None), dict(token="stale")):
        assert "error" in week_action(data, week, 0, **dict(pick, **patch))
    del pick["swapDate"]
    assert "error" in week_action(data, week, 0, **pick)
    assert path.read_bytes() == before


@pytest.mark.windows_profile
def test_swap_respects_both_dated_profiles_and_held_dates(carb_week):
    scenario = carb_week["scenario"]
    scenario["slots"][0]["extra"][0].pop()
    fields = scenario["weekType2Carbs"]
    first, second, *rest = fields
    fields[second]["limits"][0].update(low="20", high="20")
    declarations = {day: combined_sodium(carb_week, day) for day in fields}
    declarations[first].update(saltG="0", upperMg="1500")
    scenario.update(combinedApproved=True, weekSodium=declarations)
    week = respond(carb_week)
    args = dict(action="menu_week_options", explainWeek=True)
    unique = week_action(carb_week, week, 1, **args)
    assert unique["blocked"] == unique["swaps"] == [] and not unique["swapCount"]
    review = week_action(carb_week, week, 0, **args, heldDates=rest[:-1])
    assert next(b for b in review["blocked"] if b["used"] == second)["exchange"] == "missing"
    choice, = review["swaps"]
    assert choice["candidate"]["carbSource"] == "Kart 0"
    assert choice["partner"]["candidate"]["carbSource"] == "Kart 6"
    assert choice["partner"]["candidate"]["date"] == rest[-1]
    for proposed, outside in ((choice["candidate"], 0), (choice["partner"]["candidate"], 500)):
        na = proposed["sodium"]
        assert Fraction(na["exactTotal"]) - Fraction(na["exactFood"]) == outside
        assert proposed["meals"][1]["locked"]
        assert proposed["meals"][1] == week["candidates"][0]["meals"][1]
    assert choice["impact"]["changes"] == []
    assert not week_action(carb_week, week, 0, **args, heldDates=rest)["swaps"]
    assert "error" in week_action(carb_week, week, 0, **args, heldDates=[first])
    changed = week_action(carb_week, week, 0, action="menu_week_pick", heldDates=rest[:-1],
                          option=choice["key"], swapDate=rest[-1])
    assert changed["candidates"][0] == choice["candidate"]
    assert changed["candidates"][6] == choice["partner"]["candidate"]
    assert changed["candidates"][1:6] == week["candidates"][1:6]
    assert changed["shopping"] != week["shopping"]  # Same weekly totals, different dated contributions.
    declarations[first]["saltG"] = "0,5"
    assert "error" in week_action(carb_week, week, 0, action="menu_week_pick", heldDates=rest[:-1],
                                  option=choice["key"], swapDate=rest[-1])


def test_week_options_keep_dated_limits_and_report_no_available_replacement(data):
    dated_input(data)
    week = respond(data)
    fixed = week_action(data, week, 1, action="menu_week_options")
    assert fixed["alternatives"] == [] and sum(fixed["counts"].values()) == 0
    options = week_action(data, week, 3, action="menu_week_options")
    choice, = options["alternatives"]
    assert choice["candidate"]["totals"][1]["low"] == "3.3"
    selected = week_action(data, week, 3, action="menu_week_pick", option=choice["key"])
    assert selected["candidates"][3] == choice["candidate"]
    assert selected["candidates"][1] == week["candidates"][1]


def test_week_renewal_without_alternative_keeps_the_week_and_token(data):
    week_request(data)
    # Seven single-food dinners, with two amounts each. Fourteen amounts still give seven identities.
    only_meal(data, [dict(PEAR, fdc=code, high="150", step="50") for code in
                     ("169118", "171688", "171477", "173718", "173757", "170457", "168409")])
    data["scenario"]["mainMeal"] = 0
    week = respond(data)
    assert week["checked"] == 14 and week["distinct"] == 7
    options = week_action(data, week, 3, action="menu_week_options")
    assert not options["alternatives"] and options["counts"]["used"] == 6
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
    assert result["mealOptions"] == [
        dict(total=n, excluded=0, missing=0, outside=0, unmatched=0, usable=n, distinct=k)
        for n, k in [(8, 2), (8, 2), (24, 3)]]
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
    assert result["mealOptions"][1] == dict(total=1, excluded=0, missing=0, outside=0, unmatched=0, usable=1, distinct=1)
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


def test_target_priority_checks_every_order_against_exact_distances(data, tmp_path):
    # SR Legacy, per 100 g. Each row wins on a different first target.
    rows = {"169118": ("57", "0.36", "15.23", "0.14"),
            "171688": ("52", "0.26", "13.81", "0.17"),
            "173424": ("155", "12.58", "1.12", "10.61"),
            "171477": ("165", "31.02", "0", "3.57")}
    only_meal(data, [dict(PEAR, fdc=code) for code in rows])
    scenario = data["scenario"]
    targets = dict(energy="57", protein="31", carb_total="14", fat="10")
    for code, value in targets.items():
        scenario["targets"][code].update(low=value, high="")
    gaps = {food: {code: abs(Fraction(value) - Fraction(targets[code]))
                   for code, value in zip(targets, amounts, strict=True)} for food, amounts in rows.items()}
    path = tmp_path / "foods.sqlite3"
    before = path.read_bytes()
    original = respond(data)
    winners = set()
    for order in permutations(targets):
        scenario["targetOrder"] = list(order)
        result = respond(data)
        expected = sorted(rows, key=lambda food: tuple(gaps[food][code] for code in order))
        winners.add(expected[0])
        assert [c["meals"][0]["lines"][0]["fdc"] for c in result["candidates"]] == expected[:3]
        assert result["checked"] == result["distinct"] == 4
        for i, candidate in enumerate(result["candidates"]):
            assert [t["code"] for t in candidate["totals"]] == list(order)
            review = candidate["review"]
            assert not review["checks"]
            assert [p["code"] for p in review["priorities"]] == list(order)
            for p in review["priorities"]:
                assert not p["required"]
                assert Fraction(p["distance"]) == gaps[expected[i]][p["code"]]
                assert Fraction(p["firstDistance"]) == gaps[expected[0]][p["code"]]
            for t in candidate["totals"]:
                assert abs(Fraction(t["difference"])) == gaps[expected[i]][t["code"]]
            if i:
                deciding = next(code for code in order if gaps[expected[i]][code] != gaps[expected[0]][code])
                assert candidate["rankReason"] == dict(kind="target", code=deciding)
            else:
                assert "rankReason" not in candidate
        if order == tuple(targets):
            assert result["candidates"] == original["candidates"]
    assert winners == set(rows)
    assert respond(data) == result
    assert "değişti" in apply(data, original)["error"]
    assert apply(data, result)["meals"] == result["candidates"][0]["meals"]
    assert path.read_bytes() == before


def test_target_order_rejects_bad_permutations_before_catalog_access(data, monkeypatch):
    monkeypatch.setattr("app.services.desktop_menu.read_catalog", lambda: pytest.fail("unexpected read"))
    for order in (None, {}, "fat", [], ["energy", "fat", "protein"],
                  *[["energy", "protein", "fat", last] for last in ("fat", "na", True, [], {})]):
        data["scenario"]["targetOrder"] = order
        assert "önceliği" in respond(data)["error"]


def test_week_priority_respects_locks_and_dated_limits_and_invalidates_approval(data):
    scenario = dated_input(data)
    data["meals"].append(dict(name="Ek", at="10:00", lines=[dict(fdc="169118", grams="100")]))
    scenario["slots"].append(dict(kind="locked"))
    scenario["dayTargets"]["2026-12-31"]["energy"]["low"] = "114"
    scenario["targetOrder"] = ["protein", "fat", "carb_total", "energy"]
    result = respond(data)
    assert len(result["candidates"]) == 7
    for day in result["candidates"]:
        assert day["meals"][1]["locked"] and day["meals"][1]["lines"][0]["fdc"] == "169118"
        assert [t["code"] for t in day["totals"]] == scenario["targetOrder"]
        assert "rankReason" not in day
    assert result["candidates"][1]["totals"][-1]["value"] == "114"
    assert result["candidates"][3]["totals"][0]["low"] == "3.3"
    assert week_action(data, result, 1)["date"] == "2026-12-31"
    scenario["targetOrder"][1:3] = ["carb_total", "fat"]
    assert "error" in week_action(data, result, 1)


@pytest.mark.windows_profile
def test_week_priority_alone_does_not_duplicate_archived_snapshots(data):
    scenario = dated_input(data)
    scenario["dayTargets"] = {}
    for goal in scenario["targets"].values():
        goal.update(low="0.001", high="9000")
    data["client"], data["case"] = clients.save_versioned(example())

    def save_week():
        week = respond(data)
        assert "error" not in week
        return respond(dict(data, action="menu_week_save", title="A", confirmed=True,
                            selection=week["selection"], token=week["token"]))

    first = save_week()
    assert first["created"]
    scenario["targetOrder"] = ["fat", "carb_total", "protein", "energy"]
    assert save_week() == dict(first, created=False)


def test_missing_sources_count_portions_once_per_line_after_exclusions(data, tmp_path):
    data["meals"] = data["meals"][:2]
    group = [dict(PEAR, high="150", step="50"), dict(PEAR, fdc="171688"), dict(PEAR, fdc="170457")]
    data["scenario"].update(slots=[dict(kind="custom", extra=[group]) for _ in range(2)],
                            excluded=["170457"])
    with catalog.catalog() as db:
        db.execute("""DELETE FROM food_nutrients WHERE nutrient_code IN ('energy','fat')
                      AND food_id IN (SELECT id FROM foods WHERE external_id IN ('169118','170457'))""")
        db.execute("""UPDATE food_nutrients SET amount=0 WHERE nutrient_code='protein'
                      AND food_id=(SELECT id FROM foods WHERE external_id='169118')""")
    path = tmp_path / "foods.sqlite3"
    before = path.read_bytes()
    result = respond(data)
    assert (result["removed"], result["checked"], result["incomplete"]) == (2, 9, 8)
    assert result["mealOptions"] == [dict(total=4, excluded=1, missing=2, outside=0, unmatched=0,
                                          usable=1, distinct=1)] * 2
    assert len(result["candidates"]) == 1
    assert [(r["meal"], r["line"], r["fdc"], r["count"]) for r in result["missingSources"]] == [
        (1, 1, "169118", 6), (2, 1, "169118", 6)]
    for row in result["missingSources"]:
        assert row["nutrients"] == [dict(code="energy", unit="kcal", ingredients=[]),
                                    dict(code="fat", unit="g", ingredients=[])]
    assert apply(data, result)["meals"] and path.read_bytes() == before


def test_recipe_gaps_keep_ingredient_order_and_disappear_with_exclusion(data):
    only_meal(data, [PEAR, SOUP])
    initial = respond(data)
    with catalog.catalog() as db:
        db.executemany("""DELETE FROM food_nutrients WHERE nutrient_code=?
                          AND food_id=(SELECT id FROM foods WHERE external_id=?)""",
                       [("energy", "172420"), ("energy", "170000"), ("fat", "171413")])
    assert "değişti" in apply(data, initial)["error"]
    result = respond(data)
    assert result["incomplete"] == 3 and result["checked"] == 4 and result["candidates"]
    row, = result["missingSources"]
    assert (row["name"], row["recipe"], row["revision"], row["count"]) == ("Mercimek çorbası (ders)", 1, 1, 3)
    assert row["nutrients"] == [
        dict(code="energy", unit="kcal", ingredients=[dict(position=1, fdc="172420"), dict(position=2, fdc="170000")]),
        dict(code="fat", unit="g", ingredients=[dict(position=4, fdc="171413")])]
    data["scenario"]["excluded"] = ["170000"]
    filtered = respond(data)
    assert filtered["checked"] == 1 and filtered["removed"] == 3 and "missingSources" not in filtered


def test_locked_recipe_gap_uses_editor_position_after_replacement(data):
    data["meals"][1]["lines"] = [dict(fdc="171688", grams="100"), dict(recipe=1, revision=1, grams="150")]
    data["scenario"]["slots"][1] = dict(kind="replace", row=0, extra=[[PEAR]])
    with catalog.catalog() as db:
        db.execute("""DELETE FROM food_nutrients WHERE nutrient_code='energy'
                      AND food_id=(SELECT id FROM foods WHERE external_id='170000')""")
    error = respond(data)["error"]
    assert "2. öğün · 2. satır · Tarif 1 v1 · 2. malzeme · FDC 170000" in error


@pytest.fixture
def carb_day(data):
    client, case = clients.save_versioned(example())
    data.update(client=client, case=case)
    scenario = data["scenario"]
    scenario["type2Carbs"] = dict(client=client, case=case, date=data["date"], profile="T2",
        scope=True, matched=True, approved=True, source=" Ders kartı ", code="carb_total", unit="g",
        schedule=[dict(name=m["name"], at=m["at"]) for m in data["meals"]])
    scenario["targets"]["carb_total"].update(low="35", high="45", required=True)
    scenario["mealLimits"] = [dict(carb_total=dict(low=low, high=high))
                              for low, high in [("", "0"), ("8", "10"), ("25", "")]]
    scenario["slots"] = [dict(kind="custom", extra=[[dict(PEAR, fdc=fdc)]])
                         for fdc in ("171688", "169118", "171284")]
    with catalog.catalog() as db:
        for fdc, grams in (("171688", 0), ("169118", 10), ("171284", 30)):
            db.execute("""UPDATE food_nutrients SET amount=? WHERE nutrient_code='carb_total'
                          AND food_id=(SELECT id FROM foods WHERE external_id=?)""", (grams, fdc))
        db.execute("""UPDATE food_nutrients SET amount=3 WHERE nutrient_code='fiber'
                      AND food_id=(SELECT id FROM foods WHERE external_id='169118')""")
        db.execute("""INSERT INTO food_nutrients
                      SELECT food_id,'carb_available',6,quality,source_id,source_record FROM food_nutrients
                      WHERE nutrient_code='carb_total' AND food_id=(SELECT id FROM foods WHERE external_id='169118')""")
    return data


def combined_sodium(data, day):
    return dict(client=data["client"], case=data["case"], date=day, scope=True, eligible=True,
                exclusions=True, saltConfirmed=True, approved=True, source="Na kartı",
                saltG="1,25", upperMg="2000", sign="<=")


@pytest.mark.windows_profile
def test_combined_requires_explicit_consent_and_both_current_declarations(carb_day, monkeypatch):
    monkeypatch.setattr("app.services.desktop_menu.read_catalog", lambda: pytest.fail("catalog opened"))
    scenario = carb_day["scenario"]
    scenario["combinedApproved"] = True
    assert "hem sodyum" in respond(carb_day)["error"]
    scenario["sodium"] = combined_sodium(carb_day, carb_day["date"])
    for flag in (False, 1, "true", None):
        invalid = dict(scenario, combinedApproved=flag)
        assert "birlikte" in respond(dict(carb_day, scenario=invalid))["error"]
    del scenario["combinedApproved"]
    assert "birlikte" in respond(carb_day)["error"]
    scenario["combinedApproved"] = True
    for key in ("sodium", "type2Carbs"):
        for change in (dict(approved=False), dict(scope=False), dict(source=""), dict(date="2027-01-01"),
                       dict(case="other"), dict(client="other")):
            invalid = {**scenario, key: dict(scenario[key], **change)}
            assert "error" in respond(dict(carb_day, scenario=invalid))
    del scenario["type2Carbs"]
    assert "hem sodyum" in respond(carb_day)["error"]


@pytest.mark.windows_profile
def test_combined_day_same_candidate_equality_and_missing_contributions(carb_day, tmp_path):
    scenario = carb_day["scenario"]
    sodium = combined_sodium(carb_day, carb_day["date"])
    scenario.update(combinedApproved=True, sodium=sodium)
    with catalog.catalog() as db:
        db.execute("""UPDATE food_nutrients SET amount=500 WHERE nutrient_code='na'
                      AND food_id IN (SELECT id FROM foods WHERE external_id IN ('171688','169118','171284'))""")
    paths = [tmp_path / name for name in ("foods.sqlite3", "clients.sqlite3")]
    before = [p.read_bytes() for p in paths]
    result = respond(carb_day)
    candidate, = result["candidates"]
    assert candidate["sodium"]["exactTotal"] == "2000"
    assert candidate["carbs"]["exactGrams"] == "40"
    assert [m["exactPercent"] for m in candidate["carbs"]["meals"]] == ["0", "25", "75"]
    review = candidate["review"]
    assert [p["code"] for p in review["priorities"] if p["required"]] == ["carb_total"]
    assert [(r["meal"], r["sign"], r["limit"], r["value"], r["gap"])
            for r in review["checks"] if r["card"] == "KH-04"] == [
        (None, ">=", "35", "40", "5"), (None, "<=", "45", "40", "5"),
        (1, "<=", "0", "0", "0"), (2, ">=", "8", "10", "2"),
        (2, "<=", "10", "10", "0"), (3, ">=", "25", "30", "5")]
    na, = [r for r in review["checks"] if r["card"] == "NA-03"]
    assert (na["value"], na["limit"], na["gap"]) == ("2000", "2000", "0")
    assert apply(carb_day, result) == {"meals": candidate["meals"]}
    assert [p.read_bytes() for p in paths] == before
    for key in ("sodium", "type2Carbs"):
        changed = {**scenario, key: dict(scenario[key], source="Yeni kart")}
        assert "değişti" in apply(dict(carb_day, scenario=changed), result)["error"]
    sodium["sign"] = "<"
    rejected = respond(carb_day)
    assert rejected["failures"] == {"ht:food-na": 1} and not rejected["candidates"]
    assert "profileConflict" not in rejected
    # A second option passes sodium but misses the 8 g meal minimum.
    scenario["slots"][1]["extra"][0].append(dict(PEAR, low="75"))
    conflict = respond(carb_day)
    assert conflict["separate"] and not conflict["candidates"]
    assert conflict["breakdown"] == dict(passed=0, sodiumOnly=1, carbsOnly=1, both=0, other=0)
    assert conflict["failures"] == {"ht:food-na": 1, "carb_total:low:2": 1}
    assert conflict["singleFailures"] == [
        dict(key="carb_total:low:2", meal=2, code="carb_total", unit="g", sign=">=", limit="8",
             closest="7.5", count=1),
        dict(key="ht:food-na", meal=None, code="na", unit="mg", sign="<", limit="1500",
             closest="1500", count=1),
    ]
    assert conflict["multipleFailures"] == 0
    assert [(r["card"], r["sign"], r["limit"], r["value"], r["gap"], r["count"])
            for r in conflict["profileConflict"]] == [
        ("KH-04", ">=", "8", "7.5", "0.5", 1), ("NA-03", "<", "2000", "2000", "0", 1)]
    assert conflict["sodium"]["source"] == "Na kartı" and conflict["carbSource"] == "Ders kartı"
    assert conflict["carbTarget"] == dict(low="35", high="45")
    assert conflict["carbBounds"][1] == dict(low="8", high="10")
    with catalog.catalog() as db:
        db.execute("""DELETE FROM food_nutrients WHERE nutrient_code='na'
                      AND food_id=(SELECT id FROM foods WHERE external_id='169118')""")
    missing = respond(carb_day)
    assert missing["incomplete"] == 2 and missing["failures"] == {"eksik:gün:na": 2}
    assert sum(missing["breakdown"].values()) == 0
    assert "profileConflict" not in missing
    assert "carbOverlaps" not in missing
    assert not missing["candidates"] and not missing.get("separate")
    assert "singleFailures" not in missing


@pytest.mark.windows_profile
def test_combined_review_matches_independent_portion_grid(carb_day):
    # The first and last meals together supply 30 g KH and 1000 mg Na.
    scenario = carb_day["scenario"]
    sodium = combined_sodium(carb_day, carb_day["date"])
    scenario.update(combinedApproved=True, sodium=sodium)
    with catalog.catalog() as db:
        db.execute("""UPDATE food_nutrients SET amount=500 WHERE nutrient_code='na'
                      AND food_id IN (SELECT id FROM foods WHERE external_id IN ('171688','169118','171284'))""")
    portions = (40, 75, 80, 90, 100, 101, 150, 200)
    scenario["slots"][1]["extra"][0] = [dict(PEAR, low=str(g)) for g in portions]
    for salt, sign, limit in product(("0", "1.25"), ("<", "<="), (1400, 1500, 1900, 2000)):
        sodium.update(saltG=salt, sign=sign, upperMg=str(limit))
        result = respond(carb_day)
        expected = dict(passed=0, sodiumOnly=0, carbsOnly=0, both=0, other=0)
        passing = []
        for grams in portions:
            meal = Fraction(grams, 10)
            na = 1000 + grams * 5 + Fraction(salt) * 2000 / 5
            kh_ok = 8 <= meal <= 10 and 35 <= meal + 30 <= 45
            na_ok = na < limit or (sign == "<=" and na == limit)
            if kh_ok and na_ok:
                passing.append(grams)
                expected["passed"] += 1
            elif kh_ok:
                expected["sodiumOnly"] += 1
            elif na_ok:
                expected["carbsOnly"] += 1
            else:
                expected["both"] += 1
        assert result["breakdown"] == expected
        assert ("profileConflict" in result) == bool(not passing and expected["sodiumOnly"] and expected["carbsOnly"])
        if "profileConflict" in result:
            # Only 40 g misses both KH minima while passing sodium. 200 g
            # misses both maxima but also fails sodium in these conflicts.
            assert result["carbOverlaps"] == dict(remaining=0, groups=[dict(count=1, bounds=[
                dict(key="carb_total:low", meal=None, sign=">=", limit="35"),
                dict(key="carb_total:low:2", meal=2, sign=">=", limit="8")])])
        else:
            assert "carbOverlaps" not in result
        if not passing:
            assert not result["candidates"]
            continue
        candidate, = result["candidates"]
        grams = int(candidate["meals"][1]["lines"][0]["grams"])
        assert grams in passing
        share = candidate["carbs"]["meals"][1]["exactPercent"]
        assert Fraction(share) == Fraction(100 * grams, 300 + grams)
        checks = {row["key"]: row for row in candidate["review"]["checks"]}
        assert Fraction(checks["carb_total:low:2"]["gap"]) == Fraction(grams - 80, 10)
        assert Fraction(checks["ht:food-na"]["gap"]) == limit - 1000 - grams * 5 - Fraction(salt) * 400


@pytest.mark.windows_profile
def test_combined_counts_portions_once_before_content_ranking(carb_day):
    scenario = carb_day["scenario"]
    scenario.update(combinedApproved=True, sodium=combined_sodium(carb_day, carb_day["date"]))
    scenario["slots"][1]["extra"][0] = [dict(PEAR, low=g) for g in ("40", "75", "90", "100", "200")]
    with catalog.catalog() as db:
        db.execute("""UPDATE food_nutrients SET amount=500 WHERE nutrient_code='na'
                      AND food_id IN (SELECT id FROM foods WHERE external_id IN ('171688','169118','171284'))""")
    # 40 g and 200 g fail both meal and daily KH. Only 200 g also fails sodium.
    result = respond(carb_day)
    assert result["checked"] == 5 and result["distinct"] == 1 and result["violations"] == 3
    assert sum(result["failures"].values()) == 6
    assert result["breakdown"] == dict(passed=2, sodiumOnly=0, carbsOnly=2, both=1, other=0)
    scenario["mealLimits"][1]["energy"] = dict(low="", high="60")
    limited = respond(carb_day)
    assert limited["breakdown"] == dict(passed=2, sodiumOnly=0, carbsOnly=2, both=0, other=1)
    scenario.pop("combinedApproved")
    scenario.pop("sodium")
    assert "breakdown" not in respond(carb_day)


@pytest.mark.windows_profile
def test_combined_week_intersects_per_date_revalidates_and_preserves_archive(carb_week):
    scenario = carb_week["scenario"]
    fields = scenario["weekType2Carbs"]
    last = next(reversed(fields))
    declarations = {day: combined_sodium(carb_week, day) for day in fields}
    scenario.update(combinedApproved=True, weekSodium=declarations)
    with catalog.catalog() as db:
        for i, item in enumerate(scenario["slots"][0]["extra"][0], 1):
            db.execute("""UPDATE food_nutrients SET amount=? WHERE nutrient_code='na'
                          AND food_id=(SELECT id FROM foods WHERE external_id=?)""", (10*i, item["fdc"]))
    # Each day includes a fixed 30 mg / 30 g meal. The final day's outside salt adds 500 mg.
    declarations[last]["upperMg"] = "529"
    error = respond(carb_week)["error"]
    assert last in error and "Kilitli" in error
    declarations[last]["upperMg"] = "550"
    fields[last]["limits"][0]["low"] = "30"
    failed = respond(carb_week)
    assert failed["failedDate"] == last and not failed["candidates"]
    assert "selection" not in failed and "shopping" not in failed
    assert failed["carbBounds"][0] == dict(low="30", high="80")
    assert failed["failures"] == {"ht:food-na": 6, "carb_total:low:1": 2}
    assert failed["breakdown"] == dict(passed=0, sodiumOnly=6, carbsOnly=2, both=0, other=0)
    assert failed["separate"] and failed["sodium"]["foodLimitMg"] == "50"
    assert [(r["key"], r["value"], r["gap"]) for r in failed["profileConflict"]] == [
        ("carb_total:low:1", "20", "10"), ("ht:food-na", "560", "10")]
    assert [(s["key"], s["limit"], s["closest"], s["count"]) for s in failed["singleFailures"]] == [
        ("carb_total:low:1", "30", "20", 2), ("ht:food-na", "50", "60", 6)]
    assert "carbOverlaps" not in failed
    # Both sodium-compatible days now miss the daily and first-meal KH minima.
    scenario["targets"]["carb_total"]["low"] = "60"
    overlap = respond(carb_week)
    assert overlap["failedDate"] == last and overlap["breakdown"] == failed["breakdown"]
    assert [r["card"] for r in overlap["profileConflict"]] == ["NA-03"]
    assert overlap["carbOverlaps"] == dict(remaining=0, groups=[dict(count=2, bounds=[
        dict(key="carb_total:low", meal=None, sign=">=", limit="60"),
        dict(key="carb_total:low:1", meal=1, sign=">=", limit="30")])])
    assert not overlap["candidates"] and "shopping" not in overlap and "selection" not in overlap
    report = overlap["elimination"]
    assert (report["mealRejected"], report["dailyRejected"]) == (2, 6)
    sample, = report["meals"][0]["groups"]
    assert sample["count"] == 2 and sample["bounds"] == [
        dict(key="carb_total:low:1", code="carb_total", unit="g", sign=">=", limit="30", value="20")]
    assert report["dailyGroups"] == [dict(count=6, bounds=[
        dict(key="ht:food-na", code="na", unit="mg", sign="<=", limit="50", low="60", high="110")])]
    scenario["targets"]["carb_total"]["low"] = "1"
    fields[last]["limits"][0]["low"] = "20"
    week = respond(carb_week)
    assert week["candidates"][-1]["carbs"]["exactGrams"] == "50"
    assert "profileConflict" not in week
    checks = {r["key"]: r for r in week["candidates"][-1]["review"]["checks"]}
    assert checks["carb_total:low:1"]["limit"] == "20"
    assert checks["ht:food-na"]["gap"] == checks["carb_total:low:1"]["gap"] == "0"
    assert "singleFailures" not in week
    assert week["dailyStats"][last]["breakdown"] == dict(passed=1, sodiumOnly=6, carbsOnly=1, both=0, other=0)
    assert week["dailyStats"][next(iter(fields))]["breakdown"]["passed"] == 8
    assert week["candidates"][-1]["sodium"]["exactTotal"] == "550"
    choices = week_action(carb_week, week, 0, action="menu_week_options")
    alternative = choices["alternatives"][0]
    picked = week_action(carb_week, week, 0, action="menu_week_pick", option=alternative["key"])
    assert picked["candidates"][0] == alternative["candidate"]
    assert ("againstDailyFirst" in alternative["candidate"]["review"]) == (alternative["rank"] > 1)
    assert picked["candidates"][1:] == week["candidates"][1:]
    renewed = week_action(carb_week, week, 0, action="menu_week_renew")
    assert picked["token"] == renewed["token"]
    assert renewed["selection"][0] != week["selection"][0]
    assert renewed["dailyStats"] == week["dailyStats"]
    assert renewed["candidates"][1:] == week["candidates"][1:]
    for row in renewed["candidates"]:
        assert int(row["sodium"]["exactTotal"]) == 500 + int(row["carbs"]["exactGrams"])
    assert week_action(carb_week, renewed, 6)["date"] == last
    for group in (fields, declarations):
        original = group[last]["source"]
        group[last]["source"] = "Yeni kart"
        for action in ("menu_week_apply", "menu_week_renew", "menu_week_save", "menu_week_purchase"):
            assert "değişti" in week_action(carb_week, renewed, 0, action=action, title="Ders")["error"]
        group[last]["source"] = original
    saved = week_action(carb_week, renewed, 0, action="menu_week_save", title="Ders")
    archive = respond(dict(action="plan_week", client=carb_week["client"], case=carb_week["case"], id=saved["id"]))
    assert len(archive["days"]) == 7 and archive["days"][-1]["totals"]["carb_total"] == "50"
    for key in ("Na kartı", "Kart 6", "sodium", "carbBounds", "combinedApproved", "review"):
        assert key not in json.dumps(archive, ensure_ascii=False)


@pytest.mark.windows_profile
def test_type2_uses_total_carbs_and_actual_day_denominator(carb_day, tmp_path):
    data = carb_day
    paths = [tmp_path / name for name in ("foods.sqlite3", "clients.sqlite3")]
    before = [p.read_bytes() for p in paths]
    result = respond(data)
    assert result["carbSource"] == "Ders kartı"
    candidate, = result["candidates"]
    assert candidate["carbs"] == dict(exactGrams="40", meals=[
        dict(exactGrams=str(g), exactPercent=str(p), percent=str(p)) for g, p in [(0, 0), (10, 25), (30, 75)]])
    assert [m["amounts"]["carb_total"] for m in candidate["meals"]] == ["0", "10", "30"]
    assert apply(data, result, carbs={"exactGrams": "99"}) == {"meals": candidate["meals"]}
    assert [p.read_bytes() for p in paths] == before
    fields = data["scenario"]["type2Carbs"]
    fields["source"] = "Yeni kart"
    assert "değişti" in apply(data, result)["error"]
    fields["source"] = " Ders kartı "
    data["scenario"]["mealLimits"][1]["carb_total"]["low"] = "8.001"
    assert "değişti" in apply(data, result)["error"]
    del data["scenario"]["type2Carbs"]
    plain = respond(data)
    assert "carbSource" not in plain and "carbs" not in plain["candidates"][0]
    assert plain["candidates"][0]["meals"] == candidate["meals"]
    assert "değişti" in apply(data, result)["error"]


@pytest.mark.windows_profile
def test_type2_missing_total_cannot_fall_back_to_available_carbs(carb_day):
    result = respond(carb_day)
    with catalog.catalog() as db:
        db.execute("""DELETE FROM food_nutrients WHERE nutrient_code='carb_total'
                      AND food_id=(SELECT id FROM foods WHERE external_id='169118')""")
    missing = respond(carb_day)
    assert missing["incomplete"] == 1 and not missing["candidates"]
    assert missing["failures"] == {"eksik:gün:carb_total": 1, "eksik:2:carb_total": 1}
    assert "değişti" in apply(carb_day, result)["error"]


@pytest.mark.windows_profile
def test_type2_rejects_invalid_scope_or_unconfirmed_bounds_before_catalog(carb_day, monkeypatch):
    data = carb_day
    scenario = data["scenario"]
    fields = scenario["type2Carbs"]
    monkeypatch.setattr("app.services.desktop_menu.read_catalog", lambda: pytest.fail("catalog opened"))
    for change in (dict(profile="T1"), dict(client="other"), dict(case="old"), dict(date="2026-12-31"),
                   dict(scope=1), dict(matched=False), dict(approved=1), dict(source=" "), dict(source="a\nb"),
                   dict(source="x"*161), dict(code="carb_available"), dict(unit="mg"), dict(age=45),
                   dict(schedule=fields["schedule"][::-1]), dict(insulin=True)):
        assert "error" in respond(dict(data, scenario=dict(scenario, type2Carbs=dict(fields, **change)))), change
    assert "v3" in respond(dict(data, client=None, case=None))["error"]
    assert "tek günde" in respond(week_request(deepcopy(data)))["error"]
    assert "ayrı" in respond(dict(data, scenario=dict(scenario, sodium={})))["error"]
    scenario["targets"]["carb_total"]["required"] = False
    assert "zorunlu" in respond(data)["error"]
    scenario["targets"]["carb_total"]["required"] = True
    scenario["mealLimits"][1] = {}
    assert "2. öğün · Öğle" in respond(data)["error"]
    scenario["mealLimits"][1] = {"carb_total": dict(low="21", high="")}
    assert "46 > 45 g" in respond(data)["error"]


@pytest.mark.windows_profile
def test_type2_meal_boundary_lock_and_version_change(carb_day):
    data = carb_day
    data["scenario"]["slots"][1] = dict(kind="locked")
    line = dict(fdc="169118", grams="100")
    data["meals"][1]["lines"] = [line]
    result = respond(data)
    assert result["candidates"][0]["meals"][1]["locked"]
    line["grams"] = "100.001"
    assert "10.0001 > 10 g" in respond(data)["error"]
    line["grams"] = "99.999"
    assert respond(data)["candidates"][0]["carbs"]["meals"][1]["exactGrams"] == "99999/10000"
    line["grams"] = "100"
    clients.revise(data["client"], data["case"], example())
    assert "sürümü değişti" in apply(data, result)["error"]


@pytest.mark.windows_profile
def test_type2_recipe_share_matches_raw_ingredients(carb_day):
    scenario = carb_day["scenario"]
    scenario["slots"][2] = dict(kind="custom", extra=[[dict(SOUP, low="1", high="1")]])
    scenario["mealLimits"][2]["carb_total"]["low"] = "0"
    scenario["targets"]["carb_total"].update(low="1", high="500")
    with catalog.read_catalog() as db:
        batch = sum(Fraction(str(g))*Fraction(str(amount))/100 for g, amount in db.execute("""
            SELECT i.net_g,n.amount FROM recipe_items i JOIN food_nutrients n ON i.food_id=n.food_id
            WHERE n.nutrient_code='carb_total'"""))
    candidate, = respond(carb_day)["candidates"]
    totals = candidate["carbs"]
    assert Fraction(totals["exactGrams"]) == 10 + batch/6
    assert Fraction(totals["meals"][2]["exactPercent"]) == 100 * batch / (60 + batch)
    assert sum(Fraction(m["exactPercent"]) for m in totals["meals"]) == 100


@pytest.fixture
def sodium_day(data):
    client, case = clients.save_versioned(example())
    data.update(client=client, case=case)
    only_meal(data, [PEAR])
    data["scenario"]["sodium"] = dict(client=client, case=case, date=data["date"], scope=True,
        eligible=True, exclusions=True, saltConfirmed=True, approved=True, source=" Örnek kart ",
        saltG="1,25", upperMg="2000", sign="<")
    with catalog.catalog() as db:
        db.execute("""UPDATE food_nutrients SET amount=1500 WHERE nutrient_code='na'
                      AND food_id=(SELECT id FROM foods WHERE external_id='169118')""")
    return data


@pytest.mark.windows_profile
def test_daily_variety_cannot_promote_incomplete_or_out_of_scope_sodium(sodium_day):
    data = sodium_day
    data["meals"].append(dict(name="Second", at="12:30", lines=[]))
    choices = [PEAR, dict(PEAR, fdc="171688"), dict(PEAR, fdc="170457")]
    scenario = data["scenario"]
    scenario["slots"] = [dict(kind="custom", extra=[choices]) for _ in range(2)]
    for target in scenario["targets"].values():
        target.update(low="0.001", high="9000")
    with catalog.catalog() as db:
        db.executemany("""UPDATE food_nutrients SET amount=? WHERE nutrient_code='na'
                          AND food_id=(SELECT id FROM foods WHERE external_id=?)""",
                       [(750, "169118"), (751, "171688")])
        db.execute("""DELETE FROM food_nutrients WHERE nutrient_code='na'
                      AND food_id=(SELECT id FROM foods WHERE external_id='170457')""")
    # Of 3 x 3 pairs, five are incomplete. With 500 mg outside, the others
    # total 2000, 2001, 2001 and 2002. Strict equality excludes both mixed pairs.
    scenario["sodium"].update(upperMg="2001", sign="<")
    strict = respond(data)
    assert (strict["checked"], strict["incomplete"], strict["violations"]) == (9, 5, 3)
    only, = strict["candidates"]
    assert only["diversity"]["repeats"] == 1 and only["sodium"]["exactTotal"] == "2000"
    scenario["sodium"]["sign"] = "<="
    inclusive = respond(data)
    assert [c["sodium"]["exactTotal"] for c in inclusive["candidates"]] == ["2001", "2001", "2000"]
    assert [c["diversity"]["repeats"] for c in inclusive["candidates"]] == [0, 0, 1]
    assert "değişti" in apply(data, strict)["error"]


@pytest.mark.windows_profile
def test_sodium_day_equality_revalidation_and_read_only_apply(sodium_day, tmp_path):
    data = sodium_day
    fields = data["scenario"]["sodium"]
    paths = [tmp_path / name for name in ("foods.sqlite3", "clients.sqlite3")]
    before = [p.read_bytes() for p in paths]
    result = respond(data)
    assert not result["candidates"] and result["failures"] == {"ht:food-na": 1}
    assert result["ranges"] == [dict(meal=None, code="na", unit="mg", low="1500", high="1500",
                                     sign="<", limit="1500")]
    assert not result["separate"]
    fields["sign"] = "<="
    result = respond(data)
    assert result["sodium"] == dict(source="Örnek kart", sign="<=", upperMg="2000",
                                    outsideMg="500", foodLimitMg="1500")
    candidate, = result["candidates"]
    assert candidate["sodium"] == dict(foodMg="1500", totalMg="2000", exactFood="1500", exactTotal="2000")
    assert apply(data, result, sodium={"totalMg": "1"}) == {"meals": candidate["meals"]}
    assert [p.read_bytes() for p in paths] == before
    for key, value in (("source", "Yeni kaynak"), ("upperMg", "2000.01"), ("saltG", "0"), ("sign", "<")):
        old, fields[key] = fields[key], value
        assert "değişti" in apply(data, result)["error"]
        fields[key] = old
    fields.update(saltG="0", upperMg="1500.01", sign="<")
    assert respond(data)["candidates"][0]["sodium"]["exactTotal"] == "1500"
    fields["upperMg"] = "1499,99"
    assert not respond(data)["candidates"]


@pytest.mark.windows_profile
def test_sodium_requires_complete_declaration_for_current_v3_day(sodium_day):
    data = sodium_day
    fields = data["scenario"]["sodium"]
    for key, value in (("client", "other"), ("case", "old"), ("date", "2026-12-29"),
                       ("scope", False), ("eligible", 1), ("exclusions", False), ("approved", False),
                       ("saltConfirmed", 1), ("source", " "), ("source", "a\nb"), ("source", "a"*161),
                       ("saltG", ""), ("saltG", None), ("saltG", "-1"), ("saltG", "5"),
                       ("upperMg", 2000), ("sign", ">="), ("age", 45), ("unit", "g")):
        scenario = dict(data["scenario"], sodium={**fields, key: value})
        assert "error" in respond(dict(data, scenario=scenario)), key
    assert "error" in respond(dict(data, scenario=dict(data["scenario"], sodium=None)))
    assert "v3" in respond(dict(data, client=None, case=None))["error"]
    assert "tek günlük" in respond(week_request(deepcopy(data)))["error"]
    fields["saltG"] = "0"
    result = respond(data)
    other, revision = clients.save_versioned(example())
    assert "danışana" in apply(data, result, client=other, case=revision)["error"]
    clients.revise(data["client"], data["case"], example())
    assert "sürümü değişti" in apply(data, result)["error"]


@pytest.mark.windows_profile
def test_sodium_day_locks_missing_data_and_explicit_zero(sodium_day):
    data = sodium_day
    fields = data["scenario"]["sodium"]
    locked = deepcopy(data)
    locked["meals"].append(dict(name="Öğle", at="12:00", lines=[dict(fdc=PEAR["fdc"], grams="100")]))
    locked["scenario"]["slots"].append(dict(kind="locked"))
    assert "Kilitli öğünler (2)" in respond(locked)["error"]
    with catalog.catalog() as db:
        db.execute("UPDATE food_nutrients SET amount=0 WHERE nutrient_code='na'")
    fields.update(sign="<=", saltG="5")
    assert respond(data)["candidates"][0]["sodium"]["exactTotal"] == "2000"
    with catalog.catalog() as db:
        db.execute("DELETE FROM food_nutrients WHERE nutrient_code='na'")
    result = respond(data)
    assert result["incomplete"] == 1 and result["failures"] == {"eksik:gün:na": 1}
    assert result["missingSources"][0]["nutrients"] == [dict(code="na", unit="mg", ingredients=[])]
    assert not result["candidates"] and not result["ranges"]
    error = respond(locked)["error"]
    assert "Sodyum verisi eksik" in error and "2. öğün · 1. satır · FDC 169118" in error
    del data["scenario"]["sodium"]
    plain = respond(data)
    assert "sodium" not in plain["candidates"][0] and "missingSources" not in plain


@pytest.mark.windows_profile
def test_sodium_default_day_matches_independent_catalog_enumeration(data):
    client, case = clients.save_versioned(example())
    data.update(client=client, case=case)
    data["scenario"]["sodium"] = dict(client=client, case=case, date=data["date"], scope=True,
        eligible=True, exclusions=True, saltConfirmed=True, approved=True, source="S33",
        saltG="1,25", upperMg="1300", sign="<")
    options = respond({"action": "menu_options"})
    groups = [group for m in data["meals"] for group in options[m["name"]]]
    with catalog.read_catalog() as db:
        sodium = {fdc: Fraction(str(amount)) for fdc, amount in db.execute("""
            SELECT f.external_id,n.amount FROM foods f JOIN food_nutrients n ON f.id=n.food_id
            WHERE n.nutrient_code='na' AND n.amount IS NOT NULL""")}

    def total(rows):
        return 500 + sum(sodium[row["fdc"]] * Fraction(row["grams"]) / 100 for row in rows)

    days = list(product(*groups))
    allowed = [rows for rows in days if total(rows) < 1300]
    distinct = {tuple(r["fdc"] for r in rows) for rows in allowed}
    result = respond(data)
    assert (result["checked"], result["incomplete"]) == (len(days), 0) == (1536, 0)
    assert result["violations"] == len(days) - len(allowed) == 69
    assert result["distinct"] == len(distinct) == 12
    assert len(result["candidates"]) == 3
    for candidate in result["candidates"]:
        rows = [row for meal in candidate["meals"] for row in meal["lines"]]
        assert Fraction(candidate["sodium"]["exactTotal"]) == total(rows) < 1300


@pytest.mark.windows_profile
def test_tiny_positive_sodium_and_rounded_equality_do_not_change_decisions(sodium_day):
    data = sodium_day
    data["scenario"]["sodium"].update(upperMg="1", saltG="0")
    for amount, display in (("0.00001", "<0.0001"), ("0.99999", "≈1"), ("1.00001", None)):
        with catalog.catalog() as db:
            db.execute("""UPDATE food_nutrients SET amount=? WHERE nutrient_code='na'
                          AND food_id=(SELECT id FROM foods WHERE external_id='169118')""", (amount,))
        result = respond(data)
        if display is None:
            assert result["violations"] == 1 and not result["candidates"]
        else:
            sodium = result["candidates"][0]["sodium"]
            assert sodium["totalMg"] == display and Fraction(sodium["exactTotal"]) == Fraction(amount)
            check, = [r for r in result["candidates"][0]["review"]["checks"] if r["code"] == "na"]
            assert Fraction(check["gap"]) == 1 - Fraction(amount)


@pytest.mark.windows_profile
def test_s56_recipe_salt_uses_catalog_sodium_and_only_outside_salt_uses_conversion(sodium_day, tmp_path):
    data = sodium_day
    only_meal(data, [dict(SOUP, low="1", high="1")])
    fields = data["scenario"]["sodium"]
    fields.update(source=" Ö" + "ç"*159 + " ", saltG="1,25", upperMg="839,92", sign="<")
    paths = [tmp_path / name for name in ("foods.sqlite3", "clients.sqlite3")]
    before = [p.read_bytes() for p in paths]
    # Frozen SR Legacy values in the S56 worksheet, independent of SQLite and recipe analysis.
    batch = Fraction(200*6 + 100*4 + 80*69 + 20*2 + 5*38758 + 1500*2, 100)
    assert batch == Fraction(4079, 2)
    result = respond(data)
    candidate, = result["candidates"]
    assert result["sodium"]["source"] == fields["source"].strip()
    assert result["sodium"]["outsideMg"] == "500"
    assert Fraction(candidate["sodium"]["exactFood"]) == batch / 6
    assert Fraction(candidate["sodium"]["exactTotal"]) == Fraction(10079, 12)
    assert "error" in apply(data, result, confirmed=False)
    assert apply(data, result) == {"meals": candidate["meals"]}
    fields.update(upperMg="839,91", sign="<=")
    assert "error" in apply(data, result)
    rejected = respond(data)
    assert not rejected["candidates"] and rejected["failures"] == {"ht:food-na": 1}
    assert [p.read_bytes() for p in paths] == before


@pytest.mark.windows_profile
def test_sodium_recipe_and_meal_constraints_keep_exact_contributions(sodium_day):
    data = sodium_day
    only_meal(data, [dict(SOUP, low="1", high="1")])
    data["scenario"]["mealLimits"] = [energy(low="1")]
    with catalog.read_catalog() as db:
        batch = sum(Fraction(str(g))*Fraction(str(amount))/100 for g, amount in db.execute("""
            SELECT i.net_g,n.amount FROM recipe_items i JOIN food_nutrients n ON i.food_id=n.food_id
            WHERE n.nutrient_code='na'"""))
    result = respond(data)
    candidate, = result["candidates"]
    assert Fraction(candidate["sodium"]["exactFood"]) == batch/6
    assert Fraction(candidate["sodium"]["exactTotal"]) == batch/6 + 500
    assert "energy" in candidate["meals"][0]["amounts"]
    with catalog.catalog() as db:
        db.execute("UPDATE food_nutrients SET amount=amount+1 WHERE nutrient_code='na'")
    assert "değişti" in apply(data, result)["error"]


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
    assert result["mealOptions"] == [dict(total=3, excluded=0, missing=0, outside=2, unmatched=0, usable=1, distinct=1)]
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
    assert result["singleFailures"][0]["closest"] == "57"
    assert result["singleFailures"][0]["count"] == 2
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
    assert {(s["sign"], s["limit"], s["closest"]) for s in result["singleFailures"]} == {
        (">=", "60", "57"), ("<=", "61", "85.5")}


def test_failed_day_counts_double_violations_separately_and_hides_partial_results(data):
    only_meal(data, [dict(PEAR, low="50", high="150", step="50")])
    scenario = data["scenario"]
    scenario["targets"]["energy"].update(low="60", high="61", required=True)
    scenario["mealLimits"] = [energy("50", "70")]
    # 28.5 and 85.5 miss both day and meal. Only 57 misses the daily minimum alone.
    result = respond(data)
    assert result["singleFailures"] == [dict(key="energy:low", meal=None, code="energy",
        unit="kcal", sign=">=", limit="60", count=1, closest="57")]
    assert result["multipleFailures"] == 2 and not result["candidates"]
    report = result["elimination"]
    assert (report["mealRejected"], report["dailyRejected"]) == (2, 1)
    assert report["dailyGroups"] == [dict(count=1, bounds=[
        dict(key="energy:low", code="energy", unit="kcal", sign=">=", limit="60", low="57", high="57")])]
    meal, = report["meals"]
    assert (meal["eligible"], meal["missing"], meal["remaining"]) == (1, 0, 0)
    assert [(g["lines"][0]["grams"], g["bounds"][0]["value"], g["bounds"][0]["sign"])
            for g in meal["groups"]] == [("50", "28.5", ">="), ("150", "85.5", "<=")]
    assert "error" in apply(data, result)
    scenario["mealLimits"] = [energy("60", "61")]
    none = respond(data)
    assert none["singleFailures"] == [] and none["multipleFailures"] == 3
    assert none["elimination"]["dailyRejected"] == 0 and not none["elimination"]["dailyGroups"]
    nearest = none["elimination"]["meals"][0]["groups"][0]
    assert nearest["count"] == 2 and nearest["lines"][0]["grams"] == "100"
    scenario["targets"]["energy"].update(low="57")
    scenario["mealLimits"] = [energy("57", "61")]
    success = respond(data)
    assert "singleFailures" not in success and "elimination" not in success


def test_failed_meal_evidence_keeps_missing_excluded_and_local_groups_separate(data):
    apple = dict(PEAR, fdc="171688")
    egg = dict(PEAR, fdc="173424")
    only_meal(data, [PEAR, apple, egg, dict(PEAR, low="150")])
    scenario = data["scenario"]
    scenario["excluded"] = [apple["fdc"]]
    scenario["mealLimits"] = [dict(energy("60"), protein=dict(low="0.5", high=""))]
    scenario["targets"]["energy"].update(low="90", required=True)
    scenario["targets"]["fat"].update(low="1", required=True)
    with catalog.catalog() as db:
        db.execute("""DELETE FROM food_nutrients WHERE nutrient_code='fat'
                      AND food_id=(SELECT id FROM foods WHERE external_id='173424')""")
    result = respond(data)
    report = result["elimination"]
    assert (result["removed"], result["incomplete"], report["mealRejected"], report["dailyRejected"]) == (1, 1, 1, 1)
    row, = report["meals"]
    assert (row["meal"], row["eligible"], row["missing"]) == (1, 1, 1)
    group, = row["groups"]
    assert [(b["key"], b["value"]) for b in group["bounds"]] == [
        ("energy:low:1", "57"), ("protein:low:1", "0.36")]
    line, = group["lines"]
    assert line["fdc"] == PEAR["fdc"] and line["grams"] == "100" and not line["fixed"]
    daily, = report["dailyGroups"]
    assert daily["count"] == 1
    assert [(b["key"], b["low"], b["high"]) for b in daily["bounds"]] == [
        ("energy:low", "85.5", "85.5"), ("fat:low", "0.21", "0.21")]


def test_failed_meal_example_shows_actual_recipe_portion_and_preserved_rows(data, tmp_path):
    only_meal(data, [dict(SOUP, low="1", high="1")])
    data["meals"][0]["lines"] = [dict(fdc="169118", grams="100"), dict(fdc="171688", grams="50")]
    scenario = data["scenario"]
    scenario["slots"][0].update(kind="replace", row=1)
    scenario["mealLimits"] = [energy("9000")]
    path = tmp_path / "foods.sqlite3"
    before = path.read_bytes()
    result = respond(data)
    group, = result["elimination"]["meals"][0]["groups"]
    fixed, changed = group["lines"]
    assert fixed["fixed"] and fixed["fdc"] == "169118" and fixed["grams"] == "100"
    assert not changed["fixed"] and (changed["recipe"], changed["revision"], changed["grams"]) == (1, 1, "275")
    assert group["bounds"][0]["value"] == result["ranges"][0]["low"]
    assert not result["candidates"] and "error" in apply(data, result)
    assert path.read_bytes() == before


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
    assert result["mealOptions"] == [dict(total=9, excluded=0, missing=0, outside=0, unmatched=0, usable=9, distinct=1)]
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
    assert result["mealOptions"] == [dict(total=4, excluded=3, missing=0, outside=0, unmatched=0, usable=1, distinct=1)]
    assert len(result["reasons"]) == 2
    assert any("Mercimek" in r and "FDC 173468" in r for r in result["reasons"])
    assert apply(data, result)["meals"][0]["lines"][0]["fdc"] == "169118"
    assert "değişti" in apply(data, first)["error"]
    data["scenario"]["excluded"].append("169118")
    empty = respond(data)
    assert empty["removed"] == 4 and empty["checked"] == 0 and not empty["candidates"]
    assert empty["mealOptions"] == [dict(total=4, excluded=4)]
    assert "elimination" not in empty
    assert "error" in apply(data, empty)


def test_empty_slot_reports_only_exclusions_across_all_meals(data):
    data["scenario"]["excluded"] = ["173424"]
    result = respond(data)
    assert result["checked"] == 0 and not result["candidates"]
    assert result["mealOptions"] == [dict(total=8, excluded=8), dict(total=8, excluded=0), dict(total=24, excluded=0)]


def test_daily_alternatives_avoid_repeats_recheck_and_compare_locked_recipe(data, tmp_path):
    scenario = data["scenario"]
    for target in scenario["targets"].values():
        target.update(low="0.001", high="9000")
    data["meals"][0]["lines"] = [dict(recipe=1, revision=1, grams="275")]
    scenario["slots"] = [dict(kind="locked")] + [
        dict(kind="custom", extra=[[PEAR, dict(PEAR, fdc="171688"), SOUP]]) for _ in range(2)]
    before = (tmp_path / "foods.sqlite3").read_bytes()
    result = respond(data)
    assert result["checked"] == 25 and result["distinct"] == 9
    assert result == respond(data)
    first, second, third = result["candidates"]
    assert [m["lines"][0]["fdc"] for m in first["meals"][1:]] == ["169118", "171688"]
    assert [m["lines"][0]["fdc"] for m in second["meals"][1:]] == ["171688", "169118"]
    assert first["diversity"] == dict(repeats=0, changes=[])
    assert second["diversity"] == dict(repeats=0, changes=[
        dict(meal=i, added=[0], removed=[0]) for i in (1, 2)])
    assert third["diversity"]["repeats"] == 1
    assert third["meals"][2]["lines"][0]["recipe"] == 1
    chosen = apply(data, result, index=1, candidates=[first])
    assert chosen == dict(meals=second["meals"]) and chosen["meals"][0]["locked"]
    scenario["excluded"] = ["171688"]
    assert "değişti" in apply(data, result, index=1)["error"]
    assert (tmp_path / "foods.sqlite3").read_bytes() == before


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


def test_preferred_meal_tracks_recipe_and_direct_food_once_and_preserves_locks(data, tmp_path):
    data["meals"] = data["meals"][:2]
    data["meals"][1]["lines"] = [dict(recipe=1, revision=1, grams="275"), dict(fdc="170393", grams="80")]
    scenario = data["scenario"]
    for target in scenario["targets"].values():
        target.update(low="0.001", high="9000")
    scenario.update(slots=[dict(kind="custom", extra=[[dict(PEAR, fdc="170393"), dict(PEAR, fdc="171688")]]),
                           dict(kind="locked")], preferred=["170393"], preferredMeals={"170393": 2})
    path = tmp_path / "foods.sqlite3"
    before = path.read_bytes()
    result = respond(data)
    single, repeated = result["candidates"]
    assert single["matched"] == repeated["matched"] == ["170393"]
    assert single["preferenceLocations"] == {"170393": [2]}
    assert repeated["preferenceLocations"] == {"170393": [1, 2]}
    assert single["meals"][0]["lines"][0]["fdc"] == "171688"
    assert single["meals"][1]["locked"]
    assert apply(data, result, preferenceLocations={}) == dict(meals=single["meals"])
    scenario["preferredMeals"]["170393"] = 1
    assert "değişti" in apply(data, result)["error"]
    chosen, missed = respond(data)["candidates"]
    assert chosen["matched"] == ["170393"] and chosen["preferenceLocations"] == {"170393": [1, 2]}
    assert missed["matched"] == [] and missed["preferenceLocations"] == {"170393": [2]}
    # The soup alone still contains carrot. A preferred food outside all slots stays unmatched.
    data["meals"][1]["lines"].pop()
    scenario.update(preferred=["170393", "169118"], preferredMeals={"170393": 2, "169118": 1})
    first = respond(data)["candidates"][0]
    assert first["matched"] == ["170393"] and first["preferenceLocations"] == {"170393": [2]}
    assert path.read_bytes() == before


def test_preferred_meal_rejects_invalid_slots_unlisted_and_excluded_foods(data):
    scenario = data["scenario"]
    scenario["preferred"] = ["171477"]
    for invalid in (None, [], {"169118": 1}, {"171477": 0}, {"171477": 4},
                    {"171477": True}, {"171477": "2"}, {"171477": 2.0}):
        scenario["preferredMeals"] = invalid
        assert "öğün" in respond(data)["error"]
    scenario.update(excluded=["171477"], preferredMeals={"171477": 2})
    assert "birlikte" in respond(data)["error"]


def test_week_meal_preference_uses_each_actual_day_and_rechecks_after_change(data):
    week_request(data)
    scenario = data["scenario"]
    scenario.update(preferred=["171477"], preferredMeals={"171477": 2})
    for target in scenario["targets"].values():
        target.update(low="0.001", high="9000")
    result = respond(data)
    assert len(result["candidates"]) == 7
    for day in result["candidates"]:
        positions = [i for i, m in enumerate(day["meals"], 1)
                     if any(line["fdc"] == "171477" for line in m["lines"])]
        assert day["preferenceLocations"].get("171477", []) == positions
        assert day["matched"] == (["171477"] if 2 in positions else [])
    assert week_action(data, result, 2)["meals"] == result["candidates"][2]["meals"]
    scenario["preferredMeals"]["171477"] = 3
    assert "değişti" in week_action(data, result, 2)["error"]
    assert "değişti" in week_action(data, result, 2, action="menu_week_renew")["error"]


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


def select_templates(data, *names):
    options = respond(dict(action="menu_options"))
    data["meals"] = data["meals"][:len(names)]
    data["scenario"]["slots"] = [
        dict(kind=name, choices=[r["key"] for group in options[name] for r in group]) for name in names]


def test_tahini_bulgur_fish_templates_recheck_fresh_choices_and_exclusions(data, tmp_path):
    select_templates(data, "Tahinli kahvaltı", "Bulgur salatası", "Balık ve roka")
    path = tmp_path / "foods.sqlite3"
    before = path.read_bytes()
    result = respond(data)
    assert (result["checked"], result["distinct"], result["incomplete"]) == (256, 16, 0)
    assert [(row["usable"], row["distinct"]) for row in result["mealOptions"]] == [(8, 4), (4, 2), (8, 2)]
    # Independent kcal/100 g from the pinned food_nutrient.csv, nutrient 1008.
    kcal = {"170189": 595, "169640": 304, "174665": 249, "172688": 252, "170872": 42,
            "171284": 61, "173757": 164, "172421": 116, "170287": 83, "170108": 26,
            "170416": 36, "167747": 22, "171413": 884, "173718": 168, "173694": 124,
            "170440": 86, "169387": 25, "170000": 40}
    for candidate in result["candidates"]:
        meals = candidate["meals"]
        assert [len(m["lines"]) for m in meals] == [4, 6, 6]
        amount = sum(kcal[r["fdc"]] * Fraction(r["grams"]) / 100 for m in meals for r in m["lines"])
        assert amount == Fraction(candidate["totals"][0]["value"])
    assert apply(data, result, index=1)["meals"] == result["candidates"][1]["meals"]
    week = respond(week_request(deepcopy(data)))
    fish = [day["meals"][2]["lines"][0]["fdc"] for day in week["candidates"]]
    assert len(fish) == 7 and set(fish) == {"173694", "173718"}
    assert all(a != b for a, b in zip(fish, fish[1:]))
    data["scenario"]["excluded"] = ["173694"]
    assert "değişti" in apply(data, result)["error"]
    assert respond(data)["distinct"] == 8
    data["scenario"]["excluded"] = ["170189"]
    empty = respond(data)
    assert empty["checked"] == 0 and empty["removed"] == 8 and not empty["candidates"]
    assert path.read_bytes() == before


def test_fruit_nuts_and_yogurt_salad_sources_and_missing_values(data):
    select_templates(data, "Meyve ve kuruyemiş", "Yoğurtlu salata")
    result = respond(data)
    assert (result["checked"], result["distinct"], result["incomplete"]) == (24, 24, 0)
    with catalog.catalog() as db:
        db.execute("""DELETE FROM food_nutrients WHERE nutrient_code='energy'
                      AND food_id=(SELECT id FROM foods WHERE external_id='170581')""")
    assert "değişti" in apply(data, result)["error"]
    partial = respond(data)
    assert (partial["incomplete"], partial["distinct"]) == (12, 12)
    gap, = partial["missingSources"]
    assert (gap["fdc"], gap["line"], gap["meal"], gap["count"]) == ("170581", 2, 1, 12)
    assert all(c["meals"][0]["lines"][1]["fdc"] == "170567" for c in partial["candidates"])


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
