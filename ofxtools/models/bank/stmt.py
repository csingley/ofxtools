"""
Bank statement download - OFX Section 11.4
"""

from __future__ import annotations

from typing import TYPE_CHECKING

__all__ = [
    "INV401KSOURCES",
    "Inv401kSource",
    "ACCTTYPES",
    "AcctType",
    "TRNTYPES",
    "TrnType",
    "BANKACCTFROM",
    "BANKACCTTO",
    "BANKACCTINFO",
    "CCACCTFROM",
    "CCACCTTO",
    "CCACCTINFO",
    "INCTRAN",
    "LEDGERBAL",
    "AVAILBAL",
    "BALLIST",
    "PAYEE",
    "STMTTRN",
    "BANKTRANLIST",
    "STMTRQ",
    "STMTRS",
    "STMTTRNRQ",
    "STMTTRNRS",
    "REWARDINFO",
    "CCSTMTRQ",
    "CCSTMTRS",
    "CCSTMTTRNRQ",
    "CCSTMTTRNRS",
]


import datetime
import decimal
from typing import Annotated, ClassVar, Literal, final, get_args

# local imports
from ofxtools.models.base import Aggregate, typed_init
from ofxtools.models.common import BAL, SvcStatus
from ofxtools.models.i18n import (
    CURRENCY,
    ORIGCURRENCY,
    CountryCode,
    CurrencyCode,
    Origcurrency,
)
from ofxtools.models.wrapperbases import TranList, TrnRq, TrnRs, WrapperIds
from ofxtools.Types import Length, ListAggregate, Unsupported

# Enums used in aggregate validation
Inv401kSource = Literal[
    "PRETAX",
    "AFTERTAX",
    "MATCH",
    "PROFITSHARING",
    "ROLLOVER",
    "OTHERVEST",
    "OTHERNONVEST",
]
INV401KSOURCES: tuple[Inv401kSource, ...] = get_args(Inv401kSource)
# OFX section 11.3.1.1
AcctType = Literal["CHECKING", "SAVINGS", "MONEYMRKT", "CREDITLINE", "CD"]
ACCTTYPES: tuple[AcctType, ...] = get_args(AcctType)
TrnType = Literal[
    "CREDIT",
    "DEBIT",
    "INT",
    "DIV",
    "FEE",
    "SRVCHG",
    "DEP",
    "ATM",
    "POS",
    "XFER",
    "CHECK",
    "PAYMENT",
    "CASH",
    "DIRECTDEP",
    "DIRECTDEBIT",
    "REPEATPMT",
    "OTHER",
]
TRNTYPES: tuple[TrnType, ...] = get_args(TrnType)


@final
@typed_init
class BANKACCTFROM(Aggregate):
    """OFX section 11.3.1"""

    bankid: Annotated[str, Length(9)]
    branchid: Annotated[str | None, Length(22)] = None
    acctid: Annotated[str, Length(22, strict=False)]
    accttype: AcctType
    acctkey: Annotated[str | None, Length(22)] = None


@final
@typed_init
class BANKACCTTO(Aggregate):
    """OFX section 11.3.1"""

    bankid: Annotated[str, Length(9)]
    branchid: Annotated[str | None, Length(22)] = None
    acctid: Annotated[str, Length(22, strict=False)]
    accttype: AcctType
    acctkey: Annotated[str | None, Length(22)] = None


@final
@typed_init
class BANKACCTINFO(Aggregate):
    """OFX section 11.3.3"""

    bankacctfrom: BANKACCTFROM
    suptxdl: bool
    xfersrc: bool
    xferdest: bool
    svcstatus: SvcStatus


@final
@typed_init
class CCACCTFROM(Aggregate):
    """OFX section 11.3.2"""

    acctid: Annotated[str, Length(22, strict=False)]
    acctkey: Annotated[str | None, Length(22)] = None


@final
@typed_init
class CCACCTTO(Aggregate):
    """OFX section 11.3.2"""

    acctid: Annotated[str, Length(22, strict=False)]
    acctkey: Annotated[str | None, Length(22)] = None


@final
@typed_init
class CCACCTINFO(Aggregate):
    """OFX section 11.3.4"""

    ccacctfrom: CCACCTFROM
    suptxdl: bool
    xfersrc: bool
    xferdest: bool
    svcstatus: SvcStatus


@final
@typed_init
class INCTRAN(Aggregate):
    """OFX section 11.4.2.1"""

    dtstart: datetime.datetime | None = None
    dtend: datetime.datetime | None = None
    include: bool


@final
@typed_init
class STMTRQ(Aggregate):
    """OFX section 11.4.2.1"""

    bankacctfrom: BANKACCTFROM
    inctran: INCTRAN | None = None
    includepending: bool | None = None
    inctranimg: bool | None = None


@final
@typed_init
class PAYEE(Aggregate):
    """OFX section 12.5.2.1"""

    name: Annotated[str, Length(32, strict=False)]
    addr1: Annotated[str, Length(32)]
    addr2: Annotated[str | None, Length(32)] = None
    addr3: Annotated[str | None, Length(32)] = None
    city: Annotated[str, Length(32)]
    state: Annotated[str, Length(5)]
    postalcode: Annotated[str, Length(11)]
    country: CountryCode | None = None
    phone: Annotated[str, Length(32)]


@final
@typed_init
class STMTTRN(Aggregate, Origcurrency):
    """OFX section 11.4.3"""

    trntype: TrnType
    dtposted: datetime.datetime
    dtuser: datetime.datetime | None = None
    dtavail: datetime.datetime | None = None
    trnamt: decimal.Decimal
    fitid: Annotated[str, Length(255)]
    correctfitid: Annotated[str | None, Length(255)] = None
    correctaction: Literal["REPLACE", "DELETE"] | None = None
    srvrtid: Annotated[str | None, Length(10)] = None
    checknum: Annotated[str | None, Length(12)] = None
    refnum: Annotated[str | None, Length(32)] = None
    sic: int | None = None
    payeeid: Annotated[str | None, Length(12)] = None
    name: Annotated[str | None, Length(32, strict=False)] = None
    payee: PAYEE | None = None
    extdname: Annotated[str | None, Length(100)] = None
    bankacctto: BANKACCTTO | None = None
    ccacctto: CCACCTTO | None = None
    memo: Annotated[str | None, Length(255)] = None
    imagedata: ClassVar = Unsupported()
    currency: CURRENCY | None = None
    origcurrency: ORIGCURRENCY | None = None
    inv401ksource: Inv401kSource | None = None

    optionalMutexes = [
        ["name", "payee"],
        ["ccacctto", "bankacctto"],
        ["currency", "origcurrency"],
    ]


@final
@typed_init
class BANKTRANLIST(TranList[STMTTRN]):
    """OFX section 11.4.2.2"""

    stmttrn: ClassVar = ListAggregate(STMTTRN)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: STMTTRN,
            dtstart: datetime.datetime,
            dtend: datetime.datetime,
        ) -> None: ...


@final
@typed_init
class LEDGERBAL(Aggregate):
    """OFX section 11.4.2.2"""

    balamt: decimal.Decimal
    dtasof: datetime.datetime


@final
@typed_init
class AVAILBAL(Aggregate):
    """OFX section 11.4.2.2"""

    balamt: decimal.Decimal
    dtasof: datetime.datetime


@final
@typed_init
class BALLIST(Aggregate[BAL]):
    """OFX section 11.4.2.2 & 13.9.2.7"""

    bal: ClassVar = ListAggregate(BAL)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: BAL,
        ) -> None: ...


@final
@typed_init
class STMTRS(Aggregate, WrapperIds):
    """OFX section 11.4.2.2"""

    curdef: CurrencyCode
    bankacctfrom: BANKACCTFROM
    banktranlist: BANKTRANLIST | None = None
    banktranlistp: ClassVar = Unsupported()
    ledgerbal: LEDGERBAL
    availbal: AVAILBAL | None = None
    cashadvbalamt: decimal.Decimal | None = None
    intrate: decimal.Decimal | None = None
    ballist: BALLIST | None = None
    mktginfo: Annotated[str | None, Length(360)] = None

    @property
    def account(self) -> BANKACCTFROM:
        return self.bankacctfrom

    @property
    def transactions(self) -> BANKTRANLIST | None:
        return self.banktranlist

    @property
    def balance(self) -> LEDGERBAL:
        return self.ledgerbal


# Transaction wrappers inherit TRNUID etc. from TrnRq/TrnRs, which don't
# declare elements by annotation, so their constructors aren't typed


@final
@typed_init
class STMTTRNRQ(TrnRq):
    """OFX section 11.4.2.1"""

    stmtrq: STMTRQ


@final
@typed_init
class STMTTRNRS(TrnRs):
    """OFX section 11.4.2.2"""

    stmtrs: STMTRS | None = None

    @property
    def statement(self) -> STMTRS | None:
        return self.stmtrs


@final
@typed_init
class REWARDINFO(Aggregate):
    """OFX section 11.4.3.2"""

    name: Annotated[str, Length(32)]
    rewardbal: decimal.Decimal
    rewardearned: decimal.Decimal | None = None


@final
@typed_init
class CCSTMTRQ(Aggregate):
    """OFX section 11.4.3.1"""

    ccacctfrom: CCACCTFROM
    inctran: INCTRAN | None = None
    includepending: bool | None = None
    inctranimg: bool | None = None


@final
@typed_init
class CCSTMTRS(Aggregate, WrapperIds):
    """OFX section 11.4.3.2"""

    curdef: CurrencyCode
    ccacctfrom: CCACCTFROM
    banktranlist: BANKTRANLIST | None = None
    banktranlistp: ClassVar = Unsupported()
    ledgerbal: LEDGERBAL
    availbal: AVAILBAL | None = None
    cashadvbalamt: decimal.Decimal | None = None
    intratepurch: decimal.Decimal | None = None
    intratecash: decimal.Decimal | None = None
    intratexfer: decimal.Decimal | None = None
    rewardinfo: REWARDINFO | None = None
    ballist: BALLIST | None = None
    mktginfo: Annotated[str | None, Length(360)] = None

    @property
    def account(self) -> CCACCTFROM:
        return self.ccacctfrom

    @property
    def transactions(self) -> BANKTRANLIST | None:
        return self.banktranlist

    @property
    def balance(self) -> LEDGERBAL:
        return self.ledgerbal


@final
@typed_init
class CCSTMTTRNRQ(TrnRq):
    """OFX section 11.4.3.1"""

    ccstmtrq: CCSTMTRQ


@final
@typed_init
class CCSTMTTRNRS(TrnRs):
    """OFX section 11.4.3.2"""

    ccstmtrs: CCSTMTRS | None = None

    @property
    def statement(self) -> CCSTMTRS | None:
        return self.ccstmtrs
