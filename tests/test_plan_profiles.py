from decimal import Decimal as D
import pytest

from app.clinical.plan_profiles import evaluate, PROFILES
from app.engine.daily import Entry, analyze_day
from app.engine.meal import Item, Line, Nutrient
from app.engine.nutrient_totals import total
from app.services.profile_view import result, menu


def plan(energy="1800", na="1600", sfa="12", fiber="21", unit="mg"):
    values = [("energy","kcal",energy), ("na",unit,na), ("sfa","g",sfa), ("fiber","g",fiber)]
    ns = tuple(Nutrient(k,k,u,total([None if x is None else D(x)])) for k,u,x in values)
    return [Entry("Örnek","08:00",(Line(Item("A",D(100),ns),D(100)),))]


def given(key="ht", **changes):
    return dict(profile=key, age="45", scope=True, eligible=True, matched=True,
                salt="1", drinks="0", cups="3", tee="2000") | changes


@pytest.mark.parametrize("key", PROFILES)
def test_every_profile(key):
    entries = plan()
    data = result(entries, analyze_day(entries), given(key))
    assert data["sources"] and data["tables"][0]["rows"]
    assert data["tables"][1]["rows"][0][2] == "Örnek"


@pytest.mark.parametrize("invalid", [dict(age=19), dict(age="45.5"), dict(scope=1), dict(eligible=False),
                                    dict(matched=None), dict(salt=""), dict(salt="-1"), dict(limit="NaN")])
def test_exclusions(invalid):
    with pytest.raises(ValueError):
        evaluate(analyze_day(plan()), given(**invalid))


@pytest.mark.parametrize("na,salt,expected,status", [
    ("1500", "1,25", "2000", "Sınırda veya üzerinde"),
    ("1999.99", "0", "1999.99", "Sınırın altında"),
    ("1600", "0", "1600", "Sınırın altında"),
])
def test_teaching_menu_external_salt(na, salt, expected, status):
    rows, _ = evaluate(analyze_day(plan(na=na)), given(salt=salt))
    assert rows[1][1:] == (D(expected), "< 2000", status)


def test_teaching_menu_partial_sodium_and_unknown_salt():
    day = analyze_day(plan(na="600") + plan(na=None))
    rows, _ = evaluate(day, given(salt="0"))
    assert rows[1][1] is None and rows[1][3] == "Eksik veri"
    with pytest.raises(ValueError):
        evaluate(analyze_day(plan(na="1200")), given(salt=""))
    with pytest.raises(ValueError, match="mg"):
        evaluate(analyze_day(plan(na="1.5", unit="g")), given(salt="0"))


def test_sodium_boundary_and_extra_salt():
    day = analyze_day(plan())
    rows,_ = evaluate(day, given(limit="2100"))
    assert rows[1][1:] == (2000, "< 2000", "Sınırda veya üzerinde")
    assert rows[2][1] == 5
    assert rows[3][3] == "Sınırın altında"
    assert evaluate(day,given(salt="0,99"))[0][1][3] == "Sınırın altında"
    with pytest.raises(ValueError):
        evaluate(analyze_day(plan(unit="g")),given())


def test_saturated_fat_and_missing():
    rows,_ = evaluate(analyze_day(plan()), given("heart"))
    assert rows[0][1:] == (6, "< 6", "Sınırda veya üzerinde")
    assert evaluate(analyze_day(plan(sfa="11.9999")),given("heart"))[0][0][3] == "Sınırın altında"
    day = analyze_day(plan()+plan(sfa=None,na=None))
    rows,_ = evaluate(day,given("metabolic"))
    assert rows[1][1] is rows[3][1] is None
    assert evaluate(analyze_day(plan(energy=0)),given("heart"))[0][0][1] is None


def test_gut_and_liver():
    day = analyze_day(plan())
    assert evaluate(day,given("gut"))[0][0][3] == "Sınır içinde"
    assert evaluate(day,given("gut",cups="4"))[0][0][3] == "Sınırın üzerinde"
    assert evaluate(day,given("liver",drinks="250"))[0][0][3] == "Planda var"


def test_energy_balance():
    assert evaluate(analyze_day(plan()),given("obesity"))[0][1][1] == -200
    for e in (None, "800", "1200"):
        rows,notes = evaluate(analyze_day(plan(energy=e)),given("obesity"))
        assert not rows and "kapalı" in notes[0]


def test_menu(capsys):
    answers = iter(["1","45","e","e","e","1",""])
    menu(lambda *_: next(answers), plan())
    assert "Sınırda veya üzerinde" in capsys.readouterr().out
