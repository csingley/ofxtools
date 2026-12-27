"""
Statement closing information - OFX Section 11.5
"""

from __future__ import annotations

from typing import TYPE_CHECKING

__all__ = [
    "CLOSING",
    "STMTENDRQ",
    "STMTENDRS",
    "STMTENDTRNRQ",
    "STMTENDTRNRS",
    "LASTPMTINFO",
    "CCCLOSING",
    "CCSTMTENDRQ",
    "CCSTMTENDRS",
    "CCSTMTENDTRNRQ",
    "CCSTMTENDTRNRS",
]


import datetime
import decimal
from typing import Annotated, ClassVar, final

# local imports
from ofxtools.models.bank.stmt import BANKACCTFROM, CCACCTFROM, REWARDINFO
from ofxtools.models.base import Aggregate, typed_init
from ofxtools.models.i18n import CURRENCY, ORIGCURRENCY, CurrencyCode, Origcurrency
from ofxtools.models.wrapperbases import TrnRq, TrnRs, WrapperIds
from ofxtools.Types import (
    Length,
    ListAggregate,
    Unsupported,
)


@final
@typed_init
class CLOSING(Aggregate, Origcurrency):
    """OFX section 11.5.2"""

    fitid: Annotated[str, Length(255)]
    dtopen: datetime.datetime | None = None
    dtclose: datetime.datetime
    dtnext: datetime.datetime | None = None
    balopen: decimal.Decimal | None = None
    balclose: decimal.Decimal
    balmin: decimal.Decimal | None = None
    depandcredit: decimal.Decimal | None = None
    chkanddebit: decimal.Decimal | None = None
    totalfees: decimal.Decimal | None = None
    totalint: decimal.Decimal | None = None
    dtpoststart: datetime.datetime
    dtpostend: datetime.datetime
    mktginfo: Annotated[str | None, Length(360)] = None
    currency: CURRENCY | None = None
    origcurrency: ORIGCURRENCY | None = None

    optionalMutexes = [["currency", "origcurrency"]]


@final
@typed_init
class STMTENDRQ(Aggregate):
    """OFX section 11.5.1"""

    bankacctfrom: BANKACCTFROM
    dtstart: datetime.datetime | None = None
    dtend: datetime.datetime | None = None


@final
@typed_init
class STMTENDRS(Aggregate[CLOSING], WrapperIds):
    """OFX section 11.5.2"""

    curdef: CurrencyCode
    bankacctfrom: BANKACCTFROM
    closing: ClassVar = ListAggregate(CLOSING)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: CLOSING,
            curdef: str,
            bankacctfrom: BANKACCTFROM,
        ) -> None: ...


@final
@typed_init
class STMTENDTRNRQ(TrnRq):
    """OFX section 11.5.1"""

    stmtendrq: STMTENDRQ


@final
@typed_init
class STMTENDTRNRS(TrnRs):
    """OFX section 11.5.2"""

    stmtendrs: STMTENDRS | None = None


@final
@typed_init
class LASTPMTINFO(Aggregate):
    """OFX section 11.3.10"""

    lastpmtdate: datetime.datetime
    lastpmtamt: decimal.Decimal


@final
@typed_init
class CCCLOSING(Aggregate):
    """OFX Section 11.5.4.2"""

    fitid: Annotated[str, Length(255)]
    dtopen: datetime.datetime | None = None
    dtclose: datetime.datetime
    dtnext: datetime.datetime | None = None
    balopen: decimal.Decimal | None = None
    balclose: decimal.Decimal
    intytd: decimal.Decimal | None = None
    dtpmtdue: datetime.datetime | None = None
    minpmtdue: decimal.Decimal | None = None
    pastdueamt: decimal.Decimal | None = None
    latefeeamt: decimal.Decimal | None = None
    finchg: decimal.Decimal | None = None
    intratepurch: decimal.Decimal | None = None
    intratecash: decimal.Decimal | None = None
    intratexfer: decimal.Decimal | None = None
    payandcredit: decimal.Decimal | None = None
    purandadv: decimal.Decimal | None = None
    debadj: decimal.Decimal | None = None
    creditlimit: decimal.Decimal | None = None
    cashadvcreditlimit: decimal.Decimal | None = None
    dtpoststart: datetime.datetime
    dtpostend: datetime.datetime
    autopay: bool | None = None
    lastpmtinfo: LASTPMTINFO | None = None
    rewardinfo: REWARDINFO | None = None
    mktginfo: Annotated[str | None, Length(360)] = None
    imagedata: ClassVar = Unsupported()
    currency: CURRENCY | None = None
    origcurrency: ORIGCURRENCY | None = None


@final
@typed_init
class CCSTMTENDRQ(Aggregate):
    """OFX section 11.5.3"""

    ccacctfrom: CCACCTFROM
    dtstart: datetime.datetime | None = None
    dtend: datetime.datetime | None = None
    incstmtimg: bool | None = None


@final
@typed_init
class CCSTMTENDRS(Aggregate[CCCLOSING], WrapperIds):
    """OFX section 11.5.4"""

    curdef: CurrencyCode
    ccacctfrom: CCACCTFROM
    ccclosing: ClassVar = ListAggregate(CCCLOSING)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: CCCLOSING,
            curdef: str,
            ccacctfrom: CCACCTFROM,
        ) -> None: ...


@final
@typed_init
class CCSTMTENDTRNRQ(TrnRq):
    """OFX section 11.4.3.1"""

    ccstmtendrq: CCSTMTENDRQ


@final
@typed_init
class CCSTMTENDTRNRS(TrnRs):
    """OFX section 11.4.3.2"""

    ccstmtendrs: CCSTMTENDRS | None = None

    @property
    def statement(self) -> CCSTMTENDRS | None:
        return self.ccstmtendrs
