"""Test the per-net device loop from a local Magic checkout, offline."""

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def extract_loop(source, dest):
    # Both boundaries are outside the changed lines in the two revisions.
    text = source.read_text(encoding="utf-8")
    first = "TTMaskZero(&ResTermTypesBitMask);"
    last = "DBReComputeBbox(ResUse->cu_def);"
    if text.count(first) != 1 or text.count(last) != 1:
        raise ValueError("unexpected ResMain.c loop boundaries")
    start = text.index(first, text.index("ResExtractNet(node, resisdata, cellname)"))
    end = text.index(last, start)
    headers = [
        line for line in text[:start].splitlines() if line.startswith("#include")
    ]
    (dest / "headers.inc").write_text("\n".join(headers) + "\n", encoding="utf-8")
    (dest / "loop.inc").write_text(text[start:end], encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("magic", type=Path, help="root of a trusted Magic source tree")
    parser.add_argument(
        "--baseline", action="store_true", help="expect duplicate records"
    )
    parser.add_argument("--asan", action="store_true", help="enable AddressSanitizer")
    args = parser.parse_args()
    root = args.magic.resolve()
    mock = Path(__file__).resolve().with_name("mock.c")
    with tempfile.TemporaryDirectory(prefix="device-once-") as tmp:
        out = Path(tmp)
        main_c = root / "resis/ResMain.c"
        extract_loop(main_c, out)
        (out / "database").mkdir()
        subprocess.run(
            [
                sys.executable,
                "-B",
                root / "scripts/makedbh.in",
                root / "database/database.h.in",
                out / "database/database.h",
            ],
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
        subprocess.run([*cc, "-fsyntax-only", main_c], check=True)
        if args.baseline:
            cc.append("-DEXPECT_DUPLICATES")
        if args.asan:
            cc.extend(["-fsanitize=address", "-fno-omit-frame-pointer"])
        # Magic's hash.c passes const keys to a legacy char * argument.
        exe = out / "mock"
        cc.append("-Wno-incompatible-pointer-types-discards-qualifiers")
        subprocess.run([*cc, mock, root / "utils/hash.c", "-o", exe], check=True)
        subprocess.run([exe], cwd=out, check=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f"device-once test failed: {exc}")
