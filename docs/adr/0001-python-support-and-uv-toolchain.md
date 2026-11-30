# 0001 — Python support and uv toolchain

## Status

Accepted.

## Context

The package was built with `setup.py`, tested on Python 3.7 with pinned
pip requirements, and pinned PyYAML 5.4.x. The project must now run on
Python 3.11, 3.12 and 3.13 and use uv as its only toolchain.

## Decision

**D1 — Supported Python is 3.11, 3.12 and 3.13.** `requires-python` is
`>=3.11` with no upper cap, so a new interpreter is not refused before it
is tried. The support statement is the CI matrix plus the 3.11/3.12/3.13
classifiers. 3.10 and older are dropped (end of life).

**D2 — The PyYAML floor is 6.0.1.** Releases below 6.0.1 fail to build on
at least one supported interpreter (see Evidence), so a lower floor would
admit versions that cannot be installed.

**D3 — The build backend is `uv_build`, bounded to `>=0.11.15,<0.12`.**
uv is then the only tool needed to build. The bound pins the build
backend, not the uv command. The workflows do not pin uv, so CI runs the
latest uv (0.13.10 at the time of writing), outside the bound. The build
still works: uv fetches uv_build 0.11.x from PyPI and prints a warning.
The bound is raised by hand when the project moves to a newer uv_build
minor. The layout is flat, so `module-root` is empty.

**D4 — The required status check `build` is kept.** GitHub branch
protection on `master` requires a check named `build`. The matrix job is
now `test` (reporting `test (3.11)` and so on) and a separate job with id
`build` aggregates it. GitHub treats a skipped required check as passed,
so the aggregate job runs with `if: always()` and fails unless every
needed job succeeded.

## Evidence

- 2026-11-30, uv 0.11.15: PyYAML 5.4.1 fails to build on 3.11, 3.12 and
  3.13; PyYAML 6.0 fails on 3.12 and 3.13 with `AttributeError: 'build_ext'
  object has no attribute 'cython_sources'`; PyYAML 6.0.1 installs on all
  three, and `yaml.FullLoader` / `Loader=` work on 6.x.

## Consequences and accepted limitations

- This change keeps version 1.4.5. The bump to 2.0.0 is in a later change
  of the chain, before the next release. Once the new version is
  published, users on Python 3.10 or older stay on the previous release.
- The `uv_build` bound (D3) must be bumped by hand when the minor changes.
- Branch protection keeps working without a settings change.

## Rejected alternatives

- `setuptools` build backend — keeps a second tool in the build path.
- A needs-only `build` job — a skipped or failed dependency would let a
  failing change merge.
- An upper cap on `requires-python` — blocks untested interpreters
  without evidence of breakage.

## Provenance

- `pyproject.toml` (`requires-python`, classifiers, PyYAML floor,
  `build-system`) and `.github/workflows/pythonapp.yml` (matrix, `build`
  job) apply D1-D4.
- The existing test suite runs on all three interpreters in the matrix.
