from importlib.metadata import version

from ofxtools.Client import OFXClient
from ofxtools.Parser import OFXTree

__all__ = ["OFXClient", "OFXTree", "__version__"]

__version__ = version("ofxtools")
