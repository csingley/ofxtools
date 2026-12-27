"""
Banking message sets
"""

from __future__ import annotations

__all__ = [
    "BANKMSGSRQV1",
    "BANKMSGSRSV1",
    "XFERPROF",
    "STPCHKPROF",
    "EMAILPROF",
    "BANKMSGSETV1",
    "BANKMSGSET",
    "CREDITCARDMSGSRQV1",
    "CREDITCARDMSGSRSV1",
    "CREDITCARDMSGSETV1",
    "CREDITCARDMSGSET",
    "INTERXFERMSGSRQV1",
    "INTERXFERMSGSRSV1",
    "INTERXFERMSGSETV1",
    "INTERXFERMSGSET",
    "WIREXFERMSGSRQV1",
    "WIREXFERMSGSRSV1",
    "WIREXFERMSGSETV1",
    "WIREXFERMSGSET",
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
from ofxtools.models.bank.stmt import (
    ACCTTYPES,
    CCSTMTRQ,
    CCSTMTRS,
    CCSTMTTRNRQ,
    CCSTMTTRNRS,
    STMTRQ,
    STMTRS,
    STMTTRNRQ,
    STMTTRNRS,
)
from ofxtools.models.bank.stmtend import (
    CCSTMTENDRQ,
    CCSTMTENDRS,
    CCSTMTENDTRNRQ,
    CCSTMTENDTRNRS,
    STMTENDRQ,
    STMTENDRS,
    STMTENDTRNRQ,
    STMTENDTRNRS,
)
from ofxtools.models.bank.stpchk import STPCHKTRNRQ, STPCHKTRNRS
from ofxtools.models.bank.sync import (
    BANKMAILSYNCRQ,
    BANKMAILSYNCRS,
    INTERSYNCRQ,
    INTERSYNCRS,
    INTRASYNCRQ,
    INTRASYNCRS,
    RECINTERSYNCRQ,
    RECINTERSYNCRS,
    RECINTRASYNCRQ,
    RECINTRASYNCRS,
    STPCHKSYNCRQ,
    STPCHKSYNCRS,
    WIRESYNCRQ,
    WIRESYNCRS,
)
from ofxtools.models.bank.wire import WIRETRNRQ, WIRETRNRS
from ofxtools.models.bank.xfer import INTRATRNRQ, INTRATRNRS
from ofxtools.models.base import Aggregate, ElementList
from ofxtools.models.common import MSGSETCORE
from ofxtools.Types import (
    Bool,
    Decimal,
    Integer,
    ListAggregate,
    ListElement,
    OneOf,
    SubAggregate,
    Time,
    Unsupported,
)

DAYS = ("MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY", "SUNDAY")


@final
class BANKMSGSRQV1(
    Aggregate[
        STMTTRNRQ
        | STMTENDTRNRQ
        | STPCHKTRNRQ
        | INTRATRNRQ
        | RECINTRATRNRQ
        | BANKMAILTRNRQ
        | STPCHKSYNCRQ
        | INTRASYNCRQ
        | RECINTRASYNCRQ
        | BANKMAILSYNCRQ
    ]
):
    """OFX section 11.13.1.1.1"""

    stmttrnrq = ListAggregate(STMTTRNRQ)
    stmtendtrnrq = ListAggregate(STMTENDTRNRQ)
    stpchktrnrq = ListAggregate(STPCHKTRNRQ)
    intratrnrq = ListAggregate(INTRATRNRQ)
    recintratrnrq = ListAggregate(RECINTRATRNRQ)
    bankmailtrnrq = ListAggregate(BANKMAILTRNRQ)
    stpchksyncrq = ListAggregate(STPCHKSYNCRQ)
    intrasyncrq = ListAggregate(INTRASYNCRQ)
    recintrasyncrq = ListAggregate(RECINTRASYNCRQ)
    bankmailsyncrq = ListAggregate(BANKMAILSYNCRQ)

    @property
    def statements(self) -> list[STMTRQ | STMTENDRQ]:
        stmts: list[STMTRQ | STMTENDRQ] = []
        for trnrq in self:
            stmtrq: STMTRQ | STMTENDRQ | None = None
            if isinstance(trnrq, STMTTRNRQ):
                stmtrq = trnrq.stmtrq
            elif isinstance(trnrq, STMTENDTRNRQ):
                stmtrq = trnrq.stmtendrq

            if stmtrq is not None:
                stmts.append(stmtrq)
        return stmts


@final
class BANKMSGSRSV1(
    Aggregate[
        STMTTRNRS
        | STMTENDTRNRS
        | STPCHKTRNRS
        | INTRATRNRS
        | RECINTRATRNRS
        | BANKMAILTRNRS
        | STPCHKSYNCRS
        | INTRASYNCRS
        | RECINTRASYNCRS
        | BANKMAILSYNCRS
    ]
):
    """OFX section 11.13.1.1.2"""

    stmttrnrs = ListAggregate(STMTTRNRS)
    stmtendtrnrs = ListAggregate(STMTENDTRNRS)
    stpchktrnrs = ListAggregate(STPCHKTRNRS)
    intratrnrs = ListAggregate(INTRATRNRS)
    recintratrnrs = ListAggregate(RECINTRATRNRS)
    bankmailtrnrs = ListAggregate(BANKMAILTRNRS)
    stpchksyncrs = ListAggregate(STPCHKSYNCRS)
    intrasyncrs = ListAggregate(INTRASYNCRS)
    recintrasyncrs = ListAggregate(RECINTRASYNCRS)
    bankmailsyncrs = ListAggregate(BANKMAILSYNCRS)

    @property
    def statements(self) -> list[STMTRS | STMTENDRS]:
        stmts: list[STMTRS | STMTENDRS] = []
        for trnrs in self:
            stmtrs: STMTRS | STMTENDRS | None
            if isinstance(trnrs, STMTTRNRS):
                stmtrs = trnrs.stmtrs
            elif isinstance(trnrs, STMTENDTRNRS):
                stmtrs = trnrs.stmtendrs
            else:
                continue

            if stmtrs is not None:
                # Staple wrapper TRNUID, CLTCOOKIE onto STMTRS for convenience
                stmtrs.trnuid = trnrs.trnuid
                stmtrs.cltcookie = trnrs.cltcookie
                stmts.append(stmtrs)
        return stmts


@final
class XFERPROF(ElementList[str]):
    """OFX section 11.13.2.2"""

    procdaysoff = ListElement(OneOf(*DAYS))
    procendtm = Time(required=True)
    cansched = Bool(required=True)
    canrecur = Bool(required=True)
    canloan = Bool()
    canschedloan = Bool()
    canrecurloan = Bool()
    canmodxfers = Bool(required=True)
    canmodmdls = Bool(required=True)
    modelwnd = Integer(3, required=True)
    dayswith = Integer(3, required=True)
    dfltdaystopay = Integer(3, required=True)


@final
class STPCHKPROF(ElementList[str]):
    """OFX section 11.13.2.3"""

    procdaysoff = ListElement(OneOf(*DAYS))
    procendtm = Time(required=True)
    canuserange = Bool(required=True)
    canusedesc = Bool(required=True)
    stpchkfee = Decimal(required=True)


@final
class EMAILPROF(Aggregate):
    """OFX section 11.13.2.4"""

    canemail = Bool(required=True)
    cannotify = Bool(required=True)


@final
class BANKMSGSETV1(ElementList[str]):
    """OFX section 11.13.2.1"""

    msgsetcore = SubAggregate(MSGSETCORE, required=True)
    invalidaccttype = ListElement(OneOf(*ACCTTYPES))
    closingavail = Bool(required=True)
    pendingavail = Bool()
    xferprof = SubAggregate(XFERPROF)
    stpchkprof = SubAggregate(STPCHKPROF)
    emailprof = SubAggregate(EMAILPROF, required=True)
    imageprof = Unsupported()


@final
class BANKMSGSET(Aggregate):
    """OFX section 7.3"""

    bankmsgsetv1 = SubAggregate(BANKMSGSETV1, required=True)


@final
class CREDITCARDMSGSRQV1(Aggregate[CCSTMTTRNRQ | CCSTMTENDTRNRQ]):
    """OFX section 11.13.1.1.1"""

    ccstmttrnrq = ListAggregate(CCSTMTTRNRQ)
    ccstmtendtrnrq = ListAggregate(CCSTMTENDTRNRQ)

    @property
    def statements(self) -> list[CCSTMTRQ | CCSTMTENDRQ]:
        stmts: list[CCSTMTRQ | CCSTMTENDRQ] = []
        for trnrq in self:
            stmtrq: CCSTMTRQ | CCSTMTENDRQ | None = None
            if isinstance(trnrq, CCSTMTTRNRQ):
                stmtrq = trnrq.ccstmtrq
            elif isinstance(trnrq, CCSTMTENDTRNRQ):
                stmtrq = trnrq.ccstmtendrq

            if stmtrq is not None:
                stmts.append(stmtrq)
        return stmts


@final
class CREDITCARDMSGSRSV1(Aggregate[CCSTMTTRNRS | CCSTMTENDTRNRS]):
    """OFX section 11.13.1.1.2"""

    ccstmttrnrs = ListAggregate(CCSTMTTRNRS)
    ccstmtendtrnrs = ListAggregate(CCSTMTENDTRNRS)

    @property
    def statements(self) -> list[CCSTMTRS | CCSTMTENDRS]:
        stmts: list[CCSTMTRS | CCSTMTENDRS] = []
        for trnrs in self:
            stmtrs: CCSTMTRS | CCSTMTENDRS | None = None
            if isinstance(trnrs, CCSTMTTRNRS):
                stmtrs = trnrs.ccstmtrs
            else:
                if not isinstance(trnrs, CCSTMTENDTRNRS):
                    raise TypeError(
                        f"Expected CCSTMTENDTRNRS, got {type(trnrs).__name__}"
                    )
                stmtrs = trnrs.ccstmtendrs

            if stmtrs is not None:
                # Staple wrapper TRNUID, CLTCOOKIE onto STMTRS for convenience
                stmtrs.trnuid = trnrs.trnuid
                stmtrs.cltcookie = trnrs.cltcookie
                stmts.append(stmtrs)
        return stmts


@final
class CREDITCARDMSGSETV1(Aggregate):
    """OFX section 11.13.3"""

    msgsetcore = SubAggregate(MSGSETCORE, required=True)
    closingavail = Bool(required=True)
    pendingavail = Bool()
    imageprof = Unsupported()


@final
class CREDITCARDMSGSET(Aggregate):
    """OFX section 11.13.3"""

    creditcardmsgsetv1 = SubAggregate(CREDITCARDMSGSETV1, required=True)


@final
class INTERXFERMSGSRQV1(
    Aggregate[INTERTRNRQ | RECINTERTRNRQ | INTERSYNCRQ | RECINTERSYNCRQ]
):
    """OFX section 11.13.1.3.1"""

    intertrnrq = ListAggregate(INTERTRNRQ)
    recintertrnrq = ListAggregate(RECINTERTRNRQ)
    intersyncrq = ListAggregate(INTERSYNCRQ)
    recintersyncrq = ListAggregate(RECINTERSYNCRQ)


@final
class INTERXFERMSGSRSV1(
    Aggregate[INTERTRNRS | RECINTERTRNRS | INTERSYNCRS | RECINTERSYNCRS]
):
    """OFX section 11.13.1.3.2"""

    intertrnrs = ListAggregate(INTERTRNRS)
    recintertrnrs = ListAggregate(RECINTERTRNRS)
    intersyncrs = ListAggregate(INTERSYNCRS)
    recintersyncrs = ListAggregate(RECINTERSYNCRS)


@final
class INTERXFERMSGSETV1(Aggregate):
    """OFX section 11.13.4"""

    msgsetcore = SubAggregate(MSGSETCORE, required=True)
    xferprof = SubAggregate(XFERPROF, required=True)
    canbillpay = Bool(required=True)
    cancwnd = Integer(3, required=True)
    domxferfee = Decimal(required=True)
    intlxferfee = Decimal(required=True)


@final
class INTERXFERMSGSET(Aggregate):
    """OFX section 11.13.4"""

    interxfermsgsetv1 = SubAggregate(INTERXFERMSGSETV1, required=True)


@final
class WIREXFERMSGSRQV1(Aggregate[WIRETRNRQ | WIRESYNCRQ]):
    """OFX section 11.13.1.4.1"""

    wiretrnrq = ListAggregate(WIRETRNRQ)
    wiresyncrq = ListAggregate(WIRESYNCRQ)


@final
class WIREXFERMSGSRSV1(Aggregate[WIRETRNRS | WIRESYNCRS]):
    """OFX section 11.13.1.4.2"""

    wiretrnrs = ListAggregate(WIRETRNRS)
    wiresyncrs = ListAggregate(WIRESYNCRS)


@final
class WIREXFERMSGSETV1(ElementList[str]):
    """OFX section 11.13.5"""

    msgsetcore = SubAggregate(MSGSETCORE, required=True)
    procdaysoff = ListElement(OneOf(*DAYS))
    procendtm = Time(required=True)
    cansched = Bool(required=True)
    domxferfee = Decimal(required=True)
    intlxferfee = Decimal(required=True)


@final
class WIREXFERMSGSET(Aggregate):
    """OFX section 11.13.5"""

    wirexfermsgsetv1 = SubAggregate(WIREXFERMSGSETV1, required=True)
