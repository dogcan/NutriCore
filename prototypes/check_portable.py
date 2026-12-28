"""Explicit, isolated prototype checks with the optional PyNaCl wheel."""
import sys

import pytest

from prototypes import portable as demo


PASSWORD = "  Çalışma örneği 1234  "


def test_roundtrip_and_randomization(tmp_path):
    first, second = tmp_path / "first.backup", tmp_path / "second.backup"
    demo.create(first, PASSWORD)
    demo.create(second, PASSWORD)
    assert first.read_bytes() != second.read_bytes()
    assert PASSWORD.encode() not in first.read_bytes()
    assert "Örnek plan".encode() not in first.read_bytes()
    with pytest.raises(FileExistsError):
        demo.create(first, PASSWORD)
    with pytest.raises(ValueError, match=demo.INVALID):
        demo.verify(first, PASSWORD.strip())
    demo.verify(first, PASSWORD)


def test_reject_incomplete_changed_or_extra_frames(tmp_path):
    path = tmp_path / "demo.backup"
    demo.create(path, PASSWORD)
    raw = path.read_bytes()
    offset = len(demo.PREFIX) + demo.argon2id.SALTBYTES + demo.HEADER_SIZE
    header, frames = raw[:offset], []
    while offset < len(raw):
        size, = demo.LENGTH.unpack_from(raw, offset)
        end = offset + demo.LENGTH.size + size
        frames.append(raw[offset:end])
        offset = end
    assert len(frames) == 5
    for damaged in (
        b"", raw[:8] + b"\xff" + raw[9:], raw[:-1], raw + b"x",
        header + demo.LENGTH.pack(demo.MAX_FRAME + 1),
        header + b"".join(frames[:-1]),
        header + frames[0] + frames[0] + b"".join(frames[1:]),
        header + frames[1] + frames[0] + b"".join(frames[2:]),
        raw[:-1] + bytes([raw[-1] ^ 1]),
        b"x" * (demo.MAX_FILE + 1),
    ):
        path.write_bytes(damaged)
        with pytest.raises(ValueError, match=demo.INVALID):
            demo.verify(path, PASSWORD)


def test_verification_failure_leaves_no_output(tmp_path, monkeypatch):
    def fail(*args):
        raise ValueError("verification failed")

    monkeypatch.setattr(demo, "verify", fail)
    with pytest.raises(ValueError, match="verification failed"):
        demo.create(tmp_path / "test.backup", PASSWORD)
    assert not list(tmp_path.iterdir())


def test_racing_writer_keeps_its_file(tmp_path, monkeypatch):
    path = tmp_path / "test.backup"
    verify = demo.verify

    def concurrent(*args):
        verify(*args)
        path.write_bytes(b"existing")

    monkeypatch.setattr(demo, "verify", concurrent)
    with pytest.raises(FileExistsError):
        demo.create(path, PASSWORD)
    assert path.read_bytes() == b"existing"
    assert list(tmp_path.iterdir()) == [path]


def test_cli_requires_terminal_and_confirmation(tmp_path, monkeypatch):
    path = tmp_path / "test.backup"
    monkeypatch.setattr(sys, "argv", ["portable", "create", str(path)])
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False)
    with pytest.raises(SystemExit) as stop:
        demo.main()
    assert stop.value.code == 1
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(sys.stderr, "isatty", lambda: True)
    answers = iter([PASSWORD, "different", PASSWORD, PASSWORD, PASSWORD])
    monkeypatch.setattr(demo.getpass, "getpass", lambda _: next(answers))
    with pytest.raises(SystemExit) as stop:
        demo.main()
    assert stop.value.code == 1 and not path.exists()
    demo.main()
    monkeypatch.setattr(sys, "argv", ["portable", "verify", str(path)])
    demo.main()


def test_empty_password_and_interrupted_write(tmp_path, monkeypatch):
    path = tmp_path / "test.backup"
    with pytest.raises(ValueError):
        demo.create(path, "  ")

    def interrupted(stream, password):
        stream.write(b"partial")
        raise OSError("write failed")

    monkeypatch.setattr(demo, "write_sample", interrupted)
    with pytest.raises(OSError, match="write failed"):
        demo.create(path, PASSWORD)
    assert not list(tmp_path.iterdir())
