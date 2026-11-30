# 0002 — Typing, lint and format toolchain

## Status

Accepted.

## Context

The project had no type hints and only a flake8 step in CI that never
failed the build on style. It must use typing and linters/formatters. The
public constructor takes keyword options that were untyped.

## Decision

**D1 — ruff lints and formats; mypy checks the package in strict mode.**
ruff replaces flake8 and adds code formatting, which the project did not
have before. Rules: E, W, F, I, UP, B, SIM, RUF;
line length 120; single quotes; the target version is read from
`requires-python`. Markdown files are excluded because ruff formats
Markdown code blocks and `README.md` must stay in step with `README.rst`.
mypy runs with `strict = true` on `app_settings` only; tests are linted
and formatted but not type-checked. Tool versions come from `uv.lock`.
The `lint` CI job (ruff check, ruff format --check, mypy) is part of the
`build` gate (docs/adr/0001 D4).

**D2 — Keyword options are typed with `TypedDict` and `Unpack`.**
`AppSettings.__init__` takes `**kwargs: Unpack[AppSettingsOptions]`, so
mypy (strict) rejects unknown or mistyped options. pyright and Pylance do
not check them: `Singleton.__call__` returns `Any`, so `AppSettings(...)`
is typed `Any` there. At runtime nothing
changes: unknown keys are still accepted and ignored, and defaults stay
as they were. `configs_path` accepts `os.PathLike` as well as `str`, as
the underlying `glob` and `path.join` calls already did. Dynamic
attribute access (`cfg.some_key`) is typed `Any`.

## Evidence

- 2026-11-30, ruff 0.17.6, mypy 2.4.1: `ruff check`, `ruff format --check`
  and `mypy` pass on the package; the test suite passes on 3.11, 3.12
  and 3.13.

## Consequences and accepted limitations

- With mypy, downstream typed code may now get static errors for unknown
  or mistyped options that passed before. With pyright, option errors
  are not reported.
- Config values read through attribute access are `Any`; the type
  checker cannot verify their shape.
- Tests are not type-checked, so fixtures stay unannotated.

## Rejected alternatives

- flake8 + black + isort — three tools and configs where ruff covers all.
- Untyped `**kwargs: Any` — keeps the option names unchecked for callers.
- Explicit keyword-only parameters — changes the signature and the
  accepted-unknown-keys behavior.

## Provenance

- `pyproject.toml` (`[tool.ruff]`, `[tool.mypy]`, dev group) and
  `.github/workflows/pythonapp.yml` (`lint` job) apply D1.
- `app_settings/app_settings.py` (`AppSettingsOptions`, `__init__`) and
  `tests/test_config.py::test_unknown_option_is_ignored` apply D2.
