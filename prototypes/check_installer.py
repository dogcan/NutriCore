"""NSIS lifecycle on a disposable Windows runner. No user profile installation."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
from zipfile import ZipFile

DESKTOP = Path(__file__).resolve().parents[1] / "desktop"
TAURI = DESKTOP / "src-tauri"
RELEASE = TAURI / "target" / "release"
PREVIOUS = "31ca2d1917a31eecf16168edbae838056951498d"


def baseline(tmp):
    # The Python code is historical. Both installers use today's trial shell.
    runtime = tmp / "runtime"
    shutil.copytree(TAURI / "target/trial/runtime", runtime,
                    ignore=lambda path, names: ["app"] if Path(path).name == "runtime" else [])
    archive = tmp / "previous.zip"
    subprocess.run(["git", "archive", "--format=zip", "-o", str(archive), PREVIOUS, "app"],
                   cwd=DESKTOP.parent, check=True)
    with ZipFile(archive) as files:
        files.extractall(runtime)
    config = json.loads((TAURI / "tauri.trial.conf.json").read_text())
    config["version"] = "0.8.0"
    config["bundle"]["resources"] = {runtime.as_posix() + "/": "runtime/"}
    fixture = tmp / "baseline.json"
    fixture.write_text(json.dumps(config))
    subprocess.run(["node", "node_modules/@tauri-apps/cli/tauri.js", "bundle",
                    "--config", str(fixture), "--bundles", "nsis", "--ci"],
                   cwd=DESKTOP, check=True, timeout=300)
    return RELEASE / "bundle/nsis/NutriCoreTrial_0.8.0_x64-setup.exe"


def test_installer_lifecycle(tmp_path):
    import winreg

    if os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted":
        raise RuntimeError("Use an ephemeral GitHub-hosted Windows runner")
    key = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\NutriCoreTrial"
    profile = tmp_path / "profile"
    runtime = profile / "runtime"
    db = profile / "NutriCore" / "clients.sqlite3"
    worker = Path(__file__).with_name("check_install.py").resolve()
    env = {**os.environ, "LOCALAPPDATA": str(profile)}

    def installed_version():
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as info:
                path = winreg.QueryValueEx(info, "InstallLocation")[0].strip('"')
                assert Path(path).resolve() == profile.resolve()
                return winreg.QueryValueEx(info, "DisplayVersion")[0]
        except FileNotFoundError:
            return None

    def install(setup, version):
        # NSIS consumes the rest of the command line after /D=, including spaces.
        subprocess.run(f'"{setup}" /S /NS /D={profile}', check=True, timeout=180)
        assert installed_version() == version
        subprocess.run([profile / "nutricore.exe", "--check-install"], env=env,
                       check=True, timeout=60)

    def records(mode):
        return subprocess.check_output([runtime / "python.exe", "-I", "-B", worker, mode],
                                       cwd=runtime, env=env, timeout=60)

    assert installed_version() is None
    version = json.loads((DESKTOP / "package.json").read_text())["version"]
    candidate = tmp_path / "candidate.exe"
    shutil.copyfile(RELEASE / f"bundle/nsis/NutriCoreTrial_{version}_x64-setup.exe", candidate)
    install(baseline(tmp_path), "0.8.0")
    (profile / ".synthetic-install-test").touch()
    expected = records("create")
    assert len(json.loads(expected)) == 1
    original = db.read_bytes()
    install(candidate, version)
    assert records("read") == expected
    assert db.read_bytes() == original
    from prototypes.check_bundle import check_workspace_switch
    check_workspace_switch(runtime, tmp_path / "installed-switch")
    subprocess.run([profile / "uninstall.exe", "/S"], check=True, timeout=120)
    for _ in range(120):
        if installed_version() is None and not (profile / "nutricore.exe").exists():
            break
        time.sleep(0.5)
    assert installed_version() is None
    assert not (profile / "nutricore.exe").exists()
    assert db.read_bytes() == original
