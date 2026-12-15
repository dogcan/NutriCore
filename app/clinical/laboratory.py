"""Numerical comparisons against a fictional laboratory report only."""
from datetime import date
from decimal import Decimal
import re

from app.references import LINKS

FIELDS = {"test": "Test adı", "unit": "Birim", "lab": "Laboratuvar / yöntem kodu",
          "sample": "Örnek ve hazırlık koşulu", "date": "Tarih (YYYY-AA-GG)",
          "value": "Sayısal sonuç", "low": "Alt sınır", "high": "Üst sınır"}
MATCH = "Raporun birimi, örnek koşulu ve yaş, cinsiyet ve duruma uygun referansları doğrulandı."
SAME = "Aynı kurgusal vaka, test, laboratuvar, yöntem, birim, örnek ve hazırlık koşulu doğrulandı."
NOTE = "Referans aralığı tek başına hastalığı göstermez veya dışlamaz. Farkın klinik anlamı değerlendirilmez."


def number(raw):
    if not isinstance(raw, str) or not re.fullmatch(r"-?[0-9]{1,10}([.,][0-9]{1,8})?", raw):
        raise ValueError("Sayısal değer gir. Eşitsizlik içeren sonuçlar ve nitel testler kapsam dışı.")
    return Decimal(raw.replace(",", "."))


def stamp(raw):
    if isinstance(raw, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", raw):
        try:
            return date.fromisoformat(raw)
        except ValueError:
            pass
    raise ValueError("Geçerli tarih gir (YYYY-AA-GG).")


def show(n):
    return format(n.normalize(), "f").replace(".", ",")


def evaluate(data):
    if not isinstance(data, dict) or data.get("matched") is not True:
        raise ValueError("Referansın vakaya ve ölçüme uygunluğunu doğrula.")
    info = {}
    for key in ("test", "unit", "lab", "sample"):
        raw = data.get(key)
        if not isinstance(raw, str) or not raw.strip() or len(raw) > 80 or not raw.isprintable():
            raise ValueError(f"{FIELDS[key]} için 1–80 karakter gir.")
        info[key] = raw.strip()
    when = stamp(data.get("date"))
    value = number(data.get("value"))
    low = None if data.get("low", "") == "" else number(data["low"])
    high = None if data.get("high", "") == "" else number(data["high"])
    left, right = data.get("left"), data.get("right")
    if low is None and high is None:
        raise ValueError("Rapordan en az bir sınır gir.")
    if low is not None and high is not None and low >= high:
        raise ValueError("Alt sınır üst sınırdan küçük olmalı.")
    reference = []
    state = "Referans içinde"
    if low is not None:
        if left not in (">", "≥"):
            raise ValueError("Alt sınırın işaretini seç.")
        reference.append(left + " " + show(low))
        if value < low or (value == low and left == ">"):
            state = "Alt sınırı karşılamıyor"
    if high is not None:
        if right not in ("<", "≤"):
            raise ValueError("Üst sınırın işaretini seç.")
        reference.append(right + " " + show(high))
        if value > high or (value == high and right == "<"):
            state = "Üst sınırı karşılamıyor"
    change = "—"
    if data.get("previous", "") != "" or data.get("prior_date", "") != "":
        if data.get("same") is not True:
            raise ValueError("Önceki sonucun karşılaştırılabilirliğini doğrula veya önceki alanları boşalt.")
        previous = number(data.get("previous"))
        prior = stamp(data.get("prior_date"))
        if prior >= when:
            raise ValueError("Önceki ölçüm daha eski bir güne ait olmalı.")
        delta = value - previous
        change = ("+" if delta > 0 else "") + show(delta) + f" ({prior} • {show(previous)})"
    return {**info, "date": str(when), "value": show(value), "reference": " ve ".join(reference),
            "state": state, "change": change, "note": NOTE, "source": LINKS["lab_report"]}
