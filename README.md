# emu2-snap
Snap of emu2, the funky DOS emulator thing

This is a simple DOS emulator for the Linux text console, supporting basic
DOS system calls and console I/O.

![image](https://github.com/popey/emu2-snap/assets/1841272/e29e7edb-1856-482a-8b33-d785c56b8597)

Source: https://github.com/dmsc/emu2
Build config: https://github.com/popey/emu2-snap

## Development edge source

The core24 recipe pins upstream commit
`9d8698d06e67359bc8b230c2d19d5b1503e60819`, version
`v2021.01-162-g9d8698d`. This is the development source already used by amd64
and arm64 edge, rather than the older `v2021.01` release. Builds do not consult
Store channels to choose source. The full commit is retained in
`usr/share/emu2/source-commit` inside the snap. Future source changes require
reviewing and updating both the pin and version; no channel routing is added.

## Installed validation

CI builds with LXD, runs the official snap review, installs the strict snap,
then runs `python3 scripts/installed-test.py`. Python PyYAML and GNU binutils
are test dependencies. The test checks installed metadata/source identity and
assembles our own 8086 DOS COM program. It reads two input bytes, computes 42,
writes and reopens a DOS file, prints the result, and returns through DOS.
A second run swaps the operands; wrong, short and missing input exercise
failure exit statuses. Missing executable handling and CLI help are also checked.
Generated DOS inputs and outputs live in a temporary directory in the test user's
home. The source fixture stays in `scripts/fixtures/probe.S`; retained fixture and
output copies go to `test-results/` alongside the other CI evidence.
The tested snap and evidence are uploaded together. Validation guards also run
under Python optimization (`-O`) and reject mismatched metadata, failed commands
and incorrect DOS output.

`python3 scripts/installed-test.py --binary /path/to/emu2` rehearses the DOS
fixture against a native build; it does not establish installed snap acceptance.
CI validates amd64 runtime. The existing arm64 build declaration is retained,
without claiming arm64 runtime validation. Stable promotion remains manual.
