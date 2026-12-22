# FIR Q15 rounding-profile vectors

`python tools/generate_fir_profile_vectors.py --check` verifies these files;
omit `--check` to regenerate them. Only the Python standard library is needed.

One CSV per case, one row per output of the full convolution:

| Column | Meaning |
| --- | --- |
| `n` | output index |
| `tap` | coefficient `h[n]`, signed Q1.15; empty after the last tap |
| `x` | input sample, signed Q1.15, including the zero tail |
| `acc` | exact integer `sum(h[k] * x[n-k])` in Q2.30 units |
| `half_away` | reference contract: nearest, ties away from zero |
| `half_even`, `half_up`, `floor` | the same accumulator under other rounding rules |

All output columns saturate to [-32768, 32767] after one rounding step. The
floating-point reference is `acc / 2^30`, which is exact in binary64.

`manifest.json` lists purpose, seed, sizes, tie and saturation counts, required
accumulator width, differences between profiles and a SHA-256 for every case.
The `legacy_*` cases are read from `generate_fir_vectors.py`. The generator stops
if their `half_away` column differs from the committed `fir_q15` files, so the
two sets cannot drift apart.

Random full-precision operands almost never produce an exact tie. The
`random_*` cases therefore do not distinguish the three nearest rules. Use
`legacy_ties`, `half_lsb`, `half_lsb_near`, `rail_ties`, `ties_dense` and `step`
for that purpose.

Consumers in other repositories keep byte-identical snapshots locked by these
SHA-256 values. Do not edit a CSV by hand. A changed contract needs a new
generator version and an explanation, as required by the
[golden vector policy](../../../docs/golden-vector-policy.md).
