# Engineering Roadmap

This roadmap keeps the repository focused on demonstrable DSP engineering value.

## Near-term improvements

| Area | Improvement | Result |
|---|---|---|
| Verification | Add reusable golden vectors following `docs/golden-vector-policy.md` | stable cross-language validation |
| Benchmarks | Publish reproducible benchmark tables | visible performance evidence |
| SIMD | Expand scalar vs AVX2 comparisons | optimization credibility |
| Documentation | Add FPGA mapping notes | bridge from C++ to RTL |
| Demo | Add IQ analysis report | practical SDR relevance |

## Current state of the Q15 FIR

The vectors, the C++ kernel, its tests and its mutation test are complete on branch `feat/exp005-bit-exact-fir`. They ran locally with MSVC, GCC, GCC with AVX2 and GCC with sanitizers. The workflows start only for `main` and pull requests, so GitHub has not run them for this branch. Next step here: a pull request, merged before the consumers, that keeps commit `d565299` reachable. See [cross-repository use](golden-vector-policy.md#cross-repository-use).

## Medium-term improvements

- fixed-point reference layer;
- randomized DSP property tests;
- CI-generated benchmark dashboard;
- downloadable benchmark artifacts;
- optional Python reference scripts;
- example downstream CMake project.

## Long-term direction

The repository should become a compact reference for how to implement, validate and package DSP kernels in C++ before moving selected blocks into fixed-point and FPGA environments.

## Definition of done

A feature is considered complete when it has:

1. implementation;
2. deterministic tests;
3. benchmark or complexity note;
4. documentation;
5. connection to the portfolio-level engineering pipeline.

For DSP correctness evidence, use [Golden Vector Policy](golden-vector-policy.md) before presenting a kernel as stable portfolio material.
