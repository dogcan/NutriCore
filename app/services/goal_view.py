from app.clinical.goals import eligibility, calculate_goal
from app.services.activity_view import show_activity


def show_goal(case, ask):
    print("Ağırlık yönetimi • Kurgusal vaka • Sonuç kaydedilmez.")
    print("NICE NG246 • https://www.nice.org.uk/guidance/ng246")
    print("Uygulama sınırları klinik eşik değildir. Hedefin yeterliliği ayrıca değerlendirilmelidir.")
    _, bmi = eligibility(case)
    if ask("Yeme bozukluğu riski ve istemsiz kayıp dışlandı mı? (e/h)").lower() != "e":
        print("Önce risk değerlendirmesini tamamla.")
        return
    result = show_activity(case, ask)
    if result is None:
        return
    print(f"BKİ {bmi:.2f} • 1 Koruma (tahmini TEE)")
    if bmi >= 25:
        print("2 Enerjiyi %10 azalt   3 Manuel enerji açığı")
        print("NIDDK • https://www.niddk.nih.gov/health-information/weight-management/choosing-a-safe-successful-weight-loss-program")
    else:
        print("4 Manuel enerji artışı")
        print("NHS • https://www.nhs.uk/live-well/healthy-weight/managing-your-weight/healthy-ways-to-gain-weight/")
    mode = ask("Senaryo (Enter geri)")
    if mode in ("","0"):
        return
    if mode not in (("1","2","3") if bmi >= 25 else ("1","4")):
        raise ValueError("Ekrandaki seçeneklerden birini kullan.")
    amount = ask("Enerji farkı (1–500 tam kcal/gün, işaretsiz)") if mode in ("3","4") else None
    percent = None
    if mode in ("2","3"):
        print("Enerji açığı belirli bir kilo kaybını garanti etmez.")
        percent = ask("Bağımsız 6 aylık ağırlık kaybı hedefi (%) • 5 / 10 / Enter atla") or None
    goal = calculate_goal(case, result.total, mode, amount, percent)
    print(f"TEE {result.total:.2f} | Fark {goal.change:+.2f} | Senaryo {goal.energy:.2f} kcal/gün")
    if goal.weight is not None:
        print(f"Bağımsız ağırlık hedefi • {case.patient.weight_kg} kg → {goal.weight:.2f} kg")
    print("Eğitim hesabı. İzlemde ağırlık eğilimini ve besin yeterliliğini yeniden değerlendir.")
    return goal
