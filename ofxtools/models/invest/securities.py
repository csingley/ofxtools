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
import logging
import xml.etree.ElementTree as ET
from copy import deepcopy
from typing import TYPE_CHECKING, final

from ofxtools.models.base import Aggregate
from ofxtools.models.i18n import CURRENCY
from ofxtools.models.wrapperbases import TrnRq, TrnRs

# local imports
from ofxtools.Types import (
    DateTime,
    Decimal,
    Integer,
    ListAggregate,
    NagString,
    OneOf,
    String,
    SubAggregate,
)
from ofxtools.utils import override

logger = logging.getLogger(__name__)


ASSETCLASSES = (
    "DOMESTICBOND",
    "INTLBOND",
    "LARGESTOCK",
    "SMALLSTOCK",
    "INTLSTOCK",
    "MONEYMRKT",
    "OTHER",
)


@final
class SECID(Aggregate):
    """OFX section 13.8.1"""

    uniqueid = String(32, required=True)
    uniqueidtype = String(10, required=True)


class SecidAliases:
    """Mixin providing shortcuts to SECID attributes"""

    if TYPE_CHECKING:
        # Defined by the Aggregate subclasses that use this mixin
        secid: SubAggregate[SECID]  # pyright: ignore[reportUninitializedInstanceVariable]

    @property
    def uniqueid(self) -> str:
        return self.secid.uniqueid

    @property
    def uniqueidtype(self) -> str:
        return self.secid.uniqueidtype


@final
class SECRQ(Aggregate):
    """OFX section 13.8.2.2"""

    secid = SubAggregate(SECID)
    ticker = String(32)
    fiid = String(32)

    requiredMutexes = [["secid", "ticker", "fiid"]]


@final
class SECLISTRQ(Aggregate[SECRQ]):
    """OFX section 13.8.2.2"""

    secrq = ListAggregate(SECRQ)


@final
class SECINFO(Aggregate, SecidAliases):
    """OFX Section 13.8.5.1"""

    secid = SubAggregate(SECID, required=True)
    # FIs abuse SECNAME/TICKER
    # Relaxing the length constraints from the OFX spec does little harm
    secname = NagString(120, required=True)
    ticker = NagString(32)
    fiid = String(32)
    rating = String(10)
    unitprice = Decimal()
    dtasof = DateTime()
    currency = SubAggregate(CURRENCY)
    memo = String(255)


class SecinfoAliases:
    """Mixin providing shortcuts to SECINFO attributes, for *INFO wrappers"""

    if TYPE_CHECKING:
        # Defined by the Aggregate subclasses that use this mixin
        secinfo: SubAggregate[SECINFO]  # pyright: ignore[reportUninitializedInstanceVariable]

    @property
    def uniqueid(self) -> str:
        return self.secinfo.uniqueid

    @property
    def uniqueidtype(self) -> str:
        return self.secinfo.uniqueidtype


@final
class DEBTINFO(Aggregate, SecinfoAliases):
    """OFX Section 13.8.5.2"""

    secinfo = SubAggregate(SECINFO, required=True)
    parvalue = Decimal(required=True)
    debttype = OneOf("COUPON", "ZERO", required=True)
    debtclass = OneOf("TREASURY", "MUNICIPAL", "CORPORATE", "OTHER")
    couponrt = Decimal()
    dtcoupon = DateTime()
    couponfreq = OneOf("MONTHLY", "QUARTERLY", "SEMIANNUAL", "ANNUAL", "OTHER")
    callprice = Decimal()
    yieldtocall = Decimal()
    dtcall = DateTime()
    calltype = OneOf("CALL", "PUT", "PREFUND", "MATURITY")
    yieldtomat = Decimal()
    dtmat = DateTime()
    assetclass = OneOf(*ASSETCLASSES)
    fiassetclass = String(32)


@final
class PORTION(Aggregate):
    """OFX section 13.8.5.3"""

    assetclass = OneOf(*ASSETCLASSES, required=True)
    percent = Decimal(required=True)


@final
class MFASSETCLASS(Aggregate[PORTION]):  # pylint: disable=too-many-ancestors
    """OFX section 13.8.5.3"""

    portion = ListAggregate(PORTION)


@final
class FIPORTION(Aggregate):
    """OFX section 13.8.5.3"""

    fiassetclass = String(32, required=True)
    percent = Decimal(required=True)


@final
class FIMFASSETCLASS(Aggregate[FIPORTION]):  # pylint: disable=too-many-ancestors
    """OFX section 13.8.5.3"""

    fiportion = ListAggregate(FIPORTION)


@final
class MFINFO(Aggregate, SecinfoAliases):
    """OFX section 13.8.5.3"""

    secinfo = SubAggregate(SECINFO, required=True)
    mftype = OneOf("OPENEND", "CLOSEEND", "OTHER")
    yld = Decimal()
    dtyieldasof = DateTime()
    mfassetclass = SubAggregate(MFASSETCLASS)
    fimfassetclass = SubAggregate(FIMFASSETCLASS)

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
class OPTINFO(Aggregate, SecinfoAliases):
    """OFX Section 13.8.5.4"""

    secinfo = SubAggregate(SECINFO, required=True)
    opttype = OneOf("CALL", "PUT", required=True)
    strikeprice = Decimal(required=True)
    dtexpire = DateTime(required=True)
    shperctrct = Integer(required=True)
    secid = SubAggregate(SECID)
    assetclass = OneOf(*ASSETCLASSES)
    fiassetclass = String(32)


@final
class OTHERINFO(Aggregate, SecinfoAliases):
    """OFX Section 13.8.5.5"""

    secinfo = SubAggregate(SECINFO, required=True)
    typedesc = String(32)
    assetclass = OneOf(*ASSETCLASSES)
    fiassetclass = String(32)


@final
class STOCKINFO(Aggregate, SecinfoAliases):
    """OFX Section 13.8.5.6"""

    secinfo = SubAggregate(SECINFO, required=True)
    stocktype = OneOf("COMMON", "PREFERRED", "CONVERTIBLE", "OTHER")
    yld = Decimal()
    dtyieldasof = DateTime()
    typedesc = String(32)
    assetclass = OneOf(*ASSETCLASSES)
    fiassetclass = String(32)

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
class SECLIST(Aggregate[DEBTINFO | MFINFO | OPTINFO | OTHERINFO | STOCKINFO]):
    """OFX section 13.8.4.4"""

    debtinfo = ListAggregate(DEBTINFO)
    mfinfo = ListAggregate(MFINFO)
    optinfo = ListAggregate(OPTINFO)
    otherinfo = ListAggregate(OTHERINFO)
    stockinfo = ListAggregate(STOCKINFO)


@final
class SECLISTTRNRQ(TrnRq):
    """OFX section 13.8.2.1"""

    seclistrq = SubAggregate(SECLISTRQ, required=True)


class SECLISTRS(Aggregate):
    """
    The only empty aggregate in OFX.

    OFX section 13.8.2.2
    """


@final
class SECLISTTRNRS(TrnRs):
    """OFX section 13.8.2.1"""

    seclistrs = SubAggregate(SECLISTRS)
