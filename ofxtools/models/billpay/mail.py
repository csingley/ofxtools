"""
Payment mail - OFX Section 12.8
"""

__all__ = [
    "PMTMAILRQ",
    "PMTMAILRS",
    "PMTMAILTRNRQ",
    "PMTMAILTRNRS",
    "PMTMAILSYNCRQ",
    "PMTMAILSYNCRS",
]


from typing import final

from ofxtools.models.base import Aggregate
from ofxtools.models.billpay.common import PMTINFO
from ofxtools.models.email import MAIL
from ofxtools.models.wrapperbases import SyncRqList, SyncRsList, TrnRq, TrnRs
from ofxtools.Types import Bool, ListAggregate, String, SubAggregate


@final
class PMTMAILRQ(Aggregate):
    """OFX Section 12.8.1.1"""

    mail = SubAggregate(MAIL, required=True)
    srvrtid = String(10)
    pmtinfo = SubAggregate(PMTINFO)


@final
class PMTMAILRS(Aggregate):
    """OFX Section 12.8.1.2"""

    mail = SubAggregate(MAIL, required=True)
    srvrtid = String(10)
    pmtinfo = SubAggregate(PMTINFO)


@final
class PMTMAILTRNRQ(TrnRq):
    """OFX Section 12.8.1.1"""

    pmtmailrq = SubAggregate(PMTMAILRQ, required=True)


@final
class PMTMAILTRNRS(TrnRs):
    """OFX Section 12.8.1.2"""

    pmtmailrs = SubAggregate(PMTMAILRS)


@final
class PMTMAILSYNCRQ(SyncRqList[PMTMAILTRNRQ]):
    """OFX Section 12.8.2.1"""

    incimages = Bool(required=True)
    usehtml = Bool(required=True)
    pmtmailtrnrq = ListAggregate(PMTMAILTRNRQ)


@final
class PMTMAILSYNCRS(SyncRsList[PMTMAILTRNRS]):
    """OFX Section 12.8.2.2"""

    pmtmailtrnrs = ListAggregate(PMTMAILTRNRS)
