# Magic per-net device regression

A device can have two terminals on one net. Creating two layout records
can separate the device's first tile from its other tiles. This test counts
records created by the device loop in `ResExtractNet` and checks that every
terminal remains available for later connection handling.

## Run offline

Use Python 3 and Clang with two trusted local Magic source trees. From
the toolchain repository root, substitute your checkout paths below.
The first command expects the old behavior at `b8372fb`. The second checks
the fix at `5c7e47f`. Each exits nonzero on a mismatch.

```sh
python3 -B tests/magic-device-once/run.py --baseline ../magic-baseline
python3 -B tests/magic-device-once/run.py ../magic-candidate
```

Expected output

```text
PASS baseline: 2 tied terminals made 2 records (9 cases)
PASS candidate: 2 tied terminals made 1 record (9 cases)
```

Add `--asan` to either command for AddressSanitizer. Set `CLANG` to
select another Clang executable. The test uses the source files on disk
and leaves the checkout untouched.

## Coverage

The runner generates Magic's database header in a temporary directory,
checks the syntax of `resis/ResMain.c`, then compiles its device loop with
the checkout's types and `utils/hash.c`. The mock replaces layout lookup,
device expansion and error reporting, and counts live allocations.

The nine cases cover an empty list, one terminal, two tied terminals, the
same device on another net, interleaved devices sharing model and location,
a failed lookup followed by a retry, all lookups failing, table growth
with 768 terminals on 256 devices, and layer type correction.

This checks record creation and lifetime only. It runs no Magic executable
and makes no assertion about physical connectivity or extracted values.
