"""Per-serving net quantities from Turkish Ministry of Health, 2020, Annex 6."""
from dataclasses import dataclass
from decimal import Decimal as D
from app.database.filters import number

URL = "https://hsgm.saglik.gov.tr/depo/Yayinlarimiz/Rehberler/Toplu_Beslenme_Sistemleri_Rehberi.pdf"
# Name, printed page, Turkish ingredient and net quantity. Unit defaults to grams.
BASE = (
    ("Mercimek çorbası", 384, "Mercimek=20;Un=5;Yağ=5;Salça=5;Limon=0.25 adet;Tuz=0.5"),
    ("Tas kebabı", 365, "Kemiksiz yağsız dana eti=120;Patates=75;Kuru soğan=15;Salça=7;Tuz=0.5;Sıvı yağ=5"),
    ("Erişteli yeşil mercimek çorbası", 386, "Yeşil mercimek=15;Erişte=5;Yağ=5;Nane=0.5;Salça=5;Un=2;Tuz=0.5"),
    ("Köylü çorbası", 386, "Aşurelik buğday=15;Nohut=5;Yoğurt=50;Kuru nane=0.5;Yağ=5;Tuz=0.5;Un=5"),
    ("Şehriyeli pirinç pilavı", 386, "Pirinç=60;Şehriye=10;Tuz=0.5;Yağ=10"),
    ("Meyhane pilavı", 386, "Bulgur=60;Salça=5;Kuru soğan=10;Tuz=0.5;Yağ=10;Kuru nane=0.2;Karabiber=0.2;Pul biber=0.2"),
    ("Mercimekli bulgur pilavı", 386, "Bulgur=60;Yeşil mercimek=10;Kuru soğan=10;Salça=5;Tuz=0.5;Yağ=15"),
    ("Soslu makarna", 387, "Makarna=60;Salça=10;Tuz=0.5;Yağ=10"),
    ("Peynirli makarna", 387, "Makarna=60;Peynir=20;Tuz=0.5;Yağ=10"),
    ("Brokoli çorbası", 384, "Brokoli=20;Un=5;Yağ=5;Tuz=0.5;Süt=20"),
)


@dataclass(frozen=True)
class Line:
    name: str
    net: D
    unit: str = "g"
    waste: D | None = None

    def __post_init__(self):
        if not self.name.strip() or not self.name.isprintable() or len(self.name)>100:
            raise ValueError("Malzeme adını kontrol et.")
        if self.unit not in ("g", "adet") or not number(self.net):
            raise ValueError("Pozitif bir miktar ve g veya adet birimi gerekli.")
        if self.waste is not None and (self.unit != "g" or number(self.waste) >= 100):
            raise ValueError("Fire yalnız gram için 0 ile 100 arasında olmalı, 100 hariç.")

    def scale(self, count):
        if type(count) is not int or not 1 <= count <= 10000:
            raise ValueError("1–10000 arasında tam sayı gir.")
        net = self.net * count
        if self.waste is None:
            return net, None, None
        gross = net * 100 / (100 - self.waste)
        return net, gross, gross - net


@dataclass(frozen=True)
class Card:
    name: str
    kind: str
    source: str
    lines: tuple[Line, ...]
    portion: D | None = None

    def __post_init__(self):
        if self.kind not in ("Ev", "TBS") or not self.lines:
            raise ValueError("Tür ve malzemeleri kontrol et.")
        if any(not x.strip() or not x.isprintable() or len(x)>500 for x in (self.name,self.source)):
            raise ValueError("Ad ve kaynak gerekli.")
        if self.portion is not None and not number(self.portion):
            raise ValueError("Porsiyon pozitif olmalı.")


def standard(index):
    if not 1 <= index <= len(BASE):
        raise ValueError("Listeden seç.")
    title, page, spec = BASE[index-1]
    lines = []
    for field in spec.split(";"):
        name, raw = field.split("=")
        value, _, unit = raw.partition(" ")
        lines.append(Line(name, D(value), unit or "g"))
    return Card(title, "TBS", f"Sağlık Bakanlığı 2020 • Ek 6 s. {page} • {URL}", tuple(lines))
