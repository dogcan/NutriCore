"""Explicit offline trial. Never replace the active database or change the session."""
import getpass
import os
from pathlib import Path
import sqlite3
import sys
import warnings

from app.database import catalog


def selected_path(ask, label, suffix, *, output=False):
    return file_path(ask(label), suffix, output=output)


def file_path(value, suffix, *, output=False):
    path = Path(value)
    if os.name == "nt" and (len(path.drive) != 2 or os.path.isreserved(path)):
        raise ValueError
    if (not path.is_absolute() or path.suffix.lower() != suffix or path.is_symlink()
            or ":" in path.name or not path.parent.is_dir()):
        raise ValueError
    if output:
        if path.resolve().is_relative_to(catalog.ROOT.resolve()):
            raise ValueError
        if path.exists():
            raise FileExistsError
    return path


def password_for(export):
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        password = getpass.getpass("Yedek parolası: ")
        if not password.strip() or export and password != getpass.getpass("Tekrar: "):
            return None
        return password


def portable_menu(ask):
    print("Deneysel • Yalnız kurgusal v1–v3 kayıtları. Diğer NutriCore pencerelerini kapat.")
    print("Etkin dosya değişmez. Parola sıfırlanamaz. Uzun ve benzersiz parola kullan.")
    mode = ask("1 Tüm danışanları yedekle   2 Yedeği doğrula   3 Ayrı dosyaya yükle   0 Geri")
    if mode not in ("1", "2", "3"):
        return
    if not sys.stdin.isatty() or not sys.stderr.isatty():
        print("Gizli parola girişi için yerel terminal gerekli.")
        return
    try:
        from app.services import portable_v3 as v3
        from app.database.portable_frames import CryptoError, DerivationError
    except (ImportError, OSError):
        print("Yedek bileşeni yüklenemedi. requirements-portable.txt bağımlılıklarını kontrol et.")
        return
    export = mode == "1"
    try:
        if export:
            source = catalog.ROOT / "clients.sqlite3"
            if not source.is_file() or source.is_symlink():
                print("Etkin danışan dosyası bulunamadı veya bağlantı kullanılıyor.")
                return
            target = selected_path(ask, "Yeni .ncb dosyasının tam yolu", ".ncb", output=True)
            if ask("Tüm kayıtlı danışanlar ve geçmişleri dışa aktarılsın mı? e/h", "h") != "e":
                return
        else:
            source = selected_path(ask, "Yedeğin tam yolu (.ncb)", ".ncb")
            if mode == "3":
                target = selected_path(ask, "Yeni .sqlite3 dosyasının tam yolu", ".sqlite3", output=True)
    except FileExistsError:
        print("Hedef var. Yeni bir dosya adı seç.")
        return
    except (ValueError, OSError):
        print("Tam yolu, uzantıyı ve klasörü kontrol et. Çıktı veri klasörünün dışında olmalı.")
        return
    try:
        password = password_for(export)
        if password is None:
            print("Parola boş veya girişler eşleşmedi.")
            return
        if export:
            counts = v3.export(source, target, password)
            print("Yedek oluşturuldu ve yeniden okunarak doğrulandı.")
        else:
            data = v3.read(source, password)
            counts = v3.counts(data)
            print("Yedek doğrulandı.")
    except (EOFError, KeyboardInterrupt, getpass.GetPassWarning):
        print("Parola girişi iptal edildi.")
        return
    except (DerivationError, MemoryError):
        print("Bellek veya sistem kaynakları yetersiz.")
        return
    except (OSError, sqlite3.Error, ValueError, CryptoError, ArithmeticError, RuntimeError):
        print("İşlem tamamlanamadı. Kaynağı, parolayı, dosyayı ve hedef izinlerini kontrol et.")
        return
    print("%d danışan · %d vaka sürümü · %d çalışma kaydı" % counts)
    if mode == "3" and ask("Bu içerik yeni dosyaya yüklensin mi? e/h", "h") == "e":
        try:
            v3.restore(source, target, password, expected=data)
        except (OSError, sqlite3.Error, ValueError, CryptoError, ArithmeticError, RuntimeError, MemoryError):
            print("Geri yükleme tamamlanamadı. Yedeği ve yeni hedefi kontrol et.")
            return
        print("Ayrı dosyaya yüklendi ve doğrulandı. Etkin dosya değişmedi.")
