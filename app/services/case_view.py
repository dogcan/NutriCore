from app import __version__
from datetime import date
from decimal import Decimal
from pydantic import ValidationError
from app.models.case import Case, Clinical, Nutrition, Session
from app.models.patient import Patient
from app.engine.circumferences import Circumferences
from app.engine.weight_history import Weight, Interval, report as history_report
from app.engine.composition import Composition
from app.engine.anthropometry import calculate_bmi, classify_bmi
from app.engine.weight_reference import reference_text
from app.engine.adjusted_weight import calculate_reference_weight, calculate_adjusted_weight
from app.services.composition_view import report as composition_report
from app.services.examples import circumference_report
from app.services.sources import SOURCES
from app.clinical.rules import RULES
from app.services.rule_view import print_rule

FOOD = dict(meals="Öğünler ve saatleri", skipped="Atlanan öğünler", likes="Sevdikleri",
            dislikes="Sevmedikleri", excluded="Kesinlikle tüketmedikleri",
            allergies="Alerjiler", intolerance="İntoleranslar", budget="Bütçe",
            kitchen="Yurt, ev, mutfak imkânı", water="Sıvı tüketimi", goal="Hedef")
HEALTH = dict(diagnoses="Bilinen tanılar", operations="Ameliyatlar",
              drugs="İlaçlar ve sıklık", symptoms="Sindirim şikâyetleri",
              appetite="İştah", swallowing="Çiğneme ve yutma", activity="Aktivite",
              sleep="Uyku", occupation="Meslek ve çalışma saatleri",
              fluid="Sıvı etkisi (clear/edema/ascites/unknown)")
TAPE = dict(waist_cm="Bel", hip_cm="Kalça", neck_cm="Boyun", arm_cm="Üst orta kol", calf_cm="Baldır")


class Cancel(Exception):
    pass


def ask(label, default=""):
    suffix = f" [{default}]" if default != "" and default is not None else ""
    value = input(label + suffix + ": ").strip()
    if value == "!":
        raise Cancel
    return value or default


def number(label, default=None):
    text = ask(label, default)
    if text in (None, "", "-"):
        return None
    return str(text).replace(",", ".")


def patient_data(p=None):
    return dict(age=int(ask("Yaş", p.age if p else "")),
                gender=ask("Referans (male/female/unknown)", p.gender if p else "unknown").lower(),
                height_cm=number("Boy cm", p.height_cm if p else None),
                weight_kg=number("Ağırlık kg", p.weight_kg if p else None))


def new_case():
    name = ask("Kurgusal vaka etiketi")
    day = date.fromisoformat(ask("Görüşme YYYY-AA-GG", date.today().isoformat()))
    return Case(name=name, day=day, patient=Patient(**patient_data()))


def notes(model, labels):
    print("Enter korur, - temizler, ! iptal eder.")
    data = model.model_dump()
    for key, label in labels.items():
        value = ask(label, data[key])
        if value == "-":
            value = "unknown" if key == "fluid" else ""
        data[key] = value
    return type(model)(**data)


def overview(c):
    p = c.patient
    print(f"\n{c.name} | {c.day} | {p.age} yaş | {p.gender} | {p.height_cm} cm | {p.weight_kg} kg")
    print(f"BKİ {calculate_bmi(p):.2f} | {classify_bmi(p)} | {len(c.previous)} geçmiş ölçüm")
    for model, labels in [(c.nutrition, FOOD), (c.clinical, HEALTH)]:
        for key, label in labels.items():
            print(f"{label}: {getattr(model, key) or 'Girilmedi'}")
    print("Çevre ölçümleri (cm):", c.measures.model_dump(exclude_none=True) or "Girilmedi")
    print("Kompozisyon:", c.composition.method if c.composition else "Girilmedi")


def anthropometry(c):
    p = c.patient
    print(f"BKİ {calculate_bmi(p):.2f} | {classify_bmi(p)}")
    print(reference_text(p))
    print(circumference_report(p, c.measures, applicable=c.suitable and c.clinical.fluid == "clear"))
    ref = calculate_reference_weight(patient=p, reference_bmi=25)
    if Decimal(str(p.weight_kg)) >= ref:
        print("BKİ 25 üzerinden matematiksel simülasyon • klinik hedef seçilmedi")
        for k in (0.20, 0.25, 0.33, 0.40):
            print(f"%{k*100:.0f}: {calculate_adjusted_weight(p.weight_kg,ref,k):.2f} kg")
    if ask("Çevre ölçümlerini düzenle? e/h", "h") != "e":
        return c
    print("cm gir. Enter korur, - siler.")
    m = Circumferences(**{k:number(label, getattr(c.measures,k)) for k,label in TAPE.items()})
    ok = ask("Ölçüm tekniği ve klinik uygunluk doğrulandı mı? e/h", "h") == "e"
    updated = c.revise(measures=m, suitable=ok)
    print(circumference_report(p,m,applicable=ok and c.clinical.fluid=="clear"))
    if c.clinical.fluid != "clear":
        print("Sıvı durumu için 8. menüyü kontrol et.")
    return updated


def history(c):
    print(history_report(c.history()))
    op = ask("1 Ekle | 2 Sil | Enter geri")
    if op not in ("1", "2"):
        return c
    day = date.fromisoformat(ask("Önceki tarih YYYY-AA-GG"))
    if op == "2":
        rows = tuple(x for x in c.previous if x.previous.day != day)
        if len(rows)==len(c.previous):
            raise ValueError("Bu tarihte kayıt yok.")
        if ask("Silinsin mi? e/h","h")!="e":
            return c
    else:
        w = Weight(day=day, kg=number("kg"), fluid=ask(HEALTH["fluid"],"unknown"))
        i = Interval(previous=w,intent=ask("Kayıp (planned/unplanned/unknown)","unknown"))
        rows = c.previous + (i,)
    updated = c.revise(previous=rows)
    print(history_report(updated.history()))
    return updated


def composition(c):
    if c.composition:
        print(composition_report(c.patient,c.composition))
    if ask("Kompozisyon ölçümü gir / mevcut oturumu değiştir? e/h","h")!="e":
        return c
    method = ask("DXA / BIA / boş").upper() or "other"
    data = dict(method=method, device=ask("Cihaz modeli") or None, fluid=c.composition_fluid())
    print("Yağ %, FM, FFM üçlüsünden en çok birini gir. Bilinmeyen alanları boş geç.")
    for key,label in [("fat_pct","Yağ %"),("fm_kg","FM kg"),("ffm_kg","FFM kg"),
                      ("smm_kg","SMM kg"),("asm_kg","ASM kg"),("grip_kg","Kavrama kg")]:
        data[key] = number(label)
    if method=="BIA":
        data.update(water_l=number("TBW L"),phase_deg=number("Faz açısı °"),frequency_khz=number("Frekans kHz"))
    data["compare"] = ask("65+ EWGSOP2 karşılaştırması? e/h","h")=="e"
    updated = c.revise(composition=Composition(**data))
    print(composition_report(updated.patient,updated.composition))
    return updated


def followup_menu(session):
    from app.database import clients
    from app.services.followup import Visit, measurement_row, prepare, visits

    token = session.workspace.revision_id
    if not token:
        raise ValueError("Önce Menü 37 ile v2 veya v3 danışan kaydı oluştur veya aç.")
    rows = visits(session.active, token)
    print("Kayıtlı görüşmeler • Her tarihin son sürümü")
    for case in rows:
        row = measurement_row(case)
        print(case.day, f"{case.patient.weight_kg} kg | BKİ {Decimal(row['values']['bmi']):.2f}",
              "| Sıvı", row["fluid"])
        print("Çevre (cm)", " · ".join(f"{label} {row['values'][key]}" for key, label in TAPE.items()
                                      if key in row["values"]) or "—")
        if case.composition:
            print(composition_report(case.patient, case.composition))
    print("Yöntem, cihaz, ölçüm koşulları ve sıvı durumunu her tarih için ayrıca incele.")
    if session.current != rows[-1]:
        print("Önce oturumdaki düzeltmeleri Menü 37 → 8 ile kaydet.")
        return False
    if ask("1 Yeni görüşme | Son görüşmeyi düzeltmek için Menü 3–8 ve 37 → 8 | Enter geri") != "1":
        return False
    p = session.current.patient
    print("Etiket, cinsiyet ve anamnez korunur. Yaş ve boyu kontrol et. Yeni ölçümleri gir.")
    visit = Visit(mode="new", day=ask("Görüşme YYYY-AA-GG", date.today().isoformat()),
                  age=ask("Yaş", p.age), height_cm=number("Boy cm", p.height_cm),
                  weight_kg=number("Ağırlık kg"),
                  fluid=ask("Sıvı (clear/edema/ascites/unknown)", "unknown"),
                  measures={k: number(label + " cm") for k, label in TAPE.items()})
    case = composition(prepare(session.current, visit))
    print(case.day, case.name, case.patient.weight_kg, "kg")
    print("Oturumdaki öğün, plan, stres ve tercihler temizlenir. Kaydedilmiş sürümler korunur.")
    if ask("Yeni görüşme kaydedilsin mi? e/h", "h") != "e":
        return False
    revision = clients.revise(session.active, token, case)
    session.start_visit(case, revision)
    print("Görüşme kaydedildi. Anamnezi yeniden gözden geçir.")
    return True


def example():
    return Case(name="Örnek 01", day=date.today(),
                patient=Patient(age=45,gender="male",height_cm=175,weight_kg=95),
                clinical=Clinical(fluid="clear"), nutrition=Nutrition(dislikes="Brokoli",kitchen="Ev"),
                measures=Circumferences(waist_cm=103,hip_cm=107),suitable=True,
                composition=Composition(method="BIA",fat_pct=28,fluid="clear"))


def edit(c, option):
    if option=="3":
        print("Aynı görüşmede temel bilgileri düzelt. Enter mevcut değeri korur.")
        updated = c.correct(**patient_data(c.patient))
        if updated != c:
            print("Ölçüm uygunluğu sıfırlanır. Geçmiş kg ve kayıp niyeti kayıtları korunur.")
    elif option=="4":
        updated = anthropometry(c)
    elif option=="5":
        updated = history(c)
    elif option=="6":
        updated = composition(c)
    elif option=="7":
        updated = c.revise(nutrition=notes(c.nutrition, FOOD))
    elif option=="8":
        updated = c.clinical_update(notes(c.clinical, HEALTH))
    else:
        raise ValueError("Geçersiz seçim.")
    if c.composition and c.composition != updated.composition:
        if ask("Eski kompozisyon kaydı kaldırılacak. Değişikliği uygula? e/h","h")!="e":
            raise Cancel
    return updated


def sources():
    for i,rule in enumerate(RULES.values(),1):
        print(i,rule.name)
    selected = ask("Kural numarası | t Tüm yayınlar | Enter geri")
    if selected=="t":
        for s in SOURCES.values():
            print(s.author,s.year,s.title,s.url)
    elif selected:
        if not 1<=int(selected)<=len(RULES):
            raise ValueError("Kural numarası geçersiz.")
        print_rule(list(RULES)[int(selected)-1])


def run():
    from app.services.energy_view import energy_menu
    from app.services.choice_view import show_choice
    from app.services.activity_view import show_activity
    from app.services.goal_view import show_goal
    from app.services.stress_view import stress_menu
    from app.services.macro_view import show_macros
    from app.services.protein_view import show_protein
    from app.services.fluid_view import show_fluid
    from app.services.mineral_view import show_minerals
    from app.services.assessment import assessment_menu
    from app.services.catalog_view import catalog_menu
    from app.services.usda_view import usda_menu
    from app.services.turkish_view import turkish_menu
    from app.services.filters_view import filters_menu
    from app.services.extended_view import extended_menu
    from app.services.portion_view import portion_menu
    import sqlite3
    from app.services.recipe_view import recipe_menu
    preferences = {}
    stress = {}
    session = Session()
    print(f"NutriCore v{__version__} | Yalnızca kurgusal eğitim vakaları. Çıkınca yalnız oturum temizlenir. Menü 37 kayıtları kalır.")
    print("! işlemi iptal eder. Bilinmeyen bilgi, yok anlamına gelmez.")
    while True:
        c = session.current
        meal_lines = session.workspace.meal_lines
        daily_plan = session.workspace.daily_plan
        print("\nAktif vaka:", c.name if c else "Yok", "| Oturum:",len(session.cases))
        if session.active in stress:
            print("Klinik stres kaydı etkin • Menü 16")
        print("1 Yeni vaka   2 Özet   3 Bilgileri düzelt   4 Antropometri   5 Ağırlık geçmişi")
        print("6 Kompozisyon   7 Beslenme   8 Klinik ve yaşam tarzı   9 Kaynaklar")
        print("10 Örnek vaka aç   11 Vaka değiştir   12 Enerji karşılaştırması   13 Yöntem seçimi   14 Aktivite ve TEE   15 Ağırlık yönetimi   16 Klinik stres   17 Makrolar   18 Protein   19 Sıvı   20 Mineraller")
        print("21 Merkezi vaka raporu   22 Besin veri tabanı   23 USDA SR Legacy   24 Türkçe ara   25 Filtre ve karşılaştır   26 Genişletilmiş veriler")
        print("27 Porsiyon ve ev ölçüleri   28 Tarifler   29 Pişirme analizi   30 Standart gramajlar")
        print("31 Reçete ve USDA eşleştirme   32 Bütünleşik analiz   33 Öğün analizi   34 Günlük beslenme planı   35 Hedef karşılaştırması   36 Besin değişimi   37 Danışan kayıtları   38 KBH ve günlük plan   39 Diyabet ve KH sayımı   40 Klinik plan karşılaştırması   41 Biyokimyasal değerlendirme   42 Sporcu beslenmesi   43 Akıllı menü optimizasyonu   44 Plan arşivi   45 Ölçüm geçmişi   46 Danışan takibi   0 Çıkış")
        try:
            before = tuple(daily_plan)
            op=ask("Seçim")
            if op=="0":
                if not (session.cases or meal_lines or daily_plan) or ask("Oturum verileri silinecek. Çık? e/h","h")=="e":
                    return
            elif op == "46":
                if followup_menu(session):
                    preferences.pop(session.active, None)
                    stress.pop(session.active, None)
            elif op in ("44", "45"):
                from app.services.workspace_view import archive_menu, lab_menu
                if op == "44":
                    archive_menu(ask, session, preferences.get(session.active), stress.get(session.active))
                else:
                    lab_menu(ask, session)
            elif op=="43":
                from app.services.optimization_view import menu
                menu(ask, daily_plan)
            elif op=="42":
                from app.services.profile_view import menu
                menu(ask, daily_plan, sport=True)
            elif op=="41":
                from app.services.lab_view import menu
                menu(ask)
            elif op=="40":
                from app.services.profile_view import menu
                menu(ask, daily_plan)
            elif op=="39":
                from app.services.diabetes_view import diabetes_menu
                diabetes_menu(ask, daily_plan)
            elif op=="38":
                from app.services.kidney_view import kidney_menu
                kidney_menu(ask, daily_plan)
            elif op=="37":
                from app.services.client_view import client_menu
                client_menu(ask, session)
            elif op=="36":
                from app.services.exchange_view import exchange_menu
                exchange_menu(ask, daily_plan)
            elif op=="35":
                from app.services.target_view import target_menu
                target_menu(ask, daily_plan, c, preferences.get(session.active), stress.get(session.active))
            elif op=="34":
                from app.services.daily_view import daily_menu
                daily_menu(ask, daily_plan, meal_lines)
            elif op=="33":
                from app.services.meal_view import meal_menu
                meal_menu(ask, meal_lines)
            elif op=="32":
                from app.services.integrated_view import integrated_menu
                integrated_menu(ask)
            elif op=="31":
                from app.services.match_view import match_menu
                match_menu(ask)
            elif op=="30":
                from app.services.batch_view import batch_menu
                batch_menu(ask)
            elif op=="29":
                from app.services.cooking import cooking_menu
                cooking_menu(ask)
            elif op=="28":
                recipe_menu(ask)
            elif op=="27":
                portion_menu(ask)
            elif op=="26":
                extended_menu(ask)
            elif op=="25":
                filters_menu(ask)
            elif op=="24":
                turkish_menu(ask)
            elif op=="23":
                usda_menu(ask)
            elif op=="22":
                catalog_menu(ask)
            elif op=="1":
                session.add(new_case())
            elif op=="9":
                sources()
            elif op=="10":
                session.add(example())
            elif op=="11":
                print("Etiketler:",", ".join(x.name for x in session.cases.values()))
                label = ask("Vaka etiketi (boş bırak = bağımsız taslak)")
                if label:
                    session.select(label)
                else:
                    session.active = None
            elif not c:
                print("Önce 1 veya 10 ile vaka aç.")
            elif op=="21":
                assessment_menu(c,ask,preferences,stress.get(session.active), client_id=session.active)
            elif op=="16":
                stress_menu(c, ask, stress, client_id=session.active)
                if session.active in stress:
                    preferences.pop(session.active,None)
            elif op in ("12","13","14","15","17","18") and session.active in stress:
                print("Aktif klinik stres kaydı var. Önce 16. menüde yeniden değerlendir.")
            elif op=="20":
                show_minerals(c,ask,session.active in stress)
            elif op=="19":
                show_fluid(c,ask,session.active in stress)
            elif op=="18":
                show_protein(c,ask)
            elif op=="17":
                show_macros(c,ask)
            elif op=="15":
                show_goal(c,ask)
            elif op=="14":
                show_activity(c,ask)
            elif op=="13":
                show_choice(c,ask)
            elif op=="12":
                energy_menu(c)
            elif op=="2":
                overview(c)
            else:
                updated=edit(c,op)
                session.save(updated)
                if updated != c and (op in ("5","7","8") or updated.patient.age != c.patient.age or updated.patient.gender != c.patient.gender or updated.patient.height_cm != c.patient.height_cm):
                    if preferences.pop(session.active,None) is not None:
                        print("Vaka değişti. Menü 21 için uygunluğu yeniden doğrula.")
                if updated != c:
                    print("Oturum güncellendi.")
            if op in ("34", "36", "43") and session.workspace.autosave and daily_plan and tuple(daily_plan) != before:
                from app.services.workspace_view import autosave
                autosave(session)
        except (OSError, sqlite3.Error):
            print("Dosya işlemi başarısız. Oturumdaki taslağı kontrol et.")
        except Cancel:
            print("İptal edildi.")
        except ValidationError as exc:
            for error in exc.errors(include_input=False):
                print("Girdi hatası",error["loc"],error["msg"])
        except (ValueError, ArithmeticError) as exc:
            print("Değişiklik uygulanmadı:", exc)
