# Repository instructions

Portable C++17 DSP kernels with deterministic tests. For the Q15 FIR this repository also owns the expected values that an MCU and an FPGA project check against. Read [CONTRIBUTING.md](CONTRIBUTING.md) for build and test commands.

- Write code comments, documentation, issues, pull requests and commit messages in English.
- Do not add machine-specific paths, private data or AI attribution to files or commits.
- Expected values come from the generators in `tools/`. Never edit a CSV under `verification/vectors` by hand and never change one to make a test pass. The [golden vector policy](docs/golden-vector-policy.md) applies.
- Vectors are consumed by other repositories at a pinned commit. Read [cross-repository use](docs/golden-vector-policy.md#cross-repository-use) before changing, moving or squashing them.
- Keep the results of a PC, an emulator, RTL simulation and a board apart. This repository produces PC results only.

## Start and end of a work session

Assume that no earlier conversation is available.

1. Run `git status`, `git log -5` and `git fetch`. Do not touch changes or stashes you did not make.
2. Read the [roadmap](docs/roadmap.md) and, for the FIR, [cross-repository use](docs/golden-vector-policy.md#cross-repository-use).
3. After significant work, update the document that holds the state you changed: roadmap, verification or vector policy. Record limits, open questions and the next step. Run the tests that cover the change and name those that were not run.
