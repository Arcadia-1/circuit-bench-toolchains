# Diode SOA check reports infinite power when RS is omitted or zero

With SOA warnings enabled, ngspice-47 reports `Pd=inf` for a reverse-biased diode at −5 V. Its terminal power is only 25 pW. The model has no series resistance and specifies no power limit.

## Reproduction

Save as `reverse.cir` and run `ngspice -n -b reverse.cir`. This example uses the built-in diode model and requires no PDK.

```spice
Diode SOA check - reverse
.option warn=1 maxwarns=8
Vtest a 0 -5
Dtest a 0 probe
.model probe d is=1e-20 n=10 fv_max=0.4 bv_max=5.5
.control
op
echo OPERATING_POINT $&v(a) $&i(vtest)
quit
.endc
.end
```

The unmodified release prints the following lines.

```text
Instance: dtest Model: probe Pd=inf W at Vd=-5 V has exceeded Pd_max=1e+99 W
OPERATING_POINT -5 5E-12
```

At −5 V, the diode is within its 5.5 V reverse limit. As expected, the patch removes the power warning and leaves the operating point unchanged.

```text
OPERATING_POINT -5 5E-12
```

## Cause and fix

For an absent or zero `RS` in the default configuration, `DIOsetup` sets the series conductance to zero. `DIOsoaCheck` unconditionally adds the series loss `I² / DIOtConductance` to the junction power. This divides by zero. The [proposed patch](upstream.patch) keeps the signed junction power, adds the series loss only when the conductance is nonzero, and takes the absolute value of the sum. It changes only the SOA check.

## DC results

Both builds used the ngspice-47 release source on Debian 12 (Bookworm), Linux x86-64. Each of the seven inputs was run once per build. All runs exited with status 0. The printed voltage and current matched exactly between builds for each input.

The first five rows use the model above. For the last two, replace its parameters with `is=1e-12 n=1 pd_max=1e-6`. Set the source voltage and append `rs` as indicated. Power values in the warning columns are in watts.

| Case | Vtest (V) | RS (Ω) | I(Vtest) (A), both builds | Original warnings | Patched warnings |
| --- | ---: | ---: | ---: | --- | --- |
| Reverse bias | −5 | omitted | 5E-12 | Pd=inf | None |
| Explicit zero | −5 | 0 | 5E-12 | Pd=inf | None |
| Series resistance | −5 | 1 | 5.00044E-12 | None | None |
| Reverse voltage limit | −6 | omitted | 6E-12 | Bv_max, Pd=inf | Bv_max |
| Forward voltage limit | 0.55 | omitted | −5.5E-13 | Fv_max, Pd=inf | Fv_max |
| Power limit | 0.55 | omitted | −0.00171783 | Pd=inf | Pd=0.0009448 |
| Power limit with series loss | 0.55 | 100 | −0.000386094 | Pd=0.0002124 | Pd=0.0002124 |

Both genuine voltage warnings remain. With the 1 µW power limit, the patched values agree with the absolute terminal power to within 0.2%, including the 100 Ω case.

## Development branch

Static inspection of [pre-master-48 at bd7445c5](https://sourceforge.net/p/ngspice/ngspice/ci/bd7445c52490fe178b8390a454d7d10a06b68a88/tree/src/spicelib/devices/dio/diosoachk.c#l72) shows the same unconditional division at lines 72–75. The patch passes `git apply --check` against both this revision and the `ngspice-47` tag. The seven runtime checks cover the release build only.
