import csv
import sqlite3
from decimal import Decimal as D
from zipfile import BadZipFile
from app.database.extended import extend
from app.database.usda import SOURCE
from app.database.catalog import catalog
from app.database.filters import density,number

FIELDS=[("protein","Protein"),("leu","Lösin"),("ile","İzolösin"),("val","Valin"),
        ("bcaa","BCAA (hesap)"),("leu_pro","Lösin mg/g protein"),("epa","EPA"),
        ("dha","DHA"),("epa_dha","EPA + DHA (hesap)")]


def sports(db,key,grams):
    g=number(grams)
    if not g:
        raise ValueError("Gram sıfır olamaz.")
    food=db.execute("""SELECT f.id,f.name FROM foods f JOIN sources s ON s.id=f.source_id
        WHERE s.provider=? AND s.release=? AND f.external_id=?""",(*SOURCE,key)).fetchone()
    if not food:
        raise ValueError("USDA kimliği bulunamadı.")
    row={k:D(str(n)) for k,n in db.execute("SELECT nutrient_code,amount FROM food_nutrients WHERE food_id=?",(food[0],)) if n is not None}
    row.update(density(row))
    print(food[1],g,"g")
    for code,label in FIELDS:
        n=row.get(code)
        value="Bilinmiyor" if n is None else (f"{n:.3f}" if code=="leu_pro" else f"{(n*g/100).normalize():f} g")
        print(f"{label:<24} {value}")


def extended_menu(ask):
    op=ask("1 Genişletilmiş USDA aktarımı/kontrolü   2 Sporcu özeti   Enter geri")
    try:
        if op=="1":
            print("Arşiv ve kayıtlar kontrol ediliyor…")
            print("Aktarıldı." if extend() else "Zaten yüklü. Tekrar eklenmedi.")
            print("SR Legacy • 67 ek öge • 329403 ek değer • temel ve ek toplam 428539")
            print("D2 ve D3 toplam D'ye eklenmez. Folat formları ayrı gösterilir.")
        elif op=="2":
            with catalog() as db:
                if not db.execute("SELECT 1 FROM nutrients WHERE code='leu'").fetchone():
                    print("Önce 26 → 1 ile genişletilmiş aktarımı yap.")
                    return
                sports(db,ask("FDC ID","171534"),ask("Gram","150"))
        elif op not in ("","0"):
            raise ValueError("1 veya 2 seç.")
    except (OSError,sqlite3.Error,BadZipFile,csv.Error,KeyError) as exc:
        print("İşlem tamamlanamadı.",exc)
