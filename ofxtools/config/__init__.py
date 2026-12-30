from __future__ import annotations

# stdlib imports
import copy
import json
import logging
import logging.config
import os
import sys
from pathlib import Path
from typing import Any

__all__ = [
    "CONFIGDIR",
    "USERCONFIGDIR",
    "LOGCONFIGPATH",
    "LOGPATH",
    "configure_logging",
]


CONFIGDIR = Path(__file__).parent.resolve()
HOME = Path.home().resolve()
PKGNAME = "ofxtools"


#  Cross-platform specification of user configuration directory
#  Mostly copied from:
#  https://github.com/ActiveState/appdirs
system = sys.platform.lower()
environ = os.environ


def _platform_dirs() -> tuple[Path, Path, Path]:
    """Return (config home, log directory, data home) for this platform."""
    if system.startswith("win"):  # Windows
        if "APPDATA" in environ:
            confighome = Path(environ["APPDATA"]).expanduser().resolve()
        else:
            confighome = HOME / "AppData" / "Roaming"
        return confighome, confighome / PKGNAME / "Logs", confighome

    if system.startswith("darwin"):  # Mac
        return (
            HOME / "Library" / "Preferences",
            HOME / "Library" / "Logs",
            HOME / "Library" / "Application Support",
        )

    # Linux
    if "XDG_CONFIG_HOME" in environ:
        confighome = Path(environ["XDG_CONFIG_HOME"]).expanduser().resolve()
    else:
        confighome = HOME / ".config"

    if "XDG_CACHE_HOME" in environ:
        loghome = Path(environ["XDG_CACHE_HOME"]).expanduser().resolve()
    else:
        loghome = HOME / ".cache"

    if "XDG_DATA_HOME" in environ:
        datahome = Path(environ["XDG_DATA_HOME"]).expanduser().resolve()
    else:
        datahome = HOME / ".local" / "share"

    return confighome, loghome / PKGNAME / "log", datahome


CONFIGHOME, LOGDIR, DATAHOME = _platform_dirs()


USERCONFIGDIR = CONFIGHOME / PKGNAME

# Logging configuration
LOGCONFIGPATH = USERCONFIGDIR / "logging.json"
LOGPATH = LOGDIR / "ofxtools.log"

DATADIR = DATAHOME / PKGNAME


def configure_logging(level: int | None = None) -> None:
    """
    Set up logging from user config file.
    Fall back to library default, and create user config file.
    Create directory to save logs from FileHandlers.
    """
    LOGDIR.mkdir(parents=True, exist_ok=True)
    USERCONFIGDIR.mkdir(parents=True, exist_ok=True)

    config: Any = None

    if LOGCONFIGPATH.exists():
        try:
            with open(LOGCONFIGPATH) as f:
                config = json.load(f)
            if not config:
                raise ValueError("Empty log config")
        except Exception:
            config = None

    if config is None or config == _STDOUT_LOGCONFIG:
        config = copy.deepcopy(DEFAULTLOGCONFIG)
        with open(LOGCONFIGPATH, "w") as f:
            json.dump(config, f, indent=4)

    if level is not None:
        if level not in (
            logging.DEBUG,
            logging.INFO,
            logging.WARNING,
            logging.ERROR,
            logging.CRITICAL,
        ):
            raise ValueError(f"Invalid logging level: {level}")
        for cfg in config["loggers"].values():
            cfg["level"] = level

    logging.config.dictConfig(config)
    logging.captureWarnings(True)


DEFAULTLOGCONFIG: dict[str, Any] = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "simple": {"style": "{", "format": "{name} [{levelname}] - {message}"},
        "timestamped": {
            "style": "{",
            "format": "{asctime} - {name} [{levelname}] - {message}",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            # Not stdout, where ofxget writes OFX data
            "stream": "ext://sys.stderr",
            "formatter": "simple",
        },
        "logfile": {
            "class": "logging.FileHandler",
            "filename": str(LOGPATH),
            "formatter": "timestamped",
        },
    },
    "loggers": {"": {"level": "WARNING", "handlers": ["console"]}},
}

# The default before the log went to stderr: it went to stdout, mixed into
# ofxget's output.  A user's logging config that is still this is replaced.
_STDOUT_LOGCONFIG = copy.deepcopy(DEFAULTLOGCONFIG)
_STDOUT_LOGCONFIG["handlers"]["console"]["stream"] = "ext://sys.stdout"
