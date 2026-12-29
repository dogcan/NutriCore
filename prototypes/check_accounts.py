"""Packaged transfer rehearsal locally and across accounts on disposable runners."""
import os
from pathlib import Path
import shutil
import subprocess


def test_packaged_transfer(tmp_path):
    shared = tmp_path / "shared"
    shared.mkdir()
    (shared / ".trial").touch()
    (tmp_path / "source").mkdir()
    (tmp_path / "destination").mkdir()
    runtime = Path(__file__).resolve().parents[1] / "desktop/src-tauri/target/release/runtime"
    shutil.copytree(runtime, shared / "runtime", copy_function=shutil.copyfile)
    worker = shutil.copyfile(Path(__file__).with_name("account_worker.py"), shared / "worker.py")
    command = [shared / "runtime/python.exe", "-I", "-B", worker]
    subprocess.run([*command, "send"], cwd=shared, check=True, timeout=90)
    if os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted":
        shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        subprocess.run([shell, "-NoProfile", "-NonInteractive", "-File",
                        Path(__file__).with_name("trial_account.ps1")],
                       cwd=tmp_path, check=True, timeout=180)
    else:
        subprocess.run([*command, "rehearse"], cwd=shared, check=True, timeout=90)
    assert (tmp_path / "destination/restored.sqlite3").is_file()
    assert (tmp_path / "source/NutriCore/clients.sqlite3").is_file()
