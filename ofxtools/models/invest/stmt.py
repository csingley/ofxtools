"""
Investments - OFX Section 13
"""

from __future__ import annotations

from typing import TYPE_CHECKING

__all__ = [
    "LOANPMTFREQUENCIES",
    "LoanPmtFrequency",
    "INCPOS",
    "INVSTMTRQ",
    "INVBAL",
    "INV401KBAL",
    "MATCHINFO",
    "CONTRIBSECURITY",
    "CONTRIBINFO",
    "VESTINFO",
    "LOANINFO",
    "CONTRIBUTIONS",
    "WITHDRAWALS",
    "EARNINGS",
    "YEARTODATE",
    "INCEPTODATE",
    "PERIODTODATE",
    "INV401KSUMMARY",
    "INV401K",
    "INVSTMTRS",
    "INVSTMTTRNRQ",
    "INVSTMTTRNRS",
]


import datetime
import decimal
from typing import Annotated, ClassVar, Literal, final, get_args

from ofxtools.models.bank.stmt import BALLIST, INCTRAN
from ofxtools.models.base import Aggregate, typed_init
from ofxtools.models.i18n import CurrencyCode
from ofxtools.models.invest.acct import INVACCTFROM
from ofxtools.models.invest.openorders import INVOOLIST
from ofxtools.models.invest.positions import INVPOSLIST
from ofxtools.models.invest.securities import SECID
from ofxtools.models.invest.transactions import INVTRANLIST
from ofxtools.models.wrapperbases import TrnRq, TrnRs, WrapperIds
from ofxtools.Types import (
    Length,
    ListAggregate,
)
from ofxtools.utils import all_equal, override

#  OFX section 13.9.3
LoanPmtFrequency = Literal[
    "WEEKLY",
    "BIWEEKLY",
    "TWICEMONTHLY",
    "MONTHLY",
    "FOURWEEKS",
    "BIMONTHLY",
    "QUARTERLY",
    "SEMIANNUALLY",
    "ANNUALLY",
    "OTHER",
]
LOANPMTFREQUENCIES: tuple[LoanPmtFrequency, ...] = get_args(LoanPmtFrequency)


@final
@typed_init
class INCPOS(Aggregate):
    """OFX section 13.9.1.2"""

    dtasof: datetime.datetime | None = None
    include: bool


@final
@typed_init
class INVSTMTRQ(Aggregate):
    """OFX section 13.9.1.2"""

    invacctfrom: INVACCTFROM
    inctran: INCTRAN | None = None
    incoo: bool
    incpos: INCPOS
    incbal: bool
    inc401k: bool | None = None
    inc401kbal: bool | None = None
    inctranimg: bool | None = None


@final
@typed_init
class INVBAL(Aggregate):
    """OFX section 13.9.2.7"""

    availcash: decimal.Decimal
    marginbalance: decimal.Decimal
    shortbalance: decimal.Decimal
    buypower: decimal.Decimal | None = None
    ballist: BALLIST | None = None


@final
@typed_init
class INV401KBAL(Aggregate):
    """OFX section 13.9.2.9"""

    cashbal: decimal.Decimal | None = None
    pretax: decimal.Decimal | None = None
    aftertax: decimal.Decimal | None = None
    match: decimal.Decimal | None = None
    profitsharing: decimal.Decimal | None = None
    rollover: decimal.Decimal | None = None
    othervest: decimal.Decimal | None = None
    othernonvest: decimal.Decimal | None = None
    total: decimal.Decimal
    ballist: BALLIST | None = None


@final
@typed_init
class MATCHINFO(Aggregate):
    """OFX section 13.9.3"""

    matchpct: decimal.Decimal
    maxmatchamt: decimal.Decimal | None = None
    maxmatchpct: decimal.Decimal | None = None
    startofyear: datetime.datetime | None = None
    basematchamt: decimal.Decimal | None = None
    basematchpct: decimal.Decimal | None = None


@final
@typed_init
class CONTRIBSECURITY(Aggregate):
    """OFX section 13.9.3"""

    secid: SECID
    pretaxcontribpct: decimal.Decimal | None = None
    pretaxcontribamt: decimal.Decimal | None = None
    aftertaxcontribpct: decimal.Decimal | None = None
    aftertaxcontribamt: decimal.Decimal | None = None
    matchcontribpct: decimal.Decimal | None = None
    matchcontribamt: decimal.Decimal | None = None
    profitsharingcontribpct: decimal.Decimal | None = None
    profitsharingcontribamt: decimal.Decimal | None = None
    rollovercontribpct: decimal.Decimal | None = None
    rollovercontribamt: decimal.Decimal | None = None
    othervestpct: decimal.Decimal | None = None
    othervestamt: decimal.Decimal | None = None
    othernonvestpct: decimal.Decimal | None = None
    othernonvestamt: decimal.Decimal | None = None

    @classmethod
    @override
    def validate_args(cls, *args: object, **kwargs: object) -> None:
        """
        Specify either <xxxPCT> or <xxxAMT>.  The new contributions to each
        security are either all specified by a percentage of contributions or
        by a fixed dollar amount, but not both.
        At least one source must be provided.
        """
        if not all_equal(key[-3:] for key in kwargs if key != "secid"):
            raise ValueError(f"{cls.__name__}: mixed *PCT and *AMT are invalid")

        if len(kwargs) < 2:
            raise ValueError(f"{cls.__name__}: at least one source must be provided")

        super().validate_args(*args, **kwargs)


@final
@typed_init
class CONTRIBINFO(Aggregate[CONTRIBSECURITY]):
    """OFX section 13.9.3"""

    contribsecurity: ClassVar = ListAggregate(CONTRIBSECURITY)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: CONTRIBSECURITY,
        ) -> None: ...

    @classmethod
    @override
    def validate_args(cls, *args: object, **kwargs: object) -> None:
        #  "current contribution allocation for a security (1 or more)"
        if len(args) == 0:
            raise ValueError(f"{cls.__name__} must contain at least one item")

        super().validate_args(*args, **kwargs)


@final
@typed_init
class VESTINFO(Aggregate):
    """OFX section 13.9.3"""

    vestdate: datetime.datetime | None = None
    vestpct: decimal.Decimal


@final
@typed_init
class LOANINFO(Aggregate):
    """OFX section 13.9.3"""

    loanid: Annotated[str, Length(32)]
    loandesc: Annotated[str | None, Length(32)] = None
    initialloanbal: decimal.Decimal | None = None
    loanstartdate: datetime.datetime | None = None
    currentloanbal: decimal.Decimal
    dtasof: datetime.datetime
    loanrate: decimal.Decimal | None = None
    loanpmtamt: decimal.Decimal | None = None
    loanpmtfreq: LoanPmtFrequency | None = None
    loanpmtsinitial: Annotated[int | None, Length(5)] = None
    loanpmtsremaining: Annotated[int | None, Length(5)] = None
    loanmaturitydate: datetime.datetime | None = None
    loantotalprojinterest: decimal.Decimal | None = None
    loaninteresttodate: decimal.Decimal | None = None
    loannextpmtdate: datetime.datetime | None = None


@typed_init
class Inv401kSubaccounts(Aggregate):
    pretax: decimal.Decimal | None = None
    aftertax: decimal.Decimal | None = None
    match: decimal.Decimal | None = None
    profitsharing: decimal.Decimal | None = None
    rollover: decimal.Decimal | None = None
    othervest: decimal.Decimal | None = None
    othernonvest: decimal.Decimal | None = None
    total: decimal.Decimal


@typed_init
class CONTRIBUTIONS(Inv401kSubaccounts):
    """OFX section 13.9.3.1"""


@typed_init
class WITHDRAWALS(Inv401kSubaccounts):
    """OFX section 13.9.3.2"""


@typed_init
class EARNINGS(Inv401kSubaccounts):
    """OFX section 13.9.3.3"""


@typed_init
class ToDate(Aggregate):
    """Base class for YEARTODATE, INCEPTODATE and PERIODTODATE"""

    dtstart: datetime.datetime
    dtend: datetime.datetime
    contributions: CONTRIBUTIONS | None = None
    withdrawals: WITHDRAWALS | None = None
    earnings: EARNINGS | None = None


@typed_init
class YEARTODATE(ToDate):
    """OFX section 13.9.3"""


@typed_init
class INCEPTODATE(ToDate):
    """OFX section 13.9.3"""


@typed_init
class PERIODTODATE(ToDate):
    """OFX section 13.9.3"""


@final
@typed_init
class INV401KSUMMARY(Aggregate):
    """OFX section 13.9.3"""

    yeartodate: YEARTODATE
    inceptodate: INCEPTODATE | None = None
    periodtodate: PERIODTODATE | None = None


@final
@typed_init
class INV401K(Aggregate[VESTINFO | LOANINFO]):
    """OFX section 13.9.3"""

    employername: Annotated[str, Length(32, strict=False)]
    planid: Annotated[str | None, Length(32)] = None
    planjoindate: datetime.datetime | None = None
    employercontactinfo: Annotated[str | None, Length(255)] = None
    brokercontactinfo: Annotated[str | None, Length(255)] = None
    deferpctpretax: decimal.Decimal | None = None
    deferpctaftertax: decimal.Decimal | None = None
    matchinfo: MATCHINFO | None = None
    contribinfo: CONTRIBINFO | None = None
    currentvestpct: decimal.Decimal | None = None
    vestinfo: ClassVar = ListAggregate(VESTINFO)
    loaninfo: ClassVar = ListAggregate(LOANINFO)
    inv401ksummary: INV401KSUMMARY | None = None

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: VESTINFO | LOANINFO,
            employername: str,
            planid: str | None = None,
            planjoindate: datetime.datetime | None = None,
            employercontactinfo: str | None = None,
            brokercontactinfo: str | None = None,
            deferpctpretax: decimal.Decimal | None = None,
            deferpctaftertax: decimal.Decimal | None = None,
            matchinfo: MATCHINFO | None = None,
            contribinfo: CONTRIBINFO | None = None,
            currentvestpct: decimal.Decimal | None = None,
            inv401ksummary: INV401KSUMMARY | None = None,
        ) -> None: ...


@final
@typed_init
class INVSTMTRS(Aggregate, WrapperIds):
    """OFX section 13.9.2.1"""

    dtasof: datetime.datetime
    curdef: CurrencyCode
    invacctfrom: INVACCTFROM
    invtranlist: INVTRANLIST | None = None
    invposlist: INVPOSLIST | None = None
    invbal: INVBAL | None = None
    invoolist: INVOOLIST | None = None
    mktginfo: Annotated[str | None, Length(360)] = None
    inv401k: INV401K | None = None
    inv401kbal: INV401KBAL | None = None

    @property
    def account(self) -> INVACCTFROM:
        return self.invacctfrom

    @property
    def transactions(self) -> INVTRANLIST | None:
        return self.invtranlist

    @property
    def positions(self) -> INVPOSLIST | None:
        return self.invposlist

    @property
    def balances(self) -> INVBAL | None:
        return self.invbal


@final
@typed_init
class INVSTMTTRNRQ(TrnRq):
    """OFX section 13.9.1.1"""

    invstmtrq: INVSTMTRQ


@final
@typed_init
class INVSTMTTRNRS(TrnRs):
    """OFX section 13.9.2.1"""

    invstmtrs: INVSTMTRS | None = None

    @property
    def statement(self) -> INVSTMTRS | None:
        return self.invstmtrs
