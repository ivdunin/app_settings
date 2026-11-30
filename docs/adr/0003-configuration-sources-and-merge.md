# 0003 — Env file selection, recursive merge and env variable matching

## Status

Accepted.

## Context

Three parts of configuration loading did more than documented:

- Env files were selected with `settings/{APP_ENV}*.yml`, so `APP_ENV=prod`
  also loaded `production.yml` and let it override prod values.
- Files were merged with `dict.update()`, which replaces a nested section
  wholesale: an env file overriding only `db.host` dropped `db.port`.
- Env variables were matched with `startswith(prefix)` and parsed with
  `replace(prefix, '')`, so `SETTINGSX` and `SETTINGS_DIR` were accepted
  and `SETTINGS__APP_SETTINGS` became the key `app_`.

## Decision

**D1 — An env file is `<env>.yml` or `<env>.*.yml`.** A file in
`<config>/settings` is loaded only if its base name starts with `<env>.`
and ends with `.yml`. The glob keeps `<env>*.yml` with the env value
escaped (`glob.escape`), and the result is filtered by the `<env>.`
prefix, so the sorted listing and the load order stay as they were
(`prod.db.yml` before `prod.yml`). The env value is literal: `qa[1]`
loads `qa[1].yml`, not `qa1.yml`. An empty value loads nothing and logs
the INFO `"<env>.yml" or "<env>.*.yml" configs not found!`.

**D2 — Files merge recursively, only dict into dict.** When both the
current and the new value are dicts they are merged key by key; in every
other case (lists, scalars, null, dict to non-dict and back) the new value
replaces the old one. `section: null` clears a section, `section: {}`
changes nothing. This applies to every file: top-level files in
alphabetical order, then env files. The merge is a pure function: it
modifies neither input, builds a new dict wherever both sides are dicts
and keeps untouched values by reference; the top-level config stays a
`CustomDict`. Env variable overrides are not merged: they keep writing
through `setdefault` and modify nested dicts in place (see Consequences). A falsy document is still skipped; a truthy
document that is not a mapping raises `TypeError` naming the file.

**D3 — An env variable counts only as `PREFIX + splitter + path`.** The
head is the upper-cased prefix followed by the splitter exactly as given;
a variable counts only if its name starts with it (case-sensitive). The
head is stripped once, the rest is split on the splitter and each segment
is lower-cased; nothing is stripped from the segment edges, so
`SETTINGS___X` sets `_x`. If any segment is empty (`SETTINGS____X`,
`SETTINGS__A__`, `SETTINGS__A____B`, `SETTINGS__`) the variable is
ignored and a WARNING names the variable, never its value.

**D4 — The release is 2.0.0.** D1 to D3 change what existing
configurations load and which variables apply, which is a breaking change.
The README lists it under "Upgrading to 2.0".

## Evidence

- 2026-11-30, base `0836fd7`, PyYAML 6.x: the new tests
  `test_env_files_match_env_name_exactly`, `test_env_value_is_literal`,
  `test_empty_env_value_loads_no_env_file`, `test_nested_section_partial_override`,
  `test_merge_keeps_yaml_anchor_source`, `test_non_mapping_document_raises`,
  `test_env_variables_need_prefix_and_splitter` and
  `test_env_variable_with_empty_segment_ignored` fail on the unchanged code
  and pass with the change.
- With `FullLoader`, YAML anchors and `<<` merge keys make several
  mappings share one nested dict object
  (`tests/test_config.py::test_merge_keeps_yaml_anchor_source`).

## Consequences and accepted limitations

- Breaking: `settings/production.yml` is no longer loaded for
  `APP_ENV=prod`, and a file named `<env>-x.yml` or `<env>x.yml` is no
  longer loaded for `<env>`. Files named `<env>.<name>.yml` still are.
- Breaking: configurations that relied on a nested section being replaced
  wholesale now keep the sibling keys of the earlier file; to drop a
  section set it to `null`. Lists are still replaced, never concatenated.
- Breaking: variables such as `SETTINGSX` or `SETTINGS_DIR` no longer
  create keys; `SETTINGS___X` now sets `_x` instead of `x`.
- Breaking: the prefix must not end with the splitter. `prefix='MYAPP__'`
  or `prefix='MYAPP_'` no longer matches `MYAPP__MY_VAR`; use `prefix='MYAPP'`.
  An empty prefix reads only names that start with the splitter (`__MY_VAR`),
  not every variable as in 1.x.
- Accepted limitation: env variable writes change nested dicts in place,
  so a section shared through a YAML anchor changes for every alias and for
  the anchor source. With `defaults: &d {db: {opts: {a: 1}}}` and
  `dev: *d`, the variable `SETTINGS__DEV__DB__OPTS__A=2` also sets
  `defaults.db.opts.a` to `'2'`. Workaround: do not alias a section that
  env variables may change, or set the whole sub-section (for example
  `dev.db.opts`) in the env file; its merged copy is not shared.
- Not changed: an env variable path that crosses a non-dict value still
  raises `TypeError`; the DEBUG log still prints env values; glob
  metacharacters in `configs_path` are not escaped; an empty splitter is
  not supported.

## Rejected alternatives

- In-place deep merge — YAML anchors share nested dicts, so it would also
  modify the anchor source.
- A regex or `listdir` rewrite of the file selection — could change the
  load order that users depend on.
- Raising on a malformed env variable — a stray variable in a shared
  environment must not stop the application; a warning is enough.

## Provenance

- `app_settings/app_settings.py` (`_merge`, `__init__`, `_load_config`,
  `_redefine_variables`) applies D1 to D3; `pyproject.toml` applies D4.
- `tests/test_config.py` exercises each decision by the tests named in
  Evidence.
