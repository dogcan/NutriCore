"""Run pytest only after isolating the Windows profile and SQLite paths."""
import os
from pathlib import Path
import sys
import tempfile


def main():
    project = Path(__file__).resolve().parents[1]
    os.chdir(project)
    sys.path.insert(0, str(project))
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder).resolve()
        os.environ["LOCALAPPDATA"] = str(root)
        os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"

        def guard(event, args):
            if event == "sqlite3.connect" and str(args[0]) != ":memory:":
                raw = str(args[0])
                path = Path.from_uri(raw.split("?", 1)[0]) if raw.startswith("file:") else Path(raw)
                if not path.resolve().is_relative_to(root):
                    raise RuntimeError("SQLite outside test directory")

        sys.addaudithook(guard)
        import pytest
        return pytest.main(["-q", "-p", "no:cacheprovider", *sys.argv[1:],
                            "--basetemp", str(root / "pytest")])


if __name__ == "__main__":
    sys.exit(main())
