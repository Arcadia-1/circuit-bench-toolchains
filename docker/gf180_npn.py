"""Diagnostic GF180 Magic import candidate. Writes a new file, never edits inputs."""

import argparse
import hashlib
import re
from pathlib import Path

# Native NPN BJTDEF is the emitter. Its edge is 3.40 um inside DNWELL.
# Use the same 0.50 um inset as the existing nwelldef diffusion predicate.
# Gate on PWELL at the ID to avoid treating a PNP as an NPN. The DRC marker
# and deep well bound the derived region even on neighboring native cells.
WELL = """ templayer npncoll DNWELL
 shrink 500
 and BJTDRC
 and-not PWELL

 templayer npnid PWELL
 and BJTDEF
 and DNWELL
 grow 2900
 and npncoll

 layer nwell npnid

"""
NBASE = re.compile(
    r"(?m)^([ \t]*layer[ \t]+nbase[ \t]+NWELL,NWELLTXT[ \t]*\n[ \t]*and[ \t]+BJTDEF,BJTDRC[ \t]*)$"
)
DEVICE = re.compile(
    r"(?m)^([ \t]*device[ \t]+msubcircuit[ \t]+(npn_\w+)[ \t]+npn[ \t]+\*ndiff[ \t]+)dnwell(?=[ \t]+space/w[ \t]+error[ \t]+a1>)"
)
MODELS = {"npn_05p00x05p00", "npn_10p00x10p00"} | {
    f"npn_00p54x{x:02}p00" for x in (2, 4, 8, 16)
}


TOP = "gf180mcuD.tech"
CIF = "gf180mcuD-cifin.tech"
EXT = "gf180mcuD-extract.tech"
# Generated from 18519922 using the variant D flags in gf180mcu/Makefile.in.
# The installed files must independently match these digests.
ORIGINAL = {
    TOP: "40a435021f56e60937f83964de16fbe3466619fd03f7025db1636c6c51e02314",
    CIF: "bd67a724d00863c92df1d877622121ee4c9a76aaffe27457ca2f9a561031db24",
    EXT: "4909f7d395f1f5e9fc0c74449d625815d285e7419b82ba46467a5ed400c0ec14",
}
CANDIDATE = {
    CIF: "d1e98d27d3a04f8153fa7d0961d578e1e26cf13f93df7c7938562b09454da302",
    EXT: "35ab2cd0d53940290c6eefad7a636f067114f9ee7ab5709c29a2882958fc05a2",
}


def patch_cifin(text):
    if "npncoll" in text or "npnid" in text:
        raise ValueError("already patched or unexpected temporary layer name")
    for name, number, datatype in (
        ("PWELL", 204, 0),
        ("DNWELL", 12, 0),
        ("BJTDRC", 127, 5),
        ("BJTDEF", 118, 5),
    ):
        if not re.search(rf"(?m)^\s*calma\s+{name}\s+{number}\s+{datatype}\s*$", text):
            raise ValueError(f"unexpected {name} mapping")
    if len(NBASE.findall(text)) != 1:
        raise ValueError("unexpected N-base rule")
    return NBASE.sub(lambda m: WELL + m[1] + "\n and-not npnid", text)


def patch_extract(text):
    names = [m[1] for m in DEVICE.findall(text)]
    if set(names) != MODELS or len(names) != len(MODELS):
        raise ValueError(f"unexpected set of NPN selectors {names}")
    # All variants share a single device ID. Keep matching terminal declarations
    # across all six; do not touch their emitter area windows or pin ordering.
    return DEVICE.sub(lambda m: m[1] + "nwell", text)


def check(name, raw, expected):
    actual = hashlib.sha256(raw).hexdigest()
    if actual != expected:
        raise ValueError(f"{name}: expected {expected}, got {actual}")


def prepare(magic_dir, destination=None):
    data = {}
    for name, sha in ORIGINAL.items():
        raw = (magic_dir / name).read_bytes()
        check(name, raw, sha)
        data[name] = raw.decode("utf-8")
    for name in (CIF, EXT):
        if data[TOP].splitlines().count("include " + Path(name).stem) != 1:
            raise ValueError(f"unexpected include for {name}")
    changed = {
        CIF: patch_cifin(data[CIF]).encode("utf-8"),
        EXT: patch_extract(data[EXT]).encode("utf-8"),
    }
    for name, raw in changed.items():
        check(name, raw, CANDIDATE[name])
    if destination is not None:
        destination.mkdir()
        for name, raw in changed.items():
            with (destination / name).open("xb") as out:
                out.write(raw)
    return changed


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("magic_dir", type=Path, help="gf180mcuD/libs.tech/magic")
    cli.add_argument(
        "output", type=Path, nargs="?", help="new directory, omit to check only"
    )
    args = cli.parse_args()
    try:
        prepare(args.magic_dir, args.output)
    except (ValueError, OSError) as exc:
        cli.error(str(exc))
    for name, sha in ORIGINAL.items():
        print("source", sha, name)
    for name, sha in CANDIDATE.items():
        print("wrote" if args.output else "would write", sha, name)


if __name__ == "__main__":
    main()
