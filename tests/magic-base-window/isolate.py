"""Copy selected source blocks into temporary includes for cases.c."""


def extract_callbacks(resis, out):
    sources = {
        name: (resis / name).read_text(encoding="utf-8")
        for name in ("ResUtils.c", "ResMain.c", "ResBasic.c", "ResRex.c")
    }

    def block(name, first, last=None):
        # Magic closes the selected file-scope functions at column zero.
        source = sources[name]
        if source.count(first) != 1:
            raise ValueError(f"{name}: expected one occurrence of {first!r}")
        start = source.index(first)
        if last is None:
            end = source.find("\n}\n", start)
            if end < 0:
                raise ValueError(f"{name}: missing closing brace after {first!r}")
            end += 2
        else:
            if source.count(last, start) != 1:
                raise ValueError(
                    f"{name}: expected one boundary {last!r} after {first!r}"
                )
            end = source.index(last, start)
        return source[start:end].rstrip() + "\n"

    def emit(filename, *blocks):
        (out / filename).write_text("\n".join(blocks), encoding="utf-8")

    emit("headers.inc", block("ResUtils.c", "#include <stdio.h>", "/*\n * resIsTermType"))
    emit(
        "callbacks.inc",
        block(
            "ResUtils.c",
            "/* Client data for resRecordDevTerm",
            "static void\nresRecordGateWindow",
        ),
        block("ResUtils.c", "static void\nresRecordGateWindow"),
        block("ResRex.c", "void InitializeResNode("),
        block("ResRex.c", "void\nResNewBreak("),
        block("ResUtils.c", "void\nResAddToQueue("),
        block("ResBasic.c", "static void\nresGateBreak"),
    )
    emit(
        "initgate.inc",
        block("ResMain.c", "thisDev->gateNet =", "thisDev->overlap = 0;"),
    )
    emit(
        "schedule.inc",
        block("ResUtils.c", "if (TileList->gateNet)", "TTMaskZero(&subMask)"),
    )
    emit(
        "dispatch.inc",
        block(
            "ResBasic.c",
            "he = HashLookOnly(devNodeTable,",
            "tstructs->ri_status |= RES_TILE_DONE",
        ),
    )
    emit(
        "direct.inc",
        block(
            "ResBasic.c",
            "if (TTMaskHasType(&(ExtCurStyle->exts_deviceMask), t1))",
            "/* Process all the contact points */",
        ),
    )
