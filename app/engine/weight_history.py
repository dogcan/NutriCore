"""Eğitim amaçlı tarihli karşılaştırmalar. Pozitif yüzde kaybı gösterir."""
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)


class Weight(Record):
    day: date
    kg: Decimal = Field(gt=0, max_digits=9, decimal_places=4)
    fluid: Literal["clear", "edema", "ascites", "unknown"] = "unknown"


class Interval(Record):
    # Niyet iki tarih arasındaki değişime aittir.
    previous: Weight
    intent: Literal["unplanned", "planned", "unknown"] = "unknown"


class History(Record):
    age: int = Field(gt=0, le=120, strict=True)
    current: Weight
    previous: tuple[Interval, ...] = ()

    @model_validator(mode="after")
    def check_dates(self):
        days = [x.previous.day for x in self.previous]
        if any(day >= self.current.day for day in days):
            raise ValueError("Önceki ölçüm güncel tarihten önce olmalı.")
        if len(set(days)) != len(days):
            raise ValueError("Aynı tarih için tek ölçüm gir.")
        return self


def months_before(day: date, months: int) -> date:
    year, month = divmod(day.year * 12 + day.month - 1 - months, 12)
    last = monthrange(year, month + 1)[1]
    return date(year, month + 1, min(day.day, last))


def loss_percent(before: Weight, now: Weight) -> Decimal:
    return (before.kg - now.kg) * 100 / before.kg


def loss_threshold(old: Weight, now: Weight):
    """Return the GLIM percentage and strict comparison for screened intervals."""
    limit = 5 if old.day >= months_before(now.day, 6) else 10
    return limit, (old.kg - now.kg) * 100 > old.kg * limit


def review(age: int, interval: Interval, now: Weight) -> str:
    """GLIM 2025 kilo kaybı bileşeni. Tanı, şiddet veya toplam risk skoru üretmez."""
    old = interval.previous
    if old.day >= now.day:
        raise ValueError("Ölçüm tarihlerini kontrol et.")
    if age < 20:
        return "NutriCore 20+ kapsamı dışında"
    if old.fluid != "clear" or now.fluid != "clear":
        return "Yorum yok • ödem/asit veya sıvı durumu belirsiz"
    if old.kg <= now.kg:
        return "Bu aralıkta net kayıp yok"
    if interval.intent == "planned":
        return "İstemli kayıp • eşik uygulanmadı"
    if interval.intent != "unplanned":
        return "Yorum yok • kaybın istemli olup olmadığı belirsiz"
    # Güncel tarihten altı takvim ayı geri git. Eşik kontrolünde yuvarlama yok.
    limit, exceeds = loss_threshold(old, now)
    result = "aşıldı" if exceeds else "aşılmadı"
    return f"GLIM • istemsiz kayıp eşiği (%{limit}) {result}"


def report(history: History) -> str:
    now = history.current
    rows = {x.previous.day: x for x in history.previous}
    dates = {now.day - timedelta(days=7): "1 hafta"}
    for months in (1, 3, 6, 12):
        dates[months_before(now.day, months)] = f"{months} ay"
    lines = [f"Güncel ölçüm • {now.day} • {now.kg} kg"]
    for day in sorted(set(dates) | set(rows), reverse=True):
        label = f"{day} | {dates.get(day, 'Ara ölçüm')}"
        if day not in rows:
            lines.append(f"{label} | Tam tarihte kayıt yok")
            continue
        interval = rows[day]
        old = interval.previous
        loss = loss_percent(old, now)
        direction = "kayıp" if loss > 0 else "artış" if loss < 0 else "sabit"
        lines.append(f"{label} | {old.kg} kg → {now.kg} kg | {abs(old.kg-now.kg)} kg "
                     f"(%{abs(loss):.2f}) {direction}")
        lines.append("  " + review(history.age, interval, now))
    lines.append("Her satır güncel ölçümle karşılaştırılır. Yüzde yalnızca ekranda yuvarlanır.")
    lines.append("Tek ölçüt tanı koydurmaz. Eşik aşılmasa da malnütrisyon dışlanmaz.")
    return "\n".join(lines)
