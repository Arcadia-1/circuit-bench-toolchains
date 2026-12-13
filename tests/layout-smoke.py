"""Run inside the layout image. Exercises stock PDK cells without a schematic."""
from pathlib import Path
import json
import os
import subprocess
import tempfile

import klayout.db as db

PDKS = {
    "sky130A": ("sky130_fd_sc_hd", "sky130_fd_sc_hd__inv_1"),
    "gf180mcuD": ("gf180mcu_fd_sc_mcu7t5v0", "gf180mcu_fd_sc_mcu7t5v0__inv_1"),
    "ihp-sg13g2": ("sg13g2_stdcell", "sg13g2_inv_1"),
}
root = Path(os.environ["PDK_ROOT"])


def run_drc(work, env, stem, expected_code):
    result = subprocess.run(["sak-drc.sh", "-k", "-l", "macro", "-j", "2", "--json",
                             "-w", str(work / (stem + "-drc")), stem + ".gds"],
                            cwd=work, env=env, stdout=subprocess.PIPE, text=True, timeout=600)
    assert result.returncode == expected_code, result.stdout
    return json.loads(result.stdout.splitlines()[-1])


def check(pdk, library, name, work):
    tech = root / pdk
    env = dict(os.environ, PDK=pdk, PDKPATH=str(tech),
               KLAYOUT_PATH=f"/headless/.klayout:{tech}/libs.tech/klayout:{tech}/libs.tech/klayout/tech")
    # Both GF180 variants use the same low-metal inverter geometry from D.
    # The active variant supplies its own DRC rules and Magic technology.
    if pdk.startswith("gf180mcu"):
        env["GF_PDK_OPTION"] = pdk[-1]
    cells = root / "gf180mcuD" if pdk == "gf180mcuA" else tech
    layout = db.Layout()
    layout.read(str(cells / "libs.ref" / library / "gds" / (library + ".gds")))
    inv = layout.cell(name)
    if pdk.startswith("gf180mcu"):
        # Library gates require adjacent well and substrate taps at macro level.
        tie = layout.cell(library + "__filltie")
        inv.insert(db.CellInstArray(tie.cell_index(), db.Trans(round(2.24 / layout.dbu), 0)))
        inv.flatten(False)
    inv.name = "inv"
    inv.write(str(work / "inv.gds"))
    drc = run_drc(work, env, "inv", 0)
    assert drc["status"] == "clean" and drc["total"] == 0 and drc["reports"], drc
    subprocess.run(["sak-pex.sh", "-m", "3", "-c", "0.01", "-t", "1000", "-r", "100", "-y", "0",
                    "-w", str(work / "rc"), "inv.gds"], cwd=work, env=env, check=True, timeout=600)
    net = (work / "rc/inv.pex.spice").read_text()
    assert "technology: " + pdk in net and ".subckt inv " in net
    counts = [sum(line.startswith(k) for line in net.splitlines()) for k in "XRC"]
    assert all(counts), counts
    print(pdk, "macro DRC clean, devices/R/C", counts, flush=True)

    if pdk == "gf180mcuA":
        # An undersized slot 2 um from the expanded M2/FuseTop exclusion.
        # MSLOT2.9 specifically exercises the A-only bottom plate correction.
        inv.shapes(layout.layer(36, 0)).insert(db.DBox(10, 10, 20, 20))
        inv.shapes(layout.layer(75, 0)).insert(db.DBox(12, 12, 18, 18))
        inv.shapes(layout.layer(36, 3)).insert(db.DBox(25, 10, 26, 11))
        inv.name = "bad"
        inv.write(str(work / "bad.gds"))
        bad = run_drc(work, env, "bad", 1)
        rules = {r["rule"] for report in bad["reports"] for r in report["rules"] if r["count"]}
        assert bad["status"] == "findings" and {"MSLOT2.2", "MSLOT2.3", "MSLOT2.9"} <= rules, bad
        print(pdk, "slot violations detected", sorted(rules), flush=True)


PDKS["gf180mcuA"] = PDKS["gf180mcuD"]
for pdk, (library, name) in PDKS.items():
    with tempfile.TemporaryDirectory() as tmp:
        check(pdk, library, name, Path(tmp))
