import sqlite3
from app.database.catalog import catalog
from app.database.turkish import install
from app.database.filters import RATIOS,read_foods,filters,search,compare


def fmt(value):
    if value is None:
        return "—"
    if 0<value<0.0001:
        return "<0.0001"
    if value<1 and value!=round(value,2):
        return f"{value:.4f}"
    return f"{value:.2f}"


def filters_menu(ask):
    try:
        with catalog() as db:
            records=install(db)
            labels={k:f"{name} ({unit})" for k,name,unit in db.execute("SELECT code,name,unit FROM nutrients")}
            if "leu" in labels:
                labels.update(bcaa="BCAA (g, hesap)",epa_dha="EPA + DHA (g, hesap)")
            labels.update({k:v[0] for k,v in RATIOS.items()})
            if "leu" not in labels:
                labels.pop("leu_pro")
            foods=read_foods(db,records)
    except (sqlite3.Error,OSError) as exc:
        print("Katalog açılamadı.",exc)
        return
    print(f"{len(foods)} USDA kaydı • {len(records)} Türkçe taslak • — bilinmiyor veya hesaplanamaz")
    while True:
        mode=ask("1 Filtrele   2 Karşılaştır   3 Örnek filtre   Enter geri")
        if mode in ("","0"):
            return
        if mode=="2":
            ids=ask("FDC kodları (ör. 171534 171496 175168)").split()
            grams=ask("Her besin için yenilebilir gram","100")
            values=compare(foods,ids,grams,labels)
            for i in ids:
                r=foods[i]
                print(i,r["label"])
                if r["tr"]:
                    print("  USDA •",r["original"])
            print(f"{'Karşılaştırma':<35}",*(f"{i:>12}" for i in ids))
            for k,vals in values.items():
                if k==next(x for x in labels if x in RATIOS):
                    print("Yoğunluk • porsiyondan bağımsız")
                print(f"{labels[k]:<35}",*(f"{fmt(n):>12}" for n in vals))
            continue
        if mode=="3":
            raw="energy - 200; protein 15 -; fat - 10; na - 150; k - 300"
            print("100 g için",raw)
            term,sort,only="","-protein",False
        elif mode=="1":
            print("100 g için miktarlar ve sabit yoğunluk oranları")
            for k,v in labels.items():
                print(f"{k:<16} {v}")
            term=ask("Türkçe/İngilizce ad veya FDC kodu (Enter tümü)")
            only=ask("Yalnız Türkçe eşleşmiş kayıtlar? e/h","h").lower()=="e"
            raw=ask("Kod alt üst • Örnek protein 15 -; na - 150 (Enter sınırsız)")
            sort=ask("Sıralama • -protein azalan, na artan","-protein")
            if sort not in labels and sort not in ["-"+k for k in labels]:
                raise ValueError("Sıralama kodu geçersiz.")
        else:
            raise ValueError("1–3 arasında seç.")
        limits=filters(raw,labels)
        hits=search(foods,limits,sort,term,only)
        columns=list(dict.fromkeys([sort.lstrip("-"),*limits,"energy","protein"]))
        print(len(hits),"sonuç • 100 g • sınırlar dahil")
        for start in range(0,len(hits),15):
            for row in hits[start:start+15]:
                print(row["id"],row["label"],"|"," ".join(f"{k}={fmt(row.get(k))}" for k in columns))
            if start+15<len(hits) and ask("Sonraki 15 için +, menü için Enter")!="+":
                break
