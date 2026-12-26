"""
Base classes for OFX message wrappers

These can't be defined in models.base because models.common.STATUS would
create circular imports.
"""

from __future__ import annotations

__all__ = ["TrnRq", "TrnRs", "SyncRqList", "SyncRsList"]


from typing import TYPE_CHECKING

# local imports
from ofxtools.models.base import Aggregate
from ofxtools.models.common import OFXEXTENSION, STATUS
from ofxtools.Types import Bool, DateTime, String, SubAggregate
from ofxtools.utils import override

if TYPE_CHECKING:
    from typing import Any

    from typing_extensions import TypeVar

    # List item type; see ofxtools.models.base
    _I = TypeVar("_I", default=Any)
else:
    from typing import TypeVar

    _I = TypeVar("_I")


class TrnRq(Aggregate):
    """
    Base class for *TRNRQ wrappers.

    OFX section 2.4.6.1
    """

    trnuid = String(36, required=True)
    cltcookie = String(32)
    tan = String(80)
    ofxextension = SubAggregate(OFXEXTENSION)


class TrnRs(Aggregate):
    """
    Base class for *TRNRS wrappers.

    OFX section 2.4.6.1
    """

    trnuid = String(36, required=True)
    status = SubAggregate(STATUS, required=True)
    cltcookie = String(32)
    ofxextension = SubAggregate(OFXEXTENSION)


class TranList(Aggregate[_I]):
    """
    Base class for OFX *TRANLIST

    Cf. OFX section 3.2.7
    """

    dtstart = DateTime(required=True)
    dtend = DateTime(required=True)

    @override
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} dtstart='{self.dtstart}' dtend='{self.dtend}' len={len(self)}>"


class SyncRqList(Aggregate[_I]):
    """Base class for *SYNCRQ"""

    token = String(10)
    tokenonly = Bool()
    refresh = Bool()
    rejectifmissing = Bool(required=True)

    requiredMutexes = [["token", "tokenonly", "refresh"]]


class SyncRsList(Aggregate[_I]):
    """Base class for *SYNCRS"""

    token = String(10, required=True)
    lostsync = Bool()
