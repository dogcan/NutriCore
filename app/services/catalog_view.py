import sqlite3
from app.database.catalog import catalog, check, totals


def catalog_menu(ask):
    print("22  •  Çevrimdışı SQLite   |   Hasta bilgisi kaydedilmez.")
    print("1 Besin kataloğu oluştur/kontrol et   2 SQL ders dosyası oluştur/aç")
    choice=ask("Seçim (Enter geri)")
    if choice in ("","0"):
        return
    if choice not in ("1","2"):
        raise ValueError("1 veya 2 seç.")
    demo=choice=="2"
    try:
        with catalog(demo=demo) as db:
            foods,nutrients,entries=check(db)
            print("Dosya",db.execute("PRAGMA database_list").fetchone()[2])
            print(f"Bütünlük OK | {foods} besin | {nutrients} besin ögesi türü | {entries} değer kaydı")
            if not demo:
                if not foods:
                    print("Katalog hazır. Henüz USDA verisi aktarılmadı.")
                return
            print("SENTETİK VERİ • Sadece SQL alıştırması. Gerçek besin değeri değildir.")
            for i,name,state in db.execute("SELECT id,name,preparation FROM foods ORDER BY id"):
                print(i,name,state)
            key=ask("Porsiyon hesabı için kayıt numarası (Enter geri)")
            if not key:
                return
            grams=ask("Gram").replace(",",".")
            for code,name,unit in db.execute("SELECT code,name,unit FROM nutrients WHERE code IN ('na','protein') ORDER BY code"):
                total,missing=totals(db,[(int(key),grams)],code)
                print(name,"Bilinmiyor" if missing else f"{total:.2f} {unit}")
    except (OSError,sqlite3.Error) as error:
        print("Dosya veya SQLite hatası:",error)
