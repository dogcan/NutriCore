import sqlite3
from app.database.batch_cards import load
from app.database.card_matches import LEVELS, Match, build, candidates, read_profile, save_profile, setup
from app.database.catalog import catalog
from app.database.filters import number
from app.database.portions import food
from app.database.recipes import analysis
from app.database.usda import SOURCE, search


def choose(db,ask,line):
    print(line.name, line.net, line.unit, "• Adaylar yaklaşık, orijinal adı kontrol et.")
    ids = candidates(line.name)
    while True:
        for i,fdc in enumerate(ids,1):
            print(i,fdc,food(db,fdc)[1])
        raw = ask("Sıra, FDC kimliği veya İngilizce arama • ! iptal")
        if not raw:
            continue
        if not raw.isdigit():
            ids = [row[0] for row in search(db,raw)]
            if not ids:
                print("Sonuç yok. Başka bir terim gir.")
            continue
        fdc = ids[int(raw)-1] if 1<=int(raw)<=len(ids) else raw
        try:
            _, name = food(db,fdc)
        except ValueError as exc:
            print(exc)
            continue
        print("Seçim",fdc,name)
        try:
            each = None
            if line.unit == "adet":
                each = number(ask("Bir TAM adetten elde edilen seçili ürünün yenilebilir gramı"))
                if not each:
                    raise ValueError("Gram sıfır olamaz.")
                print(f"{line.name} • {line.net:f} adet × {each:f} g = {line.net*each:f} g")
                if ask("Bu dönüşümü onaylıyor musun? e/h", "h").lower() != "e":
                    continue
            level = int(ask("Eşleşmeye güvenin • 1 yaklaşık  2 yüksek  3 düşük","1"))
            if not 1<=level<=3:
                raise ValueError("1–3 arasında seç.")
            return Match(fdc, LEVELS[level-1], each)
        except ValueError as exc:
            print(exc)


def report(db,card,matches,full=False):
    r = build(db,card,matches)
    print("\n",card.name, *SOURCE)
    for i,(line,m,(_,grams)) in enumerate(zip(card.lines,matches,r.items),1):
        print(i,line.name,"→",m.fdc,food(db,m.fdc)[1],f"| {grams:f} g |",m.level)
    print("Kişi başına listelenen girdiler • Pişirme kaybı uygulanmadı. Güven kullanıcı beyanıdır.")
    print("Listede olmayan su ve ek malzemeler dahil edilmedi.")
    for i,(_,name,unit,values,gaps) in enumerate(analysis(db,r)):
        if not full and i>=14:
            break
        if values is None:
            print(name,"Bilinmiyor • eksik satır",*gaps)
        else:
            print(f"{name:<32} {values[0]:12.4f} {unit}")


def match_menu(ask):
    try:
        with catalog() as db:
            setup(db)
            cards = db.execute("SELECT id,name,kind,revision FROM batch_cards ORDER BY id DESC").fetchall()
            if not cards:
                print("Önce Menü 30 → 6 ile yerel kart kaydet.")
                return
            for key,name,kind,rev in cards:
                print(key,name,kind,"sürüm",rev)
            raw = ask("31 • Yerel kart ID • Enter geri")
            if not raw:
                return
            key = int(raw)
            card = load(db,key)
            print(card.source)
            profiles = db.execute("SELECT id,label FROM card_profiles WHERE card_id=? ORDER BY id",(key,)).fetchall()
            for pid,label in profiles:
                print(pid,label)
            pid = int(ask("Profil ID • 0 yeni eşleştirme","0"))
            if pid:
                matches = read_profile(db,key,pid)
            else:
                matches = [choose(db,ask,line) for line in card.lines]
            while True:
                report(db,card,matches)
                cmd = ask("1 Malzeme değiştir   2 Tüm ögeler   3 Yeni profil kaydet   Enter geri")
                if not cmd:
                    return
                if cmd=="1":
                    pos = int(ask("Satır numarası"))-1
                    if 0<=pos<len(matches):
                        matches[pos] = choose(db,ask,card.lines[pos])
                elif cmd=="2":
                    report(db,card,matches,True)
                elif cmd=="3":
                    try:
                        print("Kaydedildi • Profil",save_profile(db,key,ask("Profil adı"),matches))
                        return
                    except sqlite3.IntegrityError:
                        print("Profil kaydedilemedi. Kartta kullanılmayan bir ad dene.")
                    except ValueError as exc:
                        print(exc)
    except (ValueError,sqlite3.Error,OSError) as exc:
        print("Eşleştirme tamamlanamadı.",exc)
