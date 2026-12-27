"""
Banking message sets
"""

from __future__ import annotations

from typing import TYPE_CHECKING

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


import datetime
import decimal
from typing import Annotated, ClassVar, Literal, final, get_args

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
from ofxtools.models.base import Aggregate, ElementList, typed_init
from ofxtools.models.common import MSGSETCORE
from ofxtools.Types import (
    Length,
    ListAggregate,
    ListElement,
    OneOf,
    Unsupported,
)

Day = Literal[
    "MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY", "SUNDAY"
]
DAYS: tuple[Day, ...] = get_args(Day)


@final
@typed_init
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

    stmttrnrq: ClassVar = ListAggregate(STMTTRNRQ)
    stmtendtrnrq: ClassVar = ListAggregate(STMTENDTRNRQ)
    stpchktrnrq: ClassVar = ListAggregate(STPCHKTRNRQ)
    intratrnrq: ClassVar = ListAggregate(INTRATRNRQ)
    recintratrnrq: ClassVar = ListAggregate(RECINTRATRNRQ)
    bankmailtrnrq: ClassVar = ListAggregate(BANKMAILTRNRQ)
    stpchksyncrq: ClassVar = ListAggregate(STPCHKSYNCRQ)
    intrasyncrq: ClassVar = ListAggregate(INTRASYNCRQ)
    recintrasyncrq: ClassVar = ListAggregate(RECINTRASYNCRQ)
    bankmailsyncrq: ClassVar = ListAggregate(BANKMAILSYNCRQ)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: STMTTRNRQ
            | STMTENDTRNRQ
            | STPCHKTRNRQ
            | INTRATRNRQ
            | RECINTRATRNRQ
            | BANKMAILTRNRQ
            | STPCHKSYNCRQ
            | INTRASYNCRQ
            | RECINTRASYNCRQ
            | BANKMAILSYNCRQ,
        ) -> None: ...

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
@typed_init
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

    stmttrnrs: ClassVar = ListAggregate(STMTTRNRS)
    stmtendtrnrs: ClassVar = ListAggregate(STMTENDTRNRS)
    stpchktrnrs: ClassVar = ListAggregate(STPCHKTRNRS)
    intratrnrs: ClassVar = ListAggregate(INTRATRNRS)
    recintratrnrs: ClassVar = ListAggregate(RECINTRATRNRS)
    bankmailtrnrs: ClassVar = ListAggregate(BANKMAILTRNRS)
    stpchksyncrs: ClassVar = ListAggregate(STPCHKSYNCRS)
    intrasyncrs: ClassVar = ListAggregate(INTRASYNCRS)
    recintrasyncrs: ClassVar = ListAggregate(RECINTRASYNCRS)
    bankmailsyncrs: ClassVar = ListAggregate(BANKMAILSYNCRS)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: STMTTRNRS
            | STMTENDTRNRS
            | STPCHKTRNRS
            | INTRATRNRS
            | RECINTRATRNRS
            | BANKMAILTRNRS
            | STPCHKSYNCRS
            | INTRASYNCRS
            | RECINTRASYNCRS
            | BANKMAILSYNCRS,
        ) -> None: ...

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
@typed_init
class XFERPROF(ElementList[str]):
    """OFX section 11.13.2.2"""

    procdaysoff: ClassVar = ListElement(OneOf(*DAYS))
    procendtm: datetime.time
    cansched: bool
    canrecur: bool
    canloan: bool | None = None
    canschedloan: bool | None = None
    canrecurloan: bool | None = None
    canmodxfers: bool
    canmodmdls: bool
    modelwnd: Annotated[int, Length(3)]
    dayswith: Annotated[int, Length(3)]
    dfltdaystopay: Annotated[int, Length(3)]

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: str,
            procendtm: datetime.time,
            cansched: bool,
            canrecur: bool,
            canloan: bool | None = None,
            canschedloan: bool | None = None,
            canrecurloan: bool | None = None,
            canmodxfers: bool,
            canmodmdls: bool,
            modelwnd: int,
            dayswith: int,
            dfltdaystopay: int,
        ) -> None: ...


@final
@typed_init
class STPCHKPROF(ElementList[str]):
    """OFX section 11.13.2.3"""

    procdaysoff: ClassVar = ListElement(OneOf(*DAYS))
    procendtm: datetime.time
    canuserange: bool
    canusedesc: bool
    stpchkfee: decimal.Decimal

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: str,
            procendtm: datetime.time,
            canuserange: bool,
            canusedesc: bool,
            stpchkfee: decimal.Decimal,
        ) -> None: ...


@final
@typed_init
class EMAILPROF(Aggregate):
    """OFX section 11.13.2.4"""

    canemail: bool
    cannotify: bool


@final
@typed_init
class BANKMSGSETV1(ElementList[str]):
    """OFX section 11.13.2.1"""

    msgsetcore: MSGSETCORE
    invalidaccttype: ClassVar = ListElement(OneOf(*ACCTTYPES))
    closingavail: bool
    pendingavail: bool | None = None
    xferprof: XFERPROF | None = None
    stpchkprof: STPCHKPROF | None = None
    emailprof: EMAILPROF
    imageprof: ClassVar = Unsupported()

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: str,
            msgsetcore: MSGSETCORE,
            closingavail: bool,
            pendingavail: bool | None = None,
            xferprof: XFERPROF | None = None,
            stpchkprof: STPCHKPROF | None = None,
            emailprof: EMAILPROF,
        ) -> None: ...


@final
@typed_init
class BANKMSGSET(Aggregate):
    """OFX section 7.3"""

    bankmsgsetv1: BANKMSGSETV1


@final
@typed_init
class CREDITCARDMSGSRQV1(Aggregate[CCSTMTTRNRQ | CCSTMTENDTRNRQ]):
    """OFX section 11.13.1.1.1"""

    ccstmttrnrq: ClassVar = ListAggregate(CCSTMTTRNRQ)
    ccstmtendtrnrq: ClassVar = ListAggregate(CCSTMTENDTRNRQ)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: CCSTMTTRNRQ | CCSTMTENDTRNRQ,
        ) -> None: ...

    @property
    def statements(self) -> list[CCSTMTRQ | CCSTMTENDRQ]:
        stmts: list[CCSTMTRQ | CCSTMTENDRQ] = []
        for trnrq in self:
            if isinstance(trnrq, CCSTMTTRNRQ):
                stmts.append(trnrq.ccstmtrq)
            else:
                stmts.append(trnrq.ccstmtendrq)
        return stmts


@final
@typed_init
class CREDITCARDMSGSRSV1(Aggregate[CCSTMTTRNRS | CCSTMTENDTRNRS]):
    """OFX section 11.13.1.1.2"""

    ccstmttrnrs: ClassVar = ListAggregate(CCSTMTTRNRS)
    ccstmtendtrnrs: ClassVar = ListAggregate(CCSTMTENDTRNRS)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: CCSTMTTRNRS | CCSTMTENDTRNRS,
        ) -> None: ...

    @property
    def statements(self) -> list[CCSTMTRS | CCSTMTENDRS]:
        stmts: list[CCSTMTRS | CCSTMTENDRS] = []
        for trnrs in self:
            stmtrs: CCSTMTRS | CCSTMTENDRS | None = None
            if isinstance(trnrs, CCSTMTTRNRS):
                stmtrs = trnrs.ccstmtrs
            else:
                stmtrs = trnrs.ccstmtendrs

            if stmtrs is not None:
                # Staple wrapper TRNUID, CLTCOOKIE onto STMTRS for convenience
                stmtrs.trnuid = trnrs.trnuid
                stmtrs.cltcookie = trnrs.cltcookie
                stmts.append(stmtrs)
        return stmts


@final
@typed_init
class CREDITCARDMSGSETV1(Aggregate):
    """OFX section 11.13.3"""

    msgsetcore: MSGSETCORE
    closingavail: bool
    pendingavail: bool | None = None
    imageprof: ClassVar = Unsupported()


@final
@typed_init
class CREDITCARDMSGSET(Aggregate):
    """OFX section 11.13.3"""

    creditcardmsgsetv1: CREDITCARDMSGSETV1


@final
@typed_init
class INTERXFERMSGSRQV1(
    Aggregate[INTERTRNRQ | RECINTERTRNRQ | INTERSYNCRQ | RECINTERSYNCRQ]
):
    """OFX section 11.13.1.3.1"""

    intertrnrq: ClassVar = ListAggregate(INTERTRNRQ)
    recintertrnrq: ClassVar = ListAggregate(RECINTERTRNRQ)
    intersyncrq: ClassVar = ListAggregate(INTERSYNCRQ)
    recintersyncrq: ClassVar = ListAggregate(RECINTERSYNCRQ)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: INTERTRNRQ | RECINTERTRNRQ | INTERSYNCRQ | RECINTERSYNCRQ,
        ) -> None: ...


@final
@typed_init
class INTERXFERMSGSRSV1(
    Aggregate[INTERTRNRS | RECINTERTRNRS | INTERSYNCRS | RECINTERSYNCRS]
):
    """OFX section 11.13.1.3.2"""

    intertrnrs: ClassVar = ListAggregate(INTERTRNRS)
    recintertrnrs: ClassVar = ListAggregate(RECINTERTRNRS)
    intersyncrs: ClassVar = ListAggregate(INTERSYNCRS)
    recintersyncrs: ClassVar = ListAggregate(RECINTERSYNCRS)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: INTERTRNRS | RECINTERTRNRS | INTERSYNCRS | RECINTERSYNCRS,
        ) -> None: ...


@final
@typed_init
class INTERXFERMSGSETV1(Aggregate):
    """OFX section 11.13.4"""

    msgsetcore: MSGSETCORE
    xferprof: XFERPROF
    canbillpay: bool
    cancwnd: Annotated[int, Length(3)]
    domxferfee: decimal.Decimal
    intlxferfee: decimal.Decimal


@final
@typed_init
class INTERXFERMSGSET(Aggregate):
    """OFX section 11.13.4"""

    interxfermsgsetv1: INTERXFERMSGSETV1


@final
@typed_init
class WIREXFERMSGSRQV1(Aggregate[WIRETRNRQ | WIRESYNCRQ]):
    """OFX section 11.13.1.4.1"""

    wiretrnrq: ClassVar = ListAggregate(WIRETRNRQ)
    wiresyncrq: ClassVar = ListAggregate(WIRESYNCRQ)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: WIRETRNRQ | WIRESYNCRQ,
        ) -> None: ...


@final
@typed_init
class WIREXFERMSGSRSV1(Aggregate[WIRETRNRS | WIRESYNCRS]):
    """OFX section 11.13.1.4.2"""

    wiretrnrs: ClassVar = ListAggregate(WIRETRNRS)
    wiresyncrs: ClassVar = ListAggregate(WIRESYNCRS)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: WIRETRNRS | WIRESYNCRS,
        ) -> None: ...


@final
@typed_init
class WIREXFERMSGSETV1(ElementList[str]):
    """OFX section 11.13.5"""

    msgsetcore: MSGSETCORE
    procdaysoff: ClassVar = ListElement(OneOf(*DAYS))
    procendtm: datetime.time
    cansched: bool
    domxferfee: decimal.Decimal
    intlxferfee: decimal.Decimal

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: str,
            msgsetcore: MSGSETCORE,
            procendtm: datetime.time,
            cansched: bool,
            domxferfee: decimal.Decimal,
            intlxferfee: decimal.Decimal,
        ) -> None: ...


@final
@typed_init
class WIREXFERMSGSET(Aggregate):
    """OFX section 11.13.5"""

    wirexfermsgsetv1: WIREXFERMSGSETV1
