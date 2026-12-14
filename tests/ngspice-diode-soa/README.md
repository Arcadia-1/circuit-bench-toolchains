# ngspice 47 diode SOA regression

The diode setup uses zero conductance when the model has no series
resistor. In [DIOsoaCheck](https://sourceforge.net/p/ngspice/ngspice/ci/a80f6e3e95d51534905b1f23410a951802666656/tree/src/spicelib/devices/dio/diosoachk.c#l72),
dividing squared current by that zero can produce a spurious infinite
power warning at a legal bias. The candidate skips the series loss
only when the conductance is zero. It preserves signed junction power,
the absolute value of the sum, voltage limits and temperature derating.
It does not add a resistor or change the device equations.

The [recipe generator](../../docker/ngspice-diode-soa.py) checks the
stock recipe digest. It applies [one source patch](../../docker/ngspice-diode-soa.patch)
after the original tarball checksum check. The generated Dockerfile SHA-256
is `9b0fc756a7b72b6ee8b83315b1aa91a06c4bfb81941135a2fd3a91d5ced1d933`.
The standard recipe, publication workflow and image pins remain unchanged.

## Results

The [seven-case report](report.md) includes a standalone reproducer and
observed DC results. The [signed diff](upstream.patch) includes source
context for review. It makes the same change as the build recipe patch.
The two patches are alternatives. Apply only one.

## Offline check

From the repository root, run `python3 -B tests/ngspice-diode-soa/test_probe.py`
to test the log reader on synthetic text.

## Worker comparison

Use a fresh directory, build the two local images once, and run the
same PDK-free seven cases in each. No image publication is needed.
Run the following on the assigned worker from the toolchain checkout.

```bash
set -euo pipefail
out=$(mktemp -d)
echo "$out"
python3 -B docker/ngspice-diode-soa.py > "$out/candidate.Dockerfile"
sha256sum "$out/candidate.Dockerfile"
docker build -f docker/ngspice.Dockerfile -t local/diode-soa:stock .
docker build -f "$out/candidate.Dockerfile" -t local/diode-soa:candidate .
failed=0
for variant in stock candidate; do
    image="local/diode-soa:$variant"
    docker image inspect -f '{{.Id}}' "$image"
    docker run --rm --network none --cpus 1 --memory 1g \
        --user "$(id -u):$(id -g)" -w /out \
        -v "$PWD/tests/ngspice-diode-soa:/src:ro" -v "$out:/out" \
        "$image" python3 -B /src/probe.py "$variant" "/out/$variant" || failed=1
done
diff -u "$out/stock/reverse.cir" "$out/candidate/reverse.cir"
exit "$failed"
```

The runner limits each call to 30 s and keeps inputs, logs, version
and results. Return the image IDs, build logs, elapsed time and both
output trees even on failure. Compare the operating points between
images. A stock mismatch means the defect needs further investigation.

| Case | Stock expectation | Candidate expectation |
|---|---|---|
| Reverse bias at −5 V, omitted or zero RS | Infinite power warning | No warning |
| Reverse bias at −5 V, RS = 1 Ω | No warning | No warning |
| −6 V or +0.55 V with a 5.5 V reverse or 0.4 V forward limit | Voltage warning and infinite power | Voltage warning only |
| 1 µW limit, forward bias, RS omitted | Infinite power | Finite excess power |
| Same limit with 100 Ω | Finite excess power | Same finite excess power |

The finite-power controls compare the last reported power to the
absolute terminal voltage times current. The comparison allows 0.2%
for printed precision. This experiment does not establish how much
time a larger circuit spends in SOA checks.
