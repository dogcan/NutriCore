import sqlite3
from app.database.catalog import catalog,totals
from app.database.turkish import install,find,GROUPS


def turkish_menu(ask):
    try:
        with catalog() as db:
            records=install(db)
        print(f"{len(records)} Türkçe ad • USDA kimliği ve asıl ad kontrol edildi.")
        print("Türkçe adlar taslaktır. Tam İngilizce katalog için menü 23.")
        while True:
            query=ask("Türkçe ad veya FDC ID (Enter geri)")
            if not query:
                return
            group=ask("s Sade tavuk   h Hazır tavuk   m Markalı tavuk   g Diğer   Enter tümü").lower()
            hits=find(records,query,group)
            print(len(hits),"eşleşme")
            for r in hits:
                flag="Onaylı" if r["verified"] else "Taslak"
                print(f"{r['fdc']} | {GROUPS[r['group']]} | {r['label']} | {flag}")
            if not hits:
                continue
            key=ask("Ayrıntı için FDC ID (Enter yeni arama)")
            if not key:
                continue
            item=next((r for r in hits if r["fdc"]==key),None)
            if item is None:
                print("Listeden bir kimlik seç.")
                continue
            print(item["label"],"• USDA",item["original"])
            grams=ask("Yenilebilir miktar g", "100").replace(",",".")
            with catalog() as db:
                for code,name,unit in db.execute("SELECT code,name,unit FROM nutrients ORDER BY rowid"):
                    n,_=totals(db,[(item["id"],grams)],code)
                    print(f"{name:<28}", "Bilinmiyor" if n is None else (f"{n:.2f} {unit}" if n == round(n,2) else f"{n.normalize():f} {unit}"))
    except (OSError,sqlite3.Error) as exc:
        print("Türkçe katalog açılamadı.",exc)
