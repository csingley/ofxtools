"""
Investment positions - OFX Section 13.9.2.6
"""

from __future__ import annotations

__all__ = ["INVPOS", "POSDEBT", "POSMF", "POSOPT", "POSOTHER", "POSSTOCK", "INVPOSLIST"]


# stdlib imports
import datetime
import decimal
from typing import final

# Local imports
from ofxtools.models.bank import INV401KSOURCES
from ofxtools.models.base import Aggregate
from ofxtools.models.i18n import CURRENCY, CurrencyAliases
from ofxtools.models.invest.acct import INVSUBACCTS
from ofxtools.models.invest.securities import SECID, SecidAliases
from ofxtools.Types import (
    Bool,
    DateTime,
    Decimal,
    ListAggregate,
    OneOf,
    String,
    SubAggregate,
)


@final
class INVPOS(Aggregate, SecidAliases, CurrencyAliases):
    """OFX section 13.9.2.6.1"""

    secid = SubAggregate(SECID, required=True)
    heldinacct = OneOf(*INVSUBACCTS, required=True)
    postype = OneOf("SHORT", "LONG", required=True)
    units = Decimal(required=True)
    unitprice = Decimal(required=True)
    mktval = Decimal(required=True)
    avgcostbasis = Decimal()
    dtpriceasof = DateTime(required=True)
    currency = SubAggregate(CURRENCY)
    memo = String(255)
    inv401ksource = OneOf(*INV401KSOURCES)


class InvposAliases:
    """Mixin providing shortcuts to INVPOS attributes, for POS* wrappers"""

    # Defined by the POS* Aggregate subclasses that use this mixin
    invpos: SubAggregate[INVPOS]  # pyright: ignore[reportUninitializedInstanceVariable]

    @property
    def uniqueid(self) -> str:
        return self.invpos.uniqueid

    @property
    def uniqueidtype(self) -> str:
        return self.invpos.uniqueidtype

    @property
    def heldinacct(self) -> str:
        return self.invpos.heldinacct

    @property
    def postype(self) -> str:
        return self.invpos.postype

    @property
    def units(self) -> decimal.Decimal:
        return self.invpos.units

    @property
    def unitprice(self) -> decimal.Decimal:
        return self.invpos.unitprice

    @property
    def mktval(self) -> decimal.Decimal:
        return self.invpos.mktval

    @property
    def dtpriceasof(self) -> datetime.datetime:
        return self.invpos.dtpriceasof

    @property
    def cursym(self) -> str | None:
        return self.invpos.cursym

    @property
    def currate(self) -> decimal.Decimal | None:
        return self.invpos.currate


@final
class POSDEBT(Aggregate, InvposAliases):
    """OFX section 13.9.2.6.1"""

    invpos = SubAggregate(INVPOS, required=True)


@final
class POSMF(Aggregate, InvposAliases):
    """OFX section 13.9.2.6.1"""

    invpos = SubAggregate(INVPOS, required=True)
    unitsstreet = Decimal()
    unitsuser = Decimal()
    reinvdiv = Bool()
    reinvcg = Bool()


@final
class POSOPT(Aggregate, InvposAliases):
    """OFX section 13.9.2.6.1"""

    invpos = SubAggregate(INVPOS, required=True)
    secured = OneOf("NAKED", "COVERED")


@final
class POSOTHER(Aggregate, InvposAliases):
    """OFX section 13.9.2.6.1"""

    invpos = SubAggregate(INVPOS, required=True)


@final
class POSSTOCK(Aggregate, InvposAliases):
    """OFX section 13.9.2.6.1"""

    invpos = SubAggregate(INVPOS, required=True)
    unitsstreet = Decimal()
    unitsuser = Decimal()
    reinvdiv = Bool()


@final
class INVPOSLIST(Aggregate[POSDEBT | POSMF | POSOPT | POSOTHER | POSSTOCK]):
    """OFX section 13.9.2.2"""

    posdebt = ListAggregate(POSDEBT)
    posmf = ListAggregate(POSMF)
    posopt = ListAggregate(POSOPT)
    posother = ListAggregate(POSOTHER)
    posstock = ListAggregate(POSSTOCK)
