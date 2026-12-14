"""Health Canada DRI tables 1–3. All intake quantities in mg/day."""
from dataclasses import dataclass
from app.engine.macros import number


@dataclass(frozen=True)
class Reference:
    name: str
    kind: str
    amount: int
    ul: int | None = None


def references(age, sex, stage="adult"):
    if not 19 <= age <= 120 or sex not in ("male","female"):
        raise ValueError("Yetişkin yaş ve cinsiyet referansı gerekli.")
    female = sex=="female"
    if stage not in ("adult","pregnant","lactating") or (stage!="adult" and not (female and age<=50)):
        raise ValueError("Bu yaş veya profil için fizyolojik durum tablosu yok.")
    preg, milk = stage=="pregnant", stage=="lactating"
    calcium = 1200 if age>70 or (female and age>50) else 1000
    magnesium = (310 if female else 400) + (10 if female else 20)*(age>30) + 40*preg
    iron = 27 if preg else 9 if milk else 18 if female and age<=50 else 8
    potassium = 2900 if preg else 2800 if milk else 2600 if female else 3400
    zinc = 12 if milk else 11 if preg or not female else 8
    return (
        Reference("Sodyum","AI",1500),
        Reference("Potasyum","AI",potassium),
        Reference("Kalsiyum","RDA",calcium,2000 if age>50 else 2500),
        Reference("Magnezyum","RDA",magnesium,350),
        Reference("Fosfor","RDA",700,3500 if preg else 3000 if age>70 else 4000),
        Reference("Demir","RDA",iron,45),
        Reference("Çinko","RDA",zinc,40),
    )


def salt_equivalent(sodium_mg):
    return number(sodium_mg)/400


def sodium_equivalent(salt_g):
    return number(salt_g)*400


def assess(ref, total, nonfood=None):
    n = number(total)
    notes = ["referansın altında" if n < ref.amount else "referansa eşit" if n==ref.amount else "referansın üzerinde"]
    if ref.name=="Sodyum":
        notes.append("WHO <2000 mg koşulu " + ("sağlandı" if n<2000 else "sağlanmadı"))
        notes.append(f"yaklaşık {salt_equivalent(n):.3f} g tuz eşdeğeri")
    if ref.name=="Magnezyum":
        if nonfood is None:
            return notes+["takviye/ilaç miktarı bilinmiyor, UL değerlendirilmedi"]
        source = number(nonfood)
        if source>n:
            raise ValueError("Takviye/ilaç magnezyumu toplamı aşamaz.")
    else:
        source = n
    if ref.ul is not None and source>=ref.ul:
        notes.append("UL aşıldı" if source>ref.ul else "UL düzeyinde")
    return notes


def target_status(amount, low, high):
    n,a,b = map(number,(amount,low,high))
    if a>b:
        raise ValueError("Alt sınır üst sınırı aşamaz.")
    return "altında" if n<a else "üstünde" if n>b else "aralığında"
