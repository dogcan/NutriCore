from app.engine.composition import Composition, calculate, compare_ewgsop
from app.models.patient import Patient
from app.services.rule_view import print_rule


def report(patient, m):
    values = calculate(patient, m)
    flags = compare_ewgsop(patient, m)
    units = {"BFP": "%", "FMI": "kg/m²", "FFMI": "kg/m²", "ASMI": "kg/m²",
             "TBW": "L", "PhA": "°", "Frekans": "kHz"}
    lines = [f"{patient.age} yaş | {patient.height_cm} cm | {patient.weight_kg} kg | {m.method} | {m.device or 'Cihaz belirtilmedi'}"]
    for key, value in values.items():
        origin = "hesap" if key in ("FMI","FFMI","ASMI") or (
            key in ("FM","FFM","BFP") and
            {"FM":m.fm_kg, "FFM":m.ffm_kg, "BFP":m.fat_pct}[key] is None) else "girdi"
        text = f"{key:10} {value:.2f} {units.get(key, 'kg')} ({origin})"
        if key in flags:
            text += " | EWGSOP2: " + ("eşik altında" if flags[key] else "eşik altında değil")
        lines.append(text)
    if m.fluid != "clear":
        lines.append("Sıvı etkisi dışlanmadı. Kompozisyon değerlerini ihtiyatla yorumla.")
    if "ASMI" not in flags:
        lines.append("ASMI karşılaştırması yok. Gerekli: 65+, uygun profil, DXA ASM ve sıvı kontrolü.")
    if flags:
        lines.append("Eşik kontrolü yuvarlama öncesi yapılır. Ekranda iki ondalık gösterilir.")
    lines.append("Eğitim örneği. Ölçülmeyen veriler boş bırakılır. Tanı üretilmez.")
    return "\n".join(lines)


def read(label):
    return input(label + ": ").strip().replace(",", ".") or None


def menu():
    while True:
        print("\n[1] BIA örneği  [2] DXA örneği  [3] Kurgusal vaka gir  [4] Kaynaklar  [0] Geri")
        choice = input("Seçim: ").strip()
        if choice == "0":
            return
        if choice == "4":
            for key in ("fm_index", "muscle_strength", "asm_index"):
                print_rule(key)
            continue
        try:
            if choice == "1":
                p = Patient(age=45, gender="male", weight_kg=95, height_cm=175)
                m = Composition(method="BIA", fat_pct=28, smm_kg=35, water_l=49,
                                phase_deg=5.7, frequency_khz=50, fluid="clear")
            elif choice == "2":
                p = Patient(age=72, gender="female", weight_kg=60, height_cm=160)
                m = Composition(method="DXA", fm_kg=21, asm_kg=14, grip_kg=15,
                                fluid="clear", compare=True)
            elif choice == "3":
                print("Bağımsız eğitim vakası. Kimlik bilgisi girme. İsteğe bağlı alanları Enter ile geç.")
                p = Patient(age=int(read("Yaş (20+)") or 0), gender=read("Referans (male/female)") or "unknown",
                            height_cm=read("Boy cm"), weight_kg=read("Ağırlık kg"))
                if p.age < 20:
                    raise ValueError("Bu modül 20 yaş ve üzeri için.")
                method = (read("DXA / BIA / boş") or "").upper() or "other"
                data = dict(method=method, device=read("Cihaz modeli"))
                print("Yağ %, FM ve FFM üçlüsünden en fazla birini gir.")
                for key, label in (("fat_pct","Yağ %"),("fm_kg","FM kg"),("ffm_kg","FFM kg"),
                                  ("smm_kg","Toplam SMM kg"),("asm_kg","Apendiküler ASM kg"),
                                  ("grip_kg","Kavrama kg")):
                    data[key] = read(label)
                if method == "BIA":
                    data.update(water_l=read("TBW L"), phase_deg=read("Faz açısı derece"), frequency_khz=read("Frekans kHz"))
                data["fluid"] = read("Sıvı etkisi yok: clear / var: affected / boş: belirsiz") or "unknown"
                data["compare"] = read("65+ için EWGSOP2 karşılaştırması? e/h") == "e"
                m = Composition(**data)
            else:
                continue
            print(report(p, m))
        except ValueError as exc:
            print("Girdileri kontrol et:", exc)
