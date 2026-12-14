"""Generate flattened public GF180 BJT controls with a single label per M1 island."""

import argparse
import hashlib
from pathlib import Path

from klayout import db

# cells/klayout/pymacros/cells/bjt at 84d7b62dc6fb5809ba8db99e76f70d49a7488981
SOURCES = {
    "npn_00p54x02p00": "5279a66ea8a77dbbe2aa732da856bc6b2dba4956",
    "npn_00p54x04p00": "70b3ba586ff947c115a0f349dd2ca3cdb685e34a",
    "npn_00p54x08p00": "33c74d3fbadcf8da43eeb05b4b826b808a3db26f",
    "npn_00p54x16p00": "15c9806720128e24dc1c651e82a3460fcc7719db",
    "npn_05p00x05p00": "95e00228a3fa8ded0b6ec4153c6ab139d6dc8487",
    "npn_10p00x10p00": "bcd85abe6a8301a5f60bc1073d83a7a47e44726a",
    "pnp_05p00x00p42": "07ccb760d34dfc4d0421750ce9a369243d7a001a",
    "pnp_05p00x05p00": "201b44f89ac8f5d6e1ff37b813d42411ed900030",
    "pnp_10p00x00p42": "341b9b6e2c0dc7d4f52bc3458bc0567071bcdeaa",
    "pnp_10p00x10p00": "96c8a187dd2ce6359ea58e0387b2df8961178943",
}


def write_probe(src, dest):
    raw = src.read_bytes()
    digest = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    model = src.stem
    if SOURCES[model] != digest:
        raise ValueError(f"{src.name} Git blob mismatch: {digest}")
    layout = db.Layout()
    layout.read(str(src))
    cell = layout.top_cell()
    if cell.name != model or layout.dbu != 0.001:
        raise ValueError(model)
    pins = layout.layer(34, 10)
    layers = list(db.Region(cell.begin_shapes_rec(layout.layer(34, 0))).merged().each())
    roles = "CBES" if model.startswith("npn") else "CBE"
    by_role = {}
    for s in cell.shapes(pins).each():
        if s.is_text():
            label = s.text
            role = label.string.split("_")[-1]
            p = db.Point(label.x, label.y)
            (idx,) = [i for i, piece in enumerate(layers) if piece.inside(p)]
            if by_role.setdefault(role, (idx, p))[0] != idx:
                raise ValueError(f"{model}: {role} spans multiple islands")
    if (
        set(by_role) != set(roles)
        or {i for i, _ in by_role.values()} != set(range(len(roles)))
        or len(layers) != len(roles)
    ):
        raise ValueError(f"{model}: invalid M1 label map")
    for unit in layout.each_cell():
        for layer in layout.layer_indexes():
            unit.shapes(layer).clear(db.Shapes.STexts)
    cell.flatten(True)
    cell.name = "probe"
    for role in roles:
        _, p = by_role[role]
        cell.shapes(pins).insert(db.Text(role.lower(), db.Trans(p.x, p.y)))
    opts = db.SaveLayoutOptions()
    opts.gds2_write_timestamps = False
    dest.parent.mkdir()
    layout.write(str(dest), opts)
    return hashlib.sha256(dest.read_bytes()).hexdigest()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    cli.add_argument(
        "--library",
        type=Path,
        default=Path("/foss/pdks/gf180mcuD/libs.ref/gf180mcu_fd_pr/gds"),
    )
    args = cli.parse_args()
    args.output.mkdir()
    for name in SOURCES:
        path = args.output / name / "probe.gds"
        print(
            write_probe(args.library / (name + ".gds"), path),
            path.relative_to(args.output),
            sep="  ",
        )
