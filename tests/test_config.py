from logging import WARNING
from re import compile, escape, search

import pytest


@pytest.mark.parametrize(
    'set_environ',
    [
        pytest.param('APP_ENV:development', id='Load development configs with default ENV variable name'),
        pytest.param('APP_ENV:production', id='Load production configs with default ENV variable name'),
        pytest.param('TEST_ENV:production', id='Load production configs with custom ENV variable name'),
        pytest.param(':development', id='Load development configs if ENV not set (default)'),
    ],
    indirect=['set_environ'],
)
def test_load_config_upon_env_name(clear_config_instance, set_environ, move_config_to_custom_dir):
    """Test that proper version of config loaded"""
    env_name, env_value = set_environ
    if env_name:
        cfg = clear_config_instance(env_name=env_name, configs_path=move_config_to_custom_dir)
    else:
        cfg = clear_config_instance(configs_path=move_config_to_custom_dir)

    assert cfg.common, 'Settings not loaded!'
    assert cfg.additional_settings, 'Additional settings not loaded!'
    assert cfg.db, f'Not all {env_value}.*.yml files loaded!'
    assert cfg.__getattr__(env_value), f'{env_value} config not loaded!'
    assert env_value == cfg.current_env, 'Incorrect config variable set!'


@pytest.mark.usefixtures('init_default_configs')
def test_load_config_from_default_location(clear_config_instance):
    """Test that config correctly loaded from default location"""
    cfg = clear_config_instance()

    assert cfg.common, 'Settings not loaded!'
    assert cfg.additional_settings, 'Additional settings not loaded!'
    assert cfg.current_env == 'development', 'Incorrect config variable set!'


def test_load_config_when_no_default_location(clear_config_instance, caplog):
    """Test that correctly handled case when no config dir"""
    pattern = compile(r'Cannot find config dir/or config files:')

    caplog.clear()
    with pytest.raises(SystemExit):
        clear_config_instance(configs_path='fake')

    err_messages = []

    for rec in caplog.records:
        if rec.levelname == 'ERROR':
            err_messages.append(rec.message)

    res = search(pattern, ' '.join(err_messages))
    assert res, "Error message not found in: '{}'".format(' '.join(err_messages))


def test_load_config_from_custom_location(clear_config_instance, set_environ, move_config_to_custom_dir):
    """Test that config correctly loaded from custom location"""
    env_name, env_value = set_environ
    cfg = clear_config_instance(env_name=env_name, configs_path=move_config_to_custom_dir)
    assert cfg.common, 'Settings not loaded!'
    assert cfg.additional_settings, 'Additional settings not loaded!'
    assert cfg.__getattr__(env_value), f'{env_value} config not loaded!'
    assert env_value == cfg.current_env, 'Incorrect config variable set!'


def test_read_variables(clear_config_instance, move_config_to_custom_dir):
    """Test get variable value by path"""
    common_list = [
        'common-ba339256-f57e-4bb8-9914-bf3ec7bb1201',
        'common-9ead97e4-3ab9-4c5b-90ab-1caee3e44747',
    ]

    multilevel = ['22 - 5080c0b2-5143-461c-a277-c670cce4d942', '22 - 2571baf8-e56d-46f2-bcf6-cee7a4a4caaa']

    cfg = clear_config_instance(configs_path=move_config_to_custom_dir)
    assert cfg.common.key == 'common-774a3530-36df-11e9-b0b2-0028f8351bd7'
    assert common_list == cfg.common.list
    assert cfg.development.key == 'dev-774a3530-36df-11e9-b0b2-0028f8351bd7'
    assert multilevel == cfg.multilevel.level2.level22


def test_redefine_variables_from_file(clear_config_instance, move_config_to_custom_dir):
    """Test that variables from config/*.yml redefined by settings/*.yml variables"""
    cfg = clear_config_instance(configs_path=move_config_to_custom_dir)
    assert cfg.redefine.list == ['3', '4'], 'settings.yml not redefined by settings/development.yml'
    assert cfg.redefine.val == 'development.yml', 'settings.yml not redefined by settings/development.yml'
    assert cfg.yml_order == 'settings.yml', 'additional_settings.yml not redefined by settings.yml'


@pytest.mark.parametrize(
    'set_environ',
    [
        pytest.param('SETTINGS__VAR__GET_FROM__ENV:environment value', id='Export SETTINGS__VAR__GET_FROM__ENV'),
    ],
    indirect=['set_environ'],
)
def test_redefine_variables_from_env(clear_config_instance, set_environ, move_config_to_custom_dir):
    """Test that variables defined in file correctly redefined from ENV"""
    _, val = set_environ
    cfg = clear_config_instance(configs_path=move_config_to_custom_dir)
    assert val == cfg.var.get_from.env


@pytest.mark.parametrize(
    'set_environ',
    [
        pytest.param('SETTINGS__CUSTOM__NEW__VAR:environment value', id='Export SETTINGS__CUSTOM__NEW__VAR'),
    ],
    indirect=['set_environ'],
)
def test_use_env_variables(clear_config_instance, set_environ, move_config_to_custom_dir):
    """Test that variables from ENV line accessible in config (even if they not defined in config files)"""
    _, val = set_environ
    cfg = clear_config_instance(configs_path=move_config_to_custom_dir)
    assert val == cfg.custom.new.var


@pytest.mark.parametrize(
    'set_environ',
    [
        pytest.param('MYPREFIX__CUSTOM__NEW__VAR:environment value', id='Export MYPREFIX__CUSTOM__NEW__VAR'),
    ],
    indirect=['set_environ'],
)
def test_redefine_variable_prefix(clear_config_instance, set_environ, move_config_to_custom_dir):
    """Test that user can redefine variable prefix (default prefix SETTINGS)"""
    _, env_val = set_environ
    cfg = clear_config_instance(prefix='myprefix', configs_path=move_config_to_custom_dir)
    assert env_val == cfg.custom.new.var


@pytest.mark.parametrize(
    'set_environ',
    [
        pytest.param(
            'SETTINGS_._._CUSTOM_._._NEW_._._VAR:environment value', id='Export SETTINGS_._._CUSTOM_._._NEW_._._VAR'
        ),
    ],
    indirect=['set_environ'],
)
def test_redefine_variable_splitter(clear_config_instance, set_environ, move_config_to_custom_dir):
    """Test that user can redefine variable splitter (default splitter "__")"""
    _, env_val = set_environ
    cfg = clear_config_instance(splitter='_._._', configs_path=move_config_to_custom_dir)
    assert env_val == cfg.custom.new.var


def test_no_config_file(clear_config_instance, move_settings_yml, caplog):
    """Test that INFO message shown, if no config/settings/*.yml loaded"""
    pattern = compile(r'"development\.yml" or "development\.\*\.yml" configs not found!')

    caplog.clear()

    clear_config_instance(configs_path=move_settings_yml)

    info_messages = []

    for rec in caplog.records:
        if rec.levelname == 'INFO':
            info_messages.append(rec.message)

    res = search(pattern, ' '.join(info_messages))
    assert res, "INFO message not found in: '{}'".format(' '.join(info_messages))


@pytest.mark.parametrize(
    'set_environ',
    [
        pytest.param('SETTINGS__USE_ENV:true', id='Turn off environment variables redefine'),
    ],
    indirect=['set_environ'],
)
def test_flag_use_env_off(clear_config_instance, set_environ, move_config_to_custom_dir):
    """Test that variables not overriding when use_env=False"""
    cfg = clear_config_instance(use_env=False, configs_path=move_config_to_custom_dir)
    assert cfg.use_env == 'false', 'Variable value overridden by env variable!'


def test_raise_key_error_if_key_not_found(clear_config_instance, move_config_to_custom_dir):
    """Test that KeyError raised if key not found"""
    cfg = clear_config_instance(configs_path=move_config_to_custom_dir)
    with pytest.raises(KeyError):
        _ = cfg.fake_value


def test_no_key_error_exception(clear_config_instance, move_config_to_custom_dir):
    """Test that no Key Error raised if key not found and raise_error = false"""
    cfg = clear_config_instance(configs_path=move_config_to_custom_dir, raise_error=False)
    assert cfg.key_not_exists is None, 'Key value is not None'


def test_redefine_default_env_value(clear_config_instance, move_config_to_custom_dir):
    """Test that we can redefine default environment value"""
    cfg = clear_config_instance(default_env_value='autotest', configs_path=move_config_to_custom_dir, raise_error=False)
    assert cfg.autotest.set, 'Default environment not redefined!'


def test_unknown_option_is_ignored(clear_config_instance, move_config_to_custom_dir):
    """Test that an unknown keyword option neither raises nor prevents loading the config"""
    cfg = clear_config_instance(unknown_option=1, configs_path=move_config_to_custom_dir)
    assert cfg.common, 'Settings not loaded!'


ENV_FILES = {
    'settings.yml': 'common: 1\n',
    **{f'settings/{name}.yml': f"env_file: '{name}.yml'\nseen:\n  '{name}': true\n" for name in ('prod', 'production')},
    **{
        f'settings/{name}.db.yml': (
            f"env_file: '{name}.db.yml'\ndb:\n  name: '{name}.db.yml'\nseen:\n  '{name}.db': true\n"
        )
        for name in ('prod', 'production')
    },
}


@pytest.mark.parametrize(
    ('env_value', 'loaded'),
    [
        pytest.param('prod', {'prod', 'prod.db'}, id='prod does not load production*.yml'),
        pytest.param('production', {'production', 'production.db'}, id='production loads its additional files'),
    ],
)
def test_env_files_match_env_name_exactly(clear_config_instance, write_config, monkeypatch, env_value, loaded):
    """Test that an env file is '<env>.yml' or '<env>.*.yml', not any '<env>*.yml'"""
    monkeypatch.setenv('APP_ENV', env_value)
    cfg = clear_config_instance(configs_path=write_config(ENV_FILES))

    assert set(cfg.seen) == loaded
    assert cfg.env_file == f'{env_value}.yml'
    assert cfg.db.name == f'{env_value}.db.yml'


def test_env_value_is_literal(clear_config_instance, write_config, monkeypatch):
    """Test that glob metacharacters in the env value are not expanded"""
    files = {
        'settings.yml': 'common: 1\n',
        'settings/qa[1].yml': "env_file: 'qa[1].yml'\n",
        'settings/qa1.yml': "env_file: 'qa1.yml'\n",
    }
    monkeypatch.setenv('APP_ENV', 'qa[1]')
    cfg = clear_config_instance(configs_path=write_config(files))

    assert cfg.env_file == 'qa[1].yml'


def test_empty_env_value_loads_no_env_file(clear_config_instance, write_config, monkeypatch, caplog):
    """Test that an empty env value does not load every settings/*.yml file"""
    files = {'settings.yml': 'common: 1\n', 'settings/other.yml': 'other: 1\n', 'settings/.yml': 'hidden: 1\n'}
    monkeypatch.setenv('APP_ENV', '')
    cfg = clear_config_instance(configs_path=write_config(files), raise_error=False)

    assert cfg.common == 1
    assert cfg.other is None
    assert cfg.hidden is None
    assert 'configs not found!' in caplog.text


NESTED_FILES = {
    'a_extra.yml': 'db:\n  user: root\n',
    'settings.yml': (
        'db:\n  host: base\n  port: 5432\n  opts:\n    ssl: false\n    retries: 3\n  hosts:\n    - a\n    - b\n'
        'cache:\n  ttl: 10\n'
        'tags: [x, y]\n'
        'gone:\n  key: 1\n'
        'same:\n  key: 1\n'
    ),
    'settings/development.yml': (
        'db:\n  host: dev\n  opts:\n    ssl: true\n  hosts:\n    - c\ncache: disabled\ntags: []\ngone: null\nsame: {}\n'
    ),
}


def test_nested_section_partial_override(clear_config_instance, write_config):
    """Test that nested dicts merge recursively while lists, scalars and type changes replace the value"""
    cfg = clear_config_instance(configs_path=write_config(NESTED_FILES))

    assert cfg.db.host == 'dev'
    assert cfg.db.port == 5432
    assert cfg.db.user == 'root'
    assert cfg.db.opts.ssl is True
    assert cfg.db.opts.retries == 3
    assert cfg.db.hosts == ['c']
    assert cfg.cache == 'disabled'
    assert cfg.tags == []
    assert cfg.gone is None
    assert cfg.same.key == 1


def test_merge_keeps_yaml_anchor_source(clear_config_instance, write_config):
    """Test that overriding a section built from a YAML anchor does not modify the anchor source"""
    files = {
        'settings.yml': 'defaults: &d\n  db:\n    host: base\n    port: 1\ndev:\n  <<: *d\n',
        'settings/development.yml': 'dev:\n  db:\n    host: dev\n',
    }
    cfg = clear_config_instance(configs_path=write_config(files))

    assert cfg.dev.db.host == 'dev'
    assert cfg.dev.db.port == 1
    assert cfg.defaults.db.host == 'base'


def test_non_mapping_document_raises(clear_config_instance, write_config):
    """Test that a config file whose document is not a mapping is rejected with the file name"""
    config_dir = write_config({'settings.yml': 'common: 1\n', 'broken.yml': '- a\n- b\n'})

    with pytest.raises(TypeError, match=escape(str(config_dir / 'broken.yml'))):
        clear_config_instance(configs_path=config_dir)


def test_env_variables_need_prefix_and_splitter(clear_config_instance, write_config, monkeypatch):
    """Test that only PREFIX+splitter variables count and the prefix is stripped once, at the start"""
    monkeypatch.setenv('SETTINGS__APP_SETTINGS', '1')
    monkeypatch.setenv('SETTINGSX', '2')
    monkeypatch.setenv('SETTINGS_DIR', '3')
    cfg = clear_config_instance(configs_path=write_config({'settings.yml': 'common: 1\n'}))

    assert cfg.app_settings == '1'
    for key in ('app_', 'x', 'dir', '_dir'):
        with pytest.raises(KeyError):
            cfg.__getattr__(key)


def test_env_variable_with_empty_segment_ignored(clear_config_instance, write_config, monkeypatch, caplog):
    """Test that a variable with an empty path segment sets nothing and is reported without its value"""
    names = ('SETTINGS____X', 'SETTINGS__A__', 'SETTINGS__A____B', 'SETTINGS__')
    for name in names:
        monkeypatch.setenv(name, 'secret-value')
    caplog.set_level(WARNING)
    cfg = clear_config_instance(configs_path=write_config({'settings.yml': 'common: 1\n'}), raise_error=False)

    assert cfg.common == 1
    assert cfg.x is None
    assert cfg.a is None
    assert cfg.b is None
    warnings = [rec.getMessage() for rec in caplog.records if rec.levelno == WARNING]
    for name in names:
        assert any(search(rf'{name}(?!_)', msg) for msg in warnings), name
    assert not any('secret-value' in msg for msg in warnings)
