# Shared FIR Q15 vectors

Run `python tools/generate_fir_vectors.py --check` from the repository root.
Omit `--check` to regenerate the committed CSV files with the independent Python
integer/Fraction reference. CTest consumes these same files for C++ float32 (convolve_f32), double
convolution and `dsp_core::dsp::convolve_q15`.

Inputs and coefficients are signed Q1.15 integers. Output is full convolution
including the zero-padded tail; state starts at zero. The fixed path accumulates
in int64, rounds once to nearest with ties away from zero and saturates to
[-32768, 32767]. At most 65536 taps are accepted. The float column is the
unclipped convolution of the quantized operands, not a separately designed
floating filter. Unclipped fixed output must agree within half a Q15 LSB.

Cases exercise impulse response, signed samples/taps, positive and negative
rounding ties, both saturation rails and the -32768 endpoint. Plain CSV allows
MATLAB (`readtable`) and an RTL testbench to consume the identical data. The
cases are part of [`fir_q15_profiles`](../fir_q15_profiles/README.md), which RTL
simulation in zynq-sdr-course uses. This check itself is Python/C++ evidence;
MATLAB and board agreement remain unmeasured. It does not establish filter-design quantization error or RF accuracy.

## Streaming comparison on the host

The seven cases contain 117 outputs. The 67-sample stream stresses block
boundaries and asymmetric taps. The wide_sum case exceeds signed 32-bit
accumulation and exercises cancellation after a large partial sum. Check
float32 against the unclipped float64 column with absolute tolerance 1e-6.
Compare Q15 exactly, including both rounding ties and saturation.

With [embedded-dsp](https://github.com/Lay007/embedded-dsp) in a sibling
checkout, run from the cpp-dsp-showcase root with Python 3, C11 and C++17
compilers (on Windows use an MSVC developer shell).

```sh
python tools/generate_fir_vectors.py --check
python ../embedded-dsp/tests/check_shared_fir.py verification/vectors/fir_q15 --cpp . --report fir-report.json
```

The second command compiles both implementations locally. It compares
the batch C++ results with C streaming output after each reset and block
partition. See the embedded-dsp README for the tested block sizes.
