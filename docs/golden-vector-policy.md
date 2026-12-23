# Golden Vector Policy

Golden vectors are small deterministic datasets used to protect DSP behavior across implementations, refactors and future language ports.

## What belongs in a golden vector

| Field | Purpose |
|---|---|
| vector name | stable identifier for tests and reports |
| algorithm | FIR, Goertzel, GCC-PHAT, resampler or another kernel |
| input samples | small deterministic input sequence |
| parameters | taps, frequency bin, delay, ratio or other algorithm settings |
| expected output | reference values or summary metrics |
| tolerance | acceptable numeric error |
| source | script, hand-derived case or external reference |

## Rules

- Keep vectors small enough for code review.
- Prefer text formats such as CSV or JSON for reviewability.
- Store generation scripts when values are not hand-derived.
- Include edge cases: empty input, short input, impulse, constant signal and simple sinusoid where relevant.
- Never replace a golden vector silently. Explain why the old expected result was wrong or why the algorithm contract changed.

## Cross-repository use

The Q15 FIR contract is checked in C++, C, CMSIS-DSP and RTL. This repository owns the vectors; the others keep byte-identical copies and do not generate their own.

| Set | Generator | Consumer | Pinned commit |
|---|---|---|---|
| [`fir_q15`](../verification/vectors/fir_q15/README.md), 7 cases | `tools/generate_fir_vectors.py` | [embedded-dsp](https://github.com/Lay007/embedded-dsp), shared float32 and Q15 check | `cc8ef78` |
| [`fir_q15_profiles`](../verification/vectors/fir_q15_profiles/README.md), 40 cases | `tools/generate_fir_profile_vectors.py` | embedded-dsp, `tests/vectors/005_bit_exact_fir` | `d565299` |
| same | same | [zynq-sdr-course](https://github.com/Lay007/zynq-sdr-course), `blocks/block_05_fpga_hdl_flow/tb/fir_q15_profiles` | `d565299` |

Commit `d565299e4ff7996f0bc8129d89d9ddb7616bb784` must stay reachable: both copies name it in `vectors.lock.json`, and a CI job of embedded-dsp checks it out. After a squash or rebase, synchronize both copies with `scripts/vectors.py --sync` of Experiment 005 in embedded-dsp before merging there.

The reference column is `half_away`: exact accumulator, one rounding to nearest with ties away from zero, then saturation. It is the rule that `convolve_q15` already used. `half_even`, `half_up` and `floor` describe other implementations; CMSIS-DSP `arm_fir_q15` corresponds to `floor`. Moving the reference to ties to even was studied and not adopted. It would change existing results in three repositories and needs a separate decision.

State on 2026-12-23: all consumers match in PC tests, emulation and RTL simulation. The state of the board runs is kept in the consumers, not here. The [Experiment 005 status](https://github.com/Lay007/embedded-dsp/blob/feat/exp005-bit-exact-fir/experiments/005_bit_exact_fir/status.md) lists it, together with the order in which the branches should be merged.

## Acceptance criteria

A new DSP kernel should have at least one golden-vector test before it is presented as portfolio evidence. Performance benchmarks are useful, but they do not replace correctness vectors.

## Suggested location

```text
verification/vectors/<algorithm_name>.csv
verification/vectors/<algorithm_name>.json
```

If a vector is generated, place the generator under:

```text
tools/generate_<algorithm_name>_vectors.py
```

## Review question

A reviewer should be able to answer:

```text
Given this input and these parameters, what exact behavior is this DSP kernel expected to preserve?
```
