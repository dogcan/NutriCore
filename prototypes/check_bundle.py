"""Optional post-build tests for the Windows trial executable and its bundled Python."""
import os
from pathlib import Path
import shutil
import subprocess

RELEASE = Path(__file__).resolve().parents[1] / "desktop" / "src-tauri" / "target" / "release"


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
