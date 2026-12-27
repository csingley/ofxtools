"""
Data synchronization for banking - OFX Section 11.12
"""

from __future__ import annotations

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


from typing import ClassVar, final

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
from ofxtools.models.base import typed_init
from ofxtools.models.wrapperbases import SyncRqList, SyncRsList
from ofxtools.Types import ListAggregate


@final
@typed_init
class STPCHKSYNCRQ(SyncRqList[STPCHKTRNRQ]):
    """OFX section 11.12.1.1"""

    bankacctfrom: BANKACCTFROM
    stpchktrnrq: ClassVar = ListAggregate(STPCHKTRNRQ)


@final
@typed_init
class STPCHKSYNCRS(SyncRsList[STPCHKTRNRS]):
    """OFX section 11.12.1.2"""

    bankacctfrom: BANKACCTFROM
    stpchktrnrs: ClassVar = ListAggregate(STPCHKTRNRS)


@final
@typed_init
class INTRASYNCRQ(SyncRqList[INTRATRNRQ]):
    """OFX section 11.12.2.1"""

    bankacctfrom: BANKACCTFROM | None = None
    ccacctfrom: CCACCTFROM | None = None
    intratrnrq: ClassVar = ListAggregate(INTRATRNRQ)

    requiredMutexes = [*SyncRqList.requiredMutexes, ["bankacctfrom", "ccacctfrom"]]


@final
@typed_init
class INTRASYNCRS(SyncRsList[INTRATRNRS]):
    """OFX section 11.12.2.2"""

    bankacctfrom: BANKACCTFROM | None = None
    ccacctfrom: CCACCTFROM | None = None
    intratrnrs: ClassVar = ListAggregate(INTRATRNRS)

    requiredMutexes = [["bankacctfrom", "ccacctfrom"]]


@final
@typed_init
class INTERSYNCRQ(SyncRqList[INTERTRNRQ]):
    """OFX section 11.12.3.1"""

    bankacctfrom: BANKACCTFROM | None = None
    ccacctfrom: CCACCTFROM | None = None
    intertrnrq: ClassVar = ListAggregate(INTERTRNRQ)

    requiredMutexes = [*SyncRqList.requiredMutexes, ["bankacctfrom", "ccacctfrom"]]


@final
@typed_init
class INTERSYNCRS(SyncRsList[INTERTRNRS]):
    """OFX section 11.12.3.2"""

    bankacctfrom: BANKACCTFROM | None = None
    ccacctfrom: CCACCTFROM | None = None
    intertrnrs: ClassVar = ListAggregate(INTERTRNRS)

    requiredMutexes = [["bankacctfrom", "ccacctfrom"]]


@final
@typed_init
class WIRESYNCRQ(SyncRqList[WIRETRNRQ]):
    """OFX section 11.12.4.1"""

    bankacctfrom: BANKACCTFROM
    wiretrnrq: ClassVar = ListAggregate(WIRETRNRQ)


@final
@typed_init
class WIRESYNCRS(SyncRsList[WIRETRNRS]):
    """OFX section 11.12.4.2"""

    bankacctfrom: BANKACCTFROM
    wiretrnrs: ClassVar = ListAggregate(WIRETRNRS)


@final
@typed_init
class RECINTRASYNCRQ(SyncRqList[RECINTRATRNRQ]):
    """OFX section 11.12.5.1"""

    bankacctfrom: BANKACCTFROM | None = None
    ccacctfrom: CCACCTFROM | None = None
    recintratrnrq: ClassVar = ListAggregate(RECINTRATRNRQ)

    requiredMutexes = [*SyncRqList.requiredMutexes, ["bankacctfrom", "ccacctfrom"]]


@final
@typed_init
class RECINTRASYNCRS(SyncRsList[RECINTRATRNRS]):
    """OFX section 11.12.5.2"""

    bankacctfrom: BANKACCTFROM | None = None
    ccacctfrom: CCACCTFROM | None = None
    recintratrnrs: ClassVar = ListAggregate(RECINTRATRNRS)

    requiredMutexes = [["bankacctfrom", "ccacctfrom"]]


@final
@typed_init
class RECINTERSYNCRQ(SyncRqList[RECINTERTRNRQ]):
    """OFX section 11.12.5.1"""

    bankacctfrom: BANKACCTFROM | None = None
    ccacctfrom: CCACCTFROM | None = None
    recintertrnrq: ClassVar = ListAggregate(RECINTERTRNRQ)

    requiredMutexes = [*SyncRqList.requiredMutexes, ["bankacctfrom", "ccacctfrom"]]


@final
@typed_init
class RECINTERSYNCRS(SyncRsList[RECINTERTRNRS]):
    """OFX section 11.12.5.2"""

    bankacctfrom: BANKACCTFROM | None = None
    ccacctfrom: CCACCTFROM | None = None
    recintertrnrs: ClassVar = ListAggregate(RECINTERTRNRS)

    requiredMutexes = [["bankacctfrom", "ccacctfrom"]]


@final
@typed_init
class BANKMAILSYNCRQ(SyncRqList[BANKMAILTRNRQ]):
    """OFX section 11.12.7.1"""

    incimages: bool
    usehtml: bool
    bankacctfrom: BANKACCTFROM | None = None
    ccacctfrom: CCACCTFROM | None = None
    bankmailtrnrq: ClassVar = ListAggregate(BANKMAILTRNRQ)

    requiredMutexes = [*SyncRqList.requiredMutexes, ["bankacctfrom", "ccacctfrom"]]


@final
@typed_init
class BANKMAILSYNCRS(SyncRsList[BANKMAILTRNRS]):
    """OFX section 11.12.7.2"""

    bankacctfrom: BANKACCTFROM | None = None
    ccacctfrom: CCACCTFROM | None = None
    bankmailtrnrs: ClassVar = ListAggregate(BANKMAILTRNRS)

    requiredMutexes = [["bankacctfrom", "ccacctfrom"]]
