"""
Data synchronization for banking - OFX Section 11.12
"""

__all__ = [
    "STPCHKSYNCRQ",
    "STPCHKSYNCRS",
    "INTRASYNCRQ",
    "INTRASYNCRS",
    "INTERSYNCRQ",
    "INTERSYNCRS",
    "WIRESYNCRQ",
    "WIRESYNCRS",
    "RECINTRASYNCRQ",
    "RECINTRASYNCRS",
    "RECINTERSYNCRQ",
    "RECINTERSYNCRS",
    "BANKMAILSYNCRQ",
    "BANKMAILSYNCRS",
]


from typing import final

# local imports
from ofxtools.models.bank.interxfer import INTERTRNRQ, INTERTRNRS
from ofxtools.models.bank.mail import BANKMAILTRNRQ, BANKMAILTRNRS
from ofxtools.models.bank.recur import (
    RECINTERTRNRQ,
    RECINTERTRNRS,
    RECINTRATRNRQ,
    RECINTRATRNRS,
)
from ofxtools.models.bank.stmt import BANKACCTFROM, CCACCTFROM
from ofxtools.models.bank.stpchk import STPCHKTRNRQ, STPCHKTRNRS
from ofxtools.models.bank.wire import WIRETRNRQ, WIRETRNRS
from ofxtools.models.bank.xfer import INTRATRNRQ, INTRATRNRS
from ofxtools.models.wrapperbases import SyncRqList, SyncRsList
from ofxtools.Types import Bool, ListAggregate, SubAggregate


@final
class STPCHKSYNCRQ(SyncRqList[STPCHKTRNRQ]):
    """OFX section 11.12.1.1"""

    bankacctfrom = SubAggregate(BANKACCTFROM, required=True)
    stpchktrnrq = ListAggregate(STPCHKTRNRQ)


@final
class STPCHKSYNCRS(SyncRsList[STPCHKTRNRS]):
    """OFX section 11.12.1.2"""

    bankacctfrom = SubAggregate(BANKACCTFROM, required=True)
    stpchktrnrs = ListAggregate(STPCHKTRNRS)


@final
class INTRASYNCRQ(SyncRqList[INTRATRNRQ]):
    """OFX section 11.12.2.1"""

    bankacctfrom = SubAggregate(BANKACCTFROM)
    ccacctfrom = SubAggregate(CCACCTFROM)
    intratrnrq = ListAggregate(INTRATRNRQ)

    requiredMutexes = [*SyncRqList.requiredMutexes, ["bankacctfrom", "ccacctfrom"]]


@final
class INTRASYNCRS(SyncRsList[INTRATRNRS]):
    """OFX section 11.12.2.2"""

    bankacctfrom = SubAggregate(BANKACCTFROM)
    ccacctfrom = SubAggregate(CCACCTFROM)
    intratrnrs = ListAggregate(INTRATRNRS)

    requiredMutexes = [["bankacctfrom", "ccacctfrom"]]


@final
class INTERSYNCRQ(SyncRqList[INTERTRNRQ]):
    """OFX section 11.12.3.1"""

    bankacctfrom = SubAggregate(BANKACCTFROM)
    ccacctfrom = SubAggregate(CCACCTFROM)
    intertrnrq = ListAggregate(INTERTRNRQ)

    requiredMutexes = [*SyncRqList.requiredMutexes, ["bankacctfrom", "ccacctfrom"]]


@final
class INTERSYNCRS(SyncRsList[INTERTRNRS]):
    """OFX section 11.12.3.2"""

    bankacctfrom = SubAggregate(BANKACCTFROM)
    ccacctfrom = SubAggregate(CCACCTFROM)
    intertrnrs = ListAggregate(INTERTRNRS)

    requiredMutexes = [["bankacctfrom", "ccacctfrom"]]


@final
class WIRESYNCRQ(SyncRqList[WIRETRNRQ]):
    """OFX section 11.12.4.1"""

    bankacctfrom = SubAggregate(BANKACCTFROM, required=True)
    wiretrnrq = ListAggregate(WIRETRNRQ)


@final
class WIRESYNCRS(SyncRsList[WIRETRNRS]):
    """OFX section 11.12.4.2"""

    bankacctfrom = SubAggregate(BANKACCTFROM, required=True)
    wiretrnrs = ListAggregate(WIRETRNRS)


@final
class RECINTRASYNCRQ(SyncRqList[RECINTRATRNRQ]):
    """OFX section 11.12.5.1"""

    bankacctfrom = SubAggregate(BANKACCTFROM)
    ccacctfrom = SubAggregate(CCACCTFROM)
    recintratrnrq = ListAggregate(RECINTRATRNRQ)

    requiredMutexes = [*SyncRqList.requiredMutexes, ["bankacctfrom", "ccacctfrom"]]


@final
class RECINTRASYNCRS(SyncRsList[RECINTRATRNRS]):
    """OFX section 11.12.5.2"""

    bankacctfrom = SubAggregate(BANKACCTFROM)
    ccacctfrom = SubAggregate(CCACCTFROM)
    recintratrnrs = ListAggregate(RECINTRATRNRS)

    requiredMutexes = [["bankacctfrom", "ccacctfrom"]]


@final
class RECINTERSYNCRQ(SyncRqList[RECINTERTRNRQ]):
    """OFX section 11.12.5.1"""

    bankacctfrom = SubAggregate(BANKACCTFROM)
    ccacctfrom = SubAggregate(CCACCTFROM)
    recintertrnrq = ListAggregate(RECINTERTRNRQ)

    requiredMutexes = [*SyncRqList.requiredMutexes, ["bankacctfrom", "ccacctfrom"]]


@final
class RECINTERSYNCRS(SyncRsList[RECINTERTRNRS]):
    """OFX section 11.12.5.2"""

    bankacctfrom = SubAggregate(BANKACCTFROM)
    ccacctfrom = SubAggregate(CCACCTFROM)
    recintertrnrs = ListAggregate(RECINTERTRNRS)

    requiredMutexes = [["bankacctfrom", "ccacctfrom"]]


@final
class BANKMAILSYNCRQ(SyncRqList[BANKMAILTRNRQ]):
    """OFX section 11.12.7.1"""

    incimages = Bool(required=True)
    usehtml = Bool(required=True)
    bankacctfrom = SubAggregate(BANKACCTFROM)
    ccacctfrom = SubAggregate(CCACCTFROM)
    bankmailtrnrq = ListAggregate(BANKMAILTRNRQ)

    requiredMutexes = [*SyncRqList.requiredMutexes, ["bankacctfrom", "ccacctfrom"]]


@final
class BANKMAILSYNCRS(SyncRsList[BANKMAILTRNRS]):
    """OFX section 11.12.7.2"""

    bankacctfrom = SubAggregate(BANKACCTFROM)
    ccacctfrom = SubAggregate(CCACCTFROM)
    bankmailtrnrs = ListAggregate(BANKMAILTRNRS)

    requiredMutexes = [["bankacctfrom", "ccacctfrom"]]
