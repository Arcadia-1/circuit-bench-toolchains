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
