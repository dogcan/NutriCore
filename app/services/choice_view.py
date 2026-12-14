from app.clinical.energy_choice import Context, choose
from app.services.sources import SOURCES


def show_choice(c, ask):
    print(f"\n{c.name} | {c.patient.age} yaş | {c.patient.weight_kg} kg | {c.patient.height_cm} cm")
    print("Eğitim senaryosu • Güncel kilo kullanılır. Sonuç kaydedilmez.")
    print("1 Genel yetişkin  2 Sporcu  3 Yatan hasta  4 Yoğun bakım  5 Özel durum (gebelik vb.)  0 Geri")
    choice = ask("Profil")
    if choice in ("0",""):
        return
    options = {"1":"general","2":"sport","3":"ward","4":"icu","5":"special"}
    if choice not in options:
        raise ValueError("1–5 arası bir profil seç.")

    def answer(question):
        value = ask(question+" (e/h, Enter belirsiz)").lower()
        if value not in ("e","h",""):
            raise ValueError("Yalnızca e, h veya Enter.")
        return {"e":"yes","h":"no","":"unknown"}[value]

    data = {"setting":options[choice]}
    if choice != "5":
        data["nutrition_risk"] = answer("Beslenme taramasında risk saptandı mı?")
        if choice=="3":
            data["polymorbid"] = answer("Çoklu hastalığı olan dahiliye hastası mı?")
        if choice=="4":
            data["ventilated"] = answer("Mekanik ventilasyon var mı?")
        raw = ask("Geçerli indirekt kalorimetri REE, kcal/gün (yoksa Enter)").replace(",",".")
        if raw:
            if not raw.replace(".","",1).isdigit():
                raise ValueError("Ölçümü yalnızca sayı olarak gir.")
            data["measured_ree"]=raw
    r = choose(c,Context(**data))
    print("\nYöntem:",r.method)
    print("Gerekçe:",r.reason)
    if r.kcal is not None:
        print(f"{r.kind}: {r.kcal:.2f} kcal/gün")
    if r.formula:
        print("Hesap:",r.formula)
    for item in r.checks:
        print("•",item)
    for key in r.sources:
        source=SOURCES[key]
        print(source.author,source.year,source.url)
    print("Eğitim çıktısı. Beslenme hedefi atanmadı.")
