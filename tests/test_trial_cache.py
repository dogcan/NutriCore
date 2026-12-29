import importlib.util
import os
from pathlib import Path

import pytest

from prototypes.trial_cache import compile_sources


def test_trial_cache_rechecks_source_with_same_size_and_time(tmp_path):
    source = tmp_path / "sample.py"
    source.write_bytes(b"value = 1")
    stamp = source.stat().st_mtime_ns
    compile_sources(tmp_path.resolve(), [None, str(source)])
    cache = Path(importlib.util.cache_from_source(str(source)))
    assert cache.read_bytes()[4:8] == (3).to_bytes(4, "little")
    spec = importlib.util.spec_from_file_location("sample", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.value == 1
    source.write_bytes(b"value = 2")
    os.utime(source, ns=(stamp, stamp))
    spec.loader.exec_module(module)
    assert module.value == 2


def test_trial_cache_rejects_external_source(tmp_path):
    with pytest.raises(ValueError):
        compile_sources(tmp_path / "runtime", [str(tmp_path / "outside.py")])
