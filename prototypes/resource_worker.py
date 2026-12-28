"""Windows-only child process for the optional synthetic v3 tests."""
import ctypes as ct
import os
from pathlib import Path
import sys
import time


def limit_commit():
    """Limit only this short-lived process, leaving the parent and OS unchanged."""
    class BasicLimits(ct.Structure):
        _fields_ = [
            ("process_time", ct.c_int64), ("job_time", ct.c_int64),
            ("flags", ct.c_uint32), ("min_ws", ct.c_size_t), ("max_ws", ct.c_size_t),
            ("active", ct.c_uint32), ("affinity", ct.c_size_t),
            ("priority", ct.c_uint32), ("scheduling", ct.c_uint32),
        ]

    class Limits(ct.Structure):
        _fields_ = [
            ("basic", BasicLimits), ("io", ct.c_uint64 * 6),
            ("process_memory", ct.c_size_t), ("job_memory", ct.c_size_t),
            ("peak_process", ct.c_size_t), ("peak_job", ct.c_size_t),
        ]

    api = ct.WinDLL("kernel32", use_last_error=True)
    api.CreateJobObjectW.restype = ct.c_void_p
    api.SetInformationJobObject.argtypes = [ct.c_void_p, ct.c_int, ct.c_void_p, ct.c_uint32]
    api.AssignProcessToJobObject.argtypes = [ct.c_void_p, ct.c_void_p]
    job = api.CreateJobObjectW(None, None)
    limits = Limits()
    limits.basic.flags = 0x100  # JOB_OBJECT_LIMIT_PROCESS_MEMORY
    limits.process_memory = 160 * 1024 * 1024
    if not job or not api.SetInformationJobObject(job, 9, ct.byref(limits), ct.sizeof(limits)):
        raise ct.WinError(ct.get_last_error())
    if not api.AssignProcessToJobObject(job, ct.c_void_p(-1)):
        raise ct.WinError(ct.get_last_error())
    # The handle stays open until this worker exits.


def main():
    root = Path(os.environ["LOCALAPPDATA"]).resolve(strict=True)
    mode, action, slot, deps = sys.argv[1:]
    if mode not in ("limited", "race", "mid_write", "published") or slot not in ("0", "1"):
        raise ValueError("Invalid test mode")

    def guard(event, args):
        if event == "sqlite3.connect":
            raw = str(args[0])
            path = Path.from_uri(raw.split("?", 1)[0]) if raw.startswith("file:") else Path(raw)
            if not path.resolve().is_relative_to(root):
                raise RuntimeError("SQLite outside test directory")

    sys.addaudithook(guard)
    sys.path[:0] = [str(Path(__file__).resolve().parents[1]), deps]
    from app.services import portable_v3 as v3

    from prototypes.portable import DerivationError

    operation = {"export": v3.export, "restore": v3.restore}[action]
    source = root / slot / ("clients.sqlite3" if action == "export" else "trial.backup")
    target = root / ("out.backup" if action == "export" else "out.sqlite3")
    if mode == "limited":
        limit_commit()
    elif mode == "mid_write":
        if action == "export":
            write_frames = v3.write_frames

            def truncated(stream, password, prefix, frames, *limits):
                write_frames(stream, password, prefix, [next(frames)], *limits)
                stream.flush()
                os.fsync(stream.fileno())
                os._exit(73)  # Deliberately bypass TemporaryDirectory cleanup.

            v3.write_frames = truncated
        else:
            insert = v3.insert

            def interrupted(*args):
                insert(*args)
                os._exit(73)

            v3.insert = interrupted
    elif mode == "published":
        publish = v3.publish

        def stop_after_publish(src, dst):
            publish(src, dst)
            os._exit(73)

        v3.publish = stop_after_publish
    else:
        publish = v3.publish

        def simultaneous_publish(src, dst):
            if dst != target:
                raise ValueError("Unexpected target")
            (root / slot / "ready").touch(exist_ok=False)
            deadline = time.monotonic() + 30
            while not (root / str(1 - int(slot)) / "ready").exists():
                if time.monotonic() > deadline:
                    raise TimeoutError("Other writer did not reach publication")
                time.sleep(0.01)
            publish(src, dst)

        v3.publish = simultaneous_publish

    try:
        operation(source, target, sys.stdin.readline().rstrip("\n"))
    except FileExistsError:
        if mode != "race":
            raise
        print("collision")
    except DerivationError:
        if mode != "limited":
            raise
        print("derivation-failed")
    else:
        print("published")


if __name__ == "__main__":
    main()
