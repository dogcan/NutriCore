import csv
import sqlite3
from zipfile import BadZipFile
from app.database.catalog import catalog
from app.database.usda import import_usda,search,COUNTS,CODES,URL


def usda_menu(ask):
    print("USDA FoodData Central • SR Legacy • Nisan 2018 • CC0 1.0")
    op=ask("1 Çevrimdışı aktar/doğrula   2 İngilizce ad veya FDC ID ara   3 Kaynak   Enter geri")
    try:
        if op=="1":
            print("Arşiv ve katalog kontrol ediliyor…")
            added=import_usda()
            print("Aktarıldı." if added else "Zaten yüklü. Tekrar eklenmedi.")
            foods,values=COUNTS
            print(f"USDA • {foods} besin | {len(CODES)} öge türü | {values} değer | {foods*len(CODES)-values} eksik")
            print("Bütünlük kontrolü başarılı. Kullanılabilir karbonhidrat ayrıca hesaplanmadı.")
        elif op=="2":
            term=ask("Örnek 171287 veya chicken breast")
            if not term:
                return
            with catalog() as db:
                results=search(db,term)
            print("100 g yenilebilir kısım • ilk 20 eşleşme • — bilinmiyor")
            for key,name,kcal,protein in results:
                print(f"{key} | {name} | {kcal if kcal is not None else '—'} kcal | {protein if protein is not None else '—'} g protein")
            if not results:
                print("Kayıt bulunamadı. Önce aktarımı ve İngilizce arama terimini kontrol et.")
        elif op=="3":
            print(URL)
            print("USDA 1005 farkla hesaplanan karbonhidrattır. Hazırlama biçimi özgün isimde korunur.")
        elif op not in ("","0"):
            raise ValueError("1–3 arasında seç.")
    except (OSError,sqlite3.Error,BadZipFile,csv.Error,KeyError,ValueError) as exc:
        print("İşlem tamamlanamadı.",exc)
