"""Menu 37 only persists explicitly selected fictional cases."""
import sqlite3

from app.database import clients
from app.services.daily_view import index


def client_menu(ask, session):
    print("Kurgusal vakalar • Windows profiline bağlı • Kayıtlar ve yedekler ayrı silinir.")
    print("Yalnız vaka saklanır. Plan, öğün, stres ve rapor tercihleri oturuma aittir.")
    op = ask("1 Yeni kopya kaydet   2 Aç   3 Yedekle   4 Yedekten aç   5 Kaydı sil   6 Yedeği sil   7 İlk kaydı oluştur   8 Vaka güncelle (v2+)   9 Yedek geçmişini geri yükle (v2+)   10 Parolalı tam yedek (v3, deneysel)   0 Geri")
    if op == "10":
        from app.services.portable_view import portable_menu
        return portable_menu(ask)
    if op in ("", "0"):
        return
    try:
        if op == "8":
            token = session.workspace.revision_id
            if not token:
                raise ValueError("Önce v2 dosyasında kayıt oluştur veya aç.")
            if ask("Aktif danışana yeni vaka sürümü eklensin mi? e/h", "h") == "e":
                session.workspace.revision_id = clients.revise(session.active, token, session.current)
                print("Vaka güncellendi. Eski sürümler korundu.")
            return
        if op in ("1", "7"):
            if not session.current:
                raise ValueError("Önce vaka aç.")
            if ask("Aktif kurgusal vaka silinene kadar saklansın mı? e/h", "h") == "e":
                key = session.active if op == "7" else None
                try:
                    saved, token = clients.save_versioned(session.current, client_id=key)
                    if key:
                        session.workspace.revision_id = token
                except sqlite3.IntegrityError as exc:
                    raise ValueError("Kimlik zaten kayıtlı. Ayrı kopya için 37 → 1 kullan.") from exc
                print("Kaydedildi", saved[:8])
            return
        if op not in ("2", "3", "4", "5", "6", "9"):
            raise ValueError("Listeden işlem seç.")
        if op in ("4", "6", "9"):
            rows = [(path, None, case) for path, case in clients.backups()]
        else:
            rows = clients.entries()
        if not rows:
            print("Kayıt yok.")
            return
        for i, (key, _, case) in enumerate(rows, 1):
            print(i, f"{case.name} {case.day}" if case else "Açılamadı", getattr(key, "name", key)[:8])
        key, token, case = rows[index(ask, "Numara", rows)]
        if case is None:
            raise ValueError("Bu kopya doğrulanamadı. Windows profilini ve dosyayı kontrol et.")
        if op in ("2", "4"):
            if op == "2" and key in session.cases:
                session.select(session.cases[key].name)
                print("Açık oturuma dönüldü. Düzenlemeler korundu.")
                return
            if session.find(case.name) is not None:
                case = case.revise(name=ask("Oturumda aynı etiket var. Yeni etiket"))
            session.add(case, client_id=key if op == "2" else None)
            session.workspace.revision_id = token
            print("Oturuma açıldı. Bu vakaya ayrı öğün ve plan taslağı açıldı. Kalıcı kopya için 37 → 1.")
        elif op == "9":
            if ask("Yedekteki vaka sürümleri ve ilişkili kayıtlar ayrı danışan olarak yüklensin mi? e/h", "h") == "e":
                print("Geri yüklendi", clients.restore_history(key)[:8])
        elif op == "3":
            print("Yedek oluşturuldu", clients.backup(key))
        elif ask("Seçilen danışan, tüm vaka sürümleri, planlar, taslaklar ve ölçümler kalıcı olarak silinsin mi? e/h"
                 if token else "Yalnız seçilen kopya kalıcı olarak silinsin mi? e/h", "h") == "e":
            if op == "5":
                clients.remove(key, expected=token)
            else:
                key.unlink()
            print("Seçilen kopya silindi.")
    except (OSError, sqlite3.Error) as exc:
        raise ValueError("Danışan dosyası işlemi tamamlanamadı.") from exc
