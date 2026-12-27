"""
Bank statement download - OFX Section 11.4
"""

from __future__ import annotations

__all__ = [
    "INV401KSOURCES",
    "ACCTTYPES",
    "TRNTYPES",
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


from typing import final

# local imports
from ofxtools.models.base import Aggregate
from ofxtools.models.common import BAL, SVCSTATUSES
from ofxtools.models.i18n import (
    COUNTRY_CODES,
    CURRENCY,
    CURRENCY_CODES,
    ORIGCURRENCY,
    Origcurrency,
)
from ofxtools.models.wrapperbases import TranList, TrnRq, TrnRs
from ofxtools.Types import (
    Bool,
    DateTime,
    Decimal,
    Integer,
    ListAggregate,
    NagString,
    OneOf,
    String,
    SubAggregate,
    Unsupported,
)

# Enums used in aggregate validation
INV401KSOURCES = (
    "PRETAX",
    "AFTERTAX",
    "MATCH",
    "PROFITSHARING",
    "ROLLOVER",
    "OTHERVEST",
    "OTHERNONVEST",
)
# OFX section 11.3.1.1
ACCTTYPES = ("CHECKING", "SAVINGS", "MONEYMRKT", "CREDITLINE", "CD")
TRNTYPES = (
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
)


@final
class BANKACCTFROM(Aggregate):
    """OFX section 11.3.1"""

    bankid = String(9, required=True)
    branchid = String(22)
    acctid = NagString(22, required=True)
    accttype = OneOf(*ACCTTYPES, required=True)
    acctkey = String(22)


@final
class BANKACCTTO(Aggregate):
    """OFX section 11.3.1"""

    bankid = String(9, required=True)
    branchid = String(22)
    acctid = NagString(22, required=True)
    accttype = OneOf(*ACCTTYPES, required=True)
    acctkey = String(22)


@final
class BANKACCTINFO(Aggregate):
    """OFX section 11.3.3"""

    bankacctfrom = SubAggregate(BANKACCTFROM, required=True)
    suptxdl = Bool(required=True)
    xfersrc = Bool(required=True)
    xferdest = Bool(required=True)
    svcstatus = OneOf(*SVCSTATUSES, required=True)


@final
class CCACCTFROM(Aggregate):
    """OFX section 11.3.2"""

    acctid = NagString(22, required=True)
    acctkey = String(22)


@final
class CCACCTTO(Aggregate):
    """OFX section 11.3.2"""

    acctid = NagString(22, required=True)
    acctkey = String(22)


@final
class CCACCTINFO(Aggregate):
    """OFX section 11.3.4"""

    ccacctfrom = SubAggregate(CCACCTFROM, required=True)
    suptxdl = Bool(required=True)
    xfersrc = Bool(required=True)
    xferdest = Bool(required=True)
    svcstatus = OneOf(*SVCSTATUSES, required=True)


@final
class INCTRAN(Aggregate):
    """OFX section 11.4.2.1"""

    dtstart = DateTime()
    dtend = DateTime()
    include = Bool(required=True)


@final
class STMTRQ(Aggregate):
    """OFX section 11.4.2.1"""

    bankacctfrom = SubAggregate(BANKACCTFROM, required=True)
    inctran = SubAggregate(INCTRAN)
    includepending = Bool()
    inctranimg = Bool()


#  This class is defined here, rather than models.billpay, in order to avoid
#  circular imports.
@final
class PAYEE(Aggregate):
    """OFX section 12.5.2.1"""

    name = NagString(32, required=True)
    addr1 = String(32, required=True)
    addr2 = String(32)
    addr3 = String(32)
    city = String(32, required=True)
    state = String(5, required=True)
    postalcode = String(11, required=True)
    country = OneOf(*COUNTRY_CODES)
    phone = String(32, required=True)


@final
class STMTTRN(Aggregate, Origcurrency):
    """OFX section 11.4.3"""

    trntype = OneOf(*TRNTYPES, required=True)
    dtposted = DateTime(required=True)
    dtuser = DateTime()
    dtavail = DateTime()
    trnamt = Decimal(required=True)
    fitid = String(255, required=True)
    correctfitid = String(255)
    correctaction = OneOf("REPLACE", "DELETE")
    srvrtid = String(10)
    checknum = String(12)
    refnum = String(32)
    sic = Integer()
    payeeid = String(12)
    name = NagString(32)
    payee = SubAggregate(PAYEE)
    extdname = String(100)
    bankacctto = SubAggregate(BANKACCTTO)
    ccacctto = SubAggregate(CCACCTTO)
    memo = String(255)
    imagedata = Unsupported()
    currency = SubAggregate(CURRENCY)
    origcurrency = SubAggregate(ORIGCURRENCY)
    inv401ksource = OneOf(*INV401KSOURCES)

    optionalMutexes = [
        ["name", "payee"],
        ["ccacctto", "bankacctto"],
        ["currency", "origcurrency"],
    ]


@final
class BANKTRANLIST(TranList[STMTTRN]):
    """OFX section 11.4.2.2"""

    stmttrn = ListAggregate(STMTTRN)


@final
class LEDGERBAL(Aggregate):
    """OFX section 11.4.2.2"""

    balamt = Decimal(required=True)
    dtasof = DateTime(required=True)


@final
class AVAILBAL(Aggregate):
    """OFX section 11.4.2.2"""

    balamt = Decimal(required=True)
    dtasof = DateTime(required=True)


@final
class BALLIST(Aggregate[BAL]):
    """OFX section 11.4.2.2 & 13.9.2.7"""

    bal = ListAggregate(BAL)


@final
class STMTRS(Aggregate):
    """OFX section 11.4.2.2"""

    curdef = OneOf(*CURRENCY_CODES, required=True)
    bankacctfrom = SubAggregate(BANKACCTFROM, required=True)
    banktranlist = SubAggregate(BANKTRANLIST)
    banktranlistp = Unsupported()
    ledgerbal = SubAggregate(LEDGERBAL, required=True)
    availbal = SubAggregate(AVAILBAL)
    cashadvbalamt = Decimal()
    intrate = Decimal()
    ballist = SubAggregate(BALLIST)
    mktginfo = String(360)

    # Copied from the enclosing transaction wrapper by the message set's
    # ``statements`` property; None on instances obtained otherwise.
    trnuid: str | None = None
    cltcookie: str | None = None

    @property
    def account(self) -> BANKACCTFROM:
        return self.bankacctfrom

    @property
    def transactions(self) -> BANKTRANLIST | None:
        return self.banktranlist

    @property
    def balance(self) -> LEDGERBAL:
        return self.ledgerbal


@final
class STMTTRNRQ(TrnRq):
    """OFX section 11.4.2.1"""

    stmtrq = SubAggregate(STMTRQ, required=True)


@final
class STMTTRNRS(TrnRs):
    """OFX section 11.4.2.2"""

    stmtrs = SubAggregate(STMTRS)

    @property
    def statement(self) -> STMTRS | None:
        return self.stmtrs


@final
class REWARDINFO(Aggregate):
    """OFX section 11.4.3.2"""

    name = String(32, required=True)
    rewardbal = Decimal(required=True)
    rewardearned = Decimal()


@final
class CCSTMTRQ(Aggregate):
    """OFX section 11.4.3.1"""

    ccacctfrom = SubAggregate(CCACCTFROM, required=True)
    inctran = SubAggregate(INCTRAN)
    includepending = Bool()
    inctranimg = Bool()


@final
class CCSTMTRS(Aggregate):
    """OFX section 11.4.3.2"""

    curdef = OneOf(*CURRENCY_CODES, required=True)
    ccacctfrom = SubAggregate(CCACCTFROM, required=True)
    banktranlist = SubAggregate(BANKTRANLIST)
    banktranlistp = Unsupported()
    ledgerbal = SubAggregate(LEDGERBAL, required=True)
    availbal = SubAggregate(AVAILBAL)
    cashadvbalamt = Decimal()
    intratepurch = Decimal()
    intratecash = Decimal()
    intratexfer = Decimal()
    rewardinfo = SubAggregate(REWARDINFO)
    ballist = SubAggregate(BALLIST)
    mktginfo = String(360)

    # Copied from the enclosing transaction wrapper by the message set's
    # ``statements`` property; None on instances obtained otherwise.
    trnuid: str | None = None
    cltcookie: str | None = None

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
class CCSTMTTRNRQ(TrnRq):
    """OFX section 11.4.3.1"""

    ccstmtrq = SubAggregate(CCSTMTRQ, required=True)


@final
class CCSTMTTRNRS(TrnRs):
    """OFX section 11.4.3.2"""

    ccstmtrs = SubAggregate(CCSTMTRS)

    @property
    def statement(self) -> CCSTMTRS | None:
        return self.ccstmtrs
