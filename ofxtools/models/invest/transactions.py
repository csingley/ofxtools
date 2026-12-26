"""
Investments - OFX Section 13
"""

from __future__ import annotations

__all__ = [
    "BUYTYPES",
    "SELLTYPES",
    "OPTBUYTYPES",
    "OPTSELLTYPES",
    "INCOMETYPES",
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
from typing import TYPE_CHECKING, final

from ofxtools.models.bank import INV401KSOURCES, STMTTRN
from ofxtools.models.base import Aggregate
from ofxtools.models.i18n import CURRENCY, ORIGCURRENCY, Origcurrency
from ofxtools.models.invest.acct import INVACCTFROM, INVSUBACCTS
from ofxtools.models.invest.securities import SECID, SecidAliases
from ofxtools.models.wrapperbases import TranList
from ofxtools.Types import (
    Bool,
    DateTime,
    Decimal,
    Integer,
    ListAggregate,
    OneOf,
    String,
    SubAggregate,
)
from ofxtools.utils import override

BUYTYPES = ("BUY", "BUYTOCOVER")
SELLTYPES = ("SELL", "SELLSHORT")
OPTBUYTYPES = ("BUYTOOPEN", "BUYTOCLOSE")
OPTSELLTYPES = ("SELLTOCLOSE", "SELLTOOPEN")
INCOMETYPES = ("CGLONG", "CGSHORT", "DIV", "INTEREST", "MISC")


@final
class INVBANKTRAN(Aggregate):
    """OFX section 13.9.2.3"""

    stmttrn = SubAggregate(STMTTRN, required=True)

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

    subacctfund = OneOf(*INVSUBACCTS, required=True)


@final
class INVTRAN(Aggregate):
    """OFX section 13.9.2.4.2"""

    fitid = String(255, required=True)
    srvrtid = String(10)
    dttrade = DateTime(required=True)
    dtsettle = DateTime()
    reversalfitid = String(255)
    memo = String(255)


class InvtranAliases:
    """Mixin providing shortcuts to INVTRAN attributes"""

    if TYPE_CHECKING:
        # Defined by the Aggregate subclasses that use this mixin
        invtran: SubAggregate[INVTRAN]  # pyright: ignore[reportUninitializedInstanceVariable]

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
class INVBUY(Aggregate, Origcurrency, InvtranAliases, SecidAliases):
    """OFX section 13.9.2.4.3"""

    invtran = SubAggregate(INVTRAN, required=True)
    secid = SubAggregate(SECID, required=True)
    units = Decimal(required=True)
    unitprice = Decimal(required=True)
    markup = Decimal()
    commission = Decimal()
    taxes = Decimal()
    fees = Decimal()
    load = Decimal()
    total = Decimal(required=True)
    currency = SubAggregate(CURRENCY)
    origcurrency = SubAggregate(ORIGCURRENCY)
    subacctsec = OneOf(*INVSUBACCTS, required=True)
    subacctfund = OneOf(*INVSUBACCTS, required=True)
    loanid = String(32)
    loanprincipal = Decimal()
    loaninterest = Decimal()
    inv401ksource = OneOf(*INV401KSOURCES)
    dtpayroll = DateTime()
    prioryearcontrib = Bool()


@final
class INVSELL(Aggregate, Origcurrency, InvtranAliases, SecidAliases):
    """OFX section 13.9.2.4.3"""

    invtran = SubAggregate(INVTRAN, required=True)
    secid = SubAggregate(SECID, required=True)
    units = Decimal(required=True)
    unitprice = Decimal(required=True)
    markdown = Decimal()
    commission = Decimal()
    taxes = Decimal()
    fees = Decimal()
    load = Decimal()
    withholding = Decimal()
    taxexempt = Bool()
    total = Decimal(required=True)
    gain = Decimal()
    currency = SubAggregate(CURRENCY)
    origcurrency = SubAggregate(ORIGCURRENCY)
    subacctsec = OneOf(*INVSUBACCTS, required=True)
    subacctfund = OneOf(*INVSUBACCTS, required=True)
    loanid = String(32)
    statewithholding = Decimal()
    penalty = Decimal()
    inv401ksource = OneOf(*INV401KSOURCES)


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
        invbuy: SubAggregate[INVBUY]  # pyright: ignore[reportUninitializedInstanceVariable]

    @property
    @override
    def _trade(self) -> INVBUY:
        return self.invbuy


class InvsellAliases(_TradeAliases):
    """Mixin providing shortcuts to INVSELL attributes, for SELL* wrappers"""

    if TYPE_CHECKING:
        # Defined by the Aggregate subclasses that use this mixin
        invsell: SubAggregate[INVSELL]  # pyright: ignore[reportUninitializedInstanceVariable]

    @property
    @override
    def _trade(self) -> INVSELL:
        return self.invsell


@final
class BUYDEBT(Aggregate, InvbuyAliases):
    """OFX section 13.9.2.4.4"""

    invbuy = SubAggregate(INVBUY, required=True)
    accrdint = Decimal()


@final
class BUYMF(Aggregate, InvbuyAliases):
    """OFX section 13.9.2.4.4"""

    invbuy = SubAggregate(INVBUY, required=True)
    buytype = OneOf(*BUYTYPES, required=True)
    relfitid = String(255)


@final
class BUYOPT(Aggregate, InvbuyAliases):
    """OFX section 13.9.2.4.4"""

    invbuy = SubAggregate(INVBUY, required=True)
    optbuytype = OneOf(*OPTBUYTYPES, required=True)
    shperctrct = Integer(required=True)


@final
class BUYOTHER(Aggregate, InvbuyAliases):
    """OFX section 13.9.2.4.4"""

    invbuy = SubAggregate(INVBUY, required=True)


@final
class BUYSTOCK(Aggregate, InvbuyAliases):
    """OFX section 13.9.2.4.4"""

    invbuy = SubAggregate(INVBUY, required=True)
    buytype = OneOf(*BUYTYPES, required=True)


@final
class CLOSUREOPT(Aggregate, InvtranAliases, SecidAliases):
    """OFX section 13.9.2.4.4"""

    invtran = SubAggregate(INVTRAN, required=True)
    secid = SubAggregate(SECID, required=True)
    optaction = OneOf("EXERCISE", "ASSIGN", "EXPIRE", required=True)
    units = Decimal(required=True)
    shperctrct = Integer(required=True)
    subacctsec = OneOf(*INVSUBACCTS, required=True)
    relfitid = String(255)
    gain = Decimal()


@final
class INCOME(Aggregate, Origcurrency, InvtranAliases, SecidAliases):
    """OFX section 13.9.2.4.4"""

    invtran = SubAggregate(INVTRAN, required=True)
    secid = SubAggregate(SECID, required=True)
    incometype = OneOf(*INCOMETYPES, required=True)
    total = Decimal(required=True)
    subacctsec = OneOf(*INVSUBACCTS, required=True)
    subacctfund = OneOf(*INVSUBACCTS, required=True)
    taxexempt = Bool()
    withholding = Decimal()
    currency = SubAggregate(CURRENCY)
    origcurrency = SubAggregate(ORIGCURRENCY)
    inv401ksource = OneOf(*INV401KSOURCES)


@final
class INVEXPENSE(Aggregate, Origcurrency, InvtranAliases, SecidAliases):
    """OFX section 13.9.2.4.4"""

    invtran = SubAggregate(INVTRAN, required=True)
    secid = SubAggregate(SECID, required=True)
    total = Decimal(required=True)
    subacctsec = OneOf(*INVSUBACCTS, required=True)
    subacctfund = OneOf(*INVSUBACCTS, required=True)
    currency = SubAggregate(CURRENCY)
    origcurrency = SubAggregate(ORIGCURRENCY)
    inv401ksource = OneOf(*INV401KSOURCES)


@final
class JRNLFUND(Aggregate, InvtranAliases):
    """OFX section 13.9.2.4.4"""

    invtran = SubAggregate(INVTRAN, required=True)
    subacctto = OneOf(*INVSUBACCTS, required=True)
    subacctfrom = OneOf(*INVSUBACCTS, required=True)
    total = Decimal(required=True)


@final
class JRNLSEC(Aggregate, InvtranAliases, SecidAliases):
    """OFX section 13.9.2.4.4"""

    invtran = SubAggregate(INVTRAN, required=True)
    secid = SubAggregate(SECID, required=True)
    subacctto = OneOf(*INVSUBACCTS, required=True)
    subacctfrom = OneOf(*INVSUBACCTS, required=True)
    units = Decimal(required=True)


@final
class MARGININTEREST(Aggregate, Origcurrency, InvtranAliases):
    """OFX section 13.9.2.4.4"""

    invtran = SubAggregate(INVTRAN, required=True)
    total = Decimal(required=True)
    subacctfund = OneOf(*INVSUBACCTS, required=True)
    currency = SubAggregate(CURRENCY)
    origcurrency = SubAggregate(ORIGCURRENCY)


@final
class REINVEST(Aggregate, Origcurrency, InvtranAliases, SecidAliases):
    """OFX section 13.9.2.4.4"""

    invtran = SubAggregate(INVTRAN, required=True)
    secid = SubAggregate(SECID, required=True)
    incometype = OneOf(*INCOMETYPES, required=True)
    total = Decimal(required=True)
    subacctsec = OneOf(*INVSUBACCTS, required=True)
    units = Decimal(required=True)
    unitprice = Decimal(required=True)
    commission = Decimal()
    taxes = Decimal()
    fees = Decimal()
    load = Decimal()
    taxexempt = Bool()
    currency = SubAggregate(CURRENCY)
    origcurrency = SubAggregate(ORIGCURRENCY)
    inv401ksource = OneOf(*INV401KSOURCES)


@final
class RETOFCAP(Aggregate, Origcurrency, InvtranAliases, SecidAliases):
    """OFX section 13.9.2.4.4"""

    invtran = SubAggregate(INVTRAN, required=True)
    secid = SubAggregate(SECID, required=True)
    total = Decimal(required=True)
    subacctsec = OneOf(*INVSUBACCTS, required=True)
    subacctfund = OneOf(*INVSUBACCTS, required=True)
    currency = SubAggregate(CURRENCY)
    origcurrency = SubAggregate(ORIGCURRENCY)
    inv401ksource = OneOf(*INV401KSOURCES)


@final
class SELLDEBT(Aggregate, InvsellAliases):
    """OFX section 13.9.2.4.4"""

    invsell = SubAggregate(INVSELL, required=True)
    sellreason = OneOf("CALL", "SELL", "MATURITY", required=True)
    accrdint = Decimal()


@final
class SELLMF(Aggregate, InvsellAliases):
    """OFX section 13.9.2.4.4"""

    invsell = SubAggregate(INVSELL, required=True)
    selltype = OneOf(*SELLTYPES, required=True)
    avgcostbasis = Decimal()
    relfitid = String(255)


@final
class SELLOPT(Aggregate, InvsellAliases):
    """OFX section 13.9.2.4.4"""

    invsell = SubAggregate(INVSELL, required=True)
    optselltype = OneOf(*OPTSELLTYPES, required=True)
    shperctrct = Integer(required=True)
    relfitid = String(255)
    reltype = OneOf("SPREAD", "STRADDLE", "NONE", "OTHER")
    secured = OneOf("NAKED", "COVERED")


@final
class SELLOTHER(Aggregate, InvsellAliases):
    """OFX section 13.9.2.4.4"""

    invsell = SubAggregate(INVSELL, required=True)


@final
class SELLSTOCK(Aggregate, InvsellAliases):
    """OFX section 13.9.2.4.4"""

    invsell = SubAggregate(INVSELL, required=True)
    selltype = OneOf(*SELLTYPES, required=True)


@final
class SPLIT(Aggregate, Origcurrency, InvtranAliases, SecidAliases):
    """OFX section 13.9.2.4.4"""

    invtran = SubAggregate(INVTRAN, required=True)
    secid = SubAggregate(SECID, required=True)
    subacctsec = OneOf(*INVSUBACCTS, required=True)
    oldunits = Decimal(required=True)
    newunits = Decimal(required=True)
    numerator = Decimal(required=True)
    denominator = Decimal(required=True)
    currency = SubAggregate(CURRENCY)
    origcurrency = SubAggregate(ORIGCURRENCY)
    fraccash = Decimal()
    subacctfund = OneOf(*INVSUBACCTS)
    inv401ksource = OneOf(*INV401KSOURCES)


@final
class TRANSFER(Aggregate, InvtranAliases, SecidAliases):
    """OFX section 13.9.2.4.4"""

    invtran = SubAggregate(INVTRAN, required=True)
    secid = SubAggregate(SECID, required=True)
    subacctsec = OneOf(*INVSUBACCTS, required=True)
    units = Decimal(required=True)
    tferaction = OneOf("IN", "OUT", required=True)
    postype = OneOf("SHORT", "LONG", required=True)
    invacctfrom = SubAggregate(INVACCTFROM)
    avgcostbasis = Decimal()
    unitprice = Decimal()
    dtpurchase = DateTime()
    inv401ksource = OneOf(*INV401KSOURCES)


@final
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

    invbanktran = ListAggregate(INVBANKTRAN)
    buydebt = ListAggregate(BUYDEBT)
    buymf = ListAggregate(BUYMF)
    buyopt = ListAggregate(BUYOPT)
    buyother = ListAggregate(BUYOTHER)
    buystock = ListAggregate(BUYSTOCK)
    closureopt = ListAggregate(CLOSUREOPT)
    income = ListAggregate(INCOME)
    invexpense = ListAggregate(INVEXPENSE)
    jrnlfund = ListAggregate(JRNLFUND)
    jrnlsec = ListAggregate(JRNLSEC)
    margininterest = ListAggregate(MARGININTEREST)
    reinvest = ListAggregate(REINVEST)
    retofcap = ListAggregate(RETOFCAP)
    selldebt = ListAggregate(SELLDEBT)
    sellmf = ListAggregate(SELLMF)
    sellopt = ListAggregate(SELLOPT)
    sellother = ListAggregate(SELLOTHER)
    sellstock = ListAggregate(SELLSTOCK)
    split = ListAggregate(SPLIT)
    transfer = ListAggregate(TRANSFER)
