"""
Keep the test run out of the real user's home directory.

``ofxtools.config`` works out the user's config, log and data directories
when it's imported, and ``ofxtools.scripts.ofxget`` reads the user's
``ofxget.cfg`` when it's imported.  So point every variable those directories
come from at a scratch directory before any test module imports ofxtools.
"""

# stdlib imports
import os
import shutil
import sys
import tempfile
from pathlib import Path

if "ofxtools" in sys.modules:
    raise RuntimeError(
        "ofxtools was imported before tests/conftest.py could isolate it "
        + "from the user's home directory"
    )

_FAKE_HOME = Path(tempfile.mkdtemp(prefix="ofxtools-tests-home-")).resolve()

for _var in ("HOME", "USERPROFILE", "APPDATA"):
    os.environ[_var] = str(_FAKE_HOME)
os.environ["XDG_CONFIG_HOME"] = str(_FAKE_HOME / ".config")
os.environ["XDG_CACHE_HOME"] = str(_FAKE_HOME / ".cache")
os.environ["XDG_DATA_HOME"] = str(_FAKE_HOME / ".local" / "share")

# local imports
from ofxtools import config  # noqa: E402

for _path in (config.USERCONFIGDIR, config.LOGPATH, config.DATADIR):
    if not _path.resolve().is_relative_to(_FAKE_HOME):
        raise RuntimeError(f"{_path} is outside the scratch home {_FAKE_HOME}")


def pytest_unconfigure(config):
    shutil.rmtree(_FAKE_HOME, ignore_errors=True)


def pytest_configure(config):
    # A test that passes a lowercase identifier must expect the warning
    config.addinivalue_line(
        "filterwarnings", "error::ofxtools.utils.SecurityIdentifierWarning"
    )
