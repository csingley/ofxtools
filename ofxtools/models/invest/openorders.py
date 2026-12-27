"""
Investments - OFX Section 13
"""

from __future__ import annotations

__all__ = [
    "UNITTYPES",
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


from typing import final

# Local imports
from ofxtools.models.bank import INV401KSOURCES
from ofxtools.models.base import Aggregate
from ofxtools.models.i18n import CURRENCY, CurrencyAliases
from ofxtools.models.invest.acct import INVSUBACCTS
from ofxtools.models.invest.securities import SECID, SecidAliases
from ofxtools.models.invest.transactions import (
    BUYTYPES,
    OPTBUYTYPES,
    OPTSELLTYPES,
    SELLTYPES,
)
from ofxtools.Types import (
    Bool,
    DateTime,
    Decimal,
    ListAggregate,
    OneOf,
    String,
    SubAggregate,
)

UNITTYPES = ("SHARES", "CURRENCY")


@final
class OO(Aggregate, SecidAliases, CurrencyAliases):
    """OFX section 13.9.2.5.1 - General open order aggregate"""

    fitid = String(255, required=True)
    srvrtid = String(10)
    secid = SubAggregate(SECID, required=True)
    dtplaced = DateTime(required=True)
    units = Decimal(required=True)
    subacct = OneOf(*INVSUBACCTS, required=True)
    duration = OneOf("DAY", "GOODTILCANCEL", "IMMEDIATE", required=True)
    restriction = OneOf("ALLORNONE", "MINUNITS", "NONE", required=True)
    minunits = Decimal()
    limitprice = Decimal()
    stopprice = Decimal()
    memo = String(255)
    currency = SubAggregate(CURRENCY)
    inv401ksource = OneOf(*INV401KSOURCES)


@final
class OOBUYDEBT(Aggregate):
    """OFX section 13.9.2.5.2"""

    oo = SubAggregate(OO, required=True)
    auction = Bool(required=True)
    dtauction = DateTime()


@final
class OOBUYMF(Aggregate):
    """OFX section 13.9.2.5.2"""

    oo = SubAggregate(OO, required=True)
    buytype = OneOf(*BUYTYPES, required=True)
    unittype = OneOf(*UNITTYPES, required=True)


@final
class OOBUYOPT(Aggregate):
    """OFX section 13.9.2.5.2"""

    oo = SubAggregate(OO, required=True)
    optbuytype = OneOf(*OPTBUYTYPES, required=True)


@final
class OOBUYOTHER(Aggregate):
    """OFX section 13.9.2.5.2"""

    oo = SubAggregate(OO, required=True)
    unittype = OneOf(*UNITTYPES, required=True)


@final
class OOBUYSTOCK(Aggregate):
    """OFX section 13.9.2.5.2"""

    oo = SubAggregate(OO, required=True)
    buytype = OneOf(*BUYTYPES, required=True)


@final
class OOSELLDEBT(Aggregate):
    """OFX section 13.9.2.5.2"""

    oo = SubAggregate(OO, required=True)


@final
class OOSELLMF(Aggregate):
    """OFX section 13.9.2.5.2"""

    oo = SubAggregate(OO, required=True)
    selltype = OneOf(*SELLTYPES, required=True)
    unittype = OneOf(*UNITTYPES, required=True)
    sellall = Bool(required=True)


@final
class OOSELLOPT(Aggregate):
    """OFX section 13.9.2.5.2"""

    oo = SubAggregate(OO, required=True)
    optselltype = OneOf(*OPTSELLTYPES, required=True)


@final
class OOSELLOTHER(Aggregate):
    """OFX section 13.9.2.5.2"""

    oo = SubAggregate(OO, required=True)
    unittype = OneOf(*UNITTYPES, required=True)


@final
class OOSELLSTOCK(Aggregate):
    """OFX section 13.9.2.5.2"""

    oo = SubAggregate(OO, required=True)
    selltype = OneOf(*SELLTYPES, required=True)


@final
class SWITCHMF(Aggregate):
    """OFX section 13.9.2.5.2"""

    oo = SubAggregate(OO, required=True)
    secid = SubAggregate(SECID, required=True)
    unittype = OneOf(*UNITTYPES, required=True)
    switchall = Bool(required=True)


@final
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

    oobuydebt = ListAggregate(OOBUYDEBT)
    oobuymf = ListAggregate(OOBUYMF)
    oobuyopt = ListAggregate(OOBUYOPT)
    oobuyother = ListAggregate(OOBUYOTHER)
    oobuystock = ListAggregate(OOBUYSTOCK)
    ooselldebt = ListAggregate(OOSELLDEBT)
    oosellmf = ListAggregate(OOSELLMF)
    oosellopt = ListAggregate(OOSELLOPT)
    oosellother = ListAggregate(OOSELLOTHER)
    oosellstock = ListAggregate(OOSELLSTOCK)
    switchmf = ListAggregate(SWITCHMF)
