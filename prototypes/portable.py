"""Synthetic file-format experiment only. No SQLite access or real data input."""
import argparse
from datetime import date, datetime, timezone
from decimal import Decimal
import getpass
import os
from pathlib import Path
import secrets
import struct
import sys
import tempfile
import warnings

from nacl.bindings import (
    crypto_secretstream_xchacha20poly1305_ABYTES as FRAME_OVERHEAD,
    crypto_secretstream_xchacha20poly1305_HEADERBYTES as HEADER_SIZE,
    crypto_secretstream_xchacha20poly1305_KEYBYTES as KEY_SIZE,
    crypto_secretstream_xchacha20poly1305_TAG_FINAL as FINAL,
    crypto_secretstream_xchacha20poly1305_TAG_MESSAGE as MESSAGE,
    crypto_secretstream_xchacha20poly1305_init_pull as init_pull,
    crypto_secretstream_xchacha20poly1305_init_push as init_push,
    crypto_secretstream_xchacha20poly1305_pull as pull,
    crypto_secretstream_xchacha20poly1305_push as push,
    crypto_secretstream_xchacha20poly1305_state as State,
)
from nacl.exceptions import CryptoError
from nacl.pwhash import argon2id

from app.engine.daily import Entry
from app.engine.meal import Item, Line, Nutrient
from app.engine.nutrient_totals import total
from app.models.case import Case
from app.models.workspace import Measurement, Plan, Record

PREFIX = b"NC-DEMO\x01\x01"  # Format 1, fixed Argon2id profile 1.
LENGTH = struct.Struct(">I")
MAX_FRAME = 64 * 1024
MAX_FILE = 256 * 1024
INVALID = "Parola veya deneme dosyası doğrulanamadı."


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


class DerivationError(RuntimeError):
    """The password could not be processed, so authentication never ran."""


def derive(password, salt):
    if not password.strip():
        raise ValueError("Boş parola kullanılamaz.")
    try:
        return argon2id.kdf(KEY_SIZE, password.encode("utf-8"), salt,
                            opslimit=3, memlimit=256 * 1024 * 1024)
    except (MemoryError, RuntimeError) as exc:
        raise DerivationError("Anahtar türetilemedi. Sistem kaynaklarını kontrol et.") from exc


def write_sample(stream, password):
    write_frames(stream, password, PREFIX, sample(), MAX_FRAME)


def write_frames(stream, password, prefix, frames, max_frame, max_file=MAX_FILE):
    salt = secrets.token_bytes(argon2id.SALTBYTES)
    state = State()
    header = prefix + salt + init_push(state, derive(password, salt))
    stream.write(header)
    for tag, data in frames:
        size = len(data) + FRAME_OVERHEAD
        if size > max_frame or stream.tell() + LENGTH.size + size > max_file:
            raise ValueError("Deneme kaydı çok büyük.")
        frame = push(state, data, header, tag)
        stream.write(LENGTH.pack(len(frame)))
        stream.write(frame)


def read_exact(stream, size):
    data = stream.read(size)
    if len(data) != size:
        raise ValueError(INVALID)
    return data


def read_frames(path, password, prefix, max_frame, max_file, max_count):
    if not path.is_file() or path.is_symlink() or path.stat().st_size > max_file:
        raise ValueError(INVALID)
    with path.open("rb") as stream:
        if read_exact(stream, len(prefix)) != prefix:
            raise ValueError(INVALID)
        salt = read_exact(stream, argon2id.SALTBYTES)
        raw = read_exact(stream, HEADER_SIZE)
        header = prefix + salt + raw
        state = State()
        frames = []
        try:
            init_pull(state, raw, derive(password, salt))
            for _ in range(max_count):
                size, = LENGTH.unpack(read_exact(stream, LENGTH.size))
                if not 0 < size <= max_frame or stream.tell() + size > max_file:
                    raise ValueError(INVALID)
                data, tag = pull(state, read_exact(stream, size), header)
                frames.append((tag, data))
                if tag == FINAL:
                    if stream.read(1):
                        raise ValueError(INVALID)
                    return frames
                if tag != MESSAGE:
                    raise ValueError(INVALID)
        except CryptoError:
            raise ValueError(INVALID) from None
        raise ValueError(INVALID)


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
