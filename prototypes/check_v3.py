"""Optional Windows integration tests with synthetic, temporary databases only."""
import errno
import sqlite3
import subprocess
from dataclasses import replace

import pytest

from app.database import catalog, client_schema as schema, clients, workspace
from app.models.workspace import identifier
from app.services.progress_report import build
from app.database import portable_frames as portable
from app.services import portable_v3 as v3
from prototypes.synthetic_v3 import seed

PASSWORD = "Kurgusal deneme 123!"


@pytest.mark.parametrize("dated", [False, True])
def test_desktop_week_restores_offline_with_all_contributions(tmp_path, monkeypatch, dated):
    from app.database import usda
    from app.services.case_view import example
    from app.services.desktop import respond

    profile, recovered = tmp_path / "before", tmp_path / "after"
    recovered.mkdir()
    monkeypatch.setattr(catalog, "ROOT", profile)
    client, case = clients.save_versioned(example())
    usda.import_usda(profile)
    options = [dict(fdc=fdc, unit="g", low="100") for fdc in
               ("169118", "171688", "171477", "173718", "173757", "170457", "168409")]
    targets = {code: dict(low="100", high="", required=False)
               for code in ("energy", "protein", "carb_total", "fat")}
    owner = dict(client=client, case=case)
    request = dict(owner, action="menu_week", date="2026-12-30",
                   meals=[dict(name="Öğle", at="12:00", lines=[])],
                   scenario=dict(reviewed=True, mainMeal=0, targets=targets,
                                 slots=[dict(kind="custom", extra=[options])]))
    if dated:
        request["scenario"]["dayTargets"] = {
            "2026-12-31": {"energy": dict(low="57", high="", required=True)}}
    preview = respond(request)
    if dated:
        initial = preview
        preview = respond(dict(request, action="menu_week_rotate", heldDates=["2026-12-31"],
                               token=initial["token"], selection=initial["selection"]))
        for i, (old, new) in enumerate(zip(initial["candidates"], preview["candidates"], strict=True)):
            assert (old["meals"] == new["meals"]) == (i == 1)
    saved = respond(dict(request, action="menu_week_save", confirmed=True, title="Yedek haftası",
                         token=preview["token"], selection=preview["selection"]))
    lookup = dict(owner, action="plan_week", id=saved["id"])
    before = respond(lookup)
    assert len(before["days"]) == len(before["shopping"]) == 7
    for day, candidate in zip(before["days"], preview["candidates"], strict=True):
        assert day["date"] == candidate["date"]
        assert day["targets"]["energy"]["low"] == ("57" if dated and day["date"] == "2026-12-31" else "100")
        assert day["totals"] == {t["code"]: t["value"] for t in candidate["totals"]}
    archive = tmp_path / "week.ncb"
    assert v3.export(profile / "clients.sqlite3", archive, PASSWORD) == (1, 1, 7)
    assert v3.restore(archive, recovered / "clients.sqlite3", PASSWORD) == (1, 1, 7)
    monkeypatch.setattr(catalog, "ROOT", recovered)
    assert respond(lookup) == before
    assert not (recovered / "foods.sqlite3").exists()


@pytest.mark.parametrize("version", [1, 2, 3])
def test_desktop_portable_roundtrip(tmp_path, monkeypatch, version):
    from app.database import client_migrations
    from app.services.case_view import example
    from app.services.desktop import respond

    profile = tmp_path / "profile"
    profile.mkdir()
    monkeypatch.setattr(catalog, "ROOT", profile)
    source = profile / "clients.sqlite3"
    if version == 3:
        seed(profile, 2)
    else:
        with clients.database(create=True, writable=True):
            pass
        owner = clients.save(example())
        if version == 2:
            new = tmp_path / "history"
            new.mkdir()
            client_migrations.migrate_v1_to_v2(source, tmp_path / "v1.backup", new / source.name)
            monkeypatch.setattr(catalog, "ROOT", new)
            source = new / source.name
            clients.revise(owner, clients.entries()[0][1], example().revise(name="Second"))
    original = source.read_bytes()
    archive = tmp_path / "export.ncb"
    target = tmp_path / "new.sqlite3"
    export = dict(action="backup_export", target=str(archive), password=PASSWORD, repeat=PASSWORD)
    assert "error" in respond(export)
    assert "error" in respond(dict(export, confirmed=True, repeat="wrong"))
    assert not archive.exists()
    saved = respond(dict(export, confirmed=True))
    assert saved["counts"] == v3.counts(v3.snapshot(source))
    check = dict(action="backup_check", source=str(archive), password=PASSWORD)
    assert "error" in respond(dict(check, password="wrong"))
    preview = respond(check)
    assert preview["schema"] == version and preview["counts"] == saved["counts"]
    assert PASSWORD not in str(preview)
    restore = dict(check, action="backup_restore", target=str(target),
                   fingerprint=preview["fingerprint"], confirmed=True)
    assert "error" in respond(dict(restore, fingerprint="0"*64))
    assert not target.exists()
    assert respond(restore)["counts"] == preview["counts"]
    assert "error" in respond(restore)
    assert v3.same_content(v3.snapshot(source), v3.snapshot(target))
    assert source.read_bytes() == original
    assert client_migrations.verify(target)[0] == version


@pytest.mark.parametrize("version", [1, 2, 3])
def test_portable_preserves_empty_schema(tmp_path, version):
    source = tmp_path / "empty.sqlite3"
    source.touch()
    with schema.connection(source, writable=True) as db:
        schema.create_tables(db, version)
        db.execute(f"PRAGMA user_version={version}")
    archive = tmp_path / "empty.ncb"
    restored = tmp_path / "restored.sqlite3"
    assert v3.export(source, archive, PASSWORD) == (0, 0, 0)
    assert v3.read(archive, PASSWORD).version == version
    v3.restore(archive, restored, PASSWORD)
    assert v3.snapshot(restored).version == version


def test_legacy_header_cannot_hide_workspace_records(tmp_path):
    source, _, _ = seed(tmp_path, 2)
    data = v3.snapshot(source)
    data.version = 2
    archive = tmp_path / "invalid.ncb"
    with archive.open("xb") as stream:
        portable.write_frames(stream, PASSWORD, v3.PREFIX, v3.frames(data), v3.MAX_OWNER)
    with pytest.raises(ValueError):
        v3.read(archive, PASSWORD)


def test_daily_copy_preserves_full_v3_history(tmp_path, monkeypatch):
    from app.services import local_backups
    from app.services.desktop import respond

    profile = tmp_path / "active"
    profile.mkdir()
    monkeypatch.setattr(catalog, "ROOT", profile)
    source, _, _ = seed(profile, 3)
    local_backups.set_enabled(True)
    local_backups.after_save()
    item, = local_backups.status()["copies"]
    target = tmp_path / "extract.sqlite3"
    assert respond(dict(action="backup_extract", target=str(target), id=item["id"],
                        confirmed=True)) == {"restored": True}
    assert v3.same_content(v3.snapshot(source), v3.snapshot(target))


def test_portable_menu(tmp_path, monkeypatch, capsys):
    from app.services import portable_view as view
    from app.services.client_view import client_menu

    active = tmp_path / "active"
    active.mkdir()
    source, _, _ = seed(active, 2)
    original = source.read_bytes()
    monkeypatch.setattr(catalog, "ROOT", active)
    monkeypatch.setattr(view.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(view.sys.stderr, "isatty", lambda: True)
    archive = tmp_path / "demo.ncb"
    output = tmp_path / "restored.sqlite3"

    def menu(*answers, secrets=()):
        options = iter(("10", *answers))
        passwords = iter(secrets)
        monkeypatch.setattr(view.getpass, "getpass", lambda _: next(passwords))
        client_menu(lambda *_: next(options), None)
        text = capsys.readouterr().out
        assert PASSWORD not in text
        assert source.read_bytes() == original
        return text

    menu("1", archive, "h")
    menu("1", archive, "e", secrets=(PASSWORD, "different"))
    assert not archive.exists()
    assert "yeniden okunarak" in menu("1", archive, "e", secrets=(PASSWORD, PASSWORD))
    assert "Hedef var" in menu("1", archive)
    assert "2 danışan" in menu("2", archive, secrets=(PASSWORD,))
    assert "dışında" in menu("3", archive, active / "new.sqlite3")
    menu("3", archive, output, secrets=("wrong",))
    menu("3", archive, output, "h", secrets=(PASSWORD,))
    assert not output.exists()
    assert "Etkin dosya değişmedi" in menu("3", archive, output, "e", secrets=(PASSWORD,))
    assert v3.same_content(v3.snapshot(source), v3.snapshot(output))


def test_history(tmp_path, monkeypatch):
    source, owner, token = seed(tmp_path, 100)
    monkeypatch.setattr(catalog, "ROOT", tmp_path)
    original = source.read_bytes()
    report = build(owner, token)
    backup = tmp_path / "encrypted.backup"
    output = tmp_path / "new" / "clients.sqlite3"
    output.parent.mkdir()
    assert v3.export(source, backup, PASSWORD) == (2, 101, 1000)
    assert source.read_bytes() == original
    raw = backup.read_bytes()
    assert owner.encode() not in raw and "Kurgusal Ölçüm".encode() not in raw
    assert v3.restore(backup, output, PASSWORD) == (2, 101, 1000)
    assert backup.read_bytes() == raw
    assert v3.snapshot(source) == v3.snapshot(output)
    monkeypatch.setattr(catalog, "ROOT", output.parent)
    assert build(owner, token) == report
    assert clients.entries()[0][0] != owner
    assert not (output.parent / "foods.sqlite3").exists()


def test_failure_preserves_files(tmp_path, monkeypatch):
    source, _, _ = seed(tmp_path, 1)
    backup = tmp_path / "test.backup"
    output = tmp_path / "output"
    v3.export(source, backup, PASSWORD)
    original = source.read_bytes(), backup.read_bytes()
    with pytest.raises(FileExistsError):
        v3.restore(backup, source, PASSWORD)
    with pytest.raises(ValueError):
        v3.restore(backup, output, "wrong password")
    assert not output.exists()
    with monkeypatch.context() as patch:
        def unavailable(*args, **kwargs):
            raise ValueError("DPAPI unavailable")
        patch.setattr(workspace, "protect", unavailable)
        with pytest.raises(ValueError, match="DPAPI"):
            v3.restore(backup, output, PASSWORD)
    assert set(tmp_path.iterdir()) == {source, backup}
    assert original == (source.read_bytes(), backup.read_bytes())
    backup.write_bytes(original[1][:-1])
    with pytest.raises(ValueError):
        v3.restore(backup, output, PASSWORD)
    assert not output.exists()


@pytest.mark.parametrize("fault", ["source", "prior", "lab_value", "revision", "owner", "footer"])
def test_invalid_authenticated_content(tmp_path, fault):
    source, _, _ = seed(tmp_path, 2)
    data = v3.snapshot(source)
    rows = data[0].records
    if fault == "source":
        rows[1] = rows[1].model_copy(update={"content": rows[1].content.model_copy(
            update={"source_id": rows[2].id})})
    elif fault == "prior":
        rows[-1] = rows[-1].model_copy(update={"content": rows[-1].content.model_copy(
            update={"prior_id": rows[0].id})})
    elif fault == "lab_value":
        rows[-1].content.data["previous"] = "2"
    elif fault == "revision":
        rows.pop(3)
    elif fault == "owner":
        rows[0] = rows[0].model_copy(update={"case_id": data[1].tokens[0]})
    parts = list(v3.frames(data))
    if fault == "footer":
        parts[-1] = portable.FINAL, b"2,3,0"
    backup = tmp_path / "invalid.backup"
    with backup.open("xb") as stream:
        portable.write_frames(stream, PASSWORD, v3.PREFIX, parts, v3.MAX_OWNER)
    with pytest.raises(ValueError, match=portable.INVALID):
        v3.restore(backup, tmp_path / "out", PASSWORD)
    assert not (tmp_path / "out").exists()


def test_empty_archive_limits_and_existing_target(tmp_path, monkeypatch):
    source = tmp_path / "empty.sqlite3"
    source.touch()
    with schema.connection(source, writable=True) as db:
        schema.create_tables(db, 3)
        db.execute("PRAGMA user_version=3")
    backup = tmp_path / "empty.backup"
    with monkeypatch.context() as patch:
        patch.setattr(v3, "MAX_FILE", 64)
        with pytest.raises(ValueError):
            v3.export(source, backup, PASSWORD)
        assert set(tmp_path.iterdir()) == {source}
    assert v3.export(source, backup, PASSWORD) == (0, 0, 0)
    raw = backup.read_bytes()
    with pytest.raises(FileExistsError):
        v3.export(source, backup, PASSWORD)
    assert backup.read_bytes() == raw
    assert v3.restore(backup, tmp_path / "new.sqlite3", PASSWORD) == (0, 0, 0)


def test_profile_trial(tmp_path, monkeypatch):
    from prototypes import profile_trial as trial

    backup = tmp_path / "trial.backup"
    trial.export_sample(tmp_path, backup, PASSWORD)
    original = backup.read_bytes()
    folder = tmp_path / "receiver"
    folder.mkdir()
    with pytest.raises(ValueError, match=portable.INVALID):
        trial.receive(folder, backup, "wrong")
    with pytest.raises(trial.AccountMismatch):
        trial.receive(folder, backup, PASSWORD)
    assert not list(folder.iterdir())
    trial.receive(folder, backup, PASSWORD, rehearsal=True)
    assert backup.read_bytes() == original
    # Exercise the decision only. This does not emulate a second DPAPI profile.
    data = v3.read(backup, PASSWORD)
    monkeypatch.setattr(trial, "account_tag", lambda nonce: "different")
    trial.check_account(data, rehearsal=False)
    with pytest.raises(trial.AccountMismatch):
        trial.check_account(data, rehearsal=True)


def test_replaced_archive_rejected_before_sqlite_write(tmp_path, monkeypatch):
    source, _, _ = seed(tmp_path, 1)
    backup = tmp_path / "trial.backup"
    target = tmp_path / "new.sqlite3"
    v3.export(source, backup, PASSWORD)
    checked = v3.read(backup, PASSWORD)
    other = tmp_path / "other"
    other.mkdir()
    replacement, _, _ = seed(other, 1)
    swap = other / "swap.backup"
    v3.export(replacement, swap, PASSWORD)
    swap.replace(backup)
    assert v3.counts(v3.read(backup, PASSWORD)) == v3.counts(checked)
    monkeypatch.setattr(schema, "connection", lambda *a, **kw: pytest.fail("unexpected SQLite access"))
    with pytest.raises(ValueError, match=portable.INVALID):
        v3.restore(backup, target, PASSWORD, expected=checked)
    assert not target.exists()


def test_export_rechecks_destination_sidecars(tmp_path, monkeypatch):
    source, _, _ = seed(tmp_path, 1)
    target = tmp_path / "trial.backup"
    journal = tmp_path / "trial.backup-journal"
    read = v3.read

    def concurrent(*args):
        result = read(*args)
        journal.write_bytes(b"another process")
        return result

    monkeypatch.setattr(v3, "read", concurrent)
    with pytest.raises(ValueError, match="Yardımcı dosya bulundu"):
        v3.export(source, target, PASSWORD)
    assert journal.read_bytes() == b"another process"
    assert set(tmp_path.iterdir()) == {source, journal}


def test_client_limit_precedes_content_loading(tmp_path, monkeypatch):
    source, _, _ = seed(tmp_path, 1)
    monkeypatch.setattr(v3, "MAX_CLIENTS", 1)
    monkeypatch.setattr(schema, "verify_contents", lambda *a: pytest.fail("unexpected read"))
    with pytest.raises(ValueError, match=portable.INVALID):
        v3.export(source, tmp_path / "trial.backup", PASSWORD)
    assert set(tmp_path.iterdir()) == {source}


def test_archive_comparison_preserves_decimal_representation(tmp_path):
    source, _, _ = seed(tmp_path, 1)
    data = v3.snapshot(source)
    altered = v3.snapshot(source)
    line = altered[0].records[0].content.entries[0].lines[0]
    entry = altered[0].records[0].content.entries[0]
    changed = replace(line, quantity=line.quantity.quantize(line.quantity / 10))
    row = altered[0].records[0]
    plan = row.content.model_copy(update={"entries": (replace(entry, lines=(changed,)),)})
    altered[0].records[0] = row.model_copy(update={"content": plan})
    assert data == altered
    assert not v3.same_content(data, altered)


def test_link_source_rejected_before_resolving(tmp_path, monkeypatch):
    source = tmp_path / "linked.backup"
    target = tmp_path / "restored.sqlite3"
    with monkeypatch.context() as patch:
        patch.setattr(type(source), "is_symlink", lambda path: path == source)
        with pytest.raises(ValueError, match=portable.INVALID):
            v3.restore(source, target, PASSWORD)
    assert not target.exists()


@pytest.mark.parametrize("limit", ["MAX_DB_OWNER", "MAX_DB_TOTAL"])
def test_protected_size_before_loading(tmp_path, monkeypatch, limit):
    source, _, _ = seed(tmp_path, 1)
    with schema.connection(source) as db:
        sizes = {}
        for table in ("case_revisions", "workspace_records"):
            for key, blob in db.execute(f"SELECT client_id,payload FROM {table}"):
                sizes[key] = sizes.get(key, 0) + len(blob)
    threshold = (max if limit == "MAX_DB_OWNER" else sum)(sizes.values())
    monkeypatch.setattr(v3, limit, threshold)
    assert v3.counts(v3.snapshot(source)) == (2, 2, 10)
    monkeypatch.setattr(v3, limit, threshold - 1)
    monkeypatch.setattr(schema, "verify_contents", lambda *a: pytest.fail("unexpected read"))
    with pytest.raises(ValueError, match="boyut"):
        v3.export(source, tmp_path / "large.backup", PASSWORD)
    assert set(tmp_path.iterdir()) == {source}


@pytest.mark.parametrize("limit", ["MAX_OWNER", "MAX_FILE"])
def test_exact_ciphertext_limits(tmp_path, monkeypatch, limit):
    source, _, _ = seed(tmp_path, 1)
    data = v3.snapshot(source)
    lengths = [len(part) + portable.FRAME_OVERHEAD for _, part in v3.frames(data)]
    header = len(v3.PREFIX) + portable.argon2id.SALTBYTES + portable.HEADER_SIZE
    size = header + sum(lengths) + len(lengths) * portable.LENGTH.size
    threshold = max(lengths) if limit == "MAX_OWNER" else size
    monkeypatch.setattr(v3, limit, threshold)
    archive = tmp_path / "exact.backup"
    assert v3.export(source, archive, PASSWORD) == (2, 2, 10)
    assert archive.stat().st_size == size
    monkeypatch.setattr(v3, limit, threshold - 1)
    with pytest.raises(ValueError):
        v3.restore(archive, tmp_path / "out", PASSWORD)
    with pytest.raises(ValueError):
        v3.export(source, tmp_path / "large.backup", PASSWORD)
    assert set(tmp_path.iterdir()) == {source, archive}


def test_export_rejects_changed_order_on_readback(tmp_path, monkeypatch):
    source, _, _ = seed(tmp_path, 1)
    ordered = v3.snapshot(source)
    assert ordered[::-1].version == ordered.version
    assert not v3.same_content(ordered, ordered[::-1])
    read = v3.read
    monkeypatch.setattr(v3, "read", lambda *args: read(*args)[::-1])
    with pytest.raises(ValueError, match=portable.INVALID):
        v3.export(source, tmp_path / "wrong.backup", PASSWORD)
    assert set(tmp_path.iterdir()) == {source}


def resource_worker(root, mode, action, slot):
    import os
    from pathlib import Path
    import sys
    import nacl

    worker = Path(__file__).with_name("resource_worker.py").resolve()
    deps = Path(nacl.__file__).resolve().parents[1]
    return subprocess.run(
        [sys.executable, "-I", "-B", "-X", "utf8", worker, mode, action, str(slot), deps],
        env={**os.environ, "LOCALAPPDATA": str(root)}, input=PASSWORD + "\n",
        text=True, encoding="utf-8", capture_output=True, timeout=60, check=True,
    ).stdout.strip()


@pytest.mark.parametrize("action", ["export", "restore"])
def test_concurrent_publication(tmp_path, action):
    from concurrent.futures import ThreadPoolExecutor

    originals = []
    for slot in ("0", "1"):
        folder = tmp_path / slot
        folder.mkdir()
        db, _, _ = seed(folder, 1, name="Sample " + slot)
        originals.append(v3.snapshot(db))
        if action == "restore":
            v3.export(db, folder / "trial.backup", PASSWORD)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda i: resource_worker(tmp_path, "race", action, i), range(2)))
    assert sorted(results) == ["collision", "published"]
    if action == "export":
        target = tmp_path / "out.backup"
        actual = v3.read(target, PASSWORD)
    else:
        target = tmp_path / "out.sqlite3"
        actual = v3.snapshot(target)
    assert v3.same_content(actual, originals[results.index("published")])
    assert set(tmp_path.iterdir()) == {tmp_path / "0", tmp_path / "1", target}


@pytest.mark.parametrize("action", ["export", "restore"])
def test_low_commit_limit(tmp_path, action):
    folder = tmp_path / "0"
    folder.mkdir()
    db, _, _ = seed(folder, 1)
    backup = folder / "trial.backup"
    if action == "restore":
        v3.export(db, backup, PASSWORD)
    original = {p: p.read_bytes() for p in folder.iterdir()}
    message = resource_worker(tmp_path, "limited", action, 0)
    assert message == "derivation-failed"
    assert list(tmp_path.iterdir()) == [folder]
    assert {p: p.read_bytes() for p in folder.iterdir()} == original


@pytest.mark.parametrize("action", ["export", "restore"])
def test_mid_operation_memory_error(tmp_path, monkeypatch, action):
    db, _, _ = seed(tmp_path, 1)
    backup = tmp_path / "test.backup"
    output = tmp_path / "restored.sqlite3"
    if action == "restore":
        v3.export(db, backup, PASSWORD)
    original = {p: p.read_bytes() for p in tmp_path.iterdir()}
    module, name = (portable, "push") if action == "export" else (v3, "insert")
    real = getattr(module, name)
    calls = 0

    def interrupted(*args):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise MemoryError
        return real(*args)

    with monkeypatch.context() as patch:
        patch.setattr(module, name, interrupted)
        with pytest.raises(MemoryError):
            if action == "export":
                v3.export(db, backup, PASSWORD)
            else:
                v3.restore(backup, output, PASSWORD)
    assert calls == 2
    assert {p: p.read_bytes() for p in tmp_path.iterdir()} == original
    if action == "export":
        v3.export(db, backup, PASSWORD)
    v3.restore(backup, output, PASSWORD)
    assert v3.same_content(v3.snapshot(db), v3.snapshot(output))


@pytest.mark.parametrize("action", ["export", "restore"])
@pytest.mark.parametrize("stage", ["mid_write", "published"])
def test_abrupt_exit_and_recovery(tmp_path, action, stage):
    folder = tmp_path / "0"
    folder.mkdir()
    source, _, _ = seed(folder, 1)
    backup = folder / "trial.backup"
    if action == "restore":
        v3.export(source, backup, PASSWORD)
    original = {p: p.read_bytes() for p in folder.iterdir()}
    target = tmp_path / ("out.backup" if action == "export" else "out.sqlite3")
    operation, input_path = (v3.export, source) if action == "export" else (v3.restore, backup)
    with pytest.raises(subprocess.CalledProcessError) as exited:
        resource_worker(tmp_path, stage, action, 0)
    assert exited.value.returncode == 73
    assert {p: p.read_bytes() for p in folder.iterdir()} == original
    leftover, = tmp_path.glob(".nutricore-partial-*")
    if stage == "mid_write":
        assert not target.exists()
        assert list(leftover.iterdir())
        if action == "export":
            with pytest.raises(ValueError):
                v3.read(leftover / "archive", PASSWORD)
        operation(input_path, target, PASSWORD)
    else:
        assert target.is_file()
        assert not list(leftover.iterdir())
        before = target.read_bytes()
        with pytest.raises(FileExistsError):
            operation(input_path, target, PASSWORD)
        assert target.read_bytes() == before
    actual = v3.read(target, PASSWORD) if action == "export" else v3.snapshot(target)
    assert v3.same_content(v3.snapshot(source), actual)


@pytest.mark.parametrize("action", ["export", "restore"])
def test_full_disk_recovery(tmp_path, monkeypatch, action):
    db, _, _ = seed(tmp_path, 3)
    backup = tmp_path / "trial.backup"
    target = tmp_path / "new.sqlite3"
    if action == "restore":
        v3.export(db, backup, PASSWORD)
    original = {p: p.read_bytes() for p in tmp_path.iterdir()}

    def disk_full(fd):
        raise OSError(errno.ENOSPC, "simulated full disk")

    def restrict_growth(connection, version):
        create_tables(connection, version)
        pages, = connection.execute("PRAGMA page_count").fetchone()
        assert connection.execute(f"PRAGMA max_page_count={pages}").fetchone() == (pages,)

    with monkeypatch.context() as patch:
        if action == "export":
            patch.setattr(v3.os, "fsync", disk_full)
            with pytest.raises(OSError) as failure:
                v3.export(db, backup, PASSWORD)
            assert failure.value.errno == errno.ENOSPC
        else:
            create_tables = schema.create_tables
            patch.setattr(schema, "create_tables", restrict_growth)
            with pytest.raises(sqlite3.OperationalError) as failure:
                v3.restore(backup, target, PASSWORD)
            assert failure.value.sqlite_errorcode == sqlite3.SQLITE_FULL
    assert {p: p.read_bytes() for p in tmp_path.iterdir()} == original
    if action == "export":
        v3.export(db, backup, PASSWORD)
    v3.restore(backup, target, PASSWORD)
    assert v3.same_content(v3.snapshot(db), v3.snapshot(target))


@pytest.mark.skipif(v3.os.name != "nt", reason="Windows sharing semantics")
@pytest.mark.parametrize("action", ["export", "restore"])
def test_locked_publication(tmp_path, monkeypatch, action):
    db, _, _ = seed(tmp_path, 3)
    backup = tmp_path / "trial.backup"
    target = tmp_path / "new.sqlite3"
    if action == "restore":
        v3.export(db, backup, PASSWORD)
    original = {p: p.read_bytes() for p in tmp_path.iterdir()}
    publish = v3.publish

    def locked(temp, destination):
        with open(temp, "rb"):
            publish(temp, destination)

    with monkeypatch.context() as patch:
        patch.setattr(v3, "publish", locked)
        with pytest.raises(PermissionError) as failure:
            if action == "export":
                v3.export(db, backup, PASSWORD)
            else:
                v3.restore(backup, target, PASSWORD)
        assert failure.value.winerror == 32
    assert {p: p.read_bytes() for p in tmp_path.iterdir()} == original
    if action == "export":
        v3.export(db, backup, PASSWORD)
    v3.restore(backup, target, PASSWORD)
    assert v3.same_content(v3.snapshot(db), v3.snapshot(target))


@pytest.mark.parametrize("kind", ["sqlite", "disk", "permission"])
def test_trial_storage_message(monkeypatch, capsys, tmp_path, kind):
    import sys
    from prototypes import profile_trial as trial

    def fail(*args):
        if kind == "permission":
            raise PermissionError
        if kind == "sqlite":
            error = sqlite3.OperationalError("full")
            error.sqlite_errorcode = sqlite3.SQLITE_FULL
            raise error
        raise OSError(errno.ENOSPC, "full")

    monkeypatch.setattr(trial.tempfile, "tempdir", str(tmp_path))
    monkeypatch.setattr(trial, "export_sample", fail)
    monkeypatch.setattr(sys, "argv", ["profile_trial", "rehearse"])
    with pytest.raises(SystemExit) as stopped:
        trial.main()
    assert stopped.value.code == 1
    expected = "klasör izinlerini" if kind == "permission" else "boyut sınırı doldu"
    assert expected in capsys.readouterr().err
    assert not list(tmp_path.iterdir())
