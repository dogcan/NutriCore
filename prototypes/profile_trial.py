"""Synthetic Windows account transfer rehearsal. Never opens an active client database."""
import argparse
import csv
import errno
import getpass
import hashlib
import os
from pathlib import Path
import re
import secrets
import sqlite3
import subprocess
import sys
import tempfile
import warnings


COUNTS = (2, 101, 1000)


def account_tag(nonce):
    # Compare the current Windows account without printing or storing its raw SID.
    exe = Path(os.environ["SystemRoot"]) / "System32" / "whoami.exe"
    result = subprocess.run([exe, "/user", "/fo", "csv", "/nh"], check=True,
                            capture_output=True, timeout=15)
    row, = csv.reader(result.stdout.decode("ascii", errors="replace").splitlines())
    sid = row[-1]
    if not re.fullmatch(r"S-1-(?:[0-9]+-)+[0-9]+", sid):
        raise ValueError("Windows hesabı doğrulanamadı.")
    return hashlib.sha256(f"{nonce}:{sid}".encode()).hexdigest()[:32]


def export_sample(folder, backup, password):
    from app.services import portable_v3 as v3
    from prototypes.synthetic_v3 import seed

    nonce = secrets.token_hex(8)
    label = f"Trial-{nonce}-{account_tag(nonce)}"
    source, _, _ = seed(folder, 100, name=label)
    if v3.export(source, backup, password) != COUNTS:
        raise ValueError("Beklenmeyen kayıt sayısı.")


def check_account(clients, *, rehearsal):
    from app.services import portable_v3 as v3

    if v3.counts(clients) != COUNTS:
        raise ValueError("Beklenmeyen kayıt sayısı.")
    label = clients[0].cases[0].name
    marker = re.fullmatch(r"Trial-([0-9a-f]{16})-([0-9a-f]{32})", label)
    if not marker or any(c.name != label for client in clients for c in client.cases):
        raise ValueError("Deneme etiketi bulunamadı.")
    same = secrets.compare_digest(marker[2], account_tag(marker[1]))
    if same != rehearsal:
        raise AccountMismatch


class AccountMismatch(ValueError):
    pass


def fingerprint(histories):
    digest = hashlib.sha256()
    for owner, cases, records in histories:
        digest.update(owner.encode())
        for token, case in cases:
            digest.update(token.encode())
            digest.update(case.model_dump_json().encode() + b"\n")
        for record in records:
            digest.update(record.model_dump_json().encode() + b"\n")
    return digest.hexdigest()


def reopen(root):
    """Fresh interpreter, restricted to the restored database before importing the app."""
    target = (root / "NutriCore" / "clients.sqlite3").resolve(strict=True)

    def guard(event, args):
        if event == "sqlite3.connect":
            raw = str(args[0])
            path = Path.from_uri(raw.split("?", 1)[0]) if raw.startswith("file:") else Path(raw)
            if path.resolve() != target:
                raise RuntimeError("Unexpected SQLite path")

    sys.addaudithook(guard)
    from app.database import client_schema as schema
    from app.services.progress_report import build

    with schema.connection(target) as db:
        if schema.check_schema(db) != 3:
            raise ValueError
        cases, records = schema.verify_contents(db, 3)
    owner = next(iter(cases))
    report = build(owner, cases[owner][-1][0])
    if any(len(report[k]) != 100 for k in ("rows", "plans", "labs")):
        raise ValueError
    if any(p["version"] != 9 for p in report["plans"]):
        raise ValueError
    return fingerprint((key, history, records[key]) for key, history in cases.items())


def receive(folder, backup, password, *, rehearsal=False):
    from app.services import portable_v3 as v3

    expected = v3.read(backup, password)
    check_account(expected, rehearsal=rehearsal)
    digest = fingerprint((c.owner, zip(c.tokens, c.cases, strict=True), c.records) for c in expected)
    target = folder / "NutriCore" / "clients.sqlite3"
    target.parent.mkdir()
    if v3.restore(backup, target, password, expected=expected) != COUNTS:
        raise ValueError("Beklenmeyen kayıt sayısı.")
    # Child needs only the project dependencies, not PyNaCl or the archive password.
    command = ("import os,sys,pathlib; sys.path.insert(0, '.'); "
               "from prototypes.profile_trial import reopen; "
               "print(reopen(pathlib.Path(os.environ['LOCALAPPDATA'])))")
    result = subprocess.run([sys.executable, "-I", "-B", "-c", command],
                            cwd=Path(__file__).resolve().parents[1],
                            env={**os.environ, "LOCALAPPDATA": str(folder.resolve())},
                            check=True, capture_output=True, timeout=90)
    if result.stdout.strip() != digest.encode():
        raise ValueError("Yeniden açılan kayıtlar eşleşmedi.")


def main():
    from prototypes.portable import DerivationError

    parser = argparse.ArgumentParser(description="Kurgusal Windows hesabı aktarım provası")
    parser.add_argument("mode", choices=("rehearse", "send", "receive"))
    parser.add_argument("file", type=Path, nargs="?")
    args = parser.parse_args()
    if (args.mode == "rehearse") != (args.file is None):
        parser.error("Yalnız send ve receive için bir deneme yedeği yolu belirt.")
    try:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            if args.mode == "rehearse":
                password = secrets.token_urlsafe(32)
                backup = root / "trial.backup"
            else:
                if not sys.stdin.isatty() or not sys.stderr.isatty():
                    parser.exit(1, "Yerel terminal gerekli.\n")
                backup = args.file
                with warnings.catch_warnings():
                    warnings.simplefilter("error", getpass.GetPassWarning)
                    password = getpass.getpass("Deneme parolası: ")
                    if args.mode == "send" and password != getpass.getpass("Tekrar: "):
                        parser.exit(1, "Parolalar eşleşmiyor.\n")
            if args.mode != "receive":
                export_sample(root, backup, password)
            if args.mode != "send":
                receive(root, backup, password, rehearsal=args.mode == "rehearse")
    except DerivationError as exc:
        parser.exit(1, f"{exc}\n")
    except AccountMismatch:
        parser.exit(1, "Hesap koşulu karşılanmadı. receive için farklı Windows hesabı gerekli.\n")
    except PermissionError:
        parser.exit(1, "Dosyaya erişilemedi. Açık dosyaları ve klasör izinlerini kontrol et.\n")
    except (OSError, sqlite3.Error) as exc:
        if (getattr(exc, "errno", None) == errno.ENOSPC
                or getattr(exc, "sqlite_errorcode", None) == sqlite3.SQLITE_FULL):
            parser.exit(1, "Yazma alanı veya SQLite boyut sınırı doldu. Hedefi doğrulamadan kullanma.\n")
        parser.exit(1, "Dosya işlemi başarısız. Kaynağı ve hedefi kontrol et.\n")
    except (ValueError, RuntimeError, subprocess.SubprocessError,
            getpass.GetPassWarning, EOFError, KeyboardInterrupt, MemoryError):
        parser.exit(1, "Deneme tamamlanamadı. Hesabı, dosyayı ve parolayı kontrol et.\n")
    print({"send": "Kurgusal yedek hazır. Hedef hesap henüz sınanmadı.",
           "receive": "Farklı hesapta geri yükleme ve yeniden okuma doğrulandı.",
           "rehearse": "Aynı hesapta prova tamamlandı. Farklı hesap sınanmadı."}[args.mode])
    print("2 danışan · 101 vaka sürümü · 1.000 çalışma kaydı")


if __name__ == "__main__":
    main()
