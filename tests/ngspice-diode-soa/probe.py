"""Small worker-only ngspice 47 diode SOA controls. No PDK or design inputs."""

import argparse
import json
import math
import re
import subprocess
from pathlib import Path

# V(anode), model parameters. The reverse bias uses the same range as a well probe.
CASES = {
    "reverse": (-5, "is=1e-20 n=10 fv_max=0.4 bv_max=5.5"),
    "zero": (-5, "is=1e-20 n=10 fv_max=0.4 bv_max=5.5 rs=0"),
    "series": (-5, "is=1e-20 n=10 fv_max=0.4 bv_max=5.5 rs=1"),
    "reverse_limit": (-6, "is=1e-20 n=10 fv_max=0.4 bv_max=5.5"),
    "forward_limit": (0.55, "is=1e-20 n=10 fv_max=0.4 bv_max=5.5"),
    "power": (0.55, "is=1e-12 n=1 pd_max=1e-6"),
    "series_power": (0.55, "is=1e-12 n=1 pd_max=1e-6 rs=100"),
}


def deck(name):
    voltage, model = CASES[name]
    return f"""Diode SOA check - {name}
.option warn=1 maxwarns=8
Vtest a 0 {voltage}
Dtest a 0 probe
.model probe d {model}
.control
op
echo OPERATING_POINT $&v(a) $&i(vtest)
quit
.endc
.end
"""


def inspect(name, mode, log):
    failures = []
    points = re.findall(r"^OPERATING_POINT\s+(\S+)\s+(\S+)", log, re.MULTILINE)
    if len(points) != 1 or not all(math.isfinite(float(x)) for x in points[0]):
        failures.append("missing or invalid operating point")
    elif not math.isclose(float(points[0][0]), CASES[name][0], abs_tol=1e-8):
        failures.append("wrong stimulus voltage")
    limits = re.findall(r"has exceeded\s+(\w+)=", log.lower())
    powers = [float(p) for p in re.findall(r"\bPd=(\S+) W", log, re.IGNORECASE)]
    expected = set()
    if name == "forward_limit":
        expected.add("fv_max")
    if name == "reverse_limit":
        expected.add("bv_max")
    stock_bug = mode == "stock" and name not in ("series", "series_power")
    if name.endswith("power") or stock_bug:
        expected.add("pd_max")
    if set(limits) != expected:
        failures.append(f"expected {sorted(expected)}, observed {sorted(set(limits))}")
    if stock_bug:
        if not powers or not all(math.isinf(p) for p in powers):
            failures.append("stock issue not reproduced")
    elif name.endswith("power"):
        if not powers or not all(math.isfinite(p) and p > 1e-6 for p in powers):
            failures.append("missing finite over-power warning")
        elif len(points) == 1:
            # Include the I²R term. A junction-only calculation fails this for rs=100.
            expected_w = abs(float(points[0][0]) * float(points[0][1]))
            if not math.isclose(powers[-1], expected_w, rel_tol=0.002):
                failures.append("reported power differs from terminal power")
    elif powers:
        failures.append("unexpected power warning")
    if re.search(
        r"(?im)^\s*(?:fatal|error)|unknown parameter|unrecognized parameter", log
    ):
        failures.append("simulator error or unrecognized model option")
    return {"case": name, "point": points, "warnings": limits, "errors": failures}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=["stock", "candidate"])
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    args.output.mkdir()
    version = subprocess.check_output(["ngspice", "--version"], text=True, timeout=10)
    if "ngspice-47" not in version:
        raise ValueError("expected ngspice 47")
    (args.output / "version.txt").write_text(version)
    results = []
    for name in CASES:
        path = args.output / f"{name}.cir"
        path.write_text(deck(name))
        run = subprocess.run(
            ["ngspice", "-n", "-b", path.name],
            cwd=args.output,
            check=False,
            timeout=30,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        path.with_suffix(".log").write_text(run.stdout)
        row = inspect(name, args.mode, run.stdout)
        row["rc"] = run.returncode
        print(json.dumps(row), flush=True)
        results.append(row)
    (args.output / "results.json").write_text(json.dumps(results, indent=2) + "\n")
    return int(any(row["errors"] or row["rc"] for row in results))


if __name__ == "__main__":
    raise SystemExit(main())
