"""Check Magic's gate window callbacks in a local source tree, offline."""

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from isolate import extract_callbacks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("magic", type=Path, help="root of a trusted Magic source tree")
    parser.add_argument("--asan", action="store_true", help="enable AddressSanitizer")
    args = parser.parse_args()
    root = args.magic.resolve()
    cases = Path(__file__).resolve().with_name("cases.c")
    with tempfile.TemporaryDirectory(prefix="base-window-") as tmp:
        out = Path(tmp)
        extract_callbacks(root / "resis", out)
        (out / "database").mkdir()
        subprocess.run(
            [
                sys.executable,
                "-B",
                root / "scripts/makedbh.in",
                root / "database/database.h.in",
                out / "database/database.h",
            ],
            cwd=out,
            check=True,
        )
        cc = [
            os.environ.get("CLANG", "clang"),
            "-std=gnu11",
            "-O1",
            "-Wno-deprecated-non-prototype",
            "-DSIZEOF_VOID_P=__SIZEOF_POINTER__",
            "-DSIZEOF_UNSIGNED_LONG=__SIZEOF_LONG__",
            "-DSIZEOF_UNSIGNED_INT=__SIZEOF_INT__",
            "-DHAVE_ROUND",
            "-DHAVE_ROUNDF",
            "-DHAVE_VA_COPY",
            "-I",
            out,
            "-I",
            root,
        ]
        files = [root / "resis" / f for f in ("ResMain.c", "ResUtils.c", "ResBasic.c")]
        subprocess.run([*cc, "-fsyntax-only", *files], cwd=out, check=True)
        if args.asan:
            cc.extend(["-fsanitize=address", "-fno-omit-frame-pointer"])
        exe = out / "callbacks"
        subprocess.run([*cc, cases, "-o", exe], cwd=out, check=True)
        subprocess.run([exe], cwd=out, check=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f"base-window test failed: {exc}")
