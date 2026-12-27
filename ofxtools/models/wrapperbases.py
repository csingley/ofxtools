"""
Base classes for OFX message wrappers

These can't be defined in models.base because models.common.STATUS would
create circular imports.
"""

from __future__ import annotations

__all__ = ["TrnRq", "TrnRs", "SyncRqList", "SyncRsList"]


import datetime
from collections.abc import Sequence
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

    trnuid: String[str] = String(36, required=True)
    cltcookie: String[str | None] = String(32)
    tan: String[str | None] = String(80)
    ofxextension: SubAggregate[OFXEXTENSION | None] = SubAggregate(OFXEXTENSION)


class TrnRs(Aggregate):
    """
    Base class for *TRNRS wrappers.

    OFX section 2.4.6.1
    """

    trnuid: String[str] = String(36, required=True)
    status: SubAggregate[STATUS] = SubAggregate(STATUS, required=True)
    cltcookie: String[str | None] = String(32)
    ofxextension: SubAggregate[OFXEXTENSION | None] = SubAggregate(OFXEXTENSION)


class TranList(Aggregate[_I]):
    """
    Base class for OFX *TRANLIST

    Cf. OFX section 3.2.7
    """

    dtstart: DateTime[datetime.datetime] = DateTime(required=True)
    dtend: DateTime[datetime.datetime] = DateTime(required=True)

    @override
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} dtstart='{self.dtstart}' dtend='{self.dtend}' len={len(self)}>"


class SyncRqList(Aggregate[_I]):
    """Base class for *SYNCRQ"""

    token: String[str | None] = String(10)
    tokenonly: Bool[bool | None] = Bool()
    refresh: Bool[bool | None] = Bool()
    rejectifmissing: Bool[bool] = Bool(required=True)

    requiredMutexes: Sequence[Sequence[str]] = [["token", "tokenonly", "refresh"]]


class SyncRsList(Aggregate[_I]):
    """Base class for *SYNCRS"""

    token: String[str] = String(10, required=True)
    lostsync: Bool[bool | None] = Bool()
