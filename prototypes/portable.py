"""Synthetic file-format experiment only. No SQLite access or real data input."""
import argparse
from datetime import date, datetime, timezone
from decimal import Decimal
import getpass
import os
from pathlib import Path
import sys
import tempfile
import warnings

from app.database.portable_frames import (
    CryptoError, DerivationError, FINAL, FRAME_OVERHEAD, HEADER_SIZE, INVALID,
    LENGTH, MAX_FILE, MAX_FRAME, MESSAGE, argon2id, read_frames, write_frames,
)
from app.engine.daily import Entry
from app.engine.meal import Item, Line, Nutrient
from app.engine.nutrient_totals import total
from app.models.case import Case
from app.models.workspace import Measurement, Plan, Record

PREFIX = b"NC-DEMO\x01\x01"  # Format 1, fixed Argon2id profile 1.


def sample():
    """The only supported payload is this fixed, reproducible test vector."""
    day = date(2025, 1, 1)
    case = Case(name="Kurgusal Ölçüm", day=day,
                patient=dict(age=45, gender="male", height_cm=175, weight_kg=90))
    food = Item("Örnek besin", Decimal(100),
                (Nutrient("energy", "Enerji", "kcal", total([Decimal("125.0001")])),))
    plan = Plan(day=day, title="Örnek plan",
                entries=(Entry("Sabah", "08:00", (Line(food, Decimal("50.0001")),)),))
    lab = Measurement(data=dict(test="Test A", unit="mg/L", lab="Yöntem", sample="Serum",
                                date=day.isoformat(), value="2,05001", low="0", high="3",
                                left="≥", right="≤", matched=True))
    yield MESSAGE, b'{"schema":3,"model":"demo-1"}'
    yield MESSAGE, case.model_dump_json().encode()
    for index, content in enumerate((plan, lab), 1):
        row = Record(id=f"0000000000004000800000000000000{index}",
                     series=f"0000000000004000800000000000001{index}",
                     case_id="00000000000040008000000000000000",
                     created=datetime(2025, 1, 1, tzinfo=timezone.utc), content=content)
        yield MESSAGE, row.model_dump_json().encode()
    yield FINAL, b'{"clients":1,"cases":1,"records":2}'


def write_sample(stream, password):
    write_frames(stream, password, PREFIX, sample(), MAX_FRAME)


def verify(path, password):
    if read_frames(path, password, PREFIX, MAX_FRAME, MAX_FILE, 5) != list(sample()):
        raise ValueError(INVALID)


def create(path, password):
    if path.exists() or path.is_symlink():
        raise FileExistsError(path)
    stream = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    temp = Path(stream.name)
    try:
        with stream:
            write_sample(stream, password)
            stream.flush()
            os.fsync(stream.fileno())
        verify(temp, password)
        # Hard-link publication fails if another process has taken the name.
        os.link(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description="Yalnız kurgusal taşınabilir yedek denemesi")
    parser.add_argument("action", choices=("create", "verify"))
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    if not sys.stdin.isatty() or not sys.stderr.isatty():
        parser.exit(1, "Gizli parola girişi için yerel terminal gerekli.\n")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            password = getpass.getpass("Deneme parolası: ")
            if args.action == "create":
                if password != getpass.getpass("Parolayı tekrarla: "):
                    parser.exit(1, "Parolalar eşleşmiyor.\n")
                create(args.file, password)
            else:
                verify(args.file, password)
    except DerivationError as exc:
        parser.exit(1, f"{exc}\n")
    except FileExistsError:
        parser.exit(1, "Hedef zaten var. Yeni ad seç.\n")
    except (EOFError, KeyboardInterrupt, getpass.GetPassWarning):
        parser.exit(1, "Parola girişi tamamlanamadı.\n")
    except (OSError, MemoryError, RuntimeError, ValueError, CryptoError):
        parser.exit(1, "İşlem başarısız. Dosya, parola ve sistem kaynaklarını kontrol et.\n")
    print("Kurgusal örnek doğrulandı · 1 vaka · 1 plan · 1 laboratuvar kaydı")


if __name__ == "__main__":
    main()
