from decimal import Decimal as D
from app.engine.protein import grams_per_kg
from app.engine.macros import PROFILES, NAMES, distribute, feasible, number
from app.services.goal_view import show_goal


def show_macros(case, ask):
    print("17 Makrolar • Eğitim hesabı • Sonuç kaydedilmez.")
    mode = ask("1 Bağımsız ders enerjisi   2 Bu vaka için menü 15'i çalıştır   Enter geri")
    if mode in ("","0"):
        return
    if mode == "2":
        goal = show_goal(case, ask)
        if goal is None:
            return
        energy = goal.energy.quantize(D("0.01"))
    elif mode == "1":
        print("Bağımsız örnek. Hasta bilgileri ve kilo hedefi kullanılmaz.")
        energy = number(ask("Örnek enerji (kcal/gün)"))
    else:
        raise ValueError("Enerji seçimi geçersiz.")
    while True:
        if energy <= 0:
            raise ValueError("Enerji pozitif olmalı.")
        print(f"{energy} kcal/gün • Sıra KH / protein / yağ • 4 / 4 / 9 kcal/g")
        for key,(title,bounds,_) in PROFILES.items():
            print(key,title," / ".join(f"%{a}–{b}" for a,b in bounds))
        print("4 Özel sınırlar   5 Hazır profili ek sınırlarla daralt")
        key = ask("Profil (Enter geri)")
        if key in ("","0"):
            return
        if key == "5":
            base = ask("Temel profil (1–3)")
        else:
            base = key
        profiles = []
        if base in PROFILES:
            title, bounds, source = PROFILES[base]
            print(title,source)
            profiles.append(bounds)
        elif key != "4":
            raise ValueError("Geçersiz profil.")
        if key in ("4","5"):
            print("Alt ve üst yüzdeyi boşlukla ayır. Örnek 50 55")
            profiles.append(tuple(ask(name).split() for name in NAMES))
            if any(len(pair)!=2 for pair in profiles[-1]):
                raise ValueError("Her makro için iki sayı gir.")
        bounds = feasible(*profiles)
        print("Birlikte mümkün aralıklar", " / ".join(f"%{a}–{b}" for a,b in bounds))
        while True:
            raw = ask("KH protein yağ (%) • ör. 55 17 28 • Enter geri")
            if not raw:
                return
            try:
                shares = tuple(map(number,raw.split()))
                rows = distribute(energy,bounds,shares)
                break
            except ValueError as exc:
                print(exc)
        while True:
            print(f"Toplam {energy} kcal/gün • %100 • gramlar gösterimde yuvarlandı")
            for name,v,(k,g,lo,hi) in zip(NAMES,shares,rows):
                print(f"{name:<14} %{v} | {k:.2f} kcal | {g:.2f} g | aralık {lo:.2f}–{hi:.2f} g")
            if mode == "2":
                print(f"Protein / güncel ağırlık {grams_per_kg(rows[1][1], case.patient.weight_kg):.2f} g/kg/gün (hesaplanan oran)")
            else:
                print("Bağımsız ders örneği")
            print("Yüzde uyumu kişisel besin yeterliliğini göstermez.")
            cmd = ask("1 Profili değiştir   2 Yeni ders enerjisiyle hesapla   Enter bitir")
            if cmd == "1":
                break
            if cmd != "2":
                return
            energy = number(ask("Yeni bağımsız enerji (kcal/gün)"))
            mode = "1"
            rows = distribute(energy,bounds,shares)
