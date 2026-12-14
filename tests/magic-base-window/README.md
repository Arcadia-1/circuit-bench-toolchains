# Magic cross-plane gate window regression

An asymmetric subcircuit can represent a base with a device identifier
connected through a window to a conductor on another plane. This test
checks which tile receives the gate breakpoint and which net owns it.

## Run offline

Use Python 3, Clang and a trusted local Magic source tree containing the
gate window patch. From the toolchain repository root, replace `../magic`
with your checkout path. Set `CLANG` to select a different compiler.

```sh
python3 -B tests/magic-base-window/run.py ../magic
python3 -B tests/magic-base-window/run.py --asan ../magic
```

The second command requires AddressSanitizer. Both commands should print

```text
PASS gate windows, terminal roles, direct gate and SD controls, 48 rejections, 0 live allocations
```

The runner generates the database header in a temporary directory, checks
the syntax of `ResMain.c`, `ResUtils.c` and `ResBasic.c`, and compiles
selected Magic source blocks with synthetic tiles and mock database,
hash and allocation functions. Missing source markers, compiler errors
and failed assertions produce a nonzero exit status.

## Coverage

The cases exercise whole and fractured metal, negative coordinates,
independent and tied gates, a base on a separate net, the direct gate
path and source/drain window constraints. Rejection cases include gaps,
ambiguous windows, incomplete connectivity and interrupted searches.

The test runs no Magic executable. Physical connectivity, substrate
extraction and numerical parasitics require separate validation.
