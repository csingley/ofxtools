"""
Payment mail - OFX Section 12.8
"""

from __future__ import annotations

from typing import TYPE_CHECKING

__all__ = [
    "PMTMAILRQ",
    "PMTMAILRS",
    "PMTMAILTRNRQ",
    "PMTMAILTRNRS",
    "PMTMAILSYNCRQ",
    "PMTMAILSYNCRS",
]


from typing import Annotated, ClassVar, final

from ofxtools.models.base import Aggregate, typed_init
from ofxtools.models.billpay.common import PMTINFO
from ofxtools.models.email import MAIL
from ofxtools.models.wrapperbases import SyncRqList, SyncRsList, TrnRq, TrnRs
from ofxtools.Types import Length, ListAggregate


@final
@typed_init
class PMTMAILRQ(Aggregate):
    """OFX Section 12.8.1.1"""

    mail: MAIL
    srvrtid: Annotated[str | None, Length(10)] = None
    pmtinfo: PMTINFO | None = None


@final
@typed_init
class PMTMAILRS(Aggregate):
    """OFX Section 12.8.1.2"""

    mail: MAIL
    srvrtid: Annotated[str | None, Length(10)] = None
    pmtinfo: PMTINFO | None = None


@final
@typed_init
class PMTMAILTRNRQ(TrnRq):
    """OFX Section 12.8.1.1"""

    pmtmailrq: PMTMAILRQ


@final
@typed_init
class PMTMAILTRNRS(TrnRs):
    """OFX Section 12.8.1.2"""

    pmtmailrs: PMTMAILRS | None = None


@final
@typed_init
class PMTMAILSYNCRQ(SyncRqList[PMTMAILTRNRQ]):
    """OFX Section 12.8.2.1"""

    incimages: bool
    usehtml: bool
    pmtmailtrnrq: ClassVar = ListAggregate(PMTMAILTRNRQ)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: PMTMAILTRNRQ,
            token: str | None = None,
            tokenonly: bool | None = None,
            refresh: bool | None = None,
            rejectifmissing: bool,
            incimages: bool,
            usehtml: bool,
        ) -> None: ...


@final
@typed_init
class PMTMAILSYNCRS(SyncRsList[PMTMAILTRNRS]):
    """OFX Section 12.8.2.2"""

    pmtmailtrnrs: ClassVar = ListAggregate(PMTMAILTRNRS)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: PMTMAILTRNRS,
            token: str,
            lostsync: bool | None = None,
        ) -> None: ...
