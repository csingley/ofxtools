"""
Investments - OFX Section 13
"""

from __future__ import annotations

__all__ = [
    "BUYTYPES",
    "BuyType",
    "SELLTYPES",
    "SellType",
    "OPTBUYTYPES",
    "OptBuyType",
    "OPTSELLTYPES",
    "OptSellType",
    "INCOMETYPES",
    "IncomeType",
    "INVBANKTRAN",
    "INVTRAN",
    "INVBUY",
    "INVSELL",
    "BUYDEBT",
    "BUYMF",
    "BUYOPT",
    "BUYOTHER",
    "BUYSTOCK",
    "SELLDEBT",
    "SELLMF",
    "SELLOPT",
    "SELLOTHER",
    "SELLSTOCK",
    "REINVEST",
    "RETOFCAP",
    "SPLIT",
    "TRANSFER",
    "CLOSUREOPT",
    "INCOME",
    "INVEXPENSE",
    "JRNLFUND",
    "JRNLSEC",
    "MARGININTEREST",
    "INVTRANLIST",
]


# Local imports
import datetime
import decimal
from typing import TYPE_CHECKING, Annotated, ClassVar, Literal, final, get_args

from ofxtools.models.bank import STMTTRN
from ofxtools.models.bank.stmt import Inv401kSource
from ofxtools.models.base import Aggregate, typed_init
from ofxtools.models.i18n import CURRENCY, ORIGCURRENCY, Origcurrency
from ofxtools.models.invest.acct import INVACCTFROM, InvSubAcct
from ofxtools.models.invest.securities import SECID, SecidAliases
from ofxtools.models.wrapperbases import TranList
from ofxtools.Types import (
    Length,
    ListAggregate,
)
from ofxtools.utils import override

BuyType = Literal["BUY", "BUYTOCOVER"]
BUYTYPES: tuple[BuyType, ...] = get_args(BuyType)
SellType = Literal["SELL", "SELLSHORT"]
SELLTYPES: tuple[SellType, ...] = get_args(SellType)
OptBuyType = Literal["BUYTOOPEN", "BUYTOCLOSE"]
OPTBUYTYPES: tuple[OptBuyType, ...] = get_args(OptBuyType)
OptSellType = Literal["SELLTOCLOSE", "SELLTOOPEN"]
OPTSELLTYPES: tuple[OptSellType, ...] = get_args(OptSellType)
IncomeType = Literal["CGLONG", "CGSHORT", "DIV", "INTEREST", "MISC"]
INCOMETYPES: tuple[IncomeType, ...] = get_args(IncomeType)


@final
@typed_init
class INVBANKTRAN(Aggregate):
    """OFX section 13.9.2.3"""

    stmttrn: STMTTRN

    # Shortcuts to STMTTRN attributes
    @property
    def trntype(self) -> str:
        return self.stmttrn.trntype

    @property
    def dtposted(self) -> datetime.datetime:
        return self.stmttrn.dtposted

    @property
    def trnamt(self) -> decimal.Decimal:
        return self.stmttrn.trnamt

    @property
    def fitid(self) -> str:
        return self.stmttrn.fitid

    @property
    def memo(self) -> str | None:
        return self.stmttrn.memo

    subacctfund: InvSubAcct


@final
@typed_init
class INVTRAN(Aggregate):
    """OFX section 13.9.2.4.2"""

    fitid: Annotated[str, Length(255)]
    srvrtid: Annotated[str | None, Length(10)] = None
    dttrade: datetime.datetime
    dtsettle: datetime.datetime | None = None
    reversalfitid: Annotated[str | None, Length(255)] = None
    memo: Annotated[str | None, Length(255)] = None


class InvtranAliases:
    """Mixin providing shortcuts to INVTRAN attributes"""

    if TYPE_CHECKING:
        # Defined by the Aggregate subclasses that use this mixin
        invtran: INVTRAN  # pyright: ignore[reportUninitializedInstanceVariable]

    @property
    def fitid(self) -> str:
        return self.invtran.fitid

    @property
    def dttrade(self) -> datetime.datetime:
        return self.invtran.dttrade

    @property
    def memo(self) -> str | None:
        return self.invtran.memo


@final
@typed_init
class INVBUY(Aggregate, Origcurrency, InvtranAliases, SecidAliases):
    """OFX section 13.9.2.4.3"""

    invtran: INVTRAN
    secid: SECID
    units: decimal.Decimal
    unitprice: decimal.Decimal
    markup: decimal.Decimal | None = None
    commission: decimal.Decimal | None = None
    taxes: decimal.Decimal | None = None
    fees: decimal.Decimal | None = None
    load: decimal.Decimal | None = None
    total: decimal.Decimal
    currency: CURRENCY | None = None
    origcurrency: ORIGCURRENCY | None = None
    subacctsec: InvSubAcct
    subacctfund: InvSubAcct
    loanid: Annotated[str | None, Length(32)] = None
    loanprincipal: decimal.Decimal | None = None
    loaninterest: decimal.Decimal | None = None
    inv401ksource: Inv401kSource | None = None
    dtpayroll: datetime.datetime | None = None
    prioryearcontrib: bool | None = None


@final
@typed_init
class INVSELL(Aggregate, Origcurrency, InvtranAliases, SecidAliases):
    """OFX section 13.9.2.4.3"""

    invtran: INVTRAN
    secid: SECID
    units: decimal.Decimal
    unitprice: decimal.Decimal
    markdown: decimal.Decimal | None = None
    commission: decimal.Decimal | None = None
    taxes: decimal.Decimal | None = None
    fees: decimal.Decimal | None = None
    load: decimal.Decimal | None = None
    withholding: decimal.Decimal | None = None
    taxexempt: bool | None = None
    total: decimal.Decimal
    gain: decimal.Decimal | None = None
    currency: CURRENCY | None = None
    origcurrency: ORIGCURRENCY | None = None
    subacctsec: InvSubAcct
    subacctfund: InvSubAcct
    loanid: Annotated[str | None, Length(32)] = None
    statewithholding: decimal.Decimal | None = None
    penalty: decimal.Decimal | None = None
    inv401ksource: Inv401kSource | None = None


class _TradeAliases:
    """Shortcuts to INVBUY/INVSELL attributes, for BUY*/SELL* wrappers"""

    @property
    def _trade(self) -> INVBUY | INVSELL:
        raise NotImplementedError

    @property
    def fitid(self) -> str:
        return self._trade.fitid

    @property
    def dttrade(self) -> datetime.datetime:
        return self._trade.dttrade

    @property
    def memo(self) -> str | None:
        return self._trade.memo

    @property
    def uniqueid(self) -> str:
        return self._trade.uniqueid

    @property
    def uniqueidtype(self) -> str:
        return self._trade.uniqueidtype

    @property
    def units(self) -> decimal.Decimal:
        return self._trade.units

    @property
    def unitprice(self) -> decimal.Decimal:
        return self._trade.unitprice

    @property
    def total(self) -> decimal.Decimal:
        return self._trade.total

    @property
    def subacctsec(self) -> str:
        return self._trade.subacctsec

    @property
    def curtype(self) -> str | None:
        return self._trade.curtype

    @property
    def cursym(self) -> str | None:
        return self._trade.cursym

    @property
    def currate(self) -> decimal.Decimal | None:
        return self._trade.currate


class InvbuyAliases(_TradeAliases):
    """Mixin providing shortcuts to INVBUY attributes, for BUY* wrappers"""

    if TYPE_CHECKING:
        # Defined by the Aggregate subclasses that use this mixin
        invbuy: INVBUY  # pyright: ignore[reportUninitializedInstanceVariable]

    @property
    @override
    def _trade(self) -> INVBUY:
        return self.invbuy


class InvsellAliases(_TradeAliases):
    """Mixin providing shortcuts to INVSELL attributes, for SELL* wrappers"""

    if TYPE_CHECKING:
        # Defined by the Aggregate subclasses that use this mixin
        invsell: INVSELL  # pyright: ignore[reportUninitializedInstanceVariable]

    @property
    @override
    def _trade(self) -> INVSELL:
        return self.invsell


@final
@typed_init
class BUYDEBT(Aggregate, InvbuyAliases):
    """OFX section 13.9.2.4.4"""

    invbuy: INVBUY
    accrdint: decimal.Decimal | None = None


@final
@typed_init
class BUYMF(Aggregate, InvbuyAliases):
    """OFX section 13.9.2.4.4"""

    invbuy: INVBUY
    buytype: BuyType
    relfitid: Annotated[str | None, Length(255)] = None


@final
@typed_init
class BUYOPT(Aggregate, InvbuyAliases):
    """OFX section 13.9.2.4.4"""

    invbuy: INVBUY
    optbuytype: OptBuyType
    shperctrct: int


@final
@typed_init
class BUYOTHER(Aggregate, InvbuyAliases):
    """OFX section 13.9.2.4.4"""

    invbuy: INVBUY


@final
@typed_init
class BUYSTOCK(Aggregate, InvbuyAliases):
    """OFX section 13.9.2.4.4"""

    invbuy: INVBUY
    buytype: BuyType


@final
@typed_init
class CLOSUREOPT(Aggregate, InvtranAliases, SecidAliases):
    """OFX section 13.9.2.4.4"""

    invtran: INVTRAN
    secid: SECID
    optaction: Literal["EXERCISE", "ASSIGN", "EXPIRE"]
    units: decimal.Decimal
    shperctrct: int
    subacctsec: InvSubAcct
    relfitid: Annotated[str | None, Length(255)] = None
    gain: decimal.Decimal | None = None


@final
@typed_init
class INCOME(Aggregate, Origcurrency, InvtranAliases, SecidAliases):
    """OFX section 13.9.2.4.4"""

    invtran: INVTRAN
    secid: SECID
    incometype: IncomeType
    total: decimal.Decimal
    subacctsec: InvSubAcct
    subacctfund: InvSubAcct
    taxexempt: bool | None = None
    withholding: decimal.Decimal | None = None
    currency: CURRENCY | None = None
    origcurrency: ORIGCURRENCY | None = None
    inv401ksource: Inv401kSource | None = None


@final
@typed_init
class INVEXPENSE(Aggregate, Origcurrency, InvtranAliases, SecidAliases):
    """OFX section 13.9.2.4.4"""

    invtran: INVTRAN
    secid: SECID
    total: decimal.Decimal
    subacctsec: InvSubAcct
    subacctfund: InvSubAcct
    currency: CURRENCY | None = None
    origcurrency: ORIGCURRENCY | None = None
    inv401ksource: Inv401kSource | None = None


@final
@typed_init
class JRNLFUND(Aggregate, InvtranAliases):
    """OFX section 13.9.2.4.4"""

    invtran: INVTRAN
    subacctto: InvSubAcct
    subacctfrom: InvSubAcct
    total: decimal.Decimal


@final
@typed_init
class JRNLSEC(Aggregate, InvtranAliases, SecidAliases):
    """OFX section 13.9.2.4.4"""

    invtran: INVTRAN
    secid: SECID
    subacctto: InvSubAcct
    subacctfrom: InvSubAcct
    units: decimal.Decimal


@final
@typed_init
class MARGININTEREST(Aggregate, Origcurrency, InvtranAliases):
    """OFX section 13.9.2.4.4"""

    invtran: INVTRAN
    total: decimal.Decimal
    subacctfund: InvSubAcct
    currency: CURRENCY | None = None
    origcurrency: ORIGCURRENCY | None = None


@final
@typed_init
class REINVEST(Aggregate, Origcurrency, InvtranAliases, SecidAliases):
    """OFX section 13.9.2.4.4"""

    invtran: INVTRAN
    secid: SECID
    incometype: IncomeType
    total: decimal.Decimal
    subacctsec: InvSubAcct
    units: decimal.Decimal
    unitprice: decimal.Decimal
    commission: decimal.Decimal | None = None
    taxes: decimal.Decimal | None = None
    fees: decimal.Decimal | None = None
    load: decimal.Decimal | None = None
    taxexempt: bool | None = None
    currency: CURRENCY | None = None
    origcurrency: ORIGCURRENCY | None = None
    inv401ksource: Inv401kSource | None = None


@final
@typed_init
class RETOFCAP(Aggregate, Origcurrency, InvtranAliases, SecidAliases):
    """OFX section 13.9.2.4.4"""

    invtran: INVTRAN
    secid: SECID
    total: decimal.Decimal
    subacctsec: InvSubAcct
    subacctfund: InvSubAcct
    currency: CURRENCY | None = None
    origcurrency: ORIGCURRENCY | None = None
    inv401ksource: Inv401kSource | None = None


@final
@typed_init
class SELLDEBT(Aggregate, InvsellAliases):
    """OFX section 13.9.2.4.4"""

    invsell: INVSELL
    sellreason: Literal["CALL", "SELL", "MATURITY"]
    accrdint: decimal.Decimal | None = None


@final
@typed_init
class SELLMF(Aggregate, InvsellAliases):
    """OFX section 13.9.2.4.4"""

    invsell: INVSELL
    selltype: SellType
    avgcostbasis: decimal.Decimal | None = None
    relfitid: Annotated[str | None, Length(255)] = None


@final
@typed_init
class SELLOPT(Aggregate, InvsellAliases):
    """OFX section 13.9.2.4.4"""

    invsell: INVSELL
    optselltype: OptSellType
    shperctrct: int
    relfitid: Annotated[str | None, Length(255)] = None
    reltype: Literal["SPREAD", "STRADDLE", "NONE", "OTHER"] | None = None
    secured: Literal["NAKED", "COVERED"] | None = None


@final
@typed_init
class SELLOTHER(Aggregate, InvsellAliases):
    """OFX section 13.9.2.4.4"""

    invsell: INVSELL


@final
@typed_init
class SELLSTOCK(Aggregate, InvsellAliases):
    """OFX section 13.9.2.4.4"""

    invsell: INVSELL
    selltype: SellType


@final
@typed_init
class SPLIT(Aggregate, Origcurrency, InvtranAliases, SecidAliases):
    """OFX section 13.9.2.4.4"""

    invtran: INVTRAN
    secid: SECID
    subacctsec: InvSubAcct
    oldunits: decimal.Decimal
    newunits: decimal.Decimal
    numerator: decimal.Decimal
    denominator: decimal.Decimal
    currency: CURRENCY | None = None
    origcurrency: ORIGCURRENCY | None = None
    fraccash: decimal.Decimal | None = None
    subacctfund: InvSubAcct | None = None
    inv401ksource: Inv401kSource | None = None


@final
@typed_init
class TRANSFER(Aggregate, InvtranAliases, SecidAliases):
    """OFX section 13.9.2.4.4"""

    invtran: INVTRAN
    secid: SECID
    subacctsec: InvSubAcct
    units: decimal.Decimal
    tferaction: Literal["IN", "OUT"]
    postype: Literal["SHORT", "LONG"]
    invacctfrom: INVACCTFROM | None = None
    avgcostbasis: decimal.Decimal | None = None
    unitprice: decimal.Decimal | None = None
    dtpurchase: datetime.datetime | None = None
    inv401ksource: Inv401kSource | None = None


@final
@typed_init
class INVTRANLIST(
    TranList[
        INVBANKTRAN
        | BUYDEBT
        | BUYMF
        | BUYOPT
        | BUYOTHER
        | BUYSTOCK
        | CLOSUREOPT
        | INCOME
        | INVEXPENSE
        | JRNLFUND
        | JRNLSEC
        | MARGININTEREST
        | REINVEST
        | RETOFCAP
        | SELLDEBT
        | SELLMF
        | SELLOPT
        | SELLOTHER
        | SELLSTOCK
        | SPLIT
        | TRANSFER
    ]
):
    """OFX section 13.9.2.2"""

    invbanktran: ClassVar = ListAggregate(INVBANKTRAN)
    buydebt: ClassVar = ListAggregate(BUYDEBT)
    buymf: ClassVar = ListAggregate(BUYMF)
    buyopt: ClassVar = ListAggregate(BUYOPT)
    buyother: ClassVar = ListAggregate(BUYOTHER)
    buystock: ClassVar = ListAggregate(BUYSTOCK)
    closureopt: ClassVar = ListAggregate(CLOSUREOPT)
    income: ClassVar = ListAggregate(INCOME)
    invexpense: ClassVar = ListAggregate(INVEXPENSE)
    jrnlfund: ClassVar = ListAggregate(JRNLFUND)
    jrnlsec: ClassVar = ListAggregate(JRNLSEC)
    margininterest: ClassVar = ListAggregate(MARGININTEREST)
    reinvest: ClassVar = ListAggregate(REINVEST)
    retofcap: ClassVar = ListAggregate(RETOFCAP)
    selldebt: ClassVar = ListAggregate(SELLDEBT)
    sellmf: ClassVar = ListAggregate(SELLMF)
    sellopt: ClassVar = ListAggregate(SELLOPT)
    sellother: ClassVar = ListAggregate(SELLOTHER)
    sellstock: ClassVar = ListAggregate(SELLSTOCK)
    split: ClassVar = ListAggregate(SPLIT)
    transfer: ClassVar = ListAggregate(TRANSFER)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: INVBANKTRAN
            | BUYDEBT
            | BUYMF
            | BUYOPT
            | BUYOTHER
            | BUYSTOCK
            | CLOSUREOPT
            | INCOME
            | INVEXPENSE
            | JRNLFUND
            | JRNLSEC
            | MARGININTEREST
            | REINVEST
            | RETOFCAP
            | SELLDEBT
            | SELLMF
            | SELLOPT
            | SELLOTHER
            | SELLSTOCK
            | SPLIT
            | TRANSFER,
            dtstart: datetime.datetime,
            dtend: datetime.datetime,
        ) -> None: ...
