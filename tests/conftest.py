#!/usr/bin/env python
# Copyright (c) 2018 Dunin Ilya.
"""Set of fixtures for AppSettings tests"""

from os import chdir, environ, getcwd, makedirs, path
from shutil import copyfile, copytree, rmtree
from tempfile import mkdtemp

import pytest

from app_settings.app_settings import DEFAULT_ENV, AppSettings, Singleton

CURRENT_DIR = path.dirname(__file__)


@pytest.fixture
def clear_config_instance():
    """New singleton instance"""
    Singleton._instances = {}
    yield AppSettings


@pytest.fixture
def init_default_configs(tmp_path):
    """Create default directory for configs and config files"""
    default_path = tmp_path / 'config'
    copytree(path.join(CURRENT_DIR, 'data'), default_path)

    old_cur_dir = getcwd()
    chdir(tmp_path)

    yield

    chdir(old_cur_dir)


@pytest.fixture
def move_settings_yml():
    """Create only config/settings.yml file"""
    custom_path = path.join(mkdtemp(), 'config')

    if not path.exists(custom_path):
        makedirs(custom_path)

    copyfile(path.join(CURRENT_DIR, 'data', 'settings.yml'), path.join(custom_path, 'settings.yml'))

    yield custom_path

    rmtree(custom_path)


@pytest.fixture
def move_config_to_custom_dir(request):
    """Move configs to custom location"""
    try:
        custom_path = request.param
    except AttributeError:
        custom_path = path.join(mkdtemp(), 'config')

    copytree(path.join(CURRENT_DIR, 'data'), custom_path, dirs_exist_ok=True)

    yield custom_path

    rmtree(custom_path)


@pytest.fixture
def set_environ(request):
    """Set ENV variable"""
    try:
        env_name, env_value = request.param.split(':')
    except AttributeError:
        env_name, env_value = DEFAULT_ENV, 'development'

    if env_name:
        environ[env_name] = env_value

    yield env_name, env_value

    if env_name:
        del environ[env_name]


@pytest.fixture
def write_config(tmp_path):
    """Write a config tree from a {relative path: YAML text} map and return its root"""

    def _write(files):
        root = tmp_path / 'config'
        for name, text in files.items():
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text)
        return root

    return _write
