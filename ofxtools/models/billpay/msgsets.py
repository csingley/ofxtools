"""
Bill pay message sets - OFX Section 12.11
"""

from __future__ import annotations

__all__ = ["BILLPAYMSGSRQV1", "BILLPAYMSGSRSV1", "BILLPAYMSGSETV1", "BILLPAYMSGSET"]


import datetime
from typing import Annotated, ClassVar, final

# local imports
from ofxtools.models.base import Aggregate, AggregateList, ElementList, typed_init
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
    AggregateList[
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


@final
@typed_init
class BILLPAYMSGSRSV1(
    AggregateList[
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


@final
@typed_init
class BILLPAYMSGSET(Aggregate):
    """OFX section 12.11.2"""

    billpaymsgsetv1: BILLPAYMSGSETV1
