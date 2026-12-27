"""
Investment Email - OFX Section 13.10
"""

from typing import final

# local imports
from ofxtools.models.base import Aggregate
from ofxtools.models.email import MAIL
from ofxtools.models.invest.acct import INVACCTFROM
from ofxtools.models.wrapperbases import SyncRqList, SyncRsList, TrnRq, TrnRs
from ofxtools.Types import Bool, ListAggregate, SubAggregate


@final
class INVMAILRQ(Aggregate):
    """OFX Section 13.10.1.1"""

    invacctfrom = SubAggregate(INVACCTFROM)
    mail = SubAggregate(MAIL)


@final
class INVMAILRS(Aggregate):
    """OFX Section 13.10.1.2"""

    invacctfrom = SubAggregate(INVACCTFROM)
    mail = SubAggregate(MAIL)


@final
class INVMAILTRNRQ(TrnRq):
    invmailrq = SubAggregate(INVMAILRQ)


@final
class INVMAILTRNRS(TrnRs):
    invmailrs = SubAggregate(INVMAILRS)


@final
class INVMAILSYNCRQ(SyncRqList[INVMAILTRNRQ]):
    """OFX Section 13.10.2.1"""

    incimages = Bool(required=True)
    usehtml = Bool(required=True)
    invacctfrom = SubAggregate(INVACCTFROM)
    invmailtrnrq = ListAggregate(INVMAILTRNRQ)


@final
class INVMAILSYNCRS(SyncRsList[INVMAILTRNRS]):
    """OFX Section 13.10.2.2"""

    invacctfrom = SubAggregate(INVACCTFROM)
    invmailtrnrs = ListAggregate(INVMAILTRNRS)
