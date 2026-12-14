from app.clinical.activity import estimate
from app.clinical.energy_choice import Context
from app.services.sources import SOURCES


def show_activity(case, ask):
    print(f"\n{case.name} | {case.patient.age} yaş | {case.patient.weight_kg} kg")
    print("Bu ekran yeni bir eğitim senaryosu açar. Menü 13 yanıtları taşınmaz.")
    if ask("Ölçülmüş REE olmayan genel yetişkin mi? Sporcu, gebelik, emzirme ve yatış hariç (e/h)").lower() != "e":
        print("Bu profil için menü 13'ü kullan.")
        return
    if ask("Beslenme taramasında risk saptandı mı? (e/h, Enter belirsiz)").lower() != "h":
        print("Risk dışlanmadı. Önce taramayı değerlendir.")
        return
    print("Ders senaryosu • Mifflin REE × seçilen katsayı")
    print("1 Sedanter ×1,2   2 Hafif aktif ×1,4")
    print("3 FAO/WHO/UNU • Schofield BMR × manuel PAL")
    print("1,40–1,69 sedanter/hafif | 1,70–1,99 aktif/orta | 2,00–2,40 çok aktif")
    print("4 Harris–Benedict • ders katsayısı seç")
    mode = ask("Seçim (Enter geri)")
    if mode in ("", "0"):
        return
    equation = "msj90"
    if mode == "4":
        equation = "hb84"
        mode = ask("1 Sedanter ×1,2   2 Hafif aktif ×1,4   Enter geri")
        if mode in ("", "0"):
            return
        if mode not in ("1","2"):
            raise ValueError("1 veya 2 seç.")
    manual = ask("PAL (1,40–2,40)") if mode == "3" else None
    r = estimate(case, Context(setting="general", nutrition_risk="no"), mode, manual, equation=equation)
    print(r.label)
    print(f"Tahmini TEE = {r.base.normalize():f} × {r.factor} = {r.total:.2f} kcal/gün")
    if mode != "3":
        print("1,2 ve 1,4 kullanıcı tanımlı ders katsayılarıdır. Kaynak yalnızca REE denklemini destekler.")
    print("Kaynak", SOURCES[r.source].url)
    for warning in r.warnings:
        print("•", warning)
    print("Bu sonuç beslenme hedefi değildir. Ek çarpan uygulanmadı.")
    return r
