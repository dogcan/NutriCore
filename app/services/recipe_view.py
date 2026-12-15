from dataclasses import replace
import sqlite3
from decimal import Decimal as D
from app.database.recipes import Recipe,setup,save,load,soup,analysis
from app.database.filters import number
from app.database.portions import food,multiply,measures
from app.database.catalog import catalog
from app.database.turkish import install, find, records_for_search
from app.database.usda import search


def select_fdc(db,ask,records=None):
    term=ask("FDC kimliği, Türkçe veya İngilizce ad")
    if not term:
        raise ValueError("Malzeme gir.")
    if not term.isdigit():
        if records is None:
            records = records_for_search(db)
        hits=find(records,term)
        choices=[(r["fdc"],r["label"]) for r in hits[:20]] or [(x[0],x[1]) for x in search(db,term)]
        if not choices:
            raise ValueError("Kayıt yok.")
        for key,title in choices:
            print(key,title)
        term=ask("Listeden FDC kimliği")
        if term not in dict(choices):
            raise ValueError("Listeden seçim yap.")
    return term


def ingredient(db,ask,records=None):
    term=select_fdc(db,ask,records)
    fid,name=food(db,term)
    print(name)
    opts=measures(db,fid)
    for i,(label,g) in enumerate(opts,1):
        print(i,label,g,"g")
    idx=int(ask("Ölçü numarası • 0 net gram","0"))
    if not 0<=idx<=len(opts):
        raise ValueError("Ölçü bulunamadı.")
    g=multiply(opts[idx-1][1],ask("Satırın kaç katı?","1")) if idx else number(ask("Net gram"))
    if not g:
        raise ValueError("Gram sıfır olamaz.")
    return fid,g


def listing(db,items,labels):
    for i,(fid,g) in enumerate(items,1):
        k,name=db.execute("SELECT external_id,name FROM foods WHERE id=?",(fid,)).fetchone()
        print(f"{i:>2}. {g.normalize():f} g | {k} | {labels.get(fid,name)}")


def show(db,r,full):
    print(f"\n{r.name} | Girdi {r.raw:f} g | Son {r.final:f} g | {r.servings} porsiyon × {r.serving_grams:.2f} g")
    print("Tahmini değerler • Son ağırlık yoğunluğu değiştirir. Pişirme kayıpları uygulanmadı.")
    print(f"{'Besin ögesi':<36}{'Toplam':>13}{'100 g':>13}{'1 porsiyon':>14}")
    rows=list(analysis(db,r))
    for _,name,unit,values,gaps in rows if full else rows[:14]:
        title=f"{name} ({unit})"
        if gaps:
            print(f"{title:<36} Bilinmiyor • eksik malzeme sırası",*gaps)
        elif values is None:
            print(f"{title:<36} Bilinmiyor • pişirme sonrası su kaybı ölçülmedi")
        else:
            print(f"{title:<36}{values[0]:13.4f}{values[1]:13.4f}{values[2]:14.4f}")
    print("Eksik öge sayısı",sum(x[3] is None for x in rows),"/",len(rows))
    if len(rows)<81:
        print("Genişletilmiş veriler için 26 → 1.")


def recipe_menu(ask):
    try:
        with catalog() as db:
            setup(db)
            records=install(db)
            db.commit()
            labels={r["id"]:r["label"] for r in records}
            print("28 Tarifler • Türkçe adlar taslak • Net ağırlık kullan. ! iptal.")
            op=ask("1 Yeni   2 Kayıtlı tarifi aç   3 Örnek çorba   Enter geri")
            if op in ("","0"):
                return
            if op=="1":
                r=Recipe(ask("Tarif adı"),(),D(0),1)
            elif op=="3":
                print("Örnek varsayım • Girdi 1905 g, pişmiş 1650 g, 6 porsiyon.")
                r=soup(db)
            elif op=="2":
                stored=db.execute("SELECT id,name FROM recipes ORDER BY id").fetchall()
                if not stored:
                    print("Henüz kayıtlı tarif yok.")
                    return
                for key,name in stored:
                    print(key,name)
                r=load(db,int(ask("Tarif numarası")))
            else:
                raise ValueError("1–3 arasında seç.")
            while True:
                print("\n",r.name,"• Kayıt",r.id or "yeni")
                listing(db,r.items,labels)
                if r.final:
                    print(f"Son ağırlık {r.final:f} g • {r.servings} porsiyon")
                else:
                    print("Malzemeleri tamamlayıp 5 ile son ağırlığı gir.")
                print("1 Özet   2 Ekle   3 Değiştir   4 Çıkar   5 Ağırlık/porsiyon")
                cmd=ask("6 Tüm ögeler   7 Kaydet ve çık   8 Yeni adla kopyala   Enter kaydetmeden dön")
                try:
                    if cmd in ("","0"):
                        return
                    if cmd in ("1","6"):
                        show(db,r,cmd=="6")
                    elif cmd in ("2","3","4"):
                        items=list(r.items)
                        if cmd=="2":
                            items.append(ingredient(db,ask,records))
                        else:
                            pos=int(ask("Malzeme sıra numarası"))
                            if not 1<=pos<=len(items):
                                raise ValueError("Geçersiz sıra.")
                            if cmd=="4":
                                items.pop(pos-1)
                            else:
                                items[pos-1]=ingredient(db,ask,records)
                        r=replace(r,items=tuple(items),final=D(0))
                    elif cmd=="5":
                        final=number(ask(f"Girdi {r.raw:f} g • Pişmiş/net son g",str(r.raw)))
                        count=int(ask("Eşit porsiyon sayısı",str(r.servings)))
                        candidate=replace(r,final=final,servings=count)
                        candidate.validate()
                        r=candidate
                    elif cmd=="8":
                        r=r.copy(ask("Kopyanın yeni adı"))
                    elif cmd=="7":
                        if r.id is not None and ask("Mevcut tarif güncellensin mi? e/h").lower()!="e":
                            continue
                        key=save(db,r)
                        print("Kaydedildi • Tarif",key)
                        return
                    else:
                        print("1–8 arasında seçim yap.")
                except sqlite3.IntegrityError:
                    print("Kayıt yapılamadı. Aynı ad varsa 8 ile yeni ad seç.")
                except ValueError as exc:
                    print("Girdiyi kontrol et.",exc)
    except (OSError,sqlite3.Error) as exc:
        print("Katalog açılamadı.",exc)
