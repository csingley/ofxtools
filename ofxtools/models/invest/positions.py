"""
Investment positions - OFX Section 13.9.2.6
"""

from __future__ import annotations

from typing import TYPE_CHECKING

__all__ = ["INVPOS", "POSDEBT", "POSMF", "POSOPT", "POSOTHER", "POSSTOCK", "INVPOSLIST"]


# stdlib imports
import datetime
import decimal
from typing import Annotated, ClassVar, Literal, final

from ofxtools.models.bank.stmt import Inv401kSource

# Local imports
from ofxtools.models.base import Aggregate, typed_init
from ofxtools.models.i18n import CURRENCY, CurrencyAliases
from ofxtools.models.invest.acct import InvSubAcct
from ofxtools.models.invest.securities import SECID, SecidAliases
from ofxtools.Types import (
    Length,
    ListAggregate,
)


@final
@typed_init
class INVPOS(Aggregate, SecidAliases, CurrencyAliases):
    """OFX section 13.9.2.6.1"""

    secid: SECID
    heldinacct: InvSubAcct
    postype: Literal["SHORT", "LONG"]
    units: decimal.Decimal
    unitprice: decimal.Decimal
    mktval: decimal.Decimal
    avgcostbasis: decimal.Decimal | None = None
    dtpriceasof: datetime.datetime
    currency: CURRENCY | None = None
    memo: Annotated[str | None, Length(255)] = None
    inv401ksource: Inv401kSource | None = None


class InvposAliases:
    """Mixin providing shortcuts to INVPOS attributes, for POS* wrappers"""

    # Defined by the POS* Aggregate subclasses that use this mixin
    invpos: INVPOS  # pyright: ignore[reportUninitializedInstanceVariable]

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
@typed_init
class POSDEBT(Aggregate, InvposAliases):
    """OFX section 13.9.2.6.1"""

    invpos: INVPOS


@final
@typed_init
class POSMF(Aggregate, InvposAliases):
    """OFX section 13.9.2.6.1"""

    invpos: INVPOS
    unitsstreet: decimal.Decimal | None = None
    unitsuser: decimal.Decimal | None = None
    reinvdiv: bool | None = None
    reinvcg: bool | None = None


@final
@typed_init
class POSOPT(Aggregate, InvposAliases):
    """OFX section 13.9.2.6.1"""

    invpos: INVPOS
    secured: Literal["NAKED", "COVERED"] | None = None


@final
@typed_init
class POSOTHER(Aggregate, InvposAliases):
    """OFX section 13.9.2.6.1"""

    invpos: INVPOS


@final
@typed_init
class POSSTOCK(Aggregate, InvposAliases):
    """OFX section 13.9.2.6.1"""

    invpos: INVPOS
    unitsstreet: decimal.Decimal | None = None
    unitsuser: decimal.Decimal | None = None
    reinvdiv: bool | None = None


@final
@typed_init
class INVPOSLIST(Aggregate[POSDEBT | POSMF | POSOPT | POSOTHER | POSSTOCK]):
    """OFX section 13.9.2.2"""

    posdebt: ClassVar = ListAggregate(POSDEBT)
    posmf: ClassVar = ListAggregate(POSMF)
    posopt: ClassVar = ListAggregate(POSOPT)
    posother: ClassVar = ListAggregate(POSOTHER)
    posstock: ClassVar = ListAggregate(POSSTOCK)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: POSDEBT | POSMF | POSOPT | POSOTHER | POSSTOCK,
        ) -> None: ...
