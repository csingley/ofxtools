"""
Tax form 1099 - as of the OFX Tax Extension 2026.1 (TY2026)
"""

from __future__ import annotations

__all__ = [
    "PAYERADDR",
    "RECADDR",
    "ADDLSTTAXWHAGG",
    "STTAXWHAGG",
    "LCLTAXWHAGG",
    "ADDLSTATETAXWHAGG",
    "PROCDET_V100",
    "PROCSUM_V100",
    "EXTDBINFO_V100",
    "STKBND",
    "FORINCOME",
    "FIDIRECTDEPOSITINFO",
    "ORIGSTATE",
    "PAYERADDRESSTYPE",
    "RECIPADDR",
    "LENDERADDRESS",
    "BORROWERADDRESS",
    "CREDITORADDR",
    "DEBTORADDR",
    "SHAREHOLDERADDR",
    "CORPORATIONADDR",
    "ISSUERADDR",
    "PAYEEADDR",
    "FILERADDR",
    "POLICYHOLDERADDR",
    "INSUREDADDR",
    "TRANSFERORADDR",
    "AGENCYDETAILS",
    "DIVFROMGOVINT",
    "FORINCOMEAMTAGG",
    "STATEDETAILS",
    "TAXEXEMPTINCOMESTATEALLOCATION",
    "DADETAIL_V100",
    "EXTDDAINFO_V100",
    "TAX1099MISC_V100",
    "TAX1099R_V100",
    "TAX1099B_V100",
    "TAX1099INT_V100",
    "TAX1099DIV_V100",
    "TAX1099OID_V100",
    "TAX1099NEC_V100",
    "TAX1099DA_V100",
    "TAX1099K_V100",
    "TAX1099G_V100",
    "TAX1099A_V100",
    "TAX1099C_V100",
    "TAX1099CAP_V100",
    "TAX1099H_V100",
    "TAX1099LTC_V100",
    "TAX1099PATR_V100",
    "TAX1099Q_V100",
    "TAX1099S_V100",
    "TAX1099SA_V100",
    "TAXPDF_V100",
    "TAX1099CONSOLIDATEDSTMTINFO",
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
    unitnum: Annotated[str | None, Length(32)] = None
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
    unitnum: Annotated[str | None, Length(32)] = None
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
class ADDLSTATETAXWHAGG(Aggregate):
    """OFX tax extensions section 2.2.12"""

    statecode: Annotated[str, Length(2)]
    stateidnum: Annotated[str | None, Length(32)] = None
    statetaxwheld: decimal.Decimal


@final
class PROCDET_V100(Aggregate[ADDLSTATETAXWHAGG]):
    """OFX tax extensions section 2.2.11.2"""

    form8949code: Annotated[str | None, Length(1)] = None
    dtaqd: datetime.datetime | None = None
    dtvar: bool | None = None
    dtsale: datetime.datetime
    secname: Annotated[str | None, Length(120)] = None
    cusipnum: Annotated[str | None, Length(32)] = None
    saledescription: Annotated[str | None, Length(120)] = None
    numshrs: decimal.Decimal | None = None
    costbasis: decimal.Decimal | None = None
    salespr: decimal.Decimal
    accruedmktdiscount: decimal.Decimal | None = None
    longshort: Literal["LONG", "SHORT"] | None = None
    expiredoption: Literal["PURCHASED", "GRANTED"] | None = None
    investmentsaletype: (
        Literal[
            "CRYPTOCURRENCY",
            "EMPLOYEESTOCKPURCHASEPLAN",
            "RESTRICTEDSTOCKUNITS",
            "RESTRICTEDSTOCK",
            "INCENTIVESTOCKOPTION",
            "NONQUALIFIEDSTOCKOPTIONS",
            "OTHER",
        ]
        | None
    ) = None
    ordinary: bool | None = None
    salecode: Annotated[str | None, Length(3)] = None
    washsale: bool | None = None
    fedtaxwh: decimal.Decimal | None = None
    washsalelossdisallowed: decimal.Decimal | None = None
    adjustmentamt: decimal.Decimal | None = None
    noncoveredsecurity: bool | None = None
    lossnotallowed: bool | None = None
    basisnotshown: bool | None = None
    form1099bnotreceived: bool | None = None
    collectible: bool | None = None
    multipletran: bool | None = None
    incorrectgaintype: bool | None = None
    incorrectcostbasis: bool | None = None
    costbasisadj: decimal.Decimal | None = None
    correctedcostbasis: decimal.Decimal | None = None
    expenseadj: decimal.Decimal | None = None
    homesaleadj: decimal.Decimal | None = None
    otherndlossadj: decimal.Decimal | None = None
    nomineeadj: decimal.Decimal | None = None
    otheradj: decimal.Decimal | None = None
    qualsmbstockadj: decimal.Decimal | None = None
    rolloveradj: decimal.Decimal | None = None
    s1244maxadj: decimal.Decimal | None = None
    dcqcaadj: decimal.Decimal | None = None
    qofadj: decimal.Decimal | None = None
    totaladj: decimal.Decimal | None = None
    adjcodes: Annotated[str | None, Length(9)] = None
    qof: bool | None = None
    statecode: Annotated[str | None, Length(2)] = None
    stateidnum: Annotated[str | None, Length(32)] = None
    statetaxwheld: decimal.Decimal | None = None
    statecode2: Annotated[str | None, Length(2)] = None
    stateidnum2: Annotated[str | None, Length(32)] = None
    statetaxwheld2: decimal.Decimal | None = None
    addlstatetaxwhagg: ClassVar = ListAggregate(ADDLSTATETAXWHAGG)
    fatca: bool | None = None
    sbgros: bool | None = None
    sbgrosless: bool | None = None

    optionalMutexes = [
        ["dtaqd", "dtvar"],
        ["salecode", "washsale"],
        ["washsalelossdisallowed", "adjustmentamt"],
        ["statecode", "addlstatetaxwhagg"],
        ["stateidnum", "addlstatetaxwhagg"],
        ["statetaxwheld", "addlstatetaxwhagg"],
        ["statecode2", "addlstatetaxwhagg"],
        ["stateidnum2", "addlstatetaxwhagg"],
        ["statetaxwheld2", "addlstatetaxwhagg"],
    ]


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
    teinterest: decimal.Decimal | None = None
    pabinterest: decimal.Decimal | None = None
    teintdividend: decimal.Decimal | None = None
    pabdividend: decimal.Decimal | None = None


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
    firoutingnum: Annotated[str, Length(9)]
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
class PAYERADDRESSTYPE(Aggregate):
    """OFX Tax 2026.1: Payer name and address"""

    ofxtag: ClassVar[str] = "PAYERADDR"

    unitnum: Annotated[str | None, Length(32)] = None
    addr1: Annotated[str | None, Length(32)] = None
    addr2: Annotated[str | None, Length(32)] = None
    addr3: Annotated[str | None, Length(32)] = None
    city: Annotated[str | None, Length(32)] = None
    state: Annotated[str | None, Length(5)] = None
    postalcode: Annotated[str | None, Length(11)] = None
    countrystring: Annotated[str | None, Length(32)] = None
    phone: Annotated[str | None, Length(32)] = None
    payername1: Annotated[str, Length(32)]
    payername2: Annotated[str | None, Length(32)] = None


@final
@typed_init
class RECIPADDR(Aggregate):
    """OFX Tax 2026.1: Recipient name and address"""

    unitnum: Annotated[str | None, Length(32)] = None
    addr1: Annotated[str | None, Length(32)] = None
    addr2: Annotated[str | None, Length(32)] = None
    addr3: Annotated[str | None, Length(32)] = None
    city: Annotated[str | None, Length(32)] = None
    state: Annotated[str | None, Length(5)] = None
    postalcode: Annotated[str | None, Length(11)] = None
    recipname1: Annotated[str, Length(32)]
    recipname2: Annotated[str | None, Length(32)] = None


@final
@typed_init
class LENDERADDRESS(Aggregate):
    """OFX Tax 2026.1: Lender name and address"""

    unitnum: Annotated[str | None, Length(32)] = None
    addr1: Annotated[str | None, Length(32)] = None
    addr2: Annotated[str | None, Length(32)] = None
    addr3: Annotated[str | None, Length(32)] = None
    city: Annotated[str | None, Length(32)] = None
    state: Annotated[str | None, Length(5)] = None
    postalcode: Annotated[str | None, Length(11)] = None
    countrystring: Annotated[str | None, Length(32)] = None
    phone: Annotated[str | None, Length(32)] = None
    lendername1: Annotated[str, Length(32)]
    lendername2: Annotated[str | None, Length(32)] = None


@final
@typed_init
class BORROWERADDRESS(Aggregate):
    """OFX Tax 2026.1: Borrower name and address"""

    unitnum: Annotated[str | None, Length(32)] = None
    addr1: Annotated[str | None, Length(32)] = None
    addr2: Annotated[str | None, Length(32)] = None
    addr3: Annotated[str | None, Length(32)] = None
    city: Annotated[str | None, Length(32)] = None
    state: Annotated[str | None, Length(5)] = None
    postalcode: Annotated[str | None, Length(11)] = None
    borrowername1: Annotated[str, Length(32)]
    borrowername2: Annotated[str | None, Length(32)] = None


@final
@typed_init
class CREDITORADDR(Aggregate):
    """OFX Tax 2026.1: Creditor name and address"""

    unitnum: Annotated[str | None, Length(32)] = None
    addr1: Annotated[str | None, Length(32)] = None
    addr2: Annotated[str | None, Length(32)] = None
    addr3: Annotated[str | None, Length(32)] = None
    city: Annotated[str | None, Length(32)] = None
    state: Annotated[str | None, Length(5)] = None
    postalcode: Annotated[str | None, Length(11)] = None
    countrystring: Annotated[str | None, Length(32)] = None
    phone: Annotated[str | None, Length(32)] = None
    creditorname1: Annotated[str, Length(32)]
    creditorname2: Annotated[str | None, Length(32)] = None


@final
@typed_init
class DEBTORADDR(Aggregate):
    """OFX Tax 2026.1: Debtor name and address"""

    unitnum: Annotated[str | None, Length(32)] = None
    addr1: Annotated[str | None, Length(32)] = None
    addr2: Annotated[str | None, Length(32)] = None
    addr3: Annotated[str | None, Length(32)] = None
    city: Annotated[str | None, Length(32)] = None
    state: Annotated[str | None, Length(5)] = None
    postalcode: Annotated[str | None, Length(11)] = None
    debtorname1: Annotated[str, Length(32)]
    debtorname2: Annotated[str | None, Length(32)] = None


@final
@typed_init
class SHAREHOLDERADDR(Aggregate):
    """OFX Tax 2026.1: Shareholder name and address"""

    unitnum: Annotated[str | None, Length(32)] = None
    addr1: Annotated[str | None, Length(32)] = None
    addr2: Annotated[str | None, Length(32)] = None
    addr3: Annotated[str | None, Length(32)] = None
    city: Annotated[str | None, Length(32)] = None
    state: Annotated[str | None, Length(5)] = None
    postalcode: Annotated[str | None, Length(11)] = None
    shareholdername1: Annotated[str, Length(32)]
    shareholdername2: Annotated[str | None, Length(32)] = None


@final
@typed_init
class CORPORATIONADDR(Aggregate):
    """OFX Tax 2026.1: Corporation name and address"""

    unitnum: Annotated[str | None, Length(32)] = None
    addr1: Annotated[str | None, Length(32)] = None
    addr2: Annotated[str | None, Length(32)] = None
    addr3: Annotated[str | None, Length(32)] = None
    city: Annotated[str | None, Length(32)] = None
    state: Annotated[str | None, Length(5)] = None
    postalcode: Annotated[str | None, Length(11)] = None
    countrystring: Annotated[str | None, Length(32)] = None
    phone: Annotated[str | None, Length(32)] = None
    corporationname1: Annotated[str, Length(32)]
    corporationname2: Annotated[str | None, Length(32)] = None


@final
@typed_init
class ISSUERADDR(Aggregate):
    """OFX Tax 2026.1: Issuer name and address"""

    unitnum: Annotated[str | None, Length(32)] = None
    addr1: Annotated[str | None, Length(32)] = None
    addr2: Annotated[str | None, Length(32)] = None
    addr3: Annotated[str | None, Length(32)] = None
    city: Annotated[str | None, Length(32)] = None
    state: Annotated[str | None, Length(5)] = None
    postalcode: Annotated[str | None, Length(11)] = None
    countrystring: Annotated[str | None, Length(32)] = None
    phone: Annotated[str | None, Length(32)] = None
    issuername1: Annotated[str, Length(32)]
    issuername2: Annotated[str | None, Length(32)] = None


@final
@typed_init
class PAYEEADDR(Aggregate):
    """OFX Tax 2026.1: Payee name and address"""

    unitnum: Annotated[str | None, Length(32)] = None
    addr1: Annotated[str | None, Length(32)] = None
    addr2: Annotated[str | None, Length(32)] = None
    addr3: Annotated[str | None, Length(32)] = None
    city: Annotated[str | None, Length(32)] = None
    state: Annotated[str | None, Length(5)] = None
    postalcode: Annotated[str | None, Length(11)] = None
    payeename1: Annotated[str, Length(32)]
    payeename2: Annotated[str | None, Length(32)] = None


@final
@typed_init
class FILERADDR(Aggregate):
    """OFX Tax 2026.1: Filer name and address"""

    unitnum: Annotated[str | None, Length(32)] = None
    addr1: Annotated[str | None, Length(32)] = None
    addr2: Annotated[str | None, Length(32)] = None
    addr3: Annotated[str | None, Length(32)] = None
    city: Annotated[str | None, Length(32)] = None
    state: Annotated[str | None, Length(5)] = None
    postalcode: Annotated[str | None, Length(11)] = None
    countrystring: Annotated[str | None, Length(32)] = None
    phone: Annotated[str | None, Length(32)] = None
    filername1: Annotated[str, Length(32)]
    filername2: Annotated[str | None, Length(32)] = None


@final
@typed_init
class POLICYHOLDERADDR(Aggregate):
    """OFX Tax 2026.1: Policy holder name and address"""

    unitnum: Annotated[str | None, Length(32)] = None
    addr1: Annotated[str | None, Length(32)] = None
    addr2: Annotated[str | None, Length(32)] = None
    addr3: Annotated[str | None, Length(32)] = None
    city: Annotated[str | None, Length(32)] = None
    state: Annotated[str | None, Length(5)] = None
    postalcode: Annotated[str | None, Length(11)] = None
    policyholdername1: Annotated[str, Length(32)]
    policyholdername2: Annotated[str | None, Length(32)] = None


@final
@typed_init
class INSUREDADDR(Aggregate):
    """OFX Tax 2026.1: Insured name and address"""

    insuredname1: Annotated[str, Length(32)]
    insuredname2: Annotated[str | None, Length(32)] = None
    addr1: Annotated[str, Length(32)]
    addr2: Annotated[str | None, Length(32)] = None
    addr3: Annotated[str | None, Length(32)] = None
    city: Annotated[str, Length(32)]
    state: Annotated[str, Length(5)]
    postalcode: Annotated[str, Length(11)]
    phone: Annotated[str | None, Length(32)] = None


@final
@typed_init
class TRANSFERORADDR(Aggregate):
    """OFX Tax 2026.1: Transferor name and address"""

    unitnum: Annotated[str | None, Length(32)] = None
    addr1: Annotated[str | None, Length(32)] = None
    addr2: Annotated[str | None, Length(32)] = None
    addr3: Annotated[str | None, Length(32)] = None
    city: Annotated[str | None, Length(32)] = None
    state: Annotated[str | None, Length(5)] = None
    postalcode: Annotated[str | None, Length(11)] = None
    transferorname1: Annotated[str, Length(32)]
    transferorname2: Annotated[str | None, Length(32)] = None


@final
@typed_init
class AGENCYDETAILS(Aggregate):
    """OFX Tax 2026.1: US Government Security Details. New for TY2026"""

    agencytype: (
        Literal[
            "USTREASURY",
            "FEDHOMELOAN",
            "STUDENTLOAN",
            "TVA",
            "OTHERDIRFED",
            "FEDFARMCREDIT",
        ]
        | None
    ) = None
    sourcepercentage: decimal.Decimal | None = None
    sourceamt: decimal.Decimal | None = None


@final
class DIVFROMGOVINT(Aggregate[AGENCYDETAILS]):
    """OFX Tax 2026.1: Dividend from US Government Interest"""

    fundname: Annotated[str | None, Length(2000)] = None
    govdivamt: decimal.Decimal | None = None
    agencydetails: ClassVar = ListAggregate(AGENCYDETAILS)


@final
@typed_init
class FORINCOMEAMTAGG(Aggregate):
    """OFX Tax 2026.1: Foreign Income Amount Aggregate"""

    qualifieddiv: decimal.Decimal | None = None
    capitalgain: decimal.Decimal | None = None
    nonqualifieddiv: decimal.Decimal | None = None


@final
@typed_init
class STATEDETAILS(Aggregate):
    """OFX Tax 2026.1: State Exempt Income Details. New for TY2026"""

    statecode: Annotated[str | None, Length(2)] = None
    statepercentage: decimal.Decimal | None = None
    stateamt: decimal.Decimal | None = None


@final
class TAXEXEMPTINCOMESTATEALLOCATION(Aggregate[STATEDETAILS]):
    """OFX Tax 2026.1: Tax Exempt Income State Allocation. New for TY2026"""

    fundname: Annotated[str | None, Length(2000)] = None
    exemptamt: decimal.Decimal | None = None
    statedetails: ClassVar = ListAggregate(STATEDETAILS)


@final
@typed_init
class DADETAIL_V100(Aggregate):
    """OFX Tax 2026.1: Detail transactions"""

    procdet_v100: PROCDET_V100
    dtifcode: Annotated[str | None, Length(32)] = None
    daname: Annotated[str, Length(120)]
    daunits: decimal.Decimal
    basisreported: bool | None = None
    grossornet: Literal["GROSS", "NET"] | None = None
    cashonly: bool | None = None
    customerinfo: bool | None = None
    stablecoin: bool | None = None
    nft: bool | None = None
    numtransactions: int | None = None
    firstsaleproceeds: decimal.Decimal | None = None
    unitstransferredin: decimal.Decimal | None = None
    transferindate: datetime.datetime | None = None

    optionalMutexes = [["stablecoin", "nft"]]


@final
class EXTDDAINFO_V100(Aggregate[PROCSUM_V100 | DADETAIL_V100]):
    """OFX Tax 2026.1: Detailed 1099-DA information"""

    procsum_v100: ClassVar = ListAggregate(PROCSUM_V100)
    dadetail_v100: ClassVar = ListAggregate(DADETAIL_V100)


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
    fortaxpd: decimal.Decimal | None = None
    forcnt: Annotated[str | None, Length(32)] = None
    sttaxwh: decimal.Decimal | None = None
    payerstate: Annotated[str | None, Length(2)] = None
    payerstid: Annotated[str | None, Length(32)] = None
    stincome: decimal.Decimal | None = None
    addlsttaxwhagg: ClassVar = ListAggregate(ADDLSTTAXWHAGG)
    grossattor: decimal.Decimal | None = None
    excsgldn: decimal.Decimal | None = None
    sec409adeferrals: decimal.Decimal | None = None
    fishpurresale: decimal.Decimal | None = None
    cashtips: decimal.Decimal | None = None
    occupationcode1: Annotated[str | None, Length(32)] = None
    occupationcode2: Annotated[str | None, Length(32)] = None
    overtime: decimal.Decimal | None = None
    sec409aincome: decimal.Decimal | None = None
    payeraddr: PAYERADDR
    payerid: Annotated[str, Length(32)]
    recaddr: RECADDR | None = None
    recid: Annotated[str | None, Length(32)] = None
    recacct: Annotated[str | None, Length(32)] = None
    tinnot: bool | None = None
    fatca: bool | None = None
    nonqualdeferredcomp: decimal.Decimal | None = None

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
    corrected: bool | None = None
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
    trumpacct: bool | None = None
    excessearnings: decimal.Decimal | None = None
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
    nomineeintadj: decimal.Decimal | None = None
    oidintadj: decimal.Decimal | None = None
    bondexemptintadj: decimal.Decimal | None = None
    treasuryintadj: decimal.Decimal | None = None
    amortintadj: decimal.Decimal | None = None
    accruedintadj: decimal.Decimal | None = None
    ussavingsbondintadj: decimal.Decimal | None = None
    amtintadj: decimal.Decimal | None = None
    otherintadj: decimal.Decimal | None = None
    erlwithpen: decimal.Decimal | None = None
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
class TAX1099DIV_V100(
    Aggregate[
        DIVFROMGOVINT
        | FORINCOME
        | TAXEXEMPTINCOMESTATEALLOCATION
        | ORIGSTATE
        | ADDLSTATETAXWHAGG
    ]
):
    """OFX tax extensions section 2.2.13"""

    srvrtid: Annotated[str, Length(10)]
    taxyear: Annotated[int, Length(4)]
    void: bool | None = None
    corrected: bool | None = None
    orddiv: decimal.Decimal | None = None
    qualifieddiv: decimal.Decimal | None = None
    divnotmeetamt: decimal.Decimal | None = None
    divfromgovint: ClassVar = ListAggregate(DIVFROMGOVINT)
    totcapgain: decimal.Decimal | None = None
    postmay5capgain: decimal.Decimal | None = None
    p28gain: decimal.Decimal | None = None
    unrecsec1250: decimal.Decimal | None = None
    sec1202: decimal.Decimal | None = None
    qual5year: decimal.Decimal | None = None
    nontaxdist: decimal.Decimal | None = None
    fedtaxwh: decimal.Decimal | None = None
    sec199a: decimal.Decimal | None = None
    investexp: decimal.Decimal | None = None
    fortaxpd: decimal.Decimal | None = None
    forincomeamt: decimal.Decimal | None = None
    forincomeamtagg: FORINCOMEAMTAGG | None = None
    forcnt: Annotated[str | None, Length(32)] = None
    forincome: ClassVar = ListAggregate(FORINCOME)
    cashliq: decimal.Decimal | None = None
    noncashliq: decimal.Decimal | None = None
    exemptintdiv: decimal.Decimal | None = None
    taxexemptincomestateallocation: ClassVar = ListAggregate(
        TAXEXEMPTINCOMESTATEALLOCATION
    )
    origstate: ClassVar = ListAggregate(ORIGSTATE)
    specifiedpabintdiv: decimal.Decimal | None = None
    sec897div: decimal.Decimal | None = None
    sec897gain: decimal.Decimal | None = None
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

    optionalMutexes = [
        ["forcnt", "forincome"],
        ["statecode", "addlstatetaxwhagg"],
        ["stateidnum", "addlstatetaxwhagg"],
        ["statetaxwheld", "addlstatetaxwhagg"],
    ]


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
    fortaxpd: decimal.Decimal | None = None
    forcnt: Annotated[str | None, Length(32)] = None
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
    recaddr: RECADDR | None = None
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
class TAX1099NEC_V100(Aggregate[ADDLSTTAXWHAGG]):
    """OFX Tax 2026.1: Form 1099-NEC - Nonemployee Compensation"""

    srvrtid: Annotated[str, Length(10)]
    taxyear: Annotated[int, Length(4)]
    void: bool | None = None
    corrected: bool | None = None
    nonempcomp: decimal.Decimal | None = None
    cashtips: decimal.Decimal | None = None
    occupationcode1: Annotated[str | None, Length(32)] = None
    occupationcode2: Annotated[str | None, Length(32)] = None
    overtime: decimal.Decimal | None = None
    payer5ksales: bool | None = None
    excsgldn: decimal.Decimal | None = None
    fedtaxwh: decimal.Decimal | None = None
    sttaxwh: decimal.Decimal | None = None
    payerstate: Annotated[str | None, Length(2)] = None
    payerstid: Annotated[str | None, Length(32)] = None
    stincome: decimal.Decimal | None = None
    addlsttaxwhagg: ClassVar = ListAggregate(ADDLSTTAXWHAGG)
    payeraddr: PAYERADDR
    payerid: Annotated[str, Length(32)]
    recaddr: RECADDR | None = None
    recid: Annotated[str, Length(32)]
    recacct: Annotated[str | None, Length(32)] = None
    tinnot: bool | None = None
    fatca: bool | None = None

    optionalMutexes = [["sttaxwh", "addlsttaxwhagg"]]


@final
@typed_init
class TAX1099DA_V100(Aggregate):
    """OFX Tax 2026.1: Form 1099-DA - Digital Asset Proceeds From Broker Transactions"""

    srvrtid: Annotated[str, Length(10)]
    taxyear: Annotated[int, Length(4)]
    void: bool | None = None
    corrected: bool | None = None
    extddainfo_v100: EXTDDAINFO_V100 | None = None
    payeraddr: PAYERADDR
    payerid: Annotated[str, Length(32)]
    recaddr: RECADDR | None = None
    recid: Annotated[str, Length(11)]
    recacct: Annotated[str | None, Length(32)] = None
    tinnot: bool | None = None
    secondtinnotice: bool | None = None
    totalfedtaxwithheld: decimal.Decimal | None = None
    totalstatetaxwithheld: decimal.Decimal | None = None
    totallocaltaxwithheld: decimal.Decimal | None = None


@final
class TAX1099K_V100(Aggregate[ADDLSTATETAXWHAGG]):
    """OFX Tax 2026.1: Form 1099-K - Merchant Card and Third-Party Network Payments"""

    srvrtid: Annotated[str, Length(10)]
    taxyear: Annotated[int, Length(4)]
    void: bool | None = None
    corrected: bool | None = None
    payeeaddr: PAYEEADDR | None = None
    fileraddr: FILERADDR | None = None
    addlstatetaxwhagg: ClassVar = ListAggregate(ADDLSTATETAXWHAGG)
    pse: bool | None = None
    epf: bool | None = None
    paycard: bool | None = None
    thirdnet: bool | None = None
    acctnum: Annotated[str | None, Length(32)] = None
    filerid: Annotated[str | None, Length(32)] = None
    payeeid: Annotated[str | None, Length(32)] = None
    gross: decimal.Decimal | None = None
    cardnotpresent: decimal.Decimal | None = None
    cashtips: decimal.Decimal | None = None
    occupationcode1: Annotated[str | None, Length(32)] = None
    occupationcode2: Annotated[str | None, Length(32)] = None
    catcode: Annotated[str | None, Length(32)] = None
    numtran: Annotated[str | None, Length(32)] = None
    fedtaxwh: decimal.Decimal | None = None
    jan: decimal.Decimal | None = None
    feb: decimal.Decimal | None = None
    mar: decimal.Decimal | None = None
    apr: decimal.Decimal | None = None
    may: decimal.Decimal | None = None
    jun: decimal.Decimal | None = None
    jul: decimal.Decimal | None = None
    aug: decimal.Decimal | None = None
    sep: decimal.Decimal | None = None
    oct: decimal.Decimal | None = None
    nov: decimal.Decimal | None = None
    dec: decimal.Decimal | None = None
    psename: Annotated[str | None, Length(32)] = None
    psephone: Annotated[str | None, Length(32)] = None


@final
class TAX1099G_V100(Aggregate[ADDLSTATETAXWHAGG]):
    """OFX Tax 2026.1: Form 1099-G - Certain Government Payments"""

    srvrtid: Annotated[str, Length(10)]
    taxyear: Annotated[int, Length(4)]
    void: bool | None = None
    corrected: bool | None = None
    payeraddr: PAYERADDRESSTYPE | None = None
    recipaddr: RECIPADDR | None = None
    addlstatetaxwhagg: ClassVar = ListAggregate(ADDLSTATETAXWHAGG)
    payerid: Annotated[str | None, Length(32)] = None
    recid: Annotated[str | None, Length(32)] = None
    acctnum: Annotated[str | None, Length(32)] = None
    unemp: decimal.Decimal | None = None
    strefund: decimal.Decimal | None = None
    refundyear: Annotated[int | None, Length(4)] = None
    fedtaxwh: decimal.Decimal | None = None
    rtaa: decimal.Decimal | None = None
    grants: decimal.Decimal | None = None
    agrpmts: decimal.Decimal | None = None
    businessincome: bool | None = None
    mktgain: decimal.Decimal | None = None
    familyleave: decimal.Decimal | None = None


@final
@typed_init
class TAX1099A_V100(Aggregate):
    """OFX Tax 2026.1: Form 1099-A - Acquisition or Abandonment of Secured Property"""

    srvrtid: Annotated[str, Length(10)]
    taxyear: Annotated[int, Length(4)]
    void: bool | None = None
    corrected: bool | None = None
    lenderaddress: LENDERADDRESS | None = None
    borroweraddress: BORROWERADDRESS | None = None
    lenderid: Annotated[str | None, Length(32)] = None
    borrowerid: Annotated[str | None, Length(32)] = None
    acctnum: Annotated[str | None, Length(32)] = None
    dateacq: datetime.datetime | None = None
    balance: decimal.Decimal | None = None
    fmv: decimal.Decimal | None = None
    persliab: bool | None = None
    descprop: Annotated[str | None, Length(255)] = None


@final
@typed_init
class TAX1099C_V100(Aggregate):
    """OFX Tax 2026.1: Form 1099-C - Cancellation of Debt"""

    srvrtid: Annotated[str, Length(10)]
    taxyear: Annotated[int, Length(4)]
    void: bool | None = None
    corrected: bool | None = None
    creditoraddr: CREDITORADDR | None = None
    debtoraddr: DEBTORADDR | None = None
    creditorid: Annotated[str | None, Length(32)] = None
    debtorid: Annotated[str | None, Length(32)] = None
    acctnum: Annotated[str | None, Length(32)] = None
    dateevent: datetime.datetime | None = None
    debtdischarged: decimal.Decimal | None = None
    interestincl: decimal.Decimal | None = None
    debtdesc: Annotated[str | None, Length(255)] = None
    persliab: bool | None = None
    debtcode: Annotated[str | None, Length(32)] = None
    fmvprop: decimal.Decimal | None = None


@final
@typed_init
class TAX1099CAP_V100(Aggregate):
    """OFX Tax 2026.1: Form 1099-CAP - Changes in Corporate Control and Capital Structure"""

    srvrtid: Annotated[str, Length(10)]
    taxyear: Annotated[int, Length(4)]
    void: bool | None = None
    corrected: bool | None = None
    shareholderaddr: SHAREHOLDERADDR | None = None
    corporationaddr: CORPORATIONADDR | None = None
    corporationid: Annotated[str | None, Length(32)] = None
    shareholderid: Annotated[str | None, Length(32)] = None
    acctnum: Annotated[str | None, Length(32)] = None
    datesale: datetime.datetime | None = None
    aggramount: decimal.Decimal | None = None
    numshares: decimal.Decimal | None = None
    classstock: Annotated[str | None, Length(32)] = None


@final
@typed_init
class TAX1099H_V100(Aggregate):
    """OFX Tax 2026.1: Form 1099-H - Health Coverage Tax Credit (HCTC) Advance Payments"""

    srvrtid: Annotated[str, Length(10)]
    taxyear: Annotated[int, Length(4)]
    void: bool | None = None
    corrected: bool | None = None
    issueraddr: ISSUERADDR | None = None
    recipaddr: RECIPADDR | None = None
    issuerid: Annotated[str | None, Length(32)] = None
    recid: Annotated[str | None, Length(32)] = None
    advance: decimal.Decimal | None = None
    nummonths: str | None = None
    jan: decimal.Decimal | None = None
    feb: decimal.Decimal | None = None
    mar: decimal.Decimal | None = None
    apr: decimal.Decimal | None = None
    may: decimal.Decimal | None = None
    jun: decimal.Decimal | None = None
    jul: decimal.Decimal | None = None
    aug: decimal.Decimal | None = None
    sep: decimal.Decimal | None = None
    oct: decimal.Decimal | None = None
    nov: decimal.Decimal | None = None
    dec: decimal.Decimal | None = None


@final
@typed_init
class TAX1099LTC_V100(Aggregate):
    """OFX Tax 2026.1: Form 1099-LTC - Long-Term Care and Accelerated Death Benefits"""

    srvrtid: Annotated[str, Length(10)]
    taxyear: Annotated[int, Length(4)]
    void: bool | None = None
    corrected: bool | None = None
    policyholderaddr: POLICYHOLDERADDR | None = None
    insuredaddr: INSUREDADDR | None = None
    payeraddr: PAYERADDRESSTYPE | None = None
    payerid: Annotated[str | None, Length(32)] = None
    policyholderid: Annotated[str | None, Length(32)] = None
    recacct: Annotated[str | None, Length(32)] = None
    longtermben: decimal.Decimal | None = None
    deathben: decimal.Decimal | None = None
    perdiem: bool | None = None
    reimb: bool | None = None
    insuredid: Annotated[str | None, Length(32)] = None
    qualcontract: bool | None = None
    chronic: bool | None = None
    terminal: bool | None = None
    datecert: datetime.datetime | None = None


@final
@typed_init
class TAX1099PATR_V100(Aggregate):
    """OFX Tax 2026.1: Form 1099-PATR - Taxable Distributions Received From Cooperatives"""

    srvrtid: Annotated[str, Length(10)]
    taxyear: Annotated[int, Length(4)]
    void: bool | None = None
    corrected: bool | None = None
    payeraddr: PAYERADDRESSTYPE | None = None
    recipaddr: RECIPADDR | None = None
    payerid: Annotated[str | None, Length(32)] = None
    recid: Annotated[str | None, Length(32)] = None
    acctnum: Annotated[str | None, Length(32)] = None
    patrdiv: decimal.Decimal | None = None
    nonpatrdist: decimal.Decimal | None = None
    perunit: decimal.Decimal | None = None
    fedwithholding: decimal.Decimal | None = None
    redemption: decimal.Decimal | None = None
    dpaded: decimal.Decimal | None = None
    qualifiedpayments: decimal.Decimal | None = None
    investcred: decimal.Decimal | None = None
    workoppcred: decimal.Decimal | None = None
    amtadjust: decimal.Decimal | None = None
    other: decimal.Decimal | None = None
    s199agdeduction: decimal.Decimal | None = None
    s199aaqualitems: decimal.Decimal | None = None
    s199aasstbitems: decimal.Decimal | None = None
    specifiedcoop: bool | None = None
    form8844credit: decimal.Decimal | None = None
    form8864credit: decimal.Decimal | None = None
    form8896credit: decimal.Decimal | None = None
    form8932credit: decimal.Decimal | None = None
    sulfurdeduction: decimal.Decimal | None = None
    form8941credit: decimal.Decimal | None = None


@final
@typed_init
class TAX1099Q_V100(Aggregate):
    """OFX Tax 2026.1: Form 1099-Q - Payments From Qualified Education Programs"""

    srvrtid: Annotated[str, Length(10)]
    taxyear: Annotated[int, Length(4)]
    void: bool | None = None
    corrected: bool | None = None
    payeraddr: PAYERADDRESSTYPE | None = None
    recipaddr: RECIPADDR | None = None
    payerid: Annotated[str | None, Length(32)] = None
    recid: Annotated[str | None, Length(32)] = None
    acctnum: Annotated[str | None, Length(32)] = None
    grossdistrib: decimal.Decimal | None = None
    earnings: decimal.Decimal | None = None
    basis: decimal.Decimal | None = None
    trustee: bool | None = None
    notbeneficiary: bool | None = None
    qtppriv: bool | None = None
    qtppublic: bool | None = None
    coverdell: bool | None = None

    optionalMutexes = [["qtppriv", "qtppublic", "coverdell"]]


@final
@typed_init
class TAX1099S_V100(Aggregate):
    """OFX Tax 2026.1: Form 1099-S - Proceeds From Real Estate Transactions"""

    srvrtid: Annotated[str, Length(10)]
    taxyear: Annotated[int, Length(4)]
    void: bool | None = None
    corrected: bool | None = None
    fileraddr: FILERADDR | None = None
    transferoraddr: TRANSFERORADDR | None = None
    filerid: Annotated[str | None, Length(32)] = None
    transferorid: Annotated[str | None, Length(32)] = None
    acctnum: Annotated[str | None, Length(32)] = None
    dateclose: datetime.datetime | None = None
    grossproc: decimal.Decimal | None = None
    addrdesc: Annotated[str | None, Length(255)] = None
    propserv: bool | None = None
    foreignperson: bool | None = None
    retax: decimal.Decimal | None = None
    digitalassetcode: Annotated[str | None, Length(32)] = None
    digitalassetname: Annotated[str | None, Length(32)] = None
    units: decimal.Decimal | None = None
    digitalassetdatereceived: datetime.datetime | None = None


@final
@typed_init
class TAX1099SA_V100(Aggregate):
    """OFX Tax 2026.1: Form 1099-SA - Distributions From an HSA, Archer MSA, or Medicare Advantage MSA"""

    srvrtid: Annotated[str, Length(10)]
    taxyear: Annotated[int, Length(4)]
    void: bool | None = None
    corrected: bool | None = None
    payeraddr: PAYERADDRESSTYPE | None = None
    recipaddr: RECIPADDR | None = None
    payerid: Annotated[str | None, Length(32)] = None
    recid: Annotated[str | None, Length(32)] = None
    acctnum: Annotated[str | None, Length(32)] = None
    grossdist: decimal.Decimal | None = None
    earnings: decimal.Decimal | None = None
    distcode: Annotated[str | None, Length(32)] = None
    fmvon: decimal.Decimal | None = None
    hsa: bool | None = None
    archer: bool | None = None
    msa: bool | None = None

    optionalMutexes = [["hsa", "archer", "msa"]]


@final
@typed_init
class TAXPDF_V100(Aggregate):
    """OFX Tax 2026.1: PDF delivery of tax documents"""

    srvrtid: Annotated[str, Length(10)]
    taxyear: Annotated[int, Length(4)]
    pdfcategory: Annotated[str | None, Length(96)] = None
    pdfdescription: Annotated[str, Length(128)]
    pdffilename: Annotated[str, Length(64)]
    pdfcontent: str


@final
@typed_init
class TAX1099CONSOLIDATEDSTMTINFO(Aggregate):
    """OFX Tax 2026.1: Various tax-related items reported on consolidated brokerage or mutual fund statements not on the base forms. Added TY19"""

    srvrtid: Annotated[str, Length(10)]
    taxyear: Annotated[int, Length(4)]
    void: bool | None = None
    corrected: bool | None = None
    margininterestpaid: decimal.Decimal | None = None
    paymentinlieupaid: decimal.Decimal | None = None
    advisorfeespaid: decimal.Decimal | None = None
    otherfeespaid: decimal.Decimal | None = None
    corporatebondintpaid: decimal.Decimal | None = None
    intusbndtrspaid: decimal.Decimal | None = None
    taxexemptintpaid: decimal.Decimal | None = None
    specifiedpabintpaid: decimal.Decimal | None = None


@final
class TAX1099RQ(ElementList[int]):
    """OFX tax extensions section 2.2.5"""

    acctnum: Annotated[str | None, Length(32)] = None
    recid: Annotated[str | None, Length(32)] = None
    taxyear: ClassVar = ListElement(Integer(4))
    includepdfattachments: bool | None = None


@final
class TAX1099RS(
    Aggregate[
        FIDIRECTDEPOSITINFO
        | TAX1099CONSOLIDATEDSTMTINFO
        | TAXPDF_V100
        | TAX1099MISC_V100
        | TAX1099R_V100
        | TAX1099B_V100
        | TAX1099INT_V100
        | TAX1099DIV_V100
        | TAX1099OID_V100
        | TAX1099A_V100
        | TAX1099C_V100
        | TAX1099CAP_V100
        | TAX1099G_V100
        | TAX1099H_V100
        | TAX1099K_V100
        | TAX1099LTC_V100
        | TAX1099PATR_V100
        | TAX1099Q_V100
        | TAX1099S_V100
        | TAX1099SA_V100
        | TAX1099NEC_V100
        | TAX1099DA_V100
    ]
):
    """OFX tax extensions section 2.2.6"""

    acctnum: Annotated[str | None, Length(32)] = None
    recid: Annotated[str | None, Length(32)] = None
    fidirectdepositinfo: ClassVar = ListAggregate(FIDIRECTDEPOSITINFO)
    tax1099consolidatedstmtinfo: ClassVar = ListAggregate(TAX1099CONSOLIDATEDSTMTINFO)
    taxpdf_v100: ClassVar = ListAggregate(TAXPDF_V100)
    tax1099misc_v100: ClassVar = ListAggregate(TAX1099MISC_V100)
    tax1099r_v100: ClassVar = ListAggregate(TAX1099R_V100)
    tax1099b_v100: ClassVar = ListAggregate(TAX1099B_V100)
    tax1099int_v100: ClassVar = ListAggregate(TAX1099INT_V100)
    tax1099div_v100: ClassVar = ListAggregate(TAX1099DIV_V100)
    tax1099oid_v100: ClassVar = ListAggregate(TAX1099OID_V100)
    tax1099a_v100: ClassVar = ListAggregate(TAX1099A_V100)
    tax1099c_v100: ClassVar = ListAggregate(TAX1099C_V100)
    tax1099cap_v100: ClassVar = ListAggregate(TAX1099CAP_V100)
    tax1099g_v100: ClassVar = ListAggregate(TAX1099G_V100)
    tax1099h_v100: ClassVar = ListAggregate(TAX1099H_V100)
    tax1099k_v100: ClassVar = ListAggregate(TAX1099K_V100)
    tax1099ltc_v100: ClassVar = ListAggregate(TAX1099LTC_V100)
    tax1099patr_v100: ClassVar = ListAggregate(TAX1099PATR_V100)
    tax1099q_v100: ClassVar = ListAggregate(TAX1099Q_V100)
    tax1099s_v100: ClassVar = ListAggregate(TAX1099S_V100)
    tax1099sa_v100: ClassVar = ListAggregate(TAX1099SA_V100)
    tax1099nec_v100: ClassVar = ListAggregate(TAX1099NEC_V100)
    tax1099da_v100: ClassVar = ListAggregate(TAX1099DA_V100)

    @classmethod
    @override
    def validate_args(cls, *args: object, **kwargs: object) -> None:
        # Must contain at least one tax form, or a PDF of one
        forms = [
            a
            for a in args
            if not isinstance(a, (FIDIRECTDEPOSITINFO, TAX1099CONSOLIDATEDSTMTINFO))
        ]
        if not forms:
            mandatory = [
                name
                for name in cls.listaggregates
                if name not in ("fidirectdepositinfo", "tax1099consolidatedstmtinfo")
            ]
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
