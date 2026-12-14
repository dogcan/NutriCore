import sqlite3
from zipfile import BadZipFile
from app.database.catalog import catalog
from app.database.portions import ingest,food,measures,multiply,edible,nutrients,add_local


def portion_menu(ask):
    print("27 Porsiyonlar • Besine özgü ölçüler • ABD cup ve Türk su bardağı ayrı tutulur.")
    print("1 USDA ölçülerini yükle/kontrol et   2 Porsiyon hesapla   3 Kişisel ölçü ekle   4 Brüt ve fire")
    mode=ask("Seçim (Enter geri)")
    if mode in ("0",""):
        return
    try:
        if mode=="1":
            count=ingest()
            print(f"{count} yeni kayıt • 7526 besin, 14431 USDA ölçüsü • 18 sıfır adetli satır atlandı.")
            return
        if mode not in ("2","3","4"):
            raise ValueError("1–4 arasında seçim yap.")
        key=ask("FDC ID (menü 24 ile bulunabilir)","171287")
        with catalog() as db:
            fid,name=food(db,key)
            print(key,name)
            if mode=="3":
                print("Örneğin 1 su bardağı (200 mL), 1 kase veya 1 avuç. Kabın darasını çıkar.")
                label=ask("Ölçü adı")
                grams=ask("Ölçtüğün yenilebilir net ağırlık (g)")
                if ask("Bu besin için kaydet? e/h").lower()=="e":
                    add_local(db,fid,label,grams)
                    print("Kişisel ölçü kaydedildi.")
                return
            if mode=="4":
                print("Aynı hazırlama durumunda tart. Pişirme kaybını fireye ekleme.")
                grams=edible(ask("Brüt g"),ask("Yenmeyen kısım g"))
            else:
                options=measures(db,fid)
                for i,(label,g) in enumerate(options,1):
                    print(f"{i} | {label} = {g} g")
                if not options:
                    print("Ölçü yok. 27 → 1 ile aktar veya 27 → 3 ile ölçü ekle.")
                print("0 | Doğrudan net gram")
                raw=ask("Ölçü numarası (Enter geri)")
                if not raw:
                    return
                i=int(raw)
                if not 0<=i<=len(options):
                    raise ValueError("Listedeki ölçülerden birini seç.")
                if not i:
                    grams=multiply(ask("Net gram"),"1")
                else:
                    label,g=options[i-1]
                    print("Seçili satırın tamamı",label,"=",g,"g. Tekrar fire düşülmez.")
                    grams=multiply(g,ask("Kaç katı? Ör. 1/4, 1/2, 1,5 veya 2","1"))
            print(f"Yenilebilir miktar {grams.normalize():f} g")
            full=ask("Tüm besin ögelerini göster? e/h","h").lower()=="e"
            for i,(label,unit,n) in enumerate(nutrients(db,fid,grams)):
                if not full and i>=14:
                    break
                print(f"{label:<28}", "Bilinmiyor" if n is None else f"{n.normalize():f} {unit}")
    except (OSError,sqlite3.Error,BadZipFile,KeyError) as exc:
        print("İşlem tamamlanamadı.",exc)
