"""
Investments - OFX Section 13
"""

from __future__ import annotations

from typing import TYPE_CHECKING

__all__ = [
    "UNITTYPES",
    "UnitType",
    "OO",
    "OOBUYDEBT",
    "OOBUYMF",
    "OOBUYOPT",
    "OOBUYOTHER",
    "OOBUYSTOCK",
    "OOSELLDEBT",
    "OOSELLMF",
    "OOSELLOPT",
    "OOSELLOTHER",
    "OOSELLSTOCK",
    "SWITCHMF",
    "INVOOLIST",
]


import datetime
import decimal
from typing import Annotated, ClassVar, Literal, final, get_args

from ofxtools.models.bank.stmt import Inv401kSource

# Local imports
from ofxtools.models.base import Aggregate, typed_init
from ofxtools.models.i18n import CURRENCY, CurrencyAliases
from ofxtools.models.invest.acct import InvSubAcct
from ofxtools.models.invest.securities import SECID, SecidAliases
from ofxtools.models.invest.transactions import (
    BuyType,
    OptBuyType,
    OptSellType,
    SellType,
)
from ofxtools.Types import (
    Length,
    ListAggregate,
)

UnitType = Literal["SHARES", "CURRENCY"]
UNITTYPES: tuple[UnitType, ...] = get_args(UnitType)


@final
@typed_init
class OO(Aggregate, SecidAliases, CurrencyAliases):
    """OFX section 13.9.2.5.1 - General open order aggregate"""

    fitid: Annotated[str, Length(255)]
    srvrtid: Annotated[str | None, Length(10)] = None
    secid: SECID
    dtplaced: datetime.datetime
    units: decimal.Decimal
    subacct: InvSubAcct
    duration: Literal["DAY", "GOODTILCANCEL", "IMMEDIATE"]
    restriction: Literal["ALLORNONE", "MINUNITS", "NONE"]
    minunits: decimal.Decimal | None = None
    limitprice: decimal.Decimal | None = None
    stopprice: decimal.Decimal | None = None
    memo: Annotated[str | None, Length(255)] = None
    currency: CURRENCY | None = None
    inv401ksource: Inv401kSource | None = None


@final
@typed_init
class OOBUYDEBT(Aggregate):
    """OFX section 13.9.2.5.2"""

    oo: OO
    auction: bool
    dtauction: datetime.datetime | None = None


@final
@typed_init
class OOBUYMF(Aggregate):
    """OFX section 13.9.2.5.2"""

    oo: OO
    buytype: BuyType
    unittype: UnitType


@final
@typed_init
class OOBUYOPT(Aggregate):
    """OFX section 13.9.2.5.2"""

    oo: OO
    optbuytype: OptBuyType


@final
@typed_init
class OOBUYOTHER(Aggregate):
    """OFX section 13.9.2.5.2"""

    oo: OO
    unittype: UnitType


@final
@typed_init
class OOBUYSTOCK(Aggregate):
    """OFX section 13.9.2.5.2"""

    oo: OO
    buytype: BuyType


@final
@typed_init
class OOSELLDEBT(Aggregate):
    """OFX section 13.9.2.5.2"""

    oo: OO


@final
@typed_init
class OOSELLMF(Aggregate):
    """OFX section 13.9.2.5.2"""

    oo: OO
    selltype: SellType
    unittype: UnitType
    sellall: bool


@final
@typed_init
class OOSELLOPT(Aggregate):
    """OFX section 13.9.2.5.2"""

    oo: OO
    optselltype: OptSellType


@final
@typed_init
class OOSELLOTHER(Aggregate):
    """OFX section 13.9.2.5.2"""

    oo: OO
    unittype: UnitType


@final
@typed_init
class OOSELLSTOCK(Aggregate):
    """OFX section 13.9.2.5.2"""

    oo: OO
    selltype: SellType


@final
@typed_init
class SWITCHMF(Aggregate):
    """OFX section 13.9.2.5.2"""

    oo: OO
    secid: SECID
    unittype: UnitType
    switchall: bool


@final
@typed_init
class INVOOLIST(
    Aggregate[
        OOBUYDEBT
        | OOBUYMF
        | OOBUYOPT
        | OOBUYOTHER
        | OOBUYSTOCK
        | OOSELLDEBT
        | OOSELLMF
        | OOSELLOPT
        | OOSELLOTHER
        | OOSELLSTOCK
        | SWITCHMF
    ]
):
    """OFX section 13.9.2.2"""

    oobuydebt: ClassVar = ListAggregate(OOBUYDEBT)
    oobuymf: ClassVar = ListAggregate(OOBUYMF)
    oobuyopt: ClassVar = ListAggregate(OOBUYOPT)
    oobuyother: ClassVar = ListAggregate(OOBUYOTHER)
    oobuystock: ClassVar = ListAggregate(OOBUYSTOCK)
    ooselldebt: ClassVar = ListAggregate(OOSELLDEBT)
    oosellmf: ClassVar = ListAggregate(OOSELLMF)
    oosellopt: ClassVar = ListAggregate(OOSELLOPT)
    oosellother: ClassVar = ListAggregate(OOSELLOTHER)
    oosellstock: ClassVar = ListAggregate(OOSELLSTOCK)
    switchmf: ClassVar = ListAggregate(SWITCHMF)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: OOBUYDEBT
            | OOBUYMF
            | OOBUYOPT
            | OOBUYOTHER
            | OOBUYSTOCK
            | OOSELLDEBT
            | OOSELLMF
            | OOSELLOPT
            | OOSELLOTHER
            | OOSELLSTOCK
            | SWITCHMF,
        ) -> None: ...
