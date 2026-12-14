# Circuit-Bench Toolchains

[![Images on GHCR](https://img.shields.io/badge/images-ghcr.io%2Farcadia--1-2496ED?logo=docker&logoColor=white)](https://github.com/orgs/Arcadia-1/packages?repo_name=circuit-bench-toolchains)
[![ngspice 47](https://img.shields.io/badge/ngspice-47-blue)](https://ngspice.sourceforge.io/)
[![Xyce 7.10.0](https://img.shields.io/badge/Xyce-7.10.0-blue)](https://github.com/Xyce/Xyce)
[![VACASK 0.3.4](https://img.shields.io/badge/VACASK-0.3.4-blue)](https://codeberg.org/arpadbuermen/VACASK)
[![PDKs](https://img.shields.io/badge/PDKs-Sky130%20%7C%20GF180%20%7C%20IHP%20SG13G2-2ea44f)](docs/analog.md)
[![Publish ngspice](https://github.com/Arcadia-1/circuit-bench-toolchains/actions/workflows/publish-images.yml/badge.svg)](https://github.com/Arcadia-1/circuit-bench-toolchains/actions/workflows/publish-images.yml)

Pinned Docker images with the simulators and open PDKs that Circuit-Bench
tasks run on. Pick the image for your simulator and PDK; it contains
everything. The images carry no benchmark checker or scoring code.

## Analog

`ghcr.io/arcadia-1/circuit-bench-<name>`

| PDK | ngspice 47 | Xyce 7.10.0 | VACASK 0.3.4 |
| --- | --- | --- | --- |
| Sky130 | `sky130-ngspice:3.0.0` | — | — |
| GF180MCU | `gf180-ngspice:2.0.0` | `gf180-xyce:2.0.0` | `gf180-vacask:2.0.0` |
| IHP SG13G2 | `ihp-sg13g2-ngspice:2.1.0` (ngspice 46) | `ihp-sg13g2-xyce:2.0.0` | `ihp-sg13g2-vacask:1.0.0` |

PDK snapshots: Sky130 and GF180MCU open_pdks `e7a6777` (2026-11-12); IHP
SG13G2 `e73adb4` (2026-11-10), except the VACASK image, which stays on
`0dedf26` (2026-09-15) because VACASK 0.3.4 cannot convert later IHP models.
The IHP ngspice image to use is `2.1.0`, ngspice 46 with IHP `e73adb4`:
ngspice 47 (`2.0.0`) fails to converge on IHP HBT circuits that ngspice 46
simulates (see `validation/ngspice47-pdk-2026-11-15.md`).
Sky130 and GF180 ngspice images are amd64 + arm64; the rest are amd64.
Simulator-only bases: `ngspice:3.0.0`, `xyce:1.0.0`, `vacask:1.0.0`.
Earlier tags (ngspice 46, older PDKs) stay published; see `images.lock.json`.

## Digital

| Image | Use |
| --- | --- |
| `orfs-verilator-coverage:1.0.0` | RTL-to-GDS (full ORFS) and Verilator coverage |
| `openroad-asap7:1.0.0` | existing ASAP7 synthesis and STA tasks |

## Use

```bash
docker run --rm -v "$PWD:/work" -w /work \
  ghcr.io/arcadia-1/circuit-bench-sky130-ngspice:3.0.0 ngspice -b deck.spice
```

In task Dockerfiles, pin the digest from [`images.lock.json`](images.lock.json).

## Versions

Tags never change and there is no `latest`. Each tag fixes the simulator
version and PDK snapshot. When ngspice, Xyce, VACASK or a PDK releases a new
version, it gets a new tag; old tags stay, so existing tasks are unaffected
until they are moved and re-validated on purpose.

More: [analog notes](docs/analog.md) · [digital notes](docs/digital.md) ·
[maintaining](docs/maintainers.md) · [third-party licenses](THIRD_PARTY.md) ·
[validation records](validation/)

## Physical extraction (preview)

Build the amd64 `docker/layout.Dockerfile` with BuildKit. It pins
[IIC-OSIC-TOOLS 2026.12](https://github.com/iic-jku/IIC-OSIC-TOOLS/blob/2026.12/RELEASE_NOTES.md)
by digest. The GF180MCU A technology comes from the same open_pdks
snapshot (`18519922`) as the bundled GF180MCU D and Sky130A technologies.
The image also includes IHP SG13G2.
This image provides KLayout macro DRC and Magic full-RC extraction via
`sak-drc.sh` and `sak-pex.sh`. Electrical grading uses the separate
simulator images above. No benchmark solutions or graders are included.

```sh
docker build --platform linux/amd64 -f docker/layout.Dockerfile -t circuit-bench-layout:preview .
docker run --rm --network none -v "$PWD/tests/layout-smoke.py:/smoke.py:ro" circuit-bench-layout:preview python3 /smoke.py
```

The smoke test exercises macro DRC and full-RC extraction on all four
technology variants. The two GF180 variants share one inverter and tap
geometry from the D library. Each uses its own rules and extraction deck.

The unmodified GF180A slotting deck references M4 on a three-metal stack
and aborts even on an inverter. The recipe checks the source file hash
and uses the M2 bottom plate defined by `mim_a.rb` in that variant only.
The smoke test requires a nearby M2 slot to trigger MSLOT2.9 as well as
the minimum width and length violations. The D rules remain unchanged.

These checks cover library cells. RF electromagnetic extraction and foundry
signoff are outside their scope. The preview has no published GHCR digest.

### SG13G2 emitter diagnostic

The optional [worker overlay](docker/layout-sg13g2.Dockerfile) adds one
Magic connectivity rule for the ordinary `npn13G2`. The [IHP LVS
deck](https://github.com/iic-jku/IHP-Open-PDK/blob/141fa84d3efdc1e6e65236e1896f7f1b0ed2bc02/ihp-sg13g2/libs.tech/klayout/tech/lvs/rule_decks/bjt_connections.lvs#L33-L42)
connects the emitter window directly to Metal1. Magic recognizes this
window as `gec` but leaves it isolated. The patch checks the technology,
import and extraction file hashes before adding the overlap rule. It
does not add contacts to the layout or change the L/V device definitions.

Use an existing local amd64 December layout image and a distinct candidate
tag on the worker. Keep the original image until the comparisons pass.

```sh
docker build --network none --platform linux/amd64 --build-arg LAYOUT_BASE=circuit-bench-layout:preview \
  -t circuit-bench-layout:sg13-emitter-test - < docker/layout-sg13g2.Dockerfile
python3 tests/test_sg13_emitter.py
python3 tests/sg13_emitter.py probe.pex.spice npn13g2 3
```

For a single-device `probe` with C, B, E and S labels, compare modes 1
and 3 on both images. Check a deliberately open emitter with
`--expect-open` and the native L/V variants with `npn13g2l` and
`npn13g2v`. Check the terminal paths through resistors only. Keep
the raw decks and DRC reports. Full RC behavior on loaded nets still
requires validation before promotion.

### Magic terminal lookup comparison

[Magic #610](https://github.com/RTimothyEdwards/magic/issues/610) includes
a six-layout reproducer for distributed SG13G2 emitter and collector
buses. The [diagnostic recipe](docker/layout-magic-taps.Dockerfile)
rebuilds both the 8.3.715 control and the [candidate](https://github.com/Arcadia-1/magic/commit/20b9a90b50eda476b4d28ff9d3a1107cae5abb4f)
with the same compiler settings. It replaces only the Tcl extension in
two disposable images. No production tag or PDK changes.

Use the local amd64 Docker builder with the same previously built
emitter overlay for both variants. The build needs access to Ubuntu
packages and the public, checksum-pinned source archives. Keep
the build log and both extension hashes.

```sh
set -eu
base=circuit-bench-layout:sg13-emitter-test
docker image inspect "$base" --format '{{.Id}}'
for v in control candidate; do
  tag="circuit-bench-layout:magic-taps-$v"
  docker build --platform linux/amd64 --progress plain --pull=false \
    --build-arg LAYOUT_BASE="$base" --build-arg VARIANT="$v" \
    -t "$tag" - < docker/layout-magic-taps.Dockerfile
  docker run --rm --pull never --network none --entrypoint sha256sum \
    "$tag" /foss/tools/magic/lib/magic/tcl/tclmagic.so
done
```

On the worker run the same layouts and extraction commands in both
images offline. First reproduce the two clean MOS controls and the
internal-net failures with the rebuilt control. Then compare each HBT
tap, both MOS endpoints, orphan links, signed capacitances and terminal
warnings. A port that hides an orphan warning can still leave all taps
on one node. Check substrate warnings separately. The candidate only
addresses cross-plane lookup after a miss on the initial device tile.
Traversal of a recorded terminal is a separate condition to verify.

### SG13G2 emitter window experiment

In the [first comparison](https://github.com/RTimothyEdwards/magic/issues/610#issuecomment-7698856984),
the two collector cases each acquired four distinct taps. Both emitter
cases still reported four missing terminals. Each of those cases also
reported four unvisited terminal tiles. The substrate warnings remained.

The [window variant](https://github.com/Arcadia-1/magic/commit/b8372fb5f9cfb941c73635a06f0645480720d16c)
tests whether a non-contact emitter window should be registered on the
directly connected conductor that covers it. This only applies after
the original search missed the first asymmetric terminal. The variant
requires one other connected plane, a single enclosing conductive tile,
and positive sheet resistance on that tile. The breakpoint remains
inside the overlap between the device and the window.

Use the same base and build command above with `v=window`. Retain the
existing `candidate` build as the comparison. Run the same six layouts
and add a negative control that removes just the vias to one emitter.
The disconnected emitter must stay isolated in both extraction modes.
Check every other bus tap and both MOS endpoints. Report device counts,
resistance paths, signed capacitances, and substrate messages separately.
This optional experiment does not change the default image.

### Magic devices with tied terminals

The [window experiment](https://github.com/RTimothyEdwards/magic/issues/610#issuecomment-7699498224)
separated four emitter taps and preserved a deliberately open emitter
on the loaded probes. On a net shared by two terminals of one device,
the terminal list can also schedule that device for layout preparation
twice. Replacing the owner on the initial tile leaves other tiles
associated with the first record.

The optional [once variant](https://github.com/Arcadia-1/magic/commit/5c7e47fca2e9c87ef7e3621fbb80b8b5a4f0b08f)
retains the window change and indexes successful device lookups by
identity within each net. Each terminal remains available for connection
fixup. Different devices at the same location retain separate records.
The [offline test](tests/magic-device-once/) exercises the registration
loop without running layout extraction.

Use the same Docker command with `v=once` and retain the previous
`window` image for comparison. Check the original independent taps,
the open control, diode-connected devices and emitters sharing a net
with their substrate. Count distinct warning locations as well as lines.
Confirm device identities, terminal connectivity, resistor paths and
signed capacitances separately. This change does not implement substrate
contact handling or qualify a new production image.

The experimental [base-window variant](https://github.com/Arcadia-1/magic/commit/758e26b45f0f81c77a72ccf043a1688415b9e815)
builds on `once`. A base can reach a metal conductor through a contact
window on another plane. The patch places the gate breakpoint on the
conductor when the connection and terminal role are unambiguous.
The [offline tests](tests/magic-base-window/) exercise the callbacks
with synthetic tiles. Physical validation is pending.

Use the command above with `v=base-window`. Compare against `once` on
independent, tied and deliberately open base routes. Trace paths from
each base and collector to its intended load, excluding artificial
shorts. Record orphaned nodes, substrate warnings and negative
capacitances even if terminal connectivity improves. Keep this
comparison separate from the stock image.

### GF180D collector diagnostic

In [open_pdks 18519922](https://github.com/fossi-foundation/open-pdks/tree/18519922fbe66f4bb44388c662ab9bb1daa19f53/gf180mcu/magic),
the NPN collector uses a terminal on the deep well plane. The collector
tap is on active and Metal1. On loaded NPNs, inspect Magic's orphaned
node warnings alongside negative capacitances. [Magic 8.3.715](https://github.com/RTimothyEdwards/magic/blob/8.3.715/resis/ResPrint.c#L277-L405)
can attach an orphan to an arbitrary subnode and subtract the original
lumped capacitance there.

This experiment tests whether the collector can be reached on the well
plane. Inside an NPN marker, it represents the implicit well outside
PWELL, bounded by the inset deep well. The deep well remains. All six
NPN models share the terminal declaration. The script verifies the three
source hashes and both output hashes, writing only to a new directory.
The hashes come from the D-variant preprocessor output. Report any
installed-file mismatch before attempting a build.

```sh
export NPN_MAGIC=/foss/pdks/gf180mcuD/libs.tech/magic
python3 tests/test_gf180_npn.py
python3 docker/gf180_npn.py "$NPN_MAGIC" /tmp/gf180-npn-candidate
```

Only use the generated fragments in a disposable worker image. Compare
unloaded and loaded devices with the original under identical settings.
Review substrate identity, terminal isolation, model selection, well
resistance and capacitance independently. The 5 and 10 µm probes alone
cannot qualify the other four geometries. Do not use this experimental
mapping for grading. The default recipe is unchanged.

#### GF180 single-device controls

The [upstream proposal](https://github.com/fossi-foundation/open-pdks/pull/608)
restored base isolation in the two square NPN test arrays. The isolated
arrays still reported VSUBS separately from the substrate pad. Loaded
arrays still produced substrate warnings. These are open investigations.

[Generate controls](tests/gf180_cells.py) from the
[public primitive library](https://github.com/fossi-foundation/globalfoundries-pdk-libs-gf180mcu_fd_pr/tree/84d7b62dc6fb5809ba8db99e76f70d49a7488981/cells/klayout/pymacros/cells/bjt)
with KLayout 0.30.14. The generator checks Git blob IDs, maps each role to
one Metal1 island, removes all nested labels and adds one port per role.
It keeps the original polygons. For a geometry-only check, pass the GDS
directory as LIBRARY.

```sh
dir=$(mktemp -d)
python3 -B tests/gf180_cells.py --library "$LIBRARY" "$dir/probes"
(cd "$dir/probes" && sha256sum -c "$OLDPWD/tests/gf180_cells.sha256")
```

The assigned worker runs the following in separate clean working
directories in the original and candidate GF180D images, with the
tests directory mounted read-only at /tests. Pass the appropriate
variant as the only argument.

```sh
bash /tests/gf180_cells_worker.sh "$variant"
```

Inspect the six NPNs (C/B/E/S) and four PNPs (C/B/E) individually.
Compare mode 1 and mode 3 after following each terminal through wire
resistance. Check for a base short to S or an independent VSUBS. Keep
the full logs including failed DRC reports and the original signed
parasitics. This runner records diagnostics and does not certify a PDK.
