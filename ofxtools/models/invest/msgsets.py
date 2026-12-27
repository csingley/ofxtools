"""
Bill pay message sets
"""

from __future__ import annotations

from typing import TYPE_CHECKING

__all__ = [
    "INVSTMTMSGSRQV1",
    "INVSTMTMSGSRSV1",
    "INVSTMTMSGSETV1",
    "INVSTMTMSGSET",
    "SECLISTMSGSRQV1",
    "SECLISTMSGSRSV1",
    "SECLISTMSGSETV1",
    "SECLISTMSGSET",
]


from typing import ClassVar, final

# local imports
from ofxtools.models.base import Aggregate, typed_init
from ofxtools.models.common import MSGSETCORE
from ofxtools.models.invest.mail import (
    INVMAILSYNCRQ,
    INVMAILSYNCRS,
    INVMAILTRNRQ,
    INVMAILTRNRS,
)
from ofxtools.models.invest.securities import (
    DEBTINFO,
    MFINFO,
    OPTINFO,
    OTHERINFO,
    SECLIST,
    SECLISTTRNRQ,
    SECLISTTRNRS,
    STOCKINFO,
)
from ofxtools.models.invest.stmt import (
    INVSTMTRQ,
    INVSTMTRS,
    INVSTMTTRNRQ,
    INVSTMTTRNRS,
)
from ofxtools.Types import ListAggregate, Unsupported

# Members of SECLIST
SecInfo = DEBTINFO | MFINFO | OPTINFO | OTHERINFO | STOCKINFO


@final
@typed_init
class INVSTMTMSGSRQV1(Aggregate[INVSTMTTRNRQ | INVMAILTRNRQ | INVMAILSYNCRQ]):
    """OFX section 13.7.1.2.1"""

    invstmttrnrq: ClassVar = ListAggregate(INVSTMTTRNRQ)
    invmailtrnrq: ClassVar = ListAggregate(INVMAILTRNRQ)
    invmailsyncrq: ClassVar = ListAggregate(INVMAILSYNCRQ)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: INVSTMTTRNRQ | INVMAILTRNRQ | INVMAILSYNCRQ,
        ) -> None: ...

    @property
    def statements(self) -> list[INVSTMTRQ]:
        stmts: list[INVSTMTRQ] = []
        for trnrq in self:
            if isinstance(trnrq, INVSTMTTRNRQ):
                stmts.append(trnrq.invstmtrq)
        return stmts


@final
@typed_init
class INVSTMTMSGSRSV1(Aggregate[INVSTMTTRNRS | INVMAILTRNRS | INVMAILSYNCRS]):
    """OFX section 13.7.1.2.2"""

    invstmttrnrs: ClassVar = ListAggregate(INVSTMTTRNRS)
    invmailtrnrs: ClassVar = ListAggregate(INVMAILTRNRS)
    invmailsyncrs: ClassVar = ListAggregate(INVMAILSYNCRS)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: INVSTMTTRNRS | INVMAILTRNRS | INVMAILSYNCRS,
        ) -> None: ...

    @property
    def statements(self) -> list[INVSTMTRS]:
        stmts: list[INVSTMTRS] = []
        for trnrs in self:
            if isinstance(trnrs, INVSTMTTRNRS):
                stmtrs = trnrs.invstmtrs
                if stmtrs is not None:
                    # Staple wrapper TRNUID, CLTCOOKIE onto STMTRS for convenience
                    stmtrs.trnuid = trnrs.trnuid
                    stmtrs.cltcookie = trnrs.cltcookie
                    stmts.append(stmtrs)
        return stmts


@final
@typed_init
class INVSTMTMSGSETV1(Aggregate):
    """OFX section 13.7.1.1"""

    msgsetcore: MSGSETCORE
    trandnld: bool
    oodnld: bool
    posdnld: bool
    baldnld: bool
    canemail: bool
    inv401kdnld: bool | None = None
    closingavail: bool | None = None
    imageprof: ClassVar = Unsupported()


@final
@typed_init
class INVSTMTMSGSET(Aggregate):
    """OFX section 13.7.1.1"""

    invstmtmsgsetv1: INVSTMTMSGSETV1


@final
@typed_init
class SECLISTMSGSRQV1(Aggregate[SECLISTTRNRQ]):
    """OFX section 13.7.2.2.1"""

    seclisttrnrq: ClassVar = ListAggregate(SECLISTTRNRQ)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: SECLISTTRNRQ,
        ) -> None: ...


@final
@typed_init
class SECLISTMSGSRSV1(Aggregate[SECLISTTRNRS | SECLIST]):
    """OFX section 13.7.2.2.2"""

    # N.B. this part of the spec is unusual in that SECLIST is a direct
    # child of SECLISTMSGSRSV1, unwrapped.  SECLISTRS, wrapped in SECLISTTRNS,
    # is an empty aggregate; including SECLISTTRNRS/SECLISTRS under
    # SECLISTMSGSTSV1 merely indicates that the accompanying SECLIST was
    # generated in response to a client SECLISTRQ.
    seclisttrnrs: ClassVar = ListAggregate(SECLISTTRNRS)
    seclist: ClassVar = ListAggregate(SECLIST)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: SECLISTTRNRS | SECLIST,
        ) -> None: ...

    @property
    def securities(self) -> list[SecInfo]:
        securities: list[SecInfo] = []
        for child in self:
            if isinstance(child, SECLIST):
                securities.extend(child)
        return securities


@final
@typed_init
class SECLISTMSGSETV1(Aggregate):
    """OFX section 13.7.2.1"""

    msgsetcore: MSGSETCORE
    seclistrqdnld: bool


@final
@typed_init
class SECLISTMSGSET(Aggregate):
    """OFX section 13.7.2.1"""

    seclistmsgsetv1: SECLISTMSGSETV1
