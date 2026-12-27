"""
Security information - OFX section 13.7.2
"""

from __future__ import annotations

__all__ = [
    "SECID",
    "SECRQ",
    "SECLISTRQ",
    "SECINFO",
    "DEBTINFO",
    "PORTION",
    "MFASSETCLASS",
    "FIPORTION",
    "FIMFASSETCLASS",
    "MFINFO",
    "OPTINFO",
    "OTHERINFO",
    "STOCKINFO",
    "SECLIST",
    "SECLISTRS",
    "SECLISTTRNRQ",
    "SECLISTTRNRS",
]


# stdlib imports
import datetime
import decimal
import logging
import xml.etree.ElementTree as ET
from copy import deepcopy
from typing import TYPE_CHECKING, Annotated, ClassVar, Literal, final, get_args

from ofxtools.models.base import Aggregate, typed_init
from ofxtools.models.i18n import CURRENCY
from ofxtools.models.wrapperbases import TrnRq, TrnRs

# local imports
from ofxtools.Types import (
    Length,
    ListAggregate,
)
from ofxtools.utils import override

logger = logging.getLogger(__name__)


AssetClass = Literal[
    "DOMESTICBOND",
    "INTLBOND",
    "LARGESTOCK",
    "SMALLSTOCK",
    "INTLSTOCK",
    "MONEYMRKT",
    "OTHER",
]
ASSETCLASSES: tuple[AssetClass, ...] = get_args(AssetClass)


@final
@typed_init
class SECID(Aggregate):
    """OFX section 13.8.1"""

    uniqueid: Annotated[str, Length(32)]
    uniqueidtype: Annotated[str, Length(10)]


class SecidAliases:
    """Mixin providing shortcuts to SECID attributes"""

    if TYPE_CHECKING:
        # Defined by the Aggregate subclasses that use this mixin
        secid: SECID  # pyright: ignore[reportUninitializedInstanceVariable]

    @property
    def uniqueid(self) -> str:
        return self.secid.uniqueid

    @property
    def uniqueidtype(self) -> str:
        return self.secid.uniqueidtype


@final
@typed_init
class SECRQ(Aggregate):
    """OFX section 13.8.2.2"""

    secid: SECID | None = None
    ticker: Annotated[str | None, Length(32)] = None
    fiid: Annotated[str | None, Length(32)] = None

    requiredMutexes = [["secid", "ticker", "fiid"]]


@final
@typed_init
class SECLISTRQ(Aggregate[SECRQ]):
    """OFX section 13.8.2.2"""

    secrq: ClassVar = ListAggregate(SECRQ)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: SECRQ,
        ) -> None: ...


@final
@typed_init
class SECINFO(Aggregate, SecidAliases):
    """OFX Section 13.8.5.1"""

    secid: SECID
    # FIs abuse SECNAME/TICKER
    # Relaxing the length constraints from the OFX spec does little harm
    secname: Annotated[str, Length(120, strict=False)]
    ticker: Annotated[str | None, Length(32, strict=False)] = None
    fiid: Annotated[str | None, Length(32)] = None
    rating: Annotated[str | None, Length(10)] = None
    unitprice: decimal.Decimal | None = None
    dtasof: datetime.datetime | None = None
    currency: CURRENCY | None = None
    memo: Annotated[str | None, Length(255)] = None


class SecinfoAliases:
    """Mixin providing shortcuts to SECINFO attributes, for *INFO wrappers"""

    if TYPE_CHECKING:
        # Defined by the Aggregate subclasses that use this mixin
        secinfo: SECINFO  # pyright: ignore[reportUninitializedInstanceVariable]

    @property
    def uniqueid(self) -> str:
        return self.secinfo.uniqueid

    @property
    def uniqueidtype(self) -> str:
        return self.secinfo.uniqueidtype


@final
@typed_init
class DEBTINFO(Aggregate, SecinfoAliases):
    """OFX Section 13.8.5.2"""

    secinfo: SECINFO
    parvalue: decimal.Decimal
    debttype: Literal["COUPON", "ZERO"]
    debtclass: Literal["TREASURY", "MUNICIPAL", "CORPORATE", "OTHER"] | None = None
    couponrt: decimal.Decimal | None = None
    dtcoupon: datetime.datetime | None = None
    couponfreq: (
        Literal["MONTHLY", "QUARTERLY", "SEMIANNUAL", "ANNUAL", "OTHER"] | None
    ) = None
    callprice: decimal.Decimal | None = None
    yieldtocall: decimal.Decimal | None = None
    dtcall: datetime.datetime | None = None
    calltype: Literal["CALL", "PUT", "PREFUND", "MATURITY"] | None = None
    yieldtomat: decimal.Decimal | None = None
    dtmat: datetime.datetime | None = None
    assetclass: AssetClass | None = None
    fiassetclass: Annotated[str | None, Length(32)] = None


@final
@typed_init
class PORTION(Aggregate):
    """OFX section 13.8.5.3"""

    assetclass: AssetClass
    percent: decimal.Decimal


@final
@typed_init
class MFASSETCLASS(Aggregate[PORTION]):  # pylint: disable=too-many-ancestors
    """OFX section 13.8.5.3"""

    portion: ClassVar = ListAggregate(PORTION)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: PORTION,
        ) -> None: ...


@final
@typed_init
class FIPORTION(Aggregate):
    """OFX section 13.8.5.3"""

    fiassetclass: Annotated[str, Length(32)]
    percent: decimal.Decimal


@final
@typed_init
class FIMFASSETCLASS(Aggregate[FIPORTION]):  # pylint: disable=too-many-ancestors
    """OFX section 13.8.5.3"""

    fiportion: ClassVar = ListAggregate(FIPORTION)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: FIPORTION,
        ) -> None: ...


@final
@typed_init
class MFINFO(Aggregate, SecinfoAliases):
    """OFX section 13.8.5.3"""

    secinfo: SECINFO
    mftype: Literal["OPENEND", "CLOSEEND", "OTHER"] | None = None
    yld: decimal.Decimal | None = None
    dtyieldasof: datetime.datetime | None = None
    mfassetclass: MFASSETCLASS | None = None
    fimfassetclass: FIMFASSETCLASS | None = None

    @staticmethod
    @override
    def groom(elem: ET.Element) -> ET.Element:
        """
        Rename all Elements tagged YIELD (reserved Python keyword) to YLD
        """
        # Keep input free of side effects
        elem = deepcopy(elem)

        yld = elem.find("./YIELD")
        if yld is not None:
            logger.debug("Renaming <YIELD> to <YLD>")
            yld.tag = "YLD"

        return Aggregate.groom(elem)

    @staticmethod
    @override
    def ungroom(elem: ET.Element) -> ET.Element:
        """
        Rename YLD back to YIELD
        """
        # Keep input free of side effects
        elem = deepcopy(elem)

        yld = elem.find("./YLD")
        if yld is not None:
            logger.debug("Renaming <YLD> to <YIELD>")
            yld.tag = "YIELD"

        return Aggregate.ungroom(elem)


@final
@typed_init
class OPTINFO(Aggregate, SecinfoAliases):
    """OFX Section 13.8.5.4"""

    secinfo: SECINFO
    opttype: Literal["CALL", "PUT"]
    strikeprice: decimal.Decimal
    dtexpire: datetime.datetime
    shperctrct: int
    secid: SECID | None = None
    assetclass: AssetClass | None = None
    fiassetclass: Annotated[str | None, Length(32)] = None


@final
@typed_init
class OTHERINFO(Aggregate, SecinfoAliases):
    """OFX Section 13.8.5.5"""

    secinfo: SECINFO
    typedesc: Annotated[str | None, Length(32)] = None
    assetclass: AssetClass | None = None
    fiassetclass: Annotated[str | None, Length(32)] = None


@final
@typed_init
class STOCKINFO(Aggregate, SecinfoAliases):
    """OFX Section 13.8.5.6"""

    secinfo: SECINFO
    stocktype: Literal["COMMON", "PREFERRED", "CONVERTIBLE", "OTHER"] | None = None
    yld: decimal.Decimal | None = None
    dtyieldasof: datetime.datetime | None = None
    typedesc: Annotated[str | None, Length(32)] = None
    assetclass: AssetClass | None = None
    fiassetclass: Annotated[str | None, Length(32)] = None

    @staticmethod
    @override
    def groom(elem: ET.Element) -> ET.Element:
        """
        Rename all Elements tagged YIELD (reserved Python keyword) to YLD
        """
        # Keep input free of side effects
        elem = deepcopy(elem)

        yld = elem.find("./YIELD")
        if yld is not None:
            logger.debug("Renaming <YIELD> to <YLD>")
            yld.tag = "YLD"

        return Aggregate.groom(elem)

    @staticmethod
    @override
    def ungroom(elem: ET.Element) -> ET.Element:
        """
        Rename YLD back to YIELD
        """
        # Keep input free of side effects
        elem = deepcopy(elem)

        yld = elem.find("./YLD")
        if yld is not None:
            logger.debug("Renaming <YLD> to <YIELD>")
            yld.tag = "YIELD"

        return Aggregate.ungroom(elem)


@final
@typed_init
class SECLIST(Aggregate[DEBTINFO | MFINFO | OPTINFO | OTHERINFO | STOCKINFO]):
    """OFX section 13.8.4.4"""

    debtinfo: ClassVar = ListAggregate(DEBTINFO)
    mfinfo: ClassVar = ListAggregate(MFINFO)
    optinfo: ClassVar = ListAggregate(OPTINFO)
    otherinfo: ClassVar = ListAggregate(OTHERINFO)
    stockinfo: ClassVar = ListAggregate(STOCKINFO)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: DEBTINFO | MFINFO | OPTINFO | OTHERINFO | STOCKINFO,
        ) -> None: ...


@final
@typed_init
class SECLISTTRNRQ(TrnRq):
    """OFX section 13.8.2.1"""

    seclistrq: SECLISTRQ


@typed_init
class SECLISTRS(Aggregate):
    """
    The only empty aggregate in OFX.

    OFX section 13.8.2.2
    """


@final
@typed_init
class SECLISTTRNRS(TrnRs):
    """OFX section 13.8.2.1"""

    seclistrs: SECLISTRS | None = None
