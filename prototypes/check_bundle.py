"""Optional post-build tests for the Windows trial executable and its bundled Python."""
import os
import json
from pathlib import Path
import shutil
import subprocess

RELEASE = Path(__file__).resolve().parents[1] / "desktop" / "src-tauri" / "target" / "release"

ENTRY = r"""
import os, sys, pathlib
root = pathlib.Path.cwd().resolve()
if root != pathlib.Path(os.environ["LOCALAPPDATA"]).resolve() or not (root / ".trial").is_file():
    sys.exit("Invalid trial directory")
def guard(event, args):
    if event == "sqlite3.connect" and str(args[0]) != ":memory:":
        raw = str(args[0])
        path = pathlib.Path.from_uri(raw.split("?", 1)[0]) if raw.startswith("file:") else pathlib.Path(raw)
        if not path.resolve().is_relative_to(root):
            raise RuntimeError("SQLite outside test directory")
sys.addaudithook(guard)
from app.services.desktop import main
main()
"""


def test_packaged_ui_and_reopen(tmp_path):
    (tmp_path / ".trial").touch()
    (tmp_path / "guard.py").write_text(ENTRY, encoding="utf8")
    desktop = RELEASE.parents[2]
    subprocess.run(["node", "tests/packaged.mjs", str(tmp_path)], cwd=desktop,
                   check=True, timeout=240)


def test_packaged_ipc_and_reopen(tmp_path):
    runtime = RELEASE / "runtime"
    (tmp_path / ".trial").touch()
    env = {**os.environ, "LOCALAPPDATA": str(tmp_path), "PATH": str(Path(os.environ["SystemRoot"]) / "System32")}

    def send(action, **kwargs):
        result = subprocess.run([runtime / "python.exe", "-I", "-B", "-X", "utf8", "-c", ENTRY],
                                cwd=tmp_path, env=env, timeout=90, check=True,
                                input=json.dumps(dict(action=action, **kwargs)).encode(), capture_output=True)
        assert not result.stderr
        assert b"synthetic-password" not in result.stdout
        return json.loads(result.stdout)

    assert send("backup_policy", enabled=True, confirmed=True)["enabled"]
    form = dict(name="Demo 01", patient=dict(age=45, gender="male", height_cm=175, weight_kg=95))
    saved = send("save", form=form, confirmed=True)
    assert "backupWarning" not in saved
    assert send("list")[0]["id"] == saved["id"]
    assert len(send("backup_status")["copies"]) == 1
    archive = str(tmp_path / "sample.ncb")
    password = "synthetic-password"
    assert send("backup_export", target=archive, password=password, repeat=password,
                confirmed=True)["counts"] == [1, 1, 0]
    preview = send("backup_check", source=archive, password=password)
    assert preview["schema"] == 1
    target = tmp_path / "restore.sqlite3"
    assert send("backup_restore", source=archive, target=str(target), password=password,
                fingerprint=preview["fingerprint"], confirmed=True)["counts"] == [1, 1, 0]
    assert target.is_file()


def test_relocated_trial(tmp_path):
    install = tmp_path / "Deneme alanı"
    install.mkdir()
    exe = install / "nutricore.exe"
    shutil.copyfile(RELEASE / exe.name, exe)
    loader = RELEASE / "WebView2Loader.dll"
    if loader.exists():
        shutil.copyfile(loader, install / loader.name)
    runtime = install / "runtime"
    shutil.copytree(RELEASE / "runtime", runtime, copy_function=shutil.copyfile)
    profile = tmp_path / "profile"
    profile.mkdir()
    env = {**os.environ, "LOCALAPPDATA": str(profile), "PYTHONPATH": str(tmp_path / "absent"),
           "PATH": str(Path(os.environ["SystemRoot"]) / "System32")}

    def check():
        return subprocess.run([str(exe), "--check-install"], cwd=tmp_path, env=env,
                              timeout=45, creationflags=subprocess.CREATE_NO_WINDOW).returncode

    assert check() == 0
    package = runtime / "packages" / "pydantic"
    package.rename(package.with_name("disabled"))
    assert check() == 1
    assert not list(profile.rglob("*.sqlite3"))
