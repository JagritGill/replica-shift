# Attribution and dependencies

Original implementation, examples, tests and prose were created with OpenAI Codex
assistance. Original files are offered under [MIT](LICENSE). No claim of sole human
authorship, benchmark performance, adoption or worldwide novelty is made.

No third-party runtime package is required. Python supplies JSON, filesystem,
sorting/bisect, regular expressions, CLI and testing facilities under the
[Python license](https://docs.python.org/3/license.html). Python is not vendored or
relicensed. Established consistent-hash preference-list ideas are credited in
[related work](docs/related-work.md); no comparator implementation/tests were copied.

Routine input-validation, release-inventory and CI conventions follow earlier
original personal portfolio work. The model and coordinate oracle were written
for this project rather than copied from a prior substantive implementation.
CI reuses previously verified pins for separately licensed
[actions/checkout](https://github.com/actions/checkout/blob/main/LICENSE) and
[actions/setup-python](https://github.com/actions/setup-python/blob/main/LICENSE),
both MIT. Their code is fetched by CI, not included in this repository. No other
review service or runtime dependency is configured. Project licensing does not
change dependency licenses.
