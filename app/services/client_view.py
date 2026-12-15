"""Menu 37 only persists explicitly selected fictional cases."""
import sqlite3

from app.database import clients
from app.services.daily_view import index


def client_menu(ask, session):
    print("Kurgusal vakalar • Windows profiline bağlı • Kayıtlar ve yedekler ayrı silinir.")
    print("Yalnız vaka saklanır. Plan, öğün, stres ve rapor tercihleri oturuma aittir.")
    op = ask("1 Yeni kopya kaydet   2 Aç   3 Yedekle   4 Yedekten aç   5 Kaydı sil   6 Yedeği sil   0 Geri")
    if op in ("", "0"):
        return
    try:
        if op == "1":
            if not session.current:
                raise ValueError("Önce vaka aç.")
            if ask("Aktif kurgusal vaka silinene kadar saklansın mı? e/h", "h") == "e":
                print("Kaydedildi", clients.save(session.current)[:8])
            return
        if op not in ("2", "3", "4", "5", "6"):
            raise ValueError("Listeden işlem seç.")
        rows = clients.backups() if op in ("4", "6") else clients.records()
        if not rows:
            print("Kayıt yok.")
            return
        for i, (key, case) in enumerate(rows, 1):
            print(i, f"{case.name} {case.day}" if case else "Açılamadı", getattr(key, "name", key)[:8])
        key, case = rows[index(ask, "Numara", rows)]
        if case is None:
            raise ValueError("Bu kopya doğrulanamadı. Windows profilini ve dosyayı kontrol et.")
        if op in ("2", "4"):
            if case.name.casefold() in session.cases:
                case = case.revise(name=ask("Oturumda aynı etiket var. Yeni etiket"))
            session.add(case)
            print("Oturuma açıldı. Günlük plan değişmedi. Kalıcı kopya için 37 → 1.")
        elif op == "3":
            print("Yedek oluşturuldu", clients.backup(key))
        elif ask("Yalnız seçilen kopya kalıcı olarak silinsin mi? e/h", "h") == "e":
            if op == "5":
                clients.remove(key)
            else:
                key.unlink()
            print("Seçilen kopya silindi.")
    except (OSError, sqlite3.Error) as exc:
        raise ValueError("Danışan dosyası işlemi tamamlanamadı.") from exc
