"""Build a disposable Windows trial runtime from local CPython and pinned wheels."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from check_install import ROOT, stage


def prepare(destination):
    if sys.platform != "win32" or sys.version_info[:2] != (3, 13):
        raise RuntimeError("Windows CPython 3.13 required")
    base = Path(sys.base_prefix)
    required = {"pydantic", "pydantic_core", "annotated-types", "typing_extensions", "typing-inspection"}
    pins = [line for line in (ROOT / "requirements.txt").read_text().splitlines()
            if line.partition("==")[0] in required]
    if len(pins) != len(required):
        raise RuntimeError("Runtime dependency list changed")
    pins.extend((ROOT / "requirements-portable.txt").read_text().splitlines())
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        packages = Path(tmp) / "dependencies"
        subprocess.run([sys.executable, "-I", "-m", "pip", "install", "--only-binary=:all:",
                        "--no-compile", "--no-deps", "--target", str(packages), *pins],
                       check=True, timeout=180)
        runtime = Path(tmp) / "runtime"
        stage(packages, runtime)
        for name in ("python.exe", "python313.dll", "python3.dll", "vcruntime140.dll",
                     "vcruntime140_1.dll", "LICENSE.txt"):
            shutil.copyfile(base / name, runtime / name)
        for name in ("DLLs", "Lib"):
            shutil.copytree(base / name, runtime / name, copy_function=shutil.copyfile,
                            ignore=shutil.ignore_patterns("site-packages", "__pycache__", "*.pyc",
                                                         "test", "tests", "ensurepip", "idlelib"))
        (runtime / "python313._pth").write_text("DLLs\nLib\npackages\n.\n", encoding="ascii")
        subprocess.run([str(runtime / "python.exe"), "-I", "-B",
                        str(ROOT / "prototypes" / "trial_cache.py")],
                       cwd=runtime, check=True, timeout=60)
        subprocess.run([str(runtime / "python.exe"), "-I", "-B", "-c",
                        "from app.services.desktop import main, respond; from app.services import portable_v3"],
                       cwd=runtime, check=True, timeout=60)
        runtime.rename(destination)


if __name__ == "__main__":
    target = ROOT / "desktop" / "src-tauri" / "target" / "trial" / "runtime"
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise SystemExit("Trial runtime already exists. Archive it before rebuilding.")
    prepare(target)
