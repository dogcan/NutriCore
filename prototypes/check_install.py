"""Optional Windows installation checks. Run explicitly with guarded pytest."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from decimal import Decimal

ROOT = Path(__file__).resolve().parents[1]


def stage(packages, destination):
    """Create new files so they inherit the destination ACL, never pip's temp ACL."""
    destination.mkdir()
    shutil.copytree(packages, destination / "packages", copy_function=shutil.copyfile)
    for source in (ROOT / "app").rglob("*"):
        if source.is_file() and source.suffix in {".py", ".csv", ".sql"}:
            target = destination / source.relative_to(ROOT)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)


def check_marker(private_marker):
    # Python open() can collapse both access denial and sharing violations into errno 13.
    import ctypes as ct
    from ctypes import wintypes as wt

    kernel = ct.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateFileW
    create.argtypes = [wt.LPCWSTR, wt.DWORD, wt.DWORD, wt.LPVOID,
                       wt.DWORD, wt.DWORD, wt.HANDLE]
    create.restype = wt.HANDLE
    kernel.CloseHandle.argtypes = [wt.HANDLE]
    kernel.CloseHandle.restype = wt.BOOL
    # GENERIC_READ, share read/write/delete, OPEN_EXISTING. Never create or write.
    handle = create(str(private_marker), 0x80000000, 7, None, 3, 0, None)
    if handle == wt.HANDLE(-1).value:
        code = ct.get_last_error()
        if code == 5:  # ERROR_ACCESS_DENIED
            return
        raise ct.WinError(code)
    kernel.CloseHandle(handle)
    raise RuntimeError("Source marker was readable")


def check_isolation(private_marker, protected_sample):
    """Run only with a synthetic marker and DPAPI sample from the source profile."""
    from app.database.protection import protect

    check_marker(private_marker)
    sample = protected_sample.read_bytes()
    if not sample or protect(protect(b"local trial"), decrypt=True) != b"local trial":
        raise RuntimeError("DPAPI control failed")
    try:
        protect(sample, decrypt=True)
    except ValueError:
        return
    raise RuntimeError("Source sample was readable")


def test_readable_source_fails(tmp_path):
    import pytest

    marker = tmp_path / "marker"
    marker.write_bytes(b"synthetic")
    with pytest.raises(RuntimeError, match="Source marker was readable"):
        check_isolation(marker, tmp_path / "sample")
    with pytest.raises(FileNotFoundError):
        check_isolation(tmp_path / "missing", tmp_path / "sample")


def test_marker_access_denied(tmp_path):
    import pytest

    marker = tmp_path / "synthetic.bin"
    marker.write_bytes(b"trial")
    # Deny only file data reads on this disposable marker, keeping delete access.
    subprocess.run(["icacls.exe", str(marker), "/deny", "*S-1-1-0:(RD)"], check=True)
    with pytest.raises(PermissionError):
        marker.read_bytes()
    check_marker(marker)


def test_exclusive_lock_is_not_denial(tmp_path):
    import _winapi
    import pytest

    marker = tmp_path / "locked.bin"
    marker.write_bytes(b"trial")
    handle = _winapi.CreateFile(str(marker), 0x80000000, 0, 0, 3, 0, 0)
    try:
        with pytest.raises(OSError) as failure:
            check_marker(marker)
        assert failure.value.winerror == 32
    finally:
        _winapi.CloseHandle(handle)


def worker():
    root = Path(os.environ["LOCALAPPDATA"]).resolve(strict=True)
    if (sys.argv[1:] not in (["create"], ["read"]) or root.name != "profile"
            or not (root / ".synthetic-install-test").is_file()):
        sys.exit("Run through guarded pytest only")

    def guard(event, args):
        if event == "sqlite3.connect" and str(args[0]) != ":memory:":
            raw = str(args[0])
            path = Path.from_uri(raw.split("?", 1)[0]) if raw.startswith("file:") else Path(raw)
            if not path.resolve().is_relative_to(root):
                raise RuntimeError("SQLite outside trial profile")

    sys.addaudithook(guard)
    install = Path.cwd()
    sys.path[:0] = [str(install), str(install / "packages")]
    try:
        from pydantic import BaseModel
        from app.database import catalog, clients
        from app.services.case_view import example
        from app.services.desktop import respond
    except (ImportError, PermissionError) as exc:
        sys.exit(f"Dependency missing or inaccessible: {exc}")
    if catalog.ROOT != root / "NutriCore":
        sys.exit("Unexpected storage location")
    result = respond({"action": "summary", "form": {"name": "Trial", "patient": {
        "age": 45, "gender": "male", "height_cm": "200", "weight_kg": "100"}}})
    if "bmi" not in result or Decimal(result["bmi"]) != 25:
        sys.exit(f"Desktop summary failed: {result}")
    if sys.argv[1] == "create":
        clients.save(example().revise(name="Install trial"))
    print(json.dumps([(key, case.model_dump(mode="json")) for key, case in clients.records()]))


def run(install, profile, mode):
    return subprocess.run(
        [sys.executable, "-I", "-S", "-B", "-X", "utf8", str(Path(__file__).resolve()), mode],
        cwd=install, env={**os.environ, "LOCALAPPDATA": str(profile)},
        capture_output=True, encoding="utf-8", timeout=60,
    )


def install_pins(tmp_path, packages):
    subprocess.run([sys.executable, "-I", "-m", "pip", "install", "--only-binary=:all:",
                    "--no-compile", "--target", str(packages), "-r", str(ROOT / "requirements.txt")],
                   check=True, timeout=180, cwd=tmp_path,
                   env={**os.environ, "LOCALAPPDATA": str(tmp_path)})


def check_inheritance(folder):
    # Windows PowerShell 5.1 runs on .NET Framework. Avoid loading Get-Acl
    # through a PSModulePath inherited from a different PowerShell edition.
    shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    subprocess.run([shell, "-NoProfile", "-NonInteractive", "-Command",
                    "$ErrorActionPreference='Stop'; "
                    "foreach($item in Get-ChildItem -Recurse -Force) {"
                    "if($item.GetAccessControl().AreAccessRulesProtected)"
                    "{throw $item.FullName}}"], cwd=folder, check=True, timeout=90)


def test_inheritance_without_security_module(tmp_path, monkeypatch, capfd):
    import pytest

    monkeypatch.setenv("PSModulePath", str(tmp_path / "no-modules"))
    nested = tmp_path / "packages"
    nested.mkdir()
    marker = nested / "sample.py"
    marker.touch()
    check_inheritance(tmp_path)
    subprocess.run(["icacls.exe", str(marker), "/inheritance:d"], check=True)
    with pytest.raises(subprocess.CalledProcessError):
        check_inheritance(tmp_path)
    assert "sample.py" in capfd.readouterr().err


def test_clean_install_and_reinstall(tmp_path):
    packages = tmp_path / "download"
    install_pins(tmp_path, packages)
    profile = tmp_path / "profile"
    profile.mkdir()
    (profile / ".synthetic-install-test").touch()
    first, second = tmp_path / "first", tmp_path / "second"
    stage(packages, first)
    check_inheritance(first)
    created = run(first, profile, "create")
    assert created.returncode == 0, created.stderr
    records = json.loads(created.stdout)
    assert len(records) == 1 and records[0][1]["name"] == "Install trial"
    db = profile / "NutriCore" / "clients.sqlite3"
    original = db.read_bytes()
    stage(packages, second)
    missing = second / "packages" / "pydantic" / "__init__.py"
    missing.rename(missing.with_suffix(".disabled"))
    failed = run(second, profile, "read")
    assert failed.returncode != 0 and "pydantic" in failed.stderr
    assert "Dependency missing or inaccessible" in failed.stderr
    assert db.read_bytes() == original
    missing.with_suffix(".disabled").rename(missing)
    reopened = run(second, profile, "read")
    assert reopened.returncode == 0, reopened.stderr
    assert json.loads(reopened.stdout) == records
    assert db.read_bytes() == original


def test_upgrade_from_080(tmp_path):
    """Create a real v1 record with the previous release, then read it both ways."""
    from zipfile import ZipFile

    previous = "31ca2d1917a31eecf16168edbae838056951498d"
    archive = tmp_path / "previous.zip"
    subprocess.run(["git", "archive", "--format=zip", "-o", str(archive),
                    previous, "app", "requirements.txt"], cwd=ROOT, check=True)
    old, current = tmp_path / "old", tmp_path / "current"
    with ZipFile(archive) as files:
        files.extractall(old)
    assert (old / "requirements.txt").read_text() == (ROOT / "requirements.txt").read_text()
    packages = old / "packages"
    install_pins(tmp_path, packages)
    profile = tmp_path / "profile"
    profile.mkdir()
    (profile / ".synthetic-install-test").touch()
    created = run(old, profile, "create")
    assert created.returncode == 0, created.stderr
    expected = json.loads(created.stdout)
    assert len(expected) == 1 and expected[0][1]["name"] == "Install trial"
    db = profile / "NutriCore" / "clients.sqlite3"
    before = db.read_bytes()
    stage(packages, current)
    for install in (current, old):
        result = run(install, profile, "read")
        assert result.returncode == 0, result.stderr
        assert json.loads(result.stdout) == expected
        assert db.read_bytes() == before


if __name__ == "__main__":
    worker()
