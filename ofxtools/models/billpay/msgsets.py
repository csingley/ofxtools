"""
Bill pay message sets - OFX Section 12.11
"""

from __future__ import annotations

from typing import TYPE_CHECKING

__all__ = ["BILLPAYMSGSRQV1", "BILLPAYMSGSRSV1", "BILLPAYMSGSETV1", "BILLPAYMSGSET"]


import datetime
from typing import Annotated, ClassVar, final

# local imports
from ofxtools.models.base import Aggregate, ElementList, typed_init
from ofxtools.models.billpay.list import PAYEETRNRQ, PAYEETRNRS
from ofxtools.models.billpay.mail import (
    PMTMAILSYNCRQ,
    PMTMAILSYNCRS,
    PMTMAILTRNRQ,
    PMTMAILTRNRS,
)
from ofxtools.models.billpay.pmt import PMTINQTRNRQ, PMTINQTRNRS, PMTTRNRQ, PMTTRNRS
from ofxtools.models.billpay.recur import RECPMTTRNRQ, RECPMTTRNRS
from ofxtools.models.billpay.sync import (
    PAYEESYNCRQ,
    PAYEESYNCRS,
    PMTSYNCRQ,
    PMTSYNCRS,
    RECPMTSYNCRQ,
    RECPMTSYNCRS,
)
from ofxtools.models.common import MSGSETCORE
from ofxtools.Types import (
    Length,
    ListAggregate,
    ListElement,
    OneOf,
)

DAYS = ("MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY", "SUNDAY")


@final
@typed_init
class BILLPAYMSGSRQV1(
    Aggregate[
        PMTTRNRQ
        | RECPMTTRNRQ
        | PAYEETRNRQ
        | PMTINQTRNRQ
        | PMTMAILTRNRQ
        | PMTSYNCRQ
        | RECPMTSYNCRQ
        | PAYEESYNCRQ
        | PMTMAILSYNCRQ
    ]
):
    """OFX section 12.11.1.1"""

    pmttrnrq: ClassVar = ListAggregate(PMTTRNRQ)
    recpmttrnrq: ClassVar = ListAggregate(RECPMTTRNRQ)
    payeetrnrq: ClassVar = ListAggregate(PAYEETRNRQ)
    pmtinqtrnrq: ClassVar = ListAggregate(PMTINQTRNRQ)
    pmtmailtrnrq: ClassVar = ListAggregate(PMTMAILTRNRQ)
    pmtsyncrq: ClassVar = ListAggregate(PMTSYNCRQ)
    recpmtsyncrq: ClassVar = ListAggregate(RECPMTSYNCRQ)
    payeesyncrq: ClassVar = ListAggregate(PAYEESYNCRQ)
    pmtmailsyncrq: ClassVar = ListAggregate(PMTMAILSYNCRQ)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: PMTTRNRQ
            | RECPMTTRNRQ
            | PAYEETRNRQ
            | PMTINQTRNRQ
            | PMTMAILTRNRQ
            | PMTSYNCRQ
            | RECPMTSYNCRQ
            | PAYEESYNCRQ
            | PMTMAILSYNCRQ,
        ) -> None: ...


@final
@typed_init
class BILLPAYMSGSRSV1(
    Aggregate[
        PMTTRNRS
        | RECPMTTRNRS
        | PAYEETRNRS
        | PMTINQTRNRS
        | PMTMAILTRNRS
        | PMTSYNCRS
        | RECPMTSYNCRS
        | PAYEESYNCRS
        | PMTMAILSYNCRS
    ]
):
    """OFX section 12.11.1.2"""

    pmttrnrs: ClassVar = ListAggregate(PMTTRNRS)
    recpmttrnrs: ClassVar = ListAggregate(RECPMTTRNRS)
    payeetrnrs: ClassVar = ListAggregate(PAYEETRNRS)
    pmtinqtrnrs: ClassVar = ListAggregate(PMTINQTRNRS)
    pmtmailtrns: ClassVar = ListAggregate(PMTMAILTRNRS)
    pmtsyncrs: ClassVar = ListAggregate(PMTSYNCRS)
    recpmtsyncrs: ClassVar = ListAggregate(RECPMTSYNCRS)
    payeesyncrs: ClassVar = ListAggregate(PAYEESYNCRS)
    pmtmailsyncrs: ClassVar = ListAggregate(PMTMAILSYNCRS)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: PMTTRNRS
            | RECPMTTRNRS
            | PAYEETRNRS
            | PMTINQTRNRS
            | PMTMAILTRNRS
            | PMTSYNCRS
            | RECPMTSYNCRS
            | PAYEESYNCRS
            | PMTMAILSYNCRS,
        ) -> None: ...


@final
@typed_init
class BILLPAYMSGSETV1(ElementList[str]):
    """OFX section 12.11.2"""

    msgsetcore: MSGSETCORE
    dayswith: Annotated[int, Length(3)]
    dfltdaystopay: Annotated[int, Length(3)]
    xferdayswith: Annotated[int, Length(3)]
    xferdfltdaystopay: Annotated[int, Length(3)]
    procdaysoff: ClassVar = ListElement(OneOf(*DAYS))
    procendtm: datetime.time
    modelwnd: Annotated[int, Length(3)]
    postprocwnd: Annotated[int, Length(3)]
    stsviamods: bool
    pmtbyaddr: bool
    pmtbyxfer: bool
    pmtbypayeeid: bool
    canaddpayee: bool
    hasextdpmt: bool
    canmodpmts: bool
    canmodmdls: bool
    difffirstpmt: bool
    difflastpmt: bool
    billpubcontext: bool | None = None

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: str,
            msgsetcore: MSGSETCORE,
            dayswith: int,
            dfltdaystopay: int,
            xferdayswith: int,
            xferdfltdaystopay: int,
            procendtm: datetime.time,
            modelwnd: int,
            postprocwnd: int,
            stsviamods: bool,
            pmtbyaddr: bool,
            pmtbyxfer: bool,
            pmtbypayeeid: bool,
            canaddpayee: bool,
            hasextdpmt: bool,
            canmodpmts: bool,
            canmodmdls: bool,
            difffirstpmt: bool,
            difflastpmt: bool,
            billpubcontext: bool | None = None,
        ) -> None: ...


@final
@typed_init
class BILLPAYMSGSET(Aggregate):
    """OFX section 12.11.2"""

    billpaymsgsetv1: BILLPAYMSGSETV1
