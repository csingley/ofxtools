"""
Base classes for OFX message wrappers

These can't be defined in models.base because models.common.STATUS would
create circular imports.
"""

from __future__ import annotations

__all__ = ["TrnRq", "TrnRs", "SyncRqList", "SyncRsList", "WrapperIds"]


import datetime
from collections.abc import Sequence
from typing import TYPE_CHECKING, Annotated

# local imports
from ofxtools.models.base import Aggregate, AggregateList, typed_init
from ofxtools.models.common import OFXEXTENSION, STATUS
from ofxtools.Types import Length
from ofxtools.utils import override

if TYPE_CHECKING:
    from typing import Any

    from typing_extensions import TypeVar

    # List item type; see ofxtools.models.base
    _I = TypeVar("_I", default=Any)
else:
    from typing import TypeVar

    _I = TypeVar("_I")


@typed_init
class TrnRq(Aggregate):
    """
    Base class for *TRNRQ wrappers.

    OFX section 2.4.6.1
    """

    trnuid: Annotated[str, Length(36)]
    cltcookie: Annotated[str | None, Length(32)] = None
    tan: Annotated[str | None, Length(80)] = None
    ofxextension: OFXEXTENSION | None = None


@typed_init
class TrnRs(Aggregate):
    """
    Base class for *TRNRS wrappers.

    OFX section 2.4.6.1
    """

    trnuid: Annotated[str, Length(36)]
    status: STATUS
    cltcookie: Annotated[str | None, Length(32)] = None
    ofxextension: OFXEXTENSION | None = None


@typed_init
class TranList(AggregateList[_I]):
    """
    Base class for OFX *TRANLIST

    Cf. OFX section 3.2.7
    """

    dtstart: datetime.datetime
    dtend: datetime.datetime

    @override
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} dtstart='{self.dtstart}' dtend='{self.dtend}' len={len(self)}>"


class WrapperIds:
    """
    Mixin for statements: the message set's ``statements`` property copies
    TRNUID and CLTCOOKIE onto each statement from its transaction wrapper.
    They're None on statements obtained otherwise.

    These aren't OFX elements of the statement, so they're declared outside
    the ``Aggregate``, where annotations declare elements.
    """

    trnuid: str | None = None
    cltcookie: str | None = None


@typed_init
class SyncRqList(AggregateList[_I]):
    """Base class for *SYNCRQ"""

    token: Annotated[str | None, Length(10)] = None
    tokenonly: bool | None = None
    refresh: bool | None = None
    rejectifmissing: bool

    requiredMutexes: Sequence[Sequence[str]] = [["token", "tokenonly", "refresh"]]


@typed_init
class SyncRsList(AggregateList[_I]):
    """Base class for *SYNCRS"""

    token: Annotated[str, Length(10)]
    lostsync: bool | None = None
