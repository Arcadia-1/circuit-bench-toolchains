#!/usr/bin/env bash
# Run inside a fresh GF180D diagnostic container. $1 selects the expected rules.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
export PDK=gf180mcuD PDK_ROOT=/foss/pdks GF_PDK_OPTION=D
export PDKPATH="$PDK_ROOT/$PDK"
k="$PDKPATH/libs.tech/klayout"
export KLAYOUT_PATH="/headless/.klayout:$k:$k/tech"
case "${1:-}" in
    original)
        cif=bd67a724d00863c92df1d877622121ee4c9a76aaffe27457ca2f9a561031db24
        ext=4909f7d395f1f5e9fc0c74449d625815d285e7419b82ba46467a5ed400c0ec14 ;;
    candidate)
        cif=d1e98d27d3a04f8153fa7d0961d578e1e26cf13f93df7c7938562b09454da302
        ext=35ab2cd0d53940290c6eefad7a636f067114f9ee7ab5709c29a2882958fc05a2 ;;
    *) echo 'Expected original or candidate' >&2; exit 2 ;;
esac
(cd "$PDKPATH/libs.tech/magic" && sha256sum -c -) <<HASH
40a435021f56e60937f83964de16fbe3466619fd03f7025db1636c6c51e02314  gf180mcuD.tech
$cif  gf180mcuD-cifin.tech
$ext  gf180mcuD-extract.tech
HASH
python3 -B "$here/gf180_cells.py" probes
cd probes
sha256sum -c "$here/gf180_cells.sha256"
review=0
for name in npn_* pnp_*; do
    echo "=== $1 $name ==="
    cd "$name"
    if ! timeout 600 sak-drc.sh -k -l macro -j 4 --json -w "$PWD/drc" probe.gds > drc.stdout 2> drc.stderr ||
       ! python3 -B - <<'PY'
import json
from pathlib import Path
r = json.loads(Path("drc.stdout").read_text().strip().splitlines()[-1])
ok = r["status"] == "clean" and r["total"] == r["waived"] == 0 and r["reports"]
ok = ok and all(x["engine"] == "klayout" and x["total"] == x["waived"] == 0 for x in r["reports"])
raise SystemExit(int(not ok))
PY
    then
        echo "REVIEW $name DRC"
        review=1
        cd ..
        continue
    fi
    for mode in 1 3; do
        d=m$mode
        echo "=== $name $d ==="
        net=$d/probe.pex.spice
        log=$d/probe.pex.log
        if ! timeout 600 sak-pex.sh -m "$mode" -c 0.01 -t 1000 -r 100 -y 0 -w "$PWD/$d" probe.gds > "$d.stdout" 2> "$d.stderr" ||
           ! grep -q "m=$mode " "$net" || ! grep -q 'technology: gf180mcuD' "$net" ||
           ! grep -q 'exttospice finished' "$log"; then
            echo "REVIEW $name $d incomplete"
            review=1
            continue
        fi
        grep -iE '^([.]subckt|X|[+]|R)' "$net" || true
        if [[ $(grep -ic '^X' "$net") != 1 ]] || ! grep -iEq "^X.* $name([[:space:]]|$)" "$net"; then
            echo "REVIEW $name $d device count or model"
            review=1
        fi
        if grep -iE 'Orphaned node|not visited!|Missing .*connection|Bad Device Location|^Error:' "$log"; then review=1; fi
        if grep -iE '^C[^ ]+[[:space:]]+[^ ]+[[:space:]]+[^ ]+[[:space:]]+-' "$net"; then review=1; fi
    done
    cd ..
done
echo 'Diagnostics only. Inspect all device pins and compare the original and candidate outputs.'
exit "$review"
