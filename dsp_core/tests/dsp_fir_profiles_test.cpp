// Checks the batch kernels against the exact accumulators in fir_q15_profiles.
#include "dsp_core/dsp.hpp"
#include "dsp_core/fixed_fir.hpp"
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>
#include <gtest/gtest.h>

namespace {
struct Case {
    std::string name;
    std::vector<std::int16_t> taps, padded, expected;
    std::vector<std::int64_t> acc;
};

Case load(const std::filesystem::path& path) {
    std::ifstream stream(path);
    std::string line;
    std::getline(stream, line);
    if (line != "n,tap,x,acc,half_away,half_even,half_up,floor") {
        throw std::runtime_error("unexpected columns: " + path.string());
    }
    Case c;
    c.name = path.stem().string();
    while (std::getline(stream, line)) {
        std::istringstream row(line);
        std::string n, tap, x, acc, away;
        std::getline(row, n, ',');
        std::getline(row, tap, ',');
        std::getline(row, x, ',');
        std::getline(row, acc, ',');
        std::getline(row, away, ',');
        if (!tap.empty()) c.taps.push_back(static_cast<std::int16_t>(std::stoi(tap)));
        c.padded.push_back(static_cast<std::int16_t>(std::stoi(x)));
        c.acc.push_back(std::stoll(acc));
        c.expected.push_back(static_cast<std::int16_t>(std::stoi(away)));
    }
    return c;
}

std::vector<Case> cases() {
    std::vector<Case> result;
    for (const auto& entry : std::filesystem::directory_iterator(DSP_FIR_PROFILE_DIR)) {
        if (entry.path().extension() == ".csv") result.push_back(load(entry.path()));
    }
    std::sort(result.begin(), result.end(),
              [](const Case& a, const Case& b) { return a.name < b.name; });
    return result;
}

// Everything needed to recompute one failing output by hand.
std::string explain(const Case& c, std::size_t n, int actual) {
    std::ostringstream text;
    text << c.name << "[" << n << "] acc=" << c.acc[n] << " expected=" << c.expected[n]
         << " actual=" << actual << " error_lsb=" << std::abs(actual - c.expected[n]) << "\n h*x:";
    for (std::size_t k = 0; k < c.taps.size() && k <= n; ++k) {
        text << ' ' << c.taps[k] << '*' << c.padded[n - k];
    }
    return text.str();
}
}  // namespace

TEST(DspFirProfiles, FixedPointMatchesHalfAwayContract) {
    const auto all = cases();
    ASSERT_FALSE(all.empty());
    std::size_t outputs = 0;
    for (const auto& c : all) {
        const std::vector<std::int16_t> input(
            c.padded.begin(),
            c.padded.end() - static_cast<std::ptrdiff_t>(c.taps.size() - 1));
        const auto actual = dsp_core::dsp::convolve_q15(input, c.taps);
        ASSERT_EQ(actual.size(), c.expected.size()) << c.name;
        for (std::size_t n = 0; n < actual.size(); ++n) {
            ASSERT_EQ(actual[n], c.expected[n]) << explain(c, n, actual[n]);
        }
        outputs += actual.size();
    }
    RecordProperty("outputs", static_cast<int>(outputs));
}

TEST(DspFirProfiles, Float32StaysWithinForwardErrorBound) {
    for (const auto& c : cases()) {
        std::vector<float> input, taps;
        for (std::size_t i = 0; i + c.taps.size() <= c.padded.size(); ++i) {
            input.push_back(static_cast<float>(c.padded[i]) / 32768.0F);
        }
        for (const auto tap : c.taps) taps.push_back(static_cast<float>(tap) / 32768.0F);
        const auto actual = dsp_core::dsp::convolve_f32(input, taps);
        ASSERT_EQ(actual.size(), c.acc.size()) << c.name;
        // gamma_M * sum|h*x| bounds M rounded products and additions in
        // binary32; |acc| < 2^53, so acc / 2^30 is exact in binary64.
        const double mu = static_cast<double>(taps.size()) * std::ldexp(1.0, -24);
        for (std::size_t n = 0; n < actual.size(); ++n) {
            double magnitude = 0.0;
            for (std::size_t k = 0; k < taps.size() && k <= n; ++k) {
                magnitude += std::abs(static_cast<double>(c.taps[k]) * c.padded[n - k]);
            }
            const double reference = std::ldexp(static_cast<double>(c.acc[n]), -30);
            ASSERT_LE(std::abs(actual[n] - reference), mu / (1.0 - mu) * std::ldexp(magnitude, -30))
                << c.name << "[" << n << "]";
        }
    }
}
