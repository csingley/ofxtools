"""
Tax form 1099 - as of TY2018
"""

from __future__ import annotations

__all__ = [
    "PAYERADDR",
    "RECADDR",
    "ADDLSTTAXWHAGG",
    "STTAXWHAGG",
    "LCLTAXWHAGG",
    "PROCDET_V100",
    "PROCSUM_V100",
    "EXTDBINFO_V100",
    "STKBND",
    "FORINCOME",
    "FIDIRECTDEPOSITINFO",
    "ORIGSTATE",
    "ADDLSTATETAXWHAGG",
    "TAX1099MISC_V100",
    "TAX1099R_V100",
    "TAX1099B_V100",
    "TAX1099INT_V100",
    "TAX1099DIV_V100",
    "TAX1099OID_V100",
    "TAX1099RQ",
    "TAX1099RS",
    "TAX1099TRNRQ",
    "TAX1099TRNRS",
    "TAX1099MSGSRQV1",
    "TAX1099MSGSRSV1",
    "TAX1099MSGSETV1",
    "TAX1099MSGSET",
]


import datetime
import decimal
import xml.etree.ElementTree as ET
from copy import deepcopy
from typing import Annotated, ClassVar, Literal, final

# local imports
from ofxtools.models.base import Aggregate, ElementList, typed_init
from ofxtools.models.common import MSGSETCORE
from ofxtools.models.wrapperbases import TrnRq, TrnRs
from ofxtools.Types import (
    Integer,
    Length,
    ListAggregate,
    ListElement,
)
from ofxtools.utils import override, warn_caller


@final
@typed_init
class PAYERADDR(Aggregate):
    """OFX tax extensions section 2.2.7"""

    payername1: Annotated[str, Length(32)]
    payername2: Annotated[str | None, Length(32)] = None
    addr1: Annotated[str, Length(32)]
    addr2: Annotated[str | None, Length(32)] = None
    addr3: Annotated[str | None, Length(32)] = None
    city: Annotated[str, Length(32)]
    state: Annotated[str, Length(5)]
    postalcode: Annotated[str, Length(11)]
    phone: Annotated[str | None, Length(32)] = None


@final
@typed_init
class RECADDR(Aggregate):
    """OFX tax extensions section 2.2.8"""

    recname1: Annotated[str, Length(32)]
    recname2: Annotated[str | None, Length(32)] = None
    addr1: Annotated[str, Length(32)]
    addr2: Annotated[str | None, Length(32)] = None
    addr3: Annotated[str | None, Length(32)] = None
    city: Annotated[str | None, Length(32)] = None
    state: Annotated[str | None, Length(5)] = None
    postalcode: Annotated[str | None, Length(11)] = None
    countrystring: Annotated[str | None, Length(32)] = None
    phone: Annotated[str | None, Length(32)] = None


@final
@typed_init
class ADDLSTTAXWHAGG(Aggregate):
    """OFX tax extensions section 2.2.9"""

    sttaxwh: decimal.Decimal
    payerstate: Annotated[str, Length(2)]
    payerstid: Annotated[str | None, Length(32)] = None
    stincome: decimal.Decimal | None = None


@final
@typed_init
class STTAXWHAGG(Aggregate):
    """OFX tax extensions section 2.2.10"""

    amount: decimal.Decimal
    payerstate: Annotated[str, Length(2)]
    payerstid: Annotated[str | None, Length(32)] = None
    stdist: decimal.Decimal | None = None


@final
@typed_init
class LCLTAXWHAGG(Aggregate):
    """OFX tax extensions section 2.2.10"""

    amount: decimal.Decimal
    namelcl: Annotated[str, Length(32)]
    lcldist: decimal.Decimal | None = None


@final
@typed_init
class PROCDET_V100(Aggregate):
    """OFX tax extensions section 2.2.11.2"""

    form8949code: Annotated[str | None, Length(1)] = None
    dtaqd: datetime.datetime | None = None
    dtvar: bool | None = None
    dtsale: datetime.datetime
    secname: Annotated[str | None, Length(120)] = None
    saledescription: Annotated[str | None, Length(120)] = None
    numshrs: decimal.Decimal | None = None
    costbasis: decimal.Decimal | None = None
    salespr: decimal.Decimal
    accruedmktdiscount: decimal.Decimal | None = None
    longshort: Literal["LONG", "SHORT"] | None = None
    ordinary: bool | None = None
    washsale: bool | None = None
    fedtaxwh: decimal.Decimal | None = None
    washsalelossdisallowed: decimal.Decimal | None = None
    noncoveredsecurity: bool | None = None
    lossnotallowed: bool | None = None
    basisnotshown: bool | None = None
    form1099bnotreceived: bool | None = None
    collectible: bool | None = None
    statecode: Annotated[str | None, Length(2)] = None
    stateidnum: Annotated[str | None, Length(32)] = None
    statetaxwheld: decimal.Decimal | None = None
    statecode2: Annotated[str | None, Length(2)] = None
    stateidnum2: Annotated[str | None, Length(32)] = None
    statetaxwheld2: decimal.Decimal | None = None
    fatca: bool | None = None

    requiredMutexes = [["dtaqd", "dtvar"]]


@final
@typed_init
class PROCSUM_V100(Aggregate):
    """OFX tax extensions section 2.2.11.3"""

    form8949code: Annotated[str, Length(1)]
    adjcode: Annotated[str | None, Length(9)] = None
    sumcostbasis: decimal.Decimal | None = None
    sumsalespr: decimal.Decimal
    sumadjamt: decimal.Decimal | None = None
    sumdescription: Annotated[str | None, Length(120)] = None


@final
class EXTDBINFO_V100(Aggregate[PROCSUM_V100 | PROCDET_V100]):
    """OFX tax extensions section 2.2.11.1"""

    procsum_v100: ClassVar = ListAggregate(PROCSUM_V100)
    procdet_v100: ClassVar = ListAggregate(PROCDET_V100)


@final
@typed_init
class STKBND(Aggregate):
    """OFX tax extensions section 2.2.11"""

    stkbndamt: decimal.Decimal
    sbgros: bool | None = None
    sbgrosless: bool | None = None


@final
@typed_init
class FORINCOME(Aggregate):
    """OFX tax extensions section 2.2.12"""

    countrystring: Annotated[str, Length(32)]
    forincomeallocamt: decimal.Decimal | None = None


@final
@typed_init
class FIDIRECTDEPOSITINFO(Aggregate):
    """OFX tax extensions section 2.2.16"""

    finame_directdeposit: Annotated[str, Length(32)]
    firoutingnum: Annotated[int, Length(9)]
    fiacctnum: Annotated[str, Length(22)]
    fiaccountnickname: Annotated[str | None, Length(32)] = None


@final
@typed_init
class ORIGSTATE(Aggregate):
    """OFX tax extensions section 2.2.12"""

    origstatecode: Annotated[str, Length(2)]
    origstateallocamt: decimal.Decimal | None = None


@final
@typed_init
class ADDLSTATETAXWHAGG(Aggregate):
    """OFX tax extensions section 2.2.12"""

    statecode: Annotated[str, Length(2)]
    stateidnum: Annotated[str | None, Length(32)] = None
    statetaxwheld: decimal.Decimal


@final
class TAX1099MISC_V100(Aggregate[ADDLSTTAXWHAGG]):
    """OFX tax extensions section 2.2.9"""

    srvrtid: Annotated[str, Length(10)]
    taxyear: Annotated[int, Length(4)]
    void: bool | None = None
    corrected: bool | None = None
    rents: decimal.Decimal | None = None
    royalties: decimal.Decimal | None = None
    otherincome: decimal.Decimal | None = None
    fedtaxwh: decimal.Decimal | None = None
    fishboatpro: decimal.Decimal | None = None
    medhealthpay: decimal.Decimal | None = None
    nonempcomp: decimal.Decimal | None = None
    subpmts: decimal.Decimal | None = None
    payer5ksales: bool | None = None
    cropinspro: decimal.Decimal | None = None
    sttaxwh: decimal.Decimal | None = None
    payerstate: Annotated[str | None, Length(2)] = None
    payerstid: Annotated[str | None, Length(32)] = None
    stincome: decimal.Decimal | None = None
    addlsttaxwhagg: ClassVar = ListAggregate(ADDLSTTAXWHAGG)
    grossattor: decimal.Decimal | None = None
    excsgldn: decimal.Decimal | None = None
    sec409adeferrals: decimal.Decimal | None = None
    sec409aincome: decimal.Decimal | None = None
    payeraddr: PAYERADDR
    payerid: Annotated[str, Length(32)]
    recaddr: RECADDR | None = None
    recid: Annotated[str | None, Length(32)] = None
    recacct: Annotated[str | None, Length(32)] = None
    tinnot: bool | None = None
    fatca: bool | None = None

    optionalMutexes = [["sttaxwh", "addlsttaxwhagg"]]

    @property
    def federaltaxwh(self) -> decimal.Decimal | None:
        """Deprecated: the element is FEDTAXWH, now ``fedtaxwh``"""
        warn_caller(
            "TAX1099MISC_V100.federaltaxwh is deprecated; use fedtaxwh",
            DeprecationWarning,
        )
        return self.fedtaxwh

    @classmethod
    @override
    def validate_args(cls, *args: object, **kwargs: object) -> None:
        if "sttaxwh" in kwargs and "payerstate" not in kwargs:
            raise ValueError(
                f"{cls.__name__}: payerstate must also be provided if sttaxwh is provided"
            )
        super().validate_args(*args, **kwargs)


@final
class TAX1099R_V100(Aggregate[STTAXWHAGG | LCLTAXWHAGG]):
    """OFX tax extensions section 2.2.10"""

    srvrtid: Annotated[str, Length(10)]
    taxyear: Annotated[int, Length(4)]
    void: bool | None = None
    grossdist: decimal.Decimal | None = None
    taxamt: decimal.Decimal | None = None
    taxamtnd: bool | None = None
    totaldist: bool | None = None
    capgain: decimal.Decimal | None = None
    fedtaxwh: decimal.Decimal | None = None
    empcontins: decimal.Decimal | None = None
    netunapemp: decimal.Decimal | None = None
    # Box 7's distribution codes, which repeat in OFX, joined, e.g. "7B";
    # see groom() and ungroom()
    distcode: str
    irasepsimp: bool | None = None
    annctrctdist: decimal.Decimal | None = None
    annctrctper: decimal.Decimal | None = None
    pertotdist: decimal.Decimal | None = None
    totempcont: decimal.Decimal | None = None
    amtallocableirr: decimal.Decimal | None = None
    firstyeardesigroth: Annotated[int | None, Length(4)] = None
    sttaxwhagg: ClassVar = ListAggregate(STTAXWHAGG)
    lcltaxwhagg: ClassVar = ListAggregate(LCLTAXWHAGG)
    payeraddr: PAYERADDR
    payerid: Annotated[str, Length(32)]
    recaddr: RECADDR | None = None
    recid: Annotated[str | None, Length(32)] = None
    recacct: Annotated[str | None, Length(32)] = None
    fatca: bool | None = None
    dtbenefitpmt: datetime.datetime | None = None

    @staticmethod
    @override
    def groom(elem: ET.Element) -> ET.Element:
        """
        Join the codes of repeated DISTCODEs into one DISTCODE, where the
        first one was
        """
        elem = deepcopy(elem)
        distcodes = elem.findall("./DISTCODE")
        if len(distcodes) > 1:
            distcodes[0].text = "".join(
                (distcode.text or "").strip() for distcode in distcodes
            )
            for distcode in distcodes[1:]:
                elem.remove(distcode)
        return Aggregate.groom(elem)

    @staticmethod
    @override
    def ungroom(elem: ET.Element) -> ET.Element:
        """Split DISTCODE back into one DISTCODE per code"""
        elem = deepcopy(elem)
        distcode = elem.find("./DISTCODE")
        if distcode is not None and distcode.text and len(distcode.text) > 1:
            index = list(elem).index(distcode)
            elem.remove(distcode)
            for offset, code in enumerate(distcode.text):
                child = ET.Element("DISTCODE")
                child.text = code
                elem.insert(index + offset, child)
        return Aggregate.ungroom(elem)

    @property
    def netunapmp(self) -> decimal.Decimal | None:
        """Deprecated: the element is NETUNAPEMP, now ``netunapemp``"""
        warn_caller(
            "TAX1099R_V100.netunapmp is deprecated; use netunapemp",
            DeprecationWarning,
        )
        return self.netunapemp

    @property
    def pertodist(self) -> decimal.Decimal | None:
        """Deprecated: the element is PERTOTDIST, now ``pertotdist``"""
        warn_caller(
            "TAX1099R_V100.pertodist is deprecated; use pertotdist",
            DeprecationWarning,
        )
        return self.pertotdist

    @classmethod
    @override
    def validate_args(cls, *args: object, **kwargs: object) -> None:
        # "[IRASEPSIMP] is required if any of the following tags are present in
        # the 1099R aggregate: GROSSDIST, TAXAMT, FEDTAXWH, STTAXWH,
        # or LCLTAXWH"
        has_irasepsimp = "irasepsimp" in kwargs
        for tag in ("grossdist", "taxamt", "fedtaxwh", "sttaxwh", "lcltaxwh"):
            if tag in kwargs and not has_irasepsimp:
                raise ValueError(
                    f"{cls.__name__}.__init__(): irasepsimp must also be provided if {tag} is provided"
                )

        super().validate_args(*args, **kwargs)


@final
@typed_init
class TAX1099B_V100(Aggregate):
    """OFX tax extensions section 2.2.11"""

    srvrtid: Annotated[str, Length(10)]
    taxyear: Annotated[int, Length(4)]
    void: bool | None = None
    corrected: bool | None = None
    dtsale: datetime.datetime | None = None
    cusipnum: Annotated[str | None, Length(32)] = None
    stkbnd: STKBND | None = None
    bartering: decimal.Decimal | None = None
    fedtaxwh: decimal.Decimal | None = None
    dscr: Annotated[str | None, Length(80)] = None
    profit: decimal.Decimal | None = None
    unrelprofitprev: decimal.Decimal | None = None
    unrelprofit: decimal.Decimal | None = None
    aggprofit: decimal.Decimal | None = None
    extdbinfo_v100: EXTDBINFO_V100 | None = None
    payeraddr: PAYERADDR
    payerid: Annotated[str, Length(32)]
    recaddr: RECADDR | None = None
    recid: Annotated[str, Length(32)]
    recacct: Annotated[str | None, Length(32)] = None
    tinnot: bool | None = None


@final
class TAX1099INT_V100(Aggregate[FORINCOME | ORIGSTATE | ADDLSTATETAXWHAGG]):
    """OFX tax extensions section 2.2.12"""

    srvrtid: Annotated[str, Length(10)]
    taxyear: Annotated[int, Length(4)]
    void: bool | None = None
    corrected: bool | None = None
    payerrtn: Annotated[str | None, Length(32)] = None
    intincome: decimal.Decimal | None = None
    intusbndtrs: decimal.Decimal | None = None
    fedtaxwh: decimal.Decimal | None = None
    investexp: decimal.Decimal | None = None
    fortaxpd: decimal.Decimal | None = None
    forincomeamt: decimal.Decimal | None = None
    forcnt: Annotated[str | None, Length(32)] = None
    forincome: ClassVar = ListAggregate(FORINCOME)
    taxexemptint: decimal.Decimal | None = None
    origstate: ClassVar = ListAggregate(ORIGSTATE)
    specifiedpabint: decimal.Decimal | None = None
    marketdiscount: decimal.Decimal | None = None
    bondpremium: decimal.Decimal | None = None
    bondpremusobligations: decimal.Decimal | None = None
    tebondpremium: decimal.Decimal | None = None
    cusipnum: Annotated[str | None, Length(32)] = None
    statecode: Annotated[str | None, Length(2)] = None
    stateidnum: Annotated[str | None, Length(32)] = None
    statetaxwheld: decimal.Decimal | None = None
    addlstatetaxwhagg: ClassVar = ListAggregate(ADDLSTATETAXWHAGG)
    payeraddr: PAYERADDR
    payerid: Annotated[str, Length(32)]
    recaddr: RECADDR | None = None
    recid: Annotated[str | None, Length(32)] = None
    recacct: Annotated[str | None, Length(32)] = None
    tinnot: bool | None = None
    fatca: bool | None = None

    optionalMutexes = [
        ["forcnt", "forincome"],
        ["statecode", "addlstatetaxwhagg"],
        ["stateidnum", "addlstatetaxwhagg"],
        ["statetaxwheld", "addlstatetaxwhagg"],
    ]


@final
class TAX1099DIV_V100(Aggregate[FORINCOME | ORIGSTATE | ADDLSTATETAXWHAGG]):
    """OFX tax extensions section 2.2.13"""

    srvrtid: Annotated[str, Length(10)]
    taxyear: Annotated[int, Length(4)]
    void: bool | None = None
    corrected: bool | None = None
    orddiv: decimal.Decimal | None = None
    qualifieddiv: decimal.Decimal | None = None
    totcapgain: decimal.Decimal | None = None
    p28gain: decimal.Decimal | None = None
    unrecsec1250: decimal.Decimal | None = None
    sec1202: decimal.Decimal | None = None
    nontaxdist: decimal.Decimal | None = None
    fedtaxwh: decimal.Decimal | None = None
    sec199a: decimal.Decimal | None = None
    investexp: decimal.Decimal | None = None
    fortaxpd: decimal.Decimal | None = None
    forincomeamt: decimal.Decimal | None = None
    forcnt: Annotated[str | None, Length(32)] = None
    forincome: ClassVar = ListAggregate(FORINCOME)
    cashliq: decimal.Decimal | None = None
    noncashliq: decimal.Decimal | None = None
    exemptintdiv: decimal.Decimal | None = None
    origstate: ClassVar = ListAggregate(ORIGSTATE)
    specifiedpabintdiv: decimal.Decimal | None = None
    statecode: Annotated[str | None, Length(2)] = None
    stateidnum: Annotated[str | None, Length(32)] = None
    statetaxwheld: decimal.Decimal | None = None
    addlstatetaxwhagg: ClassVar = ListAggregate(ADDLSTATETAXWHAGG)
    payeraddr: PAYERADDR
    payerid: Annotated[str, Length(32)]
    recaddr: RECADDR | None = None
    recid: Annotated[str, Length(32)]
    recacct: Annotated[str | None, Length(32)] = None
    tinnot: bool | None = None
    fatca: bool | None = None

    optionalMutexes = [["forcnt", "forincome"], ["statetaxwheld", "addlstatetaxwhagg"]]


@final
class TAX1099OID_V100(Aggregate[ORIGSTATE | ADDLSTATETAXWHAGG]):
    """OFX tax extensions section 2.2.14"""

    srvrtid: Annotated[str, Length(10)]
    taxyear: Annotated[int, Length(4)]
    void: bool | None = None
    corrected: bool | None = None
    origisdisc: decimal.Decimal | None = None
    otherperint: decimal.Decimal | None = None
    erlwithpen: decimal.Decimal | None = None
    fedtaxwh: decimal.Decimal | None = None
    marketdiscount: decimal.Decimal | None = None
    acqpremium: decimal.Decimal | None = None
    description: Annotated[str | None, Length(2000)] = None
    oidonustres: decimal.Decimal | None = None
    investexp: decimal.Decimal | None = None
    bondpremium: decimal.Decimal | None = None
    taxexemptoid: decimal.Decimal | None = None
    origstate: ClassVar = ListAggregate(ORIGSTATE)
    privactbondamt: decimal.Decimal | None = None
    privactbondint: decimal.Decimal | None = None
    statecode: Annotated[str | None, Length(2)] = None
    stateidnum: Annotated[str | None, Length(32)] = None
    statetaxwheld: decimal.Decimal | None = None
    addlstatetaxwhagg: ClassVar = ListAggregate(ADDLSTATETAXWHAGG)
    payeraddr: PAYERADDR | None = None
    payerid: Annotated[str, Length(32)]
    recid: Annotated[str | None, Length(32)] = None
    recacct: Annotated[str | None, Length(32)] = None
    tinnot: bool | None = None
    fatca: bool | None = None

    optionalMutexes = [
        ["statecode", "addlstatetaxwhagg"],
        ["stateidnum", "addlstatetaxwhagg"],
        ["statetaxwheld", "addlstatetaxwhagg"],
    ]


@final
class TAX1099RQ(ElementList[int]):
    """OFX tax extensions section 2.2.5"""

    acctnum: Annotated[str | None, Length(32)] = None
    recid: Annotated[str | None, Length(32)] = None
    taxyear: ClassVar = ListElement(Integer(4))


@final
class TAX1099RS(
    Aggregate[
        FIDIRECTDEPOSITINFO
        | TAX1099MISC_V100
        | TAX1099R_V100
        | TAX1099B_V100
        | TAX1099INT_V100
        | TAX1099DIV_V100
        | TAX1099OID_V100
    ]
):
    """OFX tax extensions section 2.2.6"""

    acctnum: Annotated[str | None, Length(32)] = None
    recid: Annotated[str | None, Length(32)] = None
    fidirectdepositinfo: ClassVar = ListAggregate(FIDIRECTDEPOSITINFO)
    tax1099misc_v100: ClassVar = ListAggregate(TAX1099MISC_V100)
    tax1099r_v100: ClassVar = ListAggregate(TAX1099R_V100)
    tax1099b_v100: ClassVar = ListAggregate(TAX1099B_V100)
    tax1099int_v100: ClassVar = ListAggregate(TAX1099INT_V100)
    tax1099div_v100: ClassVar = ListAggregate(TAX1099DIV_V100)
    tax1099oid_v100: ClassVar = ListAggregate(TAX1099OID_V100)

    @classmethod
    @override
    def validate_args(cls, *args: object, **kwargs: object) -> None:
        # Must contain at least one TAX1099x_Vy
        if len([a for a in args if a.__class__.__name__.startswith("TAX1099")]) == 0:
            mandatory = list(cls.listaggregates)
            mandatory.remove("fidirectdepositinfo")
            raise ValueError(f"{cls.__name__} must contain at least one of {mandatory}")

        super().validate_args(*args, **kwargs)


@final
@typed_init
class TAX1099TRNRQ(TrnRq):
    """OFX tax extensions section 2.2.3"""

    tax1099rq: TAX1099RQ


@final
@typed_init
class TAX1099TRNRS(TrnRs):
    """OFX tax extensions section 2.2.4"""

    tax1099rs: TAX1099RS | None = None


@final
class TAX1099MSGSRQV1(Aggregate[TAX1099TRNRQ]):
    """OFX tax extensions section 2.2.1"""

    tax1099trnrq: ClassVar = ListAggregate(TAX1099TRNRQ)

    @classmethod
    @override
    def validate_args(cls, *args: object, **kwargs: object) -> None:
        # Must contain at least one TAX1099TRNRQ
        if len(args) == 0:
            raise ValueError(
                f"{cls.__name__} must contain at least one of {list(cls.listaggregates)}"
            )

        super().validate_args(*args, **kwargs)


@final
class TAX1099MSGSRSV1(Aggregate[TAX1099TRNRS]):
    """OFX tax extensions section 2.2.2"""

    tax1099trnrs: ClassVar = ListAggregate(TAX1099TRNRS)

    @classmethod
    @override
    def validate_args(cls, *args: object, **kwargs: object) -> None:
        # Must contain at least one TAX1099TRNRS
        if len(args) == 0:
            raise ValueError(
                f"{cls.__name__} must contain at least one of {list(cls.listaggregates)}"
            )

        super().validate_args(*args, **kwargs)


@final
class TAX1099MSGSETV1(ElementList[int]):
    """OFX tax extensions section 2.1"""

    msgsetcore: MSGSETCORE
    tax1099dnld: bool
    extd1099b: bool
    taxyearsupported: ClassVar = ListElement(Integer(4))

    @classmethod
    @override
    def validate_args(cls, *args: object, **kwargs: object) -> None:
        # Must contain at least one TAXYEARSUPPORTED
        if len(args) == 0:
            raise ValueError(
                f"{cls.__name__} must contain at least one of {list(cls.listaggregates)}"
            )

        super().validate_args(*args, **kwargs)


@final
@typed_init
class TAX1099MSGSET(Aggregate):
    """OFX tax extensions section 2.1"""

    tax1099msgsetv1: TAX1099MSGSETV1
