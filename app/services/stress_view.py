from app.references import LINKS
from app.clinical.stress import FLAGS, lesson, review
from app.services.sources import SOURCES


def display(r):
    for key in r.flags:
        name, note = FLAGS[key]
        print(f"• {name} — {note}")
    print("Sıcaklık", "bilinmiyor" if r.temperature is None else f"{r.temperature} °C")
    if r.measured is not None:
        print(f"Bildirilen indirekt kalorimetri ölçümü {r.measured} kcal/gün. Ölçüm kalitesi doğrulanmadı.")
    else:
        print("Ölçüm bildirilmedi.")
    print("Enerji hedefi oluşturulmadı. PAL, ateş ve hastalık çarpanları uygulanmadı.")
    print("ESPEN", SOURCES["espen_icu_2023"].url)
    print("ASPEN " + LINKS["aspen"])
    print("Ateş " + LINKS["fever"])
    print("Derleme " + LINKS["stress_review"])


def stress_menu(case, ask, records, *, client_id=None):
    key = client_id or case.name.casefold()
    print(case.name, "• Bu kayıt yalnızca oturum boyunca tutulur. Tanı otomatik konulmaz.")
    if key in records:
        display(records[key])
    print("1 Kayıt oluştur/değiştir   2 Bağımsız ders örneği   3 Kaydı kaldır   Enter geri")
    mode = ask("İşlem")
    if mode in ("","0"):
        return
    if mode == "2":
        print("Sabit 1500 kcal/gün örneği • Her satır bağımsızdır. Katsayıların klinik ataması yok.")
        for f, total in lesson():
            print(f"1500 × {f} = {total:.2f} kcal/gün")
        return
    if mode == "3":
        if key in records and ask("Durum yeniden değerlendirildi mi? Kaydı kaldır ve 12–15 ve 17–18 menülerini aç (e/h)").lower()=="e":
            del records[key]
            print("Oturum kaydı kaldırıldı.")
        return
    if mode != "1":
        raise ValueError("Geçersiz işlem.")
    for i,(name,_) in FLAGS.items():
        print(i,name)
    flags = ask("Durumlar (ör. 1,2,7) • Kayıt bu vaka için 12–15 ve 17–18 menülerini durdurur")
    temp = ask("Vücut sıcaklığı °C (Enter bilinmiyor)")
    measured = ask("İndirekt kalorimetri ölçümü kcal/gün (Enter yok)")
    result = review(flags,temp,measured)
    display(result)
    if ask("Bu vaka için kaydet? Önceki stres kaydı değişir (e/h)").lower()=="e":
        records[key] = result
        print("Kaydedildi. Bu vakada 12–15 ve 17–18 durduruldu.")
