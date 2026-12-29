"""Desktop backup boundary. Only counts, technical identifiers and fixed messages leave it."""
import errno
import re
import sqlite3

from app.database import catalog
from app.services import local_backups
from app.services.portable_view import file_path


def handle(payload):
    try:
        return perform(payload)
    except FileExistsError:
        return {"error": "Hedef dosya zaten var. Yeni bir ad seç."}
    except FileNotFoundError:
        return {"error": "Dosya bulunamadı. Kaynağı ve kayıtlı vaka bulunduğunu kontrol et."}
    except PermissionError:
        return {"error": "Dosya erişimi reddedildi. Klasör izinlerini ve açık dosyaları kontrol et."}
    except ImportError:
        return {"error": "Parolalı yedekleme bileşeni kurulu değil."}
    except (MemoryError, RuntimeError):
        return {"error": "İşlem tamamlanamadı. Kullanılabilir belleği kontrol et."}
    except (OSError, sqlite3.Error) as exc:
        if getattr(exc, "errno", None) == errno.ENOSPC or getattr(exc, "sqlite_errorcode", None) == sqlite3.SQLITE_FULL:
            return {"error": "Yazma alanı veya SQLite boyut sınırı doldu."}
        return {"error": "Dosya işlemi tamamlanamadı. Hedefi ve boş alanı kontrol et."}
    except (TypeError, ValueError, KeyError, ArithmeticError):
        if payload.get("action") == "backup_prepare_v3":
            return {"error": "Geçiş doğrulanamadı. Kaynağı tekrar denetle ve iki ayrı yeni hedef seç."}
        return {"error": "Dosya veya parola doğrulanamadı. Kaynağı ve seçtiğin hedefi kontrol et."}


def perform(payload):
    action = payload["action"]
    if action == "backup_verify_active":
        from app.database.client_migrations import inspect_active

        try:
            return inspect_active(catalog.ROOT / "clients.sqlite3")
        except FileNotFoundError:
            return {"error": "Etkin danışan dosyası bulunamadı. İlk kaydın ardından tekrar dene."}
        except (OSError, sqlite3.Error, TypeError, ValueError, KeyError, ArithmeticError):
            return {"error": "Danışan dosyası doğrulanamadı. Diğer açık işlemleri kapatıp aynı Windows "
                    "profilinde tekrar dene. Sorun sürerse yedeği ayrı bir dosyaya geri yükle."}
    if action == "backup_status":
        return local_backups.status()
    if action != "backup_check" and payload.get("confirmed") is not True:
        return {"error": "İşlem için açık onay gerekiyor."}
    if action == "backup_prepare_v3":
        from app.database.client_migrations import prepare_workspace

        expected = (payload["schema"], payload["clients"], payload["revisions"])
        if any(type(value) is not int for value in expected):
            raise ValueError
        backup = file_path(payload["backup"], ".sqlite3", output=True)
        target = file_path(payload["target"], ".sqlite3", output=True)
        version, clients, revisions = prepare_workspace(
            catalog.ROOT / "clients.sqlite3", backup, target, expected, payload["stamp"])
        return {"schema": version, "clients": clients, "revisions": revisions}
    if action == "backup_policy":
        if type(payload.get("enabled")) is not bool:
            raise ValueError
        return local_backups.set_enabled(payload["enabled"])
    if action in ("backup_extract", "backup_restore"):
        target = file_path(payload["target"], ".sqlite3", output=True)
        if action == "backup_extract":
            local_backups.extract(payload["id"], target)
            return {"restored": True}
    if action not in ("backup_export", "backup_check", "backup_restore"):
        raise ValueError
    from app.services import portable_v3 as portable

    password = payload["password"]
    if not isinstance(password, str) or not password.strip():
        return {"error": "Yedek parolası gerekli."}
    if action == "backup_export":
        if password != payload.get("repeat"):
            return {"error": "Parola girişleri eşleşmiyor."}
        source = catalog.ROOT / "clients.sqlite3"
        target = file_path(payload["target"], ".ncb", output=True)
        counts = portable.export(source, target, password)
    else:
        source = file_path(payload["source"], ".ncb")
        if action == "backup_check":
            data = portable.read(source, password)
            return {"counts": portable.counts(data), "schema": data.version,
                    "fingerprint": portable.fingerprint(data)}
        expected = payload["fingerprint"]
        if not isinstance(expected, str) or not re.fullmatch("[a-f0-9]{64}", expected):
            raise ValueError
        counts = portable.restore(source, target, password, expected_fingerprint=expected)
    return {"counts": counts}
