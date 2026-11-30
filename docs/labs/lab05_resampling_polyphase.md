# Lab 05 — Rational resampling and polyphase thinking

## Purpose

This lab introduces rational sample-rate conversion:

```text
Fs_in → Fs_out = Fs_in · L / M
```

It connects directly to SDR systems, where different blocks often operate at different sample rates.

Typical use cases:

- SDR front-end decimation;
- audio-rate conversion;
- channelizer preprocessing;
- FPGA streaming pipelines;
- matching ADC/DAC rates to DSP algorithm rates.

## Learning outcomes

After this lab, a student should be able to:

- explain rational resampling with factors `L/M`;
- understand why interpolation must be followed by filtering;
- understand why decimation requires anti-alias filtering;
- describe the upsample-filter-decimate flow;
- understand the motivation for polyphase filters;
- connect resampling to SDR and FPGA pipelines.

## Basic flow

```text
Input x[n]
   ↓
Upsample by L
   ↓
Low-pass FIR interpolation filter
   ↓
Decimate by M
   ↓
Output y[n]
```

## Why filtering is necessary

Upsampling inserts zeros and creates spectral images. Decimation can create aliasing. The FIR filter suppresses unwanted images and prevents aliasing before rate reduction.

## Practical comparison

| Approach | Strength | Weakness |
|---|---|---|
| Naive upsample-filter-decimate | simple and easy to verify | inefficient for large L/M |
| Polyphase resampler | efficient and streaming-friendly | more complex implementation |
| Fixed-point polyphase | FPGA/embedded-ready | requires scaling analysis |
| Vendor DSP IP | production speed | less transparent for learning |

## Suggested experiment

Use a two-tone signal and resample it by `L/M = 3/2`.

| Parameter | Value |
|---|---:|
| Input sample rate | 8000 Hz |
| Output sample rate | 12000 Hz |
| L | 3 |
| M | 2 |
| Tone 1 | 700 Hz |
| Tone 2 | 1800 Hz |

## Suggested command

```bash
pip install numpy matplotlib
python tools/generate_lab05_resampling.py
```

Output:

```text
docs/assets/lab05_resampling_polyphase.png
```

## Course connection

This lab is a bridge between algorithmic DSP and SDR system design:

1. simulate a signal at one sample rate;
2. convert it to another sample rate;
3. inspect time-domain and spectral behavior;
4. discuss CPU implementation;
5. discuss FPGA polyphase implementation.

## FPGA / Zynq discussion

Potential hardware mapping:

| Block | FPGA candidate? | Notes |
|---|---|---|
| Interpolator | yes | zero insertion can be implicit |
| FIR filter | yes | DSP slices / polyphase branches |
| Decimator | yes | output enable / rate control |
| Polyphase bank | yes | efficient streaming structure |
| Fixed-point scaling | mandatory | avoid overflow / preserve SNR |

## Complexity discussion

The batch C++ function `resample_rational` returns `ceil(N * L / M)` samples.
For output index `m`, the delay-compensated position in the upsampled signal
is `t = m * M + (K - 1) / 2` for an odd FIR length `K`. Only taps at
`t mod L`, `(t mod L) + L`, and subsequent multiples of that stride can
contribute. Each output therefore takes at most `ceil(K / L)` multiplies.
Samples outside the input record are treated as zero. The implementation
stores the FIR and the output, and computes the phase as it advances.

### Verify the C++ resampler

```bash
cmake -S . -B build -DBUILD_TESTING=ON -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
ctest --test-dir build -C Release -R DspResampler --output-on-failure
```

The equivalence test compares every output with explicit zero insertion, full
convolution and decimation, including both ends of short records and the
unreduced ratio 6/4. The downsampling test uses separate unit-amplitude tones
at 1 and 10 kHz, sampled at 48 kS/s and decimated to 16 kS/s. A 127-tap
Blackman-windowed FIR with cutoff scale 0.95 suppresses the 10 kHz tone,
which would otherwise fold to 6 kHz. After discarding 32 output samples at
each end, the test requires passband gain within 1% of unity and at least
60 dB of rejection, measured as `20 log10(RMS_pass / RMS_alias)`.
The double-precision run gave a gain of 0.999993 and 87.29 dB of rejection at
these two frequencies.

| Implementation | Computational cost | Comment |
|---|---:|---|
| Naive resampler | high | many operations on inserted zeros |
| Polyphase | lower | computes only required output phases |
| SIMD polyphase | lower CPU time | platform-specific |
| FPGA polyphase | deterministic | resource/latency planning required |

## Extension tasks

- add fixed-point coefficient quantization;
- benchmark different `L/M` ratios;
- add SDR decimation example;
- compare with MATLAB `resample` or GNU Radio rational resampler;
- map FIR branches to FPGA DSP slices.

## Engineering message

The main design lesson is:

```text
Sample-rate conversion is not just changing the number of samples.
It is filtering plus rate control.
```

A good SDR pipeline treats resampling as a first-class DSP block with validation, complexity analysis, and hardware mapping strategy.
