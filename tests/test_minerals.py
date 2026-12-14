import pytest
from app.engine.minerals import references, assess, salt_equivalent, sodium_equivalent, target_status
from app.services.mineral_view import show_minerals
from app.services.case_view import example,run


@pytest.mark.parametrize("age,sex,stage,values",[
    (30,"male","adult",[1500,3400,1000,400,700,8,11]),
    (31,"male","adult",[1500,3400,1000,420,700,8,11]),
    (70,"male","adult",[1500,3400,1000,420,700,8,11]),
    (71,"male","adult",[1500,3400,1200,420,700,8,11]),
    (30,"female","adult",[1500,2600,1000,310,700,18,8]),
    (50,"female","adult",[1500,2600,1000,320,700,18,8]),
    (51,"female","adult",[1500,2600,1200,320,700,8,8]),
    (21,"female","pregnant",[1500,2900,1000,350,700,27,11]),
    (31,"female","pregnant",[1500,2900,1000,360,700,27,11]),
    (31,"female","lactating",[1500,2800,1000,320,700,9,12])])
def test_table(age,sex,stage,values):
    assert [r.amount for r in references(age,sex,stage)]==values


@pytest.mark.parametrize("args",[(18,"male"),(30,"unknown"),(51,"female","pregnant"),(25,"male","lactating"),(30,"female","unknown")])
def test_invalid_profile(args):
    with pytest.raises(ValueError):
        references(*args)


@pytest.mark.parametrize("salt,sodium",[("2,5",1000),(5,2000),(1,400),(0,0)])
def test_salt(salt,sodium):
    assert sodium_equivalent(salt)==sodium
    assert salt_equivalent(sodium)*400==sodium


@pytest.mark.parametrize("raw",["NaN","-1","mg/dL","1e3","",None,"5 mmol/L"])
def test_units(raw):
    with pytest.raises(ValueError):
        sodium_equivalent(raw)


@pytest.mark.parametrize("n,expected",[(1999,"sağlandı"),(2000,"sağlanmadı"),(2001,"sağlanmadı")])
def test_who(n,expected):
    assert expected in assess(references(30,"male")[0],n)[1]


@pytest.mark.parametrize("extra,text",[(None,"bilinmiyor"),(350,"düzeyinde"),(351,"aşıldı"),(0,"üzerinde")])
def test_magnesium(extra,text):
    assert text in assess(references(30,"male")[3],450,extra)[-1]


def test_impossible():
    with pytest.raises(ValueError):
        assess(references(30,"male")[3],100,200)
    with pytest.raises(ValueError):
        target_status(1,3,2)


@pytest.mark.parametrize("n,text",[(9,"altında"),(10,"aralığında"),(20,"aralığında"),(21,"üstünde")])
def test_target(n,text):
    assert target_status(n,10,20)==text


@pytest.mark.parametrize("age,ca,ph",[(50,2500,4000),(51,2000,4000),(71,2000,3000)])
def test_ul(age,ca,ph):
    refs = references(age,"female")
    assert (refs[2].ul,refs[4].ul)==(ca,ph)


def test_guard(capsys):
    show_minerals(example(),lambda _:"2",True)
    assert "kapalı" in capsys.readouterr().out


def test_menu(monkeypatch,capsys):
    seq=iter(["10","20","2","2000","","","450","0","","","", "0","e"])
    monkeypatch.setattr("builtins.input",lambda _:next(seq))
    run()
    out=capsys.readouterr().out
    assert "5.000 g" in out and "UL aşıldı" not in out
