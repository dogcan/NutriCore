import sqlite3
from decimal import Decimal, ROUND_FLOOR
from app.engine.balance import balance, OILS, AMINO, MACROS, WET
from app.database.batch_cards import load
from app.database.card_matches import build, read_profile, setup
from app.database.catalog import catalog
from app.engine.cooking import METHODS, ingredients, options
from app.engine.integrated import integrated, prepare


def fmt(value):
    if value.amount is None:
        return "—"
    if value.gaps:
        return "≥" + format(value.amount.quantize(Decimal("0.0001"), rounding=ROUND_FLOOR),"f")
    return f"{value.amount:.4f}"


def display(recipe, rows, full, result=None):
    print(f"{recipe.name} • Girdi {recipe.raw:f} g → 1 porsiyon {recipe.final:f} g • Verim %{100*recipe.final/recipe.raw:.2f}")
    print("USDA Release 6 • Eğitim tahmini • ≥ bilinen katkı • — hesaplanamadı")
    print("Kapsam = değer bulunan malzeme satırı yüzdesi. Miktar veya doğruluk yüzdesi değildir.")
    print("Girdi ve son kapsamı ayrı gösterilir. Son değerde eksik veri veya katsayı olabilir.")
    if result:
        print(f"Sıvı yağ • giren {result.oil_in:f} g • kalan {result.oil_kept:f} g • ayrılan {result.oil_in-result.oil_kept:f} g")
        print(f"Varsayılan buharlaşma {result.evaporation:f} g • Süzme ve başka kayıp yok.")
        print("* Enerji ve makrolar kalan girdilerden, su kütle dengesinden tahmin edildi.")
        print("Tamamen ayrılan yağ son kapsamdan çıkarılır. Aminoasitlerde eksik girdi gramı ayrıca gösterilir.")
    else:
        print("Katsayısı bulunmayan ögelerde pişmiş sonuç boş kalabilir. Su kaybı ağırlıktan çıkarılmaz.")
    print(f"{'Besin ögesi':<32}{'Girdi':>12}{'Girdi/100g':>13}{'Porsiyon':>13}{'Son/100g':>13}   Kapsam girdi → son")
    for i,(code,name,unit,a,b,c,d) in enumerate(rows):
        if not full and i>=14 and code not in ('vit_c','folate','leu','ile','val'):
            continue
        if result and code in MACROS | {"water"}:
            name = "* "+name
        print(f"{name+' ('+unit+')':<32}{fmt(a):>12}{fmt(b):>13}{fmt(c):>13}{fmt(d):>13}   "
              f"{a.size-len(a.gaps)}/{a.size} %{a.coverage:.1f} → {c.size-len(c.gaps)}/{c.size} %{c.coverage:.1f}")
        if result and code in AMINO and a.gaps:
            missing = sum(result.grams[i-1] for i in a.gaps)
            print(f"  Verisi eksik malzeme {missing:f} g • Girdi kütle kapsamı %{100*(recipe.raw-missing)/recipe.raw:.1f} • satırlar", *a.gaps)
        if full and a.gaps:
            print("  Eksik girdi satırları", *a.gaps)
        if full and c.gaps and c.amount is not None:
            print("  Eksik son değer satırları", *c.gaps)


def integrated_menu(ask):
    try:
        with catalog() as db:
            setup(db)
            profiles = db.execute("""SELECT p.id,p.card_id,p.label,b.name,b.revision
                FROM card_profiles p JOIN batch_cards b ON b.id=p.card_id ORDER BY p.id""").fetchall()
            if not profiles:
                print("Önce Menü 31 ile profil kaydet.")
                return
            for pid,key,label,name,rev in profiles:
                print(pid,label,"•",name,"• Kart",key,"sürüm",rev)
            raw = ask("32 Profil ID • Enter geri")
            if not raw:
                return
            pid = int(raw)
            key = next((k for p,k,*_ in profiles if p==pid),None)
            if key is None:
                raise ValueError("Profil bulunamadı.")
            card = load(db,key)
            matches = read_profile(db,key,pid)
            base = build(db,card,matches)
            print(card.source)
            for line,m,(_,g) in zip(card.lines,matches,base.items):
                if m.each is not None:
                    print(f"{line.name} • {line.net:f} adet × {m.each:f} g = {g:f} g")
            print(f"Kişi başı profil {base.raw:f} g. Karttaki suyu tekrar ekleme.")
            water = ask("Ek su g/kişi • USDA şişe suyu 174158", "0")
            final = ask("Servise hazır tek porsiyon g",str(card.portion) if card.portion else "")
            recipe = prepare(db,base,water,final)
            print("1 Girdilerin korunduğu senaryo • 2 Malzeme bazında pişirme • 3 Su ve yağ dengesi")
            mode = ask("Senaryo")
            if mode not in ("1","2","3"):
                raise ValueError("1–3 arasında seç.")
            result = None
            retained = {}
            if mode=="3":
                print("Yalnız süzülmeyen yemekler. Zeytin, ayçiçeği ve kanola yağının desteklenen kayıtları ayrı sorulur.")
                print("Diğer yağlar dahil tüm kalan girdiler tüketilir. Yağ dışında yalnız su buharlaşır.")
                if ask("Bu varsayımlar geçerli mi? e/h","h").lower()!="e":
                    return
            methods = []
            for i,(fdc,name,g) in enumerate(ingredients(db,recipe),1):
                print(i,fdc,name,f"{g:f} g")
                method = "0"
                if mode=="3":
                    if fdc in OILS:
                        retained[i] = ask("Yemeğe geçen yağ g/kişi • tamamı kaldıysa listedeki gramı yaz")
                    choices = [k for k in options(fdc) if k in WET]
                    if choices:
                        for k in choices:
                            print(k,METHODS[k])
                        method = ask("Kod veya 0 korunuyor varsayımı")
                    else:
                        print("Bu satırda ek pişirme kaybı uygulanmıyor.")
                elif mode=="2":
                    for k in options(fdc):
                        print(k,METHODS[k])
                    method = ask("Kod • 0 değişmedi varsay • ? işlem belirsiz","?")
                methods.append(method)
            if mode=="3":
                result = balance(db,recipe,methods,retained)
                rows = result.rows
            else:
                rows = list(integrated(db,recipe,methods))
            print("İşlemler",*methods,"• 0 korunuyor varsayımı • ? bilinmiyor")
            display(recipe,rows,False,result)
            if ask("Tüm ögeler için 1 • Enter geri")=="1":
                display(recipe,rows,True,result)
    except (ValueError,sqlite3.Error,OSError) as exc:
        print("Analiz tamamlanamadı.",exc)
