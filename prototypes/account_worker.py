"""Exercise the packaged desktop backup API using only generated fixtures."""
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys


def run():
    shared = Path(__file__).resolve().parent
    base = shared.parent
    mode, = sys.argv[1:]
    if mode not in {"send", "receive", "reopen", "rehearse"} or not (shared / ".trial").is_file():
        raise RuntimeError("Expected isolated trial")
    root = (base / ("source" if mode == "send" else "destination")).resolve(strict=True)
    if root.parent != base or Path(sys.executable).resolve().parent != shared / "runtime":
        raise RuntimeError("Unexpected trial location")
    os.environ["LOCALAPPDATA"] = str(root)

    def guard(event, args):
        if event == "sqlite3.connect" and str(args[0]) != ":memory:":
            raw = str(args[0])
            path = Path.from_uri(raw.split("?", 1)[0]) if raw.startswith("file:") else Path(raw)
            if not path.resolve().is_relative_to(root):
                raise RuntimeError("SQLite outside this trial profile")

    sys.addaudithook(guard)
    from app.database.protection import protect
    from app.services import desktop, portable_v3

    def call(action, **fields):
        result = json.loads(json.dumps(desktop.respond(dict(action=action, **fields))))
        if "error" in result:
            raise RuntimeError(f"{action} failed")
        return result

    def tag(nonce):
        whoami = Path(os.environ["SystemRoot"]) / "System32" / "whoami.exe"
        raw = subprocess.check_output([whoami, "/user", "/fo", "csv", "/nh"], timeout=15)
        sid = raw.strip().rsplit(b",", 1)[-1].strip(b'"')
        if not sid.startswith(b"S-1-"):
            raise RuntimeError("Missing profile identity")
        return hashlib.sha256(nonce.encode() + sid).hexdigest()

    manifest = shared / "fixture.json"
    archive = str(shared / "synthetic.ncb")
    output = root / "restored.sqlite3"
    if mode == "send":
        password = secrets.token_urlsafe(32)
        nonce = secrets.token_hex(16)
        form = dict(name="Synthetic", patient=dict(age=45, gender="male", height_cm=175, weight_kg=95))
        saved = call("save", form=form, confirmed=True)
        call("backup_export", password=password, repeat=password, target=archive, confirmed=True)
        fingerprint = call("backup_check", source=archive, password=password)["fingerprint"]
        # Only the disposable synthetic fixture is shared. No Windows credential is stored.
        manifest.write_text(json.dumps(dict(password=password, nonce=nonce, owner=tag(nonce),
                            sample=protect(nonce.encode()).hex(), fingerprint=fingerprint, id=saved["id"])))
        return
    data = json.loads(manifest.read_text())
    if mode == "reopen":
        restored = portable_v3.snapshot(output)
        if (portable_v3.fingerprint(restored) != data["fingerprint"]
                or portable_v3.counts(restored) != (1, 1, 0) or restored[0].owner != data["id"]):
            raise RuntimeError("Reopened content mismatch")
        return
    same = tag(data["nonce"]) == data["owner"]
    if same != (mode == "rehearse"):
        raise RuntimeError("Unexpected account identity")
    if protect(protect(b"local"), decrypt=True) != b"local":
        raise RuntimeError("Local protection unavailable")
    try:
        sample = protect(bytes.fromhex(data["sample"]), decrypt=True)
    except ValueError:
        if same:
            raise
    else:
        if not same or sample != data["nonce"].encode():
            raise RuntimeError("Source protection check failed")
    payload = dict(source=archive, password=data["password"])
    preview = call("backup_check", **payload)
    if preview["fingerprint"] != data["fingerprint"]:
        raise RuntimeError("Changed archive")
    call("backup_restore", **payload, target=str(output), confirmed=True, fingerprint=preview["fingerprint"])
    subprocess.run([sys.executable, "-I", "-B", __file__, "reopen"], check=True, timeout=60)


if __name__ == "__main__":
    run()
