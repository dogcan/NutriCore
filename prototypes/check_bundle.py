"""Optional post-build tests for the Windows trial executable and its bundled Python."""
import hashlib
import os
import json
from pathlib import Path
import shutil
import subprocess

RELEASE = Path(__file__).resolve().parents[1] / "desktop" / "src-tauri" / "target" / "release"

GUARD = r"""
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
"""
ENTRY = GUARD + """
from app.services.desktop import main
main()
"""


def check_workspace_switch(runtime, profile):
    """Each phase runs with a fresh interpreter from the candidate package."""
    profile.mkdir()
    (profile / ".trial").touch()
    env = {**os.environ, "LOCALAPPDATA": str(profile), "PATH": str(Path(os.environ["SystemRoot"]) / "System32")}
    worker = GUARD + """
from app.database import catalog, clients, client_migrations
from app.services.case_view import example
from app.services.client_maintenance import main
from app.services.desktop import respond
active = catalog.ROOT / "clients.sqlite3"
assert active.parent == root / "NutriCore"
candidate = root / "candidate.sqlite3"
before = root / "before.sqlite3"
full = root / "full.sqlite3"
phase = sys.argv[1]
if phase == "prepare":
    with clients.database(create=True, writable=True):
        pass
    clients.save(example())
    preview = respond({"action":"backup_verify_active"})
    assert preview["schema"] == 1
    result = respond(dict(preview, action="backup_prepare_v3", confirmed=True,
                          backup=str(root/"original.sqlite3"), target=str(candidate)))
    assert result == {"schema":3,"clients":1,"revisions":1}
elif phase == "activate":
    main(["activate", str(active), str(candidate), str(before), "--apply"])
elif phase == "reopen":
    row, = respond({"action":"list"})
    assert row["workspace"] and row["revision"]
    draft = respond(dict(action="plan_save", client=row["id"], case=row["revision"], kind="draft",
                         title="Trial", date="2026-12-01", confirmed=True,
                         meals=[dict(name="Lunch", at="12:30", lines=[])]))
    assert draft["kind"] == "draft"
elif phase == "rollback":
    main(["rollback", str(active), str(before), str(full), "--apply", "--archive-newer"])
elif phase == "verify":
    assert client_migrations.verify(active) == (1,1,1)
    assert client_migrations._read(active) == client_migrations._read(before)
    version, (cases, records) = client_migrations._read(full)
    key, = cases
    draft, = records[key]
    assert version == 3 and draft.content.empty_meals[0].at == "12:30"
"""
    for phase in ("prepare", "activate", "reopen", "rollback", "verify"):
        subprocess.run([runtime / "python.exe", "-I", "-B", "-X", "utf8", "-c", worker, phase],
                       cwd=profile, env=env, timeout=90, check=True)


def test_packaged_workspace_switch(tmp_path):
    check_workspace_switch(RELEASE / "runtime", tmp_path / "switch")


def test_runtime_license_files():
    from email.parser import BytesHeaderParser

    runtime = RELEASE / "runtime"
    assert (runtime / "LICENSE.txt").read_bytes().strip()
    expected = {"pydantic", "pydantic-core", "annotated-types", "typing-extensions",
                "typing-inspection", "pynacl", "cffi", "pycparser"}
    for folder in (runtime / "packages").glob("*.dist-info"):
        metadata = BytesHeaderParser().parsebytes((folder / "METADATA").read_bytes())
        name = metadata["Name"].lower().replace("_", "-")
        expected.remove(name)
        declared = metadata.get_all("License-File", [])
        assert declared, name
        if name == "pynacl":
            assert "licenses/LICENSE.libsodium.txt" in declared
        for item in declared:
            path = folder / "licenses" / item
            assert path.resolve().is_relative_to(folder.resolve())
            assert path.read_bytes().strip(), path
    assert not expected


def test_installer_verification(tmp_path):
    script = RELEASE.parents[3] / "scripts/verify_installer.ps1"
    installer = tmp_path / "NutriCoreTrial_0.0.0_x64-setup.exe"
    version = json.loads((RELEASE.parents[2] / "package.json").read_text())["version"]
    built = RELEASE / f"bundle/nsis/NutriCoreTrial_{version}_x64-setup.exe"
    shutil.copyfile(built, installer)
    digest = hashlib.sha256(installer.read_bytes()).hexdigest()

    def verify(*flags):
        return subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive",
                               "-ExecutionPolicy", "RemoteSigned", "-File",
                               script, "-Path", installer, "-ExpectedSha256", digest, *flags],
                              env={**os.environ, "PSModulePath": str(tmp_path)},
                              capture_output=True, timeout=45)

    rejected = verify()
    assert rejected.returncode and b"Signature rejected" in rejected.stderr
    assert verify("-AllowUnsignedTrial").returncode == 0
    installer.write_bytes(b"changed")
    changed = verify("-AllowUnsignedTrial")
    assert changed.returncode and b"SHA256 mismatch" in changed.stderr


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
    assert saved["workspace"] and saved["revision"]
    row, = send("list")
    assert (row["id"], row["revision"]) == (saved["id"], saved["revision"])
    assert len(send("backup_status")["copies"]) == 1
    archive = str(tmp_path / "sample.ncb")
    password = "synthetic-password"
    assert send("backup_export", target=archive, password=password, repeat=password,
                confirmed=True)["counts"] == [1, 1, 0]
    preview = send("backup_check", source=archive, password=password)
    assert preview["schema"] == 3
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
