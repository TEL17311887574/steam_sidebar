import os
import sys
import configparser

_base_dir = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.path.dirname(__file__)
_config_path = os.path.join(_base_dir, "config.ini")

CONFIG_KEY_PLATFORM = "平台选择(0表示Steam,1表示蒸汽)"


def load_config():
    config = configparser.ConfigParser()
    if os.path.exists(_config_path):
        config.read(_config_path, encoding='utf-8')
        return {
            CONFIG_KEY_PLATFORM: config.getint("Settings", CONFIG_KEY_PLATFORM, fallback=1),
            "侧边栏宽度": config.getint("Settings", "侧边栏宽度", fallback=290),
            "好友刷新间隔秒": config.getint("Settings", "好友刷新间隔秒", fallback=60)
        }
    else:
        config.add_section("Settings")
        config.set("Settings", CONFIG_KEY_PLATFORM, "1")
        config.set("Settings", "侧边栏宽度", "290")
        config.set("Settings", "好友刷新间隔秒", "60")
        with open(_config_path, "w", encoding="utf-8") as f:
            config.write(f)
        return {
            CONFIG_KEY_PLATFORM: 1,
            "侧边栏宽度": 290,
            "好友刷新间隔秒": 60
        }


def save_config(config_dict):
    config = configparser.ConfigParser()
    if os.path.exists(_config_path):
        config.read(_config_path, encoding='utf-8')
    if not config.has_section("Settings"):
        config.add_section("Settings")
    for k, v in config_dict.items():
        config.set("Settings", k, str(v))
    with open(_config_path, "w", encoding="utf-8") as f:
        config.write(f)
