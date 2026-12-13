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


def check(pdk, library, name, work):
    tech = root / pdk
    env = dict(os.environ, PDK=pdk, PDKPATH=str(tech),
               KLAYOUT_PATH=f"/headless/.klayout:{tech}/libs.tech/klayout:{tech}/libs.tech/klayout/tech")
    layout = db.Layout()
    layout.read(str(tech / "libs.ref" / library / "gds" / (library + ".gds")))
    inv = layout.cell(name)
    if pdk == "gf180mcuD":
        # Library gates require adjacent well and substrate taps at macro level.
        tie = layout.cell(library + "__filltie")
        inv.insert(db.CellInstArray(tie.cell_index(), db.Trans(round(2.24 / layout.dbu), 0)))
        inv.flatten(False)
    inv.name = "inv"
    inv.write(str(work / "inv.gds"))
    result = subprocess.run(["sak-drc.sh", "-k", "-l", "macro", "-j", "2", "--json",
                             "-w", str(work / "drc"), "inv.gds"],
                            cwd=work, env=env, check=True, stdout=subprocess.PIPE, text=True, timeout=600)
    drc = json.loads(result.stdout.splitlines()[-1])
    assert drc["status"] == "clean" and drc["total"] == 0 and drc["reports"], drc
    subprocess.run(["sak-pex.sh", "-m", "3", "-t", "1000", "-r", "100", "-y", "0",
                    "-w", str(work / "rc"), "inv.gds"], cwd=work, env=env, check=True, timeout=600)
    net = (work / "rc/inv.pex.spice").read_text()
    assert "technology: " + pdk in net and ".subckt inv " in net
    counts = [sum(line.startswith(k) for line in net.splitlines()) for k in "XRC"]
    assert all(counts), counts
    print(pdk, "macro DRC clean, devices/R/C", counts, flush=True)


for pdk, (library, name) in PDKS.items():
    with tempfile.TemporaryDirectory() as tmp:
        check(pdk, library, name, Path(tmp))

# A has no stock cell library installed. Verify the correct technology loads.
tech = root / "gf180mcuA/libs.tech"
assert (tech / "klayout/tech/drc/gf180mcu.drc").is_file()
result = subprocess.run(["magic", "-dnull", "-noconsole", "-rcfile", str(tech / "magic/gf180mcuA.magicrc")],
                        input='puts "loaded=[tech name]"\nquit -noprompt\n', capture_output=True,
                        text=True, timeout=60, check=True)
assert "loaded=gf180mcuA" in result.stdout, result
print("gf180mcuA technology loaded")
