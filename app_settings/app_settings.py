#!/usr/bin/env python
"""YAML Config Module"""

import os
from glob import escape, glob
from json import dumps
from logging import INFO, basicConfig, getLogger
from os import environ, getcwd, path
from typing import Any, ClassVar, TypedDict, Unpack

from yaml import FullLoader, load

g_logger = getLogger(__name__)
basicConfig(
    level=INFO, format='%(asctime)s %(module)s:%(lineno)d [%(levelname)s] %(message)s', datefmt='%Y-%m-%d %H:%M:%S'
)


DEFAULT_ENV = 'APP_ENV'
DEFAULT_ENV_PREFIX = 'SETTINGS'
DEFAULT_SPLITTER = '__'
DEFAULT_ENV_VALUE = 'development'


class AppSettingsOptions(TypedDict, total=False):
    env_name: str
    default_env_value: str
    configs_path: str | os.PathLike[str]
    prefix: str
    splitter: str
    raise_error: bool
    use_env: bool


class CustomDict(dict[str, Any]):
    """Dict which allow to access to dict values using dot, e.g. my_dict.key.key1 instead my_dict['key']['key1']"""

    def __getattr__(self, item: str) -> Any:
        val = self[item]
        if isinstance(val, dict):
            return CustomDict(val)
        else:
            return val


def _merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Merge `override` into `base` without modifying either (docs/adr/0003 D2)."""
    merged = dict(base)
    for key, value in override.items():
        current = merged.get(key)
        if isinstance(current, dict) and isinstance(value, dict):
            merged[key] = _merge(current, value)
        else:
            merged[key] = value
    return merged


class Singleton(type):
    _instances: ClassVar[dict[type, Any]] = {}

    def __call__(cls, *args: Any, **kwargs: Any) -> Any:
        if cls not in cls._instances:
            cls._instances[cls] = super().__call__(*args, **kwargs)
        return cls._instances[cls]


class AppSettings(metaclass=Singleton):
    """Config class (singleton).

    Keyword options are typed by `AppSettingsOptions`; unknown keys are still accepted and ignored at runtime
    (docs/adr/0002 D2).
    """

    def __init__(self, **kwargs: Unpack[AppSettingsOptions]) -> None:
        self.__config = CustomDict()

        try:
            self._env_name = kwargs.get('env_name', DEFAULT_ENV).upper()
            self._env_value = environ[self._env_name]
        except KeyError:
            self._env_value = kwargs.get('default_env_value', DEFAULT_ENV_VALUE)

        g_logger.info(f'Config initialized! Environment variable: {self._env_name}={self._env_value}')

        config_location = kwargs.get('configs_path', path.join(getcwd(), 'config'))
        self._env_prefix = kwargs.get('prefix', DEFAULT_ENV_PREFIX).upper()
        self._env_splitter = kwargs.get('splitter', DEFAULT_SPLITTER)
        self._raise_error = kwargs.get('raise_error', True)

        configs = glob(path.join(config_location, '*.yml'))

        if configs:
            for cfg_file in sorted(configs):
                self._load_config(cfg_file)
        else:
            g_logger.error('Cannot find config dir/or config files: %s', path.join(config_location, '*.yml'))
            exit(1)

        # `<env>.yml` and `<env>.*.yml` only, not `<env>*.yml`: docs/adr/0003 D1.
        env_configs = [
            yml_file
            for yml_file in glob(path.join(config_location, 'settings', escape(self._env_value) + '*.yml'))
            if path.basename(yml_file).startswith(self._env_value + '.')
        ]

        if env_configs:
            for yml_file in sorted(env_configs):
                self._load_config(yml_file)
        else:
            g_logger.info(f'"{self._env_value}.yml" or "{self._env_value}.*.yml" configs not found!')

        if kwargs.get('use_env', True):
            self._redefine_variables()

    def __repr__(self) -> str:
        return dumps(self.__config, sort_keys=True, indent=2)

    def _load_config(self, config_file: str) -> None:
        """Load yml config from file"""
        g_logger.debug('Load config file: %s', config_file)
        with open(config_file) as fp:
            cfg = load(fp, Loader=FullLoader)
            if not cfg:
                return
            if not isinstance(cfg, dict):
                raise TypeError(f'Config file {config_file} must contain a mapping, got {type(cfg).__name__}')
            self.__config = CustomDict(_merge(self.__config, cfg))

    def _redefine_variables(self) -> None:
        """Search for ENV variables with prefix and add them into config dict"""
        head = self._env_prefix + self._env_splitter
        for env_name in [key for key in environ if key.startswith(head)]:
            env_val = environ[env_name]
            g_logger.debug(f'Found env variable: {env_name} = {env_val}')
            # Strip the head once and ignore empty segments: docs/adr/0003 D3.
            keys = [segment.lower() for segment in env_name[len(head) :].split(self._env_splitter)]
            if '' in keys:
                g_logger.warning('Ignore env variable %s: empty key in its name', env_name)
                continue
            keys.reverse()
            self._set_config_value(keys, env_val, self.__config)

    def __getattr__(self, item: str) -> Any:
        if self._raise_error:
            return self.__config.__getattr__(item)
        else:
            try:
                return self.__config.__getattr__(item)
            except KeyError:
                g_logger.warning(f'Key "{item}" not found!')
                return

    def _set_config_value(self, keys: list[str], value: str, cfg: dict[str, Any]) -> None:
        """Set config value in config dict"""
        g_logger.debug("Set value '%s' for key: %s", value, keys)
        key = keys.pop()
        if keys:
            self._set_config_value(keys, value, cfg.setdefault(key, {}))
        else:
            cfg[key] = value

    @property
    def current_env(self) -> str:
        """Get env of loaded config"""
        return self._env_value
