"""
Bill pay message sets
"""

from __future__ import annotations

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


from typing import final

# local imports
from ofxtools.models.base import Aggregate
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
from ofxtools.Types import Bool, ListAggregate, SubAggregate, Unsupported

# Members of SECLIST
SecInfo = DEBTINFO | MFINFO | OPTINFO | OTHERINFO | STOCKINFO


@final
class INVSTMTMSGSRQV1(Aggregate[INVSTMTTRNRQ | INVMAILTRNRQ | INVMAILSYNCRQ]):
    """OFX section 13.7.1.2.1"""

    invstmttrnrq = ListAggregate(INVSTMTTRNRQ)
    invmailtrnrq = ListAggregate(INVMAILTRNRQ)
    invmailsyncrq = ListAggregate(INVMAILSYNCRQ)

    @property
    def statements(self) -> list[INVSTMTRQ]:
        stmts: list[INVSTMTRQ] = []
        for trnrq in self:
            if isinstance(trnrq, INVSTMTTRNRQ):
                stmtrq = trnrq.invstmtrq
                if stmtrq is not None:
                    stmts.append(stmtrq)
        return stmts


@final
class INVSTMTMSGSRSV1(Aggregate[INVSTMTTRNRS | INVMAILTRNRS | INVMAILSYNCRS]):
    """OFX section 13.7.1.2.2"""

    invstmttrnrs = ListAggregate(INVSTMTTRNRS)
    invmailtrnrs = ListAggregate(INVMAILTRNRS)
    invmailsyncrs = ListAggregate(INVMAILSYNCRS)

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
class INVSTMTMSGSETV1(Aggregate):
    """OFX section 13.7.1.1"""

    msgsetcore = SubAggregate(MSGSETCORE, required=True)
    trandnld = Bool(required=True)
    oodnld = Bool(required=True)
    posdnld = Bool(required=True)
    baldnld = Bool(required=True)
    canemail = Bool(required=True)
    inv401kdnld = Bool()
    closingavail = Bool()
    imageprof = Unsupported()


@final
class INVSTMTMSGSET(Aggregate):
    """OFX section 13.7.1.1"""

    invstmtmsgsetv1 = SubAggregate(INVSTMTMSGSETV1, required=True)


@final
class SECLISTMSGSRQV1(Aggregate[SECLISTTRNRQ]):
    """OFX section 13.7.2.2.1"""

    seclisttrnrq = ListAggregate(SECLISTTRNRQ)


@final
class SECLISTMSGSRSV1(Aggregate[SECLISTTRNRS | SECLIST]):
    """OFX section 13.7.2.2.2"""

    # N.B. this part of the spec is unusual in that SECLIST is a direct
    # child of SECLISTMSGSRSV1, unwrapped.  SECLISTRS, wrapped in SECLISTTRNS,
    # is an empty aggregate; including SECLISTTRNRS/SECLISTRS under
    # SECLISTMSGSTSV1 merely indicates that the accompanying SECLIST was
    # generated in response to a client SECLISTRQ.
    seclisttrnrs = ListAggregate(SECLISTTRNRS)
    seclist = ListAggregate(SECLIST)

    @property
    def securities(self) -> list[SecInfo]:
        securities: list[SecInfo] = []
        for child in self:
            if isinstance(child, SECLIST):
                securities.extend(child)
        return securities


@final
class SECLISTMSGSETV1(Aggregate):
    """OFX section 13.7.2.1"""

    msgsetcore = SubAggregate(MSGSETCORE, required=True)
    seclistrqdnld = Bool(required=True)


@final
class SECLISTMSGSET(Aggregate):
    """OFX section 13.7.2.1"""

    seclistmsgsetv1 = SubAggregate(SECLISTMSGSETV1, required=True)
