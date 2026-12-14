"""Oturumluk eğitim kaydı. Klinik veriyi çarpana dönüştürmez."""
from dataclasses import dataclass
from decimal import Decimal as D
import re

FLAGS = {
    "1": ("Ateş", "Sıcaklık seyri ve ölçüm koşullarını incele. Sabit derece çarpanı yok."),
    "2": ("Enfeksiyon", "Şiddet ve klinik seyir bilinmeden enerji artışı varsayılmaz."),
    "3": ("Sepsis", "Akut faz ve dolaşım durumunu yoğun bakım ekibiyle değerlendir."),
    "4": ("Cerrahi", "Ameliyat türü, zamanı ve iyileşme evresini gözden geçir."),
    "5": ("Travma", "Yaralanma kapsamı ve klinik evreyi değerlendir."),
    "6": ("Yanık", "Yanık alanı ve iyileşme evresi için yanık ekibinin protokolüne başvur."),
    "7": ("Yatak istirahati", "Sedanter ders katsayısı otomatik uygulanmaz."),
    "8": ("İnvaziv mekanik ventilasyon", "Kritik hastada indirekt kalorimetri öncelikli. ESPEN 2023 öneri 19."),
    "9": ("Yoğun bakım", "Akut faz ve izlem ölçümlerini değerlendir. Ölçüm tek başına besleme hedefi değildir."),
}


@dataclass(frozen=True)
class Review:
    flags: tuple[str, ...]
    temperature: D | None
    measured: D | None


def number(raw, low, high):
    if not raw:
        return None
    if not re.fullmatch(r"[0-9]{1,5}([.,][0-9]{1,2})?", raw):
        raise ValueError("Birim yazmadan sayı gir.")
    n = D(raw.replace(",", "."))
    if not low <= n <= high:
        raise ValueError(f"Eğitim ekranı giriş aralığı {low}–{high}. Birimi kontrol et.")
    return n


def review(raw, temperature="", measured=""):
    flags = tuple(dict.fromkeys(raw.replace(",", " ").split()))
    if not flags or any(f not in FLAGS for f in flags):
        raise ValueError("1–9 arasında en az bir durum seç.")
    return Review(flags, number(temperature,25,45), number(measured,1,20000))


def lesson():
    # Sabit örnek, vaka veya TEE girdisi kabul etmez.
    return tuple((D(f), D(1500)*D(f)) for f in ("1.1","1.2","1.3"))
