"""Authenticated frames shared by optional portable backup tools."""
import secrets
import struct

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

LENGTH = struct.Struct(">I")
MAX_FRAME = 64 * 1024
MAX_FILE = 256 * 1024
INVALID = "Parola veya deneme dosyası doğrulanamadı."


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
