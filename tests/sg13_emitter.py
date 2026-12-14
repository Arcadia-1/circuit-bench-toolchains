"""Check the four external terminals of one SG13G2 HBT in a Magic probe."""

import argparse
import math
import re
from pathlib import Path

SIZES = {
    "npn13g2": ("we=70n", "le=0.9u"),
    "npn13g2v": ("we=0.12u", "le=1u"),
    "npn13g2l": ("we=70n", "le=1u"),
}


def check(net, model, mode, expect_open=False):
    """Validate a native single-emitter probe, including split RC nodes."""
    if f"m={mode} " not in net or "technology: ihp-sg13g2" not in net:
        raise ValueError("wrong extraction mode or PDK")
    rows = [
        line.lower().split()
        for line in net.splitlines()
        if line.strip() and not line.lstrip().startswith("*")
    ]
    if (
        not rows
        or rows[0][:2] != [".subckt", "probe"]
        or sorted(rows[0][2:]) != ["b", "c", "e", "s"]
        or rows[-1] != [".ends"]
    ):
        raise ValueError("expected a four-pin probe")
    links = {}
    devices = []
    for row in rows[1:-1]:
        kind = row[0][0]
        if kind == "x":
            devices.append(row)
            continue
        # Magic can mark a capacitor on an isolated landing in the
        # deliberately open probe. Keep both nodes and check its value.
        if expect_open and kind == "c" and row[4:] == [";", "**floating"]:
            row = row[:4]
        if kind not in ("r", "c") or len(row) != 4:
            raise ValueError(f"unexpected record {row}")
        _, a, b, value = row
        number = float(re.sub(r"(meg|[afpnumkg])$", "", value))
        if not math.isfinite(number) or number < 0:
            raise ValueError(f"invalid parasitic {row}")
        if kind == "r":
            links.setdefault(a, set()).add(b)
            links.setdefault(b, set()).add(a)
    if len(devices) != 1 or devices[0][5:] != [model, *SIZES[model]]:
        raise ValueError(f"unexpected HBT or geometry {devices}")

    def network(node):
        seen = set()
        stack = [node]
        while stack:
            current = stack.pop()
            if current not in seen:
                seen.add(current)
                stack.extend(links.get(current, ()))
        return seen

    for pin, node in zip("cbes", devices[0][1:5]):
        reached = network(node) & set("cbes")
        expected = set() if pin == "e" and expect_open else {pin}
        if reached != expected:
            raise ValueError(
                f"{pin} on {node} reaches {sorted(reached)}, expected {sorted(expected)}"
            )
    return " ".join(devices[0])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("deck", type=Path)
    cli.add_argument("model", choices=SIZES)
    cli.add_argument("mode", type=int, choices=(1, 3))
    cli.add_argument("--expect-open", action="store_true")
    args = cli.parse_args()
    print(check(args.deck.read_text(), args.model, args.mode, args.expect_open))
