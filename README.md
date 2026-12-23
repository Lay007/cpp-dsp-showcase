# cpp-dsp-showcase

[![C++17](https://img.shields.io/badge/C%2B%2B-17-blue)](#)
[![CMake](https://img.shields.io/badge/build-CMake-informational)](#)
[![CI](https://github.com/Lay007/cpp-dsp-showcase/actions/workflows/cmake-multi-platform.yml/badge.svg)](https://github.com/Lay007/cpp-dsp-showcase/actions/workflows/cmake-multi-platform.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

`cpp-dsp-showcase` is a compact, production-style DSP showcase in modern C++.
It is structured as a small engineering portfolio project rather than a single demo:
deterministic kernels, unit tests, benchmark tooling, CI, and supporting SDR course material all live in one repository.

## Highlights

- C++17 DSP library with a compact and installable public API
- Deterministic unit tests for FIR, Goertzel, GCC-PHAT, and rational resampling
- Optional AVX2 acceleration for hot paths
- Benchmark executable plus generated markdown performance reports
- SDR-oriented lab track and supporting plots under `docs/`
- Installable CMake package export for downstream projects

### Engineering collaboration

This repository is also a compact evidence base for focused C++ DSP work:
algorithm implementation, deterministic validation, performance measurement,
CMake packaging, and model-to-software transitions. For consulting or project
collaboration, see the [engineering portfolio](https://lay007.github.io/) or
[GitHub profile](https://github.com/Lay007).

## Implemented modules

| Area | What is included |
|---|---|
| FIR filtering | Windowed-sinc low-pass design, direct convolution, FFT overlap-save convolution |
| Tone detection | Single-frequency and batched Goertzel power estimation |
| Delay estimation | GCC-PHAT baseline for integer delay recovery |
| Sample-rate conversion | Rational `L/M` resampler with anti-alias filtering |
| Tooling | Demo apps, benchmarks, unit tests, generated documentation assets |

## Reviewer path

| Guide | Purpose |
|---|---|
| [Reviewer quick check](docs/reviewer-quick-check.md) | short route for checking build, tests, benchmarks and evidence quality |
| [Algorithm evidence matrix](docs/algorithm-evidence-matrix.md) | algorithm-by-algorithm proof map: tests, benchmarks, plots and FPGA direction |
| [Verification strategy](docs/verification.md) | how deterministic tests protect DSP behavior |
| [Benchmark guide](docs/benchmark.md) | how performance measurements are generated and interpreted |
| [Performance metrics](docs/performance-metrics.md) | benchmark and report metric definitions |
| [Zynq SDR course bridge](docs/zynq-sdr-course-bridge.md) | mapping between course concepts and C++ implementation evidence |
| [FPGA mapping notes](docs/fpga-mapping.md) | hardware-oriented interpretation of selected DSP kernels |

## Build

The repository includes CMake presets for a reproducible local workflow. They use Ninja and keep baseline and AVX2 builds in separate build directories:

```bash
cmake --preset release
cmake --build --preset release
ctest --preset release
```

For an AVX2-enabled build:

```bash
cmake --preset release-avx2
cmake --build --preset release-avx2
ctest --preset release-avx2
```

The equivalent explicit CMake commands remain supported:

```bash
cmake -S . -B build -DBUILD_TESTING=ON -DDSP_ENABLE_AVX2=ON -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
ctest --test-dir build --build-config Release --output-on-failure
```

Generate the benchmark markdown report:

```bash
cmake --build build --config Release --target benchmark_report
```

Install the library and exported CMake package:

```bash
cmake --install build --config Release --prefix install
```

## Using the library from another CMake project

```cmake
find_package(cpp_dsp_showcase CONFIG REQUIRED)

add_executable(example main.cpp)
target_link_libraries(example PRIVATE dsp_core::dsp)
```

The public header is:

```text
dsp_core/dsp.hpp
```

## Executables

| Target | Purpose |
|---|---|
| `dsp_core_demo` | Smoke-test style DSP demo with FIR and resampling output |
| `iq_analysis_demo` | Read CI16 IQ data and evaluate tone power with Goertzel |
| `dsp_core_benchmark` | Run timing measurements and optionally emit a markdown report |

## Project layout

```text
.
|- dsp_core/
|  |- include/dsp_core/dsp.hpp
|  |- src/
|  |- tests/
|  `- bench/
|- docs/
|  |- assets/
|  `- labs/
|- tools/
|- cmake/
`- .github/workflows/
```

## Documentation

- Reviewer quick check: [docs/reviewer-quick-check.md](docs/reviewer-quick-check.md)
- Algorithm evidence matrix: [docs/algorithm-evidence-matrix.md](docs/algorithm-evidence-matrix.md)
- Bridge to zynq-sdr-course: [docs/zynq-sdr-course-bridge.md](docs/zynq-sdr-course-bridge.md)
- Engineering notes: [docs/engineering.md](docs/engineering.md)
- Verification strategy: [docs/verification.md](docs/verification.md)
- FPGA mapping notes: [docs/fpga-mapping.md](docs/fpga-mapping.md)
- SIMD notes: [docs/simd.md](docs/simd.md)
- Performance metrics: [docs/performance-metrics.md](docs/performance-metrics.md)
- Benchmark guide: [docs/benchmark.md](docs/benchmark.md)
- Benchmark report template: [reports/benchmark_report.template.md](reports/benchmark_report.template.md)
- Engineering roadmap: [docs/roadmap.md](docs/roadmap.md)
- SDR course bridge: [docs/course_bridge.md](docs/course_bridge.md)
- Lab track: [docs/labs/README.md](docs/labs/README.md)

## Visuals

### DSP module flow

![DSP flow](docs/assets/dsp_modules_flow.svg)

### Benchmark dashboard

![DSP benchmark dashboard](docs/assets/dsp_benchmark_dashboard.svg)

### FIR response

![FIR response](docs/assets/fir_response.svg)

### Goertzel detection

![Goertzel detection](docs/assets/goertzel_detection.svg)

### GCC-PHAT delay

![GCC-PHAT delay](docs/assets/gcc_phat_delay.svg)

### Generated benchmark dashboard

![Benchmark dashboard](docs/assets/benchmark_dashboard.svg)

## Scope and intent

This repository is intentionally positioned between classroom material and production engineering:
the code is small enough to study, but structured enough to demonstrate how DSP kernels should be validated, benchmarked, and packaged in a real C++ codebase.

## License

MIT
## Fixed-point FIR evidence

The [shared Q15 vector package](verification/vectors/fir_q15/README.md) checks
Python reference, C++ float and C++ fixed-point convolution with explicit
rounding and saturation. Two other repositories check C, CMSIS-DSP and RTL
implementations against the same data in emulation and simulation; see
[cross-repository use](docs/golden-vector-policy.md#cross-repository-use).
Runs of the Q15 filter on a board remain future work.
