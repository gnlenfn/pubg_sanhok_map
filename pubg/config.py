import configparser
import logging
import os
import shutil
from pathlib import Path
import platform
from tempfile import NamedTemporaryFile


def config_path():
    system = platform.system()
    if system == "Windows":
        base = Path(os.getenv("LOCALAPPDATA") or Path.home() / "AppData/Local")
    elif system == "Darwin":
        base = Path.home() / "Library/Application Support"
    else:
        base = Path.home() / ".config"
    return base / "PUBG_Map_Overlay/config.ini"


VERSION = "1.2"
DEFAULTS = {"mode": "QHD", "scale_factor": "1.0", "offset_x": "0", "offset_y": "0"}


def invalid_fields(settings):
    checks = {
        "mode": lambda value: value in ("QHD", "FHD"),
        "scale_factor": lambda value: 0.01 <= float(value) <= 4,
        "offset_x": lambda value: abs(int(value)) <= 100000,
        "offset_y": lambda value: abs(int(value)) <= 100000,
    }
    for key, check in checks.items():
        try:
            if not check(settings[key]):
                yield key
        except ValueError:
            yield key


def load_config(path):
    config = configparser.ConfigParser(interpolation=None)
    repair = False
    if path.exists():
        try:
            with path.open() as source:
                config.read_file(source)
        except (configparser.Error, UnicodeError):
            logging.warning("Unreadable INI, restoring defaults")
            config = configparser.ConfigParser(interpolation=None)
            repair = True
        version = config.get("Settings", "version", fallback="1.0")
        if version not in ("1.0", "1.1", VERSION):
            raise ValueError(f"지원하지 않는 설정 버전입니다 ({version}). 원본 파일을 유지합니다.")
        repair |= version != VERSION

    for section, defaults in {
        "Settings": DEFAULTS,
        "Hotkeys": {"toggle_visibility": "<f8>", "open_settings": "<f12>",
                    "measure_distance": "<alt>+<f9>"},
        "Calibration": {"pixels_per_km": "0.0"},
    }.items():
        if not config.has_section(section):
            config.add_section(section)
        for key, value in defaults.items():
            config[section].setdefault(key, value)

    settings = config["Settings"]
    settings["version"] = VERSION
    for key in invalid_fields(settings):
        settings[key] = DEFAULTS[key]
        repair = True
    if repair:
        with NamedTemporaryFile(dir=path.parent, prefix="config-", suffix=".bak", delete=False) as backup:
            with path.open("rb") as source:
                shutil.copyfileobj(source, backup)
        logging.warning("Repaired settings, original saved to %s", backup.name)
    if repair or not path.exists():
        save_config(path, config)
    return config


def save_config(path, config):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = NamedTemporaryFile(mode="w", dir=path.parent, delete=False)
    try:
        with temp:
            config.write(temp)
        os.replace(temp.name, path)
    finally:
        Path(temp.name).unlink(missing_ok=True)
