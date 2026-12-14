"""Session choices only. Results are rebuilt from the current case on every view."""
from dataclasses import dataclass
from decimal import Decimal as D
from app.clinical.activity import estimate
from app.clinical.energy_choice import Context
from app.clinical.goals import calculate_goal, eligibility
from app.engine.anthropometry import calculate_bmi, classify_bmi
from app.engine.weight_history import report as history_report
from app.engine.fluid import reference, restricted
from app.engine.minerals import references
from app.engine.macros import PROFILES, NAMES, distribute
from app.engine.protein import compare_protein
from app.services.report_details import FLUID, measurements, comparison, missing, composition
from app.services.sources import SOURCES
from app.services.fluid_view import EFSA
from app.services.mineral_view import DRI
from app.services.stress_view import display


@dataclass(frozen=True)
class Preferences:
    method: str = "1"
    activity: str = "1"
    pal: str | None = None
    goal: str = "2"
    amount: str | None = None
    profile: str = "1"
    shares: tuple = ("55","17","28")
    protein: tuple = ()
    weight_percent: str | None = None


def compute(case, pref):
    eligibility(case)
    if pref.method not in ("1","2","3") or pref.profile not in PROFILES:
        raise ValueError("Yöntem veya makro profili geçersiz.")
    if pref.activity not in (("3",) if pref.method=="3" else ("1","2")):
        raise ValueError("Aktivite ve denklem uyuşmuyor.")
    ctx = Context(setting="general",nutrition_risk="no")
    r = estimate(case,ctx,pref.activity,pref.pal,equation="hb84" if pref.method=="2" else "msj90")
    goal = calculate_goal(case,r.total,pref.goal,pref.amount,pref.weight_percent)
    kcal = goal.energy.quantize(D("0.01"))
    bounds = PROFILES[pref.profile][1]
    macros = distribute(kcal,bounds,pref.shares)
    check = None
    if pref.protein:
        if len(pref.protein)!=2:
            raise ValueError("Protein için iki sınır gir.")
        check = compare_protein(case.patient.weight_kg,kcal,bounds,*pref.protein)
    return r,goal,macros,check


def report(case, pref=None, stress=None):
    _body(case,pref,stress)
    missing(case,pref)


def _body(case, pref, stress):
    from app.services.case_view import FOOD, HEALTH, TAPE
    p = case.patient
    sex = {"male":"Erkek","female":"Kadın"}.get(p.gender,"Belirsiz")
    print("\nNUTRICORE  |  MERKEZİ VAKA RAPORU  •  Eğitim amaçlı")
    print(f"{case.name}  |  {case.day}  |  {p.age} yaş  |  {sex}  |  {p.height_cm} cm  |  {p.weight_kg} kg")
    print(f"BKİ {calculate_bmi(p):.2f}  •  {classify_bmi(p)}")
    print("Çevre ölçümleri (cm)",", ".join(f"{TAPE.get(k,k)} {v}" for k,v in case.measures.model_dump(exclude_none=True).items()) or "Eksik • Menü 4")
    measurements(case)
    for label, data, labels in [("Beslenme",case.nutrition,FOOD),("Klinik",case.clinical,HEALTH)]:
        entries = [f"{labels.get(k,k)} = {v}" for k,v in data.model_dump().items() if v and k!="fluid"]
        if entries:
            print(label," • "," | ".join(entries))
    print("Sıvı durumu •",FLUID[case.clinical.fluid])
    print("\nAĞIRLIK GEÇMİŞİ")
    print(history_report(case.history()) if case.previous else "Geçmiş ölçüm yok • Menü 5")
    print("\nVÜCUT KOMPOZİSYONU")
    if case.composition:
        print(case.composition.method, case.composition.device or "Cihaz belirtilmedi")
    composition(case)
    if stress is not None:
        print("Aktif klinik stres • Menü 16. Genel hesaplamalar kapalı.")
        display(stress)
        return
    if restricted(case,False):
        print("Klinik notlar veya sıvı belirsizliği • Menü 8. Genel hesaplamalar kapalı.")
        return
    if pref is None:
        print("Henüz onaylanmış hesap tercihi yok.")
        return
    try:
        r,g,rows,check = compute(case,pref)
    except ValueError as exc:
        print("Yeniden değerlendirme gerekli.",exc)
        return
    print("\nENERJİ  •  kcal/gün")
    print(f"{r.label}  |  {r.base:.2f} × {r.factor} = TEE {r.total:.2f}")
    if pref.method!="3":
        print("Aktivite katsayısı ders varsayımıdır.")
    print(f"Enerji farkı {g.change:+.2f}  |  Senaryo {g.energy:.2f}")
    if g.weight is not None:
        print(f"Bağımsız ağırlık senaryosu • Güncel ağırlıktan %{pref.weight_percent} kayıp → {g.weight:.2f} kg")
    elif pref.goal in ("2","3"):
        print("Ağırlık hedefi seçilmedi. Enerji açığı kilo kaybı tahmini vermez.")
    title,_,src = PROFILES[pref.profile]
    print("\nMAKROLAR  • ",title)
    for name,share,(kcal,grams,lo,hi) in zip(NAMES,pref.shares,rows):
        print(f"{name:<14} %{share}  |  {kcal:.2f} kcal  |  {grams:.2f} g  |  {lo:.2f}–{hi:.2f} g")
    grams = rows[1][1]
    comparison(case,grams)
    if check:
        print("Manuel aralık (g/kg/gün)", *pref.protein)
        if check.overlap is None:
            print("UYARI • Ortak protein aralığı yok. Hedefleri yeniden değerlendir.")
        else:
            a,b = check.overlap
            print(f"Ortak protein aralığı {a:.2f}–{b:.2f} g/gün")
            if not a<=grams<=b:
                print("UYARI • Seçilen protein ortak aralığın dışında.")
    else:
        print("Bağımsız protein aralığı girilmedi. Yeterlilik değerlendirilmedi.")
    print("\nGENEL REFERANSLAR  •  Alım kaydı veya kişisel hedef değildir")
    print("Toplam su (besinler dahil, ılıman ortam ve orta aktivite)",reference(p.age,p.gender)[0],"mL/gün")
    print("AI = yeterli alım • RDA = önerilen günlük alım")
    for m in references(p.age,p.gender):
        print(f"{m.name:<14} {m.kind} {m.amount} mg/gün")
    print("UYARILAR")
    print("• Genel yetişkin eğitim hesabı. Klinik reçete oluşturulmadı.")
    for warning in r.warnings:
        print("•",warning.replace("PAL veya zayıflama hedefi eklenmedi.",""))
    print("KAYNAKLAR")
    print("Denklem",SOURCES[r.source].url)
    print("Makrolar",src)
    print("Su",EFSA)
    print("Mineraller",DRI)


def configure(ask):
    method = ask("1 Mifflin   2 Revize Harris   3 Schofield PAL")
    activity = "3" if method=="3" else ask("1 Sedanter 1,2   2 Hafif aktif 1,4")
    pal = ask("PAL 1,40–2,40") if method=="3" else None
    goal = ask("1 Koruma   2 Enerjiyi %10 azalt   3 Açık   4 Artış")
    amount = ask("Fark kcal/gün (işaretsiz)") if goal in ("3","4") else None
    profile = ask("1 Ders   2 TÜBER   3 AMDR")
    shares = tuple(ask("KH protein yağ yüzdeleri (ör. 55 17 28)").split())
    protein = tuple(ask("Güncel kg için manuel protein sınırları (ör. 1,2 1,5) • Enter atla").split())
    percent = None
    if goal in ("2","3"):
        percent = ask("Bağımsız ağırlık kaybı senaryosu (%) • 5 / 10 / Enter atla") or None
    return Preferences(method,activity,pal,goal,amount,profile,shares,protein,percent)


def assessment_menu(case,ask,store,stress):
    key = case.name.casefold()
    if restricted(case,stress is not None):
        store.pop(key,None)
        report(case,stress=stress)
        return
    if key in store:
        report(case,store[key])
        choice = ask("1 Ayarları değiştir   2 Tercihleri sil   Enter geri")
        if choice=="2":
            del store[key]
            print("Tercihler silindi.")
            return
        if choice!="1":
            return
    print("1 Sadece mevcut kayıtlar   2 Hesaplamayı yapılandır")
    demo = key=="örnek 01" and case.patient.weight_kg==95 and case.patient.age==45
    if demo:
        print("3 Ders örneği • Mifflin ×1,2 • enerji −%10 • KH/protein/yağ 55/17/28")
        print("4 Aynı ders örneği + ayrıca %10 vücut ağırlığı kaybı senaryosu")
    mode = ask("Seçim (Enter geri)")
    if mode in ("","0"):
        return
    if mode=="1":
        report(case)
        return
    if mode!="2" and not (demo and mode in ("3","4")):
        raise ValueError("Geçersiz seçim.")
    eligibility(case)
    if ask("Genel yetişkin, ölçülmüş REE yok, gebelik/emzirme, akut durum ve sporcu profili dışlandı mı? e/h").lower()!="e":
        store.pop(key,None)
        print("Uygunluk belirsiz. Hesap kapalı.")
        return
    if ask("Beslenme ve yeme bozukluğu riskleri ile istemsiz kayıp dışlandı mı? e/h").lower()!="e":
        store.pop(key,None)
        print("Risk dışlanmadı. Hesap kapalı.")
        return
    candidate = configure(ask) if mode=="2" else Preferences(weight_percent="10" if mode=="4" else None)
    compute(case,candidate)
    store[key] = candidate
    print("Tercihler yalnızca bu vaka ve oturum için kaydedildi.")
    report(case,candidate)
