"""
Investment Email - OFX Section 13.10
"""

from __future__ import annotations

from typing import ClassVar, final

# local imports
from ofxtools.models.base import Aggregate, typed_init
from ofxtools.models.email import MAIL
from ofxtools.models.invest.acct import INVACCTFROM
from ofxtools.models.wrapperbases import SyncRqList, SyncRsList, TrnRq, TrnRs
from ofxtools.Types import ListAggregate


@final
@typed_init
class INVMAILRQ(Aggregate):
    """OFX Section 13.10.1.1"""

    invacctfrom: INVACCTFROM | None = None
    mail: MAIL | None = None


@final
@typed_init
class INVMAILRS(Aggregate):
    """OFX Section 13.10.1.2"""

    invacctfrom: INVACCTFROM | None = None
    mail: MAIL | None = None


@final
@typed_init
class INVMAILTRNRQ(TrnRq):
    invmailrq: INVMAILRQ | None = None


@final
@typed_init
class INVMAILTRNRS(TrnRs):
    invmailrs: INVMAILRS | None = None


@final
@typed_init
class INVMAILSYNCRQ(SyncRqList[INVMAILTRNRQ]):
    """OFX Section 13.10.2.1"""

    incimages: bool
    usehtml: bool
    invacctfrom: INVACCTFROM | None = None
    invmailtrnrq: ClassVar = ListAggregate(INVMAILTRNRQ)


@final
@typed_init
class INVMAILSYNCRS(SyncRsList[INVMAILTRNRS]):
    """OFX Section 13.10.2.2"""

    invacctfrom: INVACCTFROM | None = None
    invmailtrnrs: ClassVar = ListAggregate(INVMAILTRNRS)
