"""Precompile only modules loaded during desktop startup and plan requests."""
from pathlib import Path
import py_compile
import sys


def compile_sources(runtime, sources):
    for source in sources:
        if source and source.endswith(".py"):
            relative = Path(source).resolve().relative_to(runtime)
            py_compile.compile(source, dfile=relative.as_posix(), doraise=True,
                               invalidation_mode=py_compile.PycInvalidationMode.CHECKED_HASH)


if __name__ == "__main__":
    from app.services import desktop, desktop_plan, portable_v3

    compile_sources(Path(sys.executable).resolve().parent,
                    [getattr(module, "__file__", None) for name, module in tuple(sys.modules.items())
                     if name != "__main__"])
