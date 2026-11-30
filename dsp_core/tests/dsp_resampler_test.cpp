#include "dsp_core/dsp.hpp"

#include <algorithm>
#include <cstddef>
#include <cmath>
#include <numeric>
#include <utility>

#include <gtest/gtest.h>

namespace {

double mean(const dsp_core::dsp::Signal& signal) {
    if (signal.empty()) {
        return 0.0;
    }
    return std::accumulate(signal.begin(), signal.end(), 0.0) / static_cast<double>(signal.size());
}

}  // namespace

TEST(DspResampler, ProducesExpectedLengthAndPreservesMainTone) {
    constexpr double kFsIn = 48'000.0;
    constexpr std::size_t kInputSamples = 2'048;
    constexpr int kL = 3;
    constexpr int kM = 2;

    const auto input = dsp_core::dsp::generate_tone(kInputSamples, kFsIn, 1'000.0, 0.9);
    const auto output = dsp_core::dsp::resample_rational(input, kL, kM, 127, 0.95);

    const std::size_t expected = static_cast<std::size_t>(
        std::ceil(static_cast<double>(kInputSamples) * static_cast<double>(kL) /
                  static_cast<double>(kM)));
    ASSERT_EQ(output.size(), expected);

    const double kFsOut = kFsIn * static_cast<double>(kL) / static_cast<double>(kM);
    const auto analysis = dsp_core::dsp::Signal(
        output.begin() + static_cast<std::ptrdiff_t>(80),
        output.end() - static_cast<std::ptrdiff_t>(80));
    const double target_power = dsp_core::dsp::goertzel_power(analysis, kFsOut, 1'000.0);
    const double spur_power = dsp_core::dsp::goertzel_power(analysis, kFsOut, 11'000.0);
    EXPECT_GT(target_power, spur_power * 40.0);
}

TEST(DspResampler, MaintainsDcLevelInSteadyState) {
    constexpr int kL = 5;
    constexpr int kM = 4;
    const dsp_core::dsp::Signal input(400, 1.0);
    const auto output = dsp_core::dsp::resample_rational(input, kL, kM, 127, 0.9);

    ASSERT_GT(output.size(), 160U);
    const auto steady_state = dsp_core::dsp::Signal(
        output.begin() + static_cast<std::ptrdiff_t>(80),
        output.end() - static_cast<std::ptrdiff_t>(80));
    EXPECT_NEAR(mean(steady_state), 1.0, 0.03);
}

TEST(DspResampler, MatchesZeroStuffedConvolutionThroughBothEdges) {
    using namespace dsp_core::dsp;
    constexpr int taps = 15;
    for (auto [up, down] : {std::pair{3, 2}, {2, 3}, {1, 4}, {4, 1}, {6, 4}, {19, 2}, {1, 1}}) {
        for (const Signal& input : {Signal{}, Signal{0.75}, Signal{1.0, -0.5, 0.25, 0.875, -1.0}}) {
            SCOPED_TRACE(::testing::Message() << up << "/" << down << ", N=" << input.size());
            Signal stuffed(input.size() * up, 0.0);
            for (std::size_t n = 0; n < input.size(); ++n) stuffed[n * up] = input[n];
            auto h = design_lowpass_fir(taps, 0.45 / std::max(up, down));
            for (auto& coefficient : h) coefficient *= up;
            const auto full = convolve(stuffed, h);
            const auto actual = resample_rational(input, up, down, taps, 0.9);
            ASSERT_EQ(actual.size(), (stuffed.size() + down - 1) / down);
            for (std::size_t n = 0; n < actual.size(); ++n) {
                EXPECT_NEAR(actual[n], full[taps / 2 + n * down], 1e-12);
            }
        }
    }
}

TEST(DspResampler, RejectsAnAliasedToneWhenDecimatingByThree) {
    using namespace dsp_core::dsp;
    auto decimate_tone = [](double frequency_hz) {
        const auto tone = generate_tone(3072, 48'000.0, frequency_hz);
        return resample_rational(tone, 1, 3, 127, 0.95);
    };
    const auto passband = decimate_tone(1'000.0);
    const auto alias = decimate_tone(10'000.0);  // folds to 6 kHz at 16 kS/s
    ASSERT_EQ(passband.size(), 1024U);
    ASSERT_EQ(alias.size(), passband.size());
    auto steady_rms = [](const Signal& output) {
        // 960 steady-state samples contain whole periods of both output tones.
        return rms(Signal(output.begin() + 32, output.end() - 32));
    };
    const double passband_rms = steady_rms(passband);
    const double alias_rms = steady_rms(alias);
    EXPECT_NEAR(passband_rms * std::sqrt(2.0), 1.0, 0.01);
    EXPECT_LT(alias_rms, passband_rms * 0.001);  // at least 60 dB of rejection
}
