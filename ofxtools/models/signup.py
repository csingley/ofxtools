"""
Activation and Account Information - OFX Section 8
"""

from __future__ import annotations

__all__ = [
    "ENROLLRQ",
    "ENROLLRS",
    "ENROLLTRNRQ",
    "ENROLLTRNRS",
    "ACCTINFO",
    "ACCTINFORQ",
    "ACCTINFORS",
    "ACCTINFOTRNRQ",
    "ACCTINFOTRNRS",
    "SVCADD",
    "SVCCHG",
    "SVCDEL",
    "ACCTRQ",
    "ACCTRS",
    "ACCTTRNRQ",
    "ACCTTRNRS",
    "ACCTSYNCRQ",
    "ACCTSYNCRS",
    "CHGUSERINFORQ",
    "CHGUSERINFORS",
    "CHGUSERINFOTRNRQ",
    "CHGUSERINFOTRNRS",
    "CHGUSERINFOSYNCRQ",
    "CHGUSERINFOSYNCRS",
    "SIGNUPMSGSRQV1",
    "SIGNUPMSGSRSV1",
    "CLIENTENROLL",
    "WEBENROLL",
    "OTHERENROLL",
    "SIGNUPMSGSETV1",
    "SIGNUPMSGSET",
]


# stdlib imports
import itertools
import operator
from typing import final

from ofxtools.models.bank import (
    BANKACCTFROM,
    BANKACCTINFO,
    BANKACCTTO,
    CCACCTFROM,
    CCACCTINFO,
    CCACCTTO,
)
from ofxtools.models.base import Aggregate
from ofxtools.models.billpay import BPACCTINFO
from ofxtools.models.common import MSGSETCORE, SVCSTATUSES
from ofxtools.models.i18n import COUNTRY_CODES
from ofxtools.models.invest import INVACCTFROM, INVACCTINFO, INVACCTTO
from ofxtools.models.wrapperbases import SyncRqList, SyncRsList, TrnRq, TrnRs

# local imports
from ofxtools.Types import Bool, DateTime, ListAggregate, OneOf, String, SubAggregate
from ofxtools.utils import override

# Enums used in aggregate validation
SVCS = ("BANKSVC", "BPSVC", "INVSVC", "PRESSVC")


@final
class ENROLLRQ(Aggregate):
    """OFX section 8.4.2"""

    firstname = String(32, required=True)
    middlename = String(32)
    lastname = String(32, required=True)
    addr1 = String(32, required=True)
    addr2 = String(32)
    addr3 = String(32)
    city = String(32, required=True)
    state = String(5, required=True)
    postalcode = String(11, required=True)
    country = OneOf(*COUNTRY_CODES)
    dayphone = String(32)
    evephone = String(32)
    email = String(80, required=True)
    userid = String(32)
    taxid = String(32)
    securityname = String(32)
    datebirth = DateTime()
    bankacctfrom = SubAggregate(BANKACCTFROM)
    ccacctfrom = SubAggregate(CCACCTFROM)
    invacctfrom = SubAggregate(INVACCTFROM)

    optionalMutexes = [
        ["bankacctfrom", "ccacctfrom"],
        ["bankacctfrom", "invacctfrom"],
        ["ccacctfrom", "invacctfrom"],
    ]


@final
class ENROLLRS(Aggregate):
    """OFX section 8.4.3"""

    temppass = String(32)
    userid = String(32)
    dtexpire = DateTime()


@final
class ENROLLTRNRQ(TrnRq):
    """OFX section 8.4.2"""

    enrollrq = SubAggregate(ENROLLRQ, required=True)


@final
class ENROLLTRNRS(TrnRs):
    """OFX section 8.4.3"""

    enrollrs = SubAggregate(ENROLLRS)


@final
class ACCTINFO(Aggregate[BANKACCTINFO | CCACCTINFO | BPACCTINFO | INVACCTINFO]):
    """
    OFX section 8.5.3

    The text description is a little ambiguous.  Here's what the schema says:
    <xsd:sequence>
        <xsd:element name="DESC" type="ofx:ShortMessageType" minOccurs="0"/>
        <xsd:element name="PHONE" type="ofx:PhoneType" minOccurs="0"/>
        <xsd:sequence maxOccurs="unbounded">
            <xsd:choice>
                <xsd:element name="BANKACCTINFO" type="ofx:BankAccountInfo"/>
                <xsd:element name="CCACCTINFO" type="ofx:CreditCardAccountInfo"/>
                <xsd:element name="BPACCTINFO" type="ofx:BillPaymentAccountInfo"/>
                <xsd:element name="INVACCTINFO" type="ofx:InvestmentAccountInfo"/>
                <xsd:element name="PRESACCTINFO" type="ofx:PresentmentAccountInfo"/>
            </xsd:choice>
        </xsd:sequence>
    </xsd:sequence>
    """

    desc = String(80)
    phone = String(32)
    bankacctinfo = ListAggregate(BANKACCTINFO)
    ccacctinfo = ListAggregate(CCACCTINFO)
    bpacctinfo = ListAggregate(BPACCTINFO)
    invacctinfo = ListAggregate(INVACCTINFO)
    #  presacctinfo = ListAggregate(PRESACCTINFO)

    @classmethod
    @override
    def validate_args(cls, *args: object, **kwargs: object) -> None:
        # Must contain at least one <xxxACCTINFO>
        if len(args) == 0:
            raise ValueError(
                f"{cls.__name__} must contain at least one of {list(cls.listaggregates)}"
            )

        #  For a given service xxx, there can be at most one <xxxACCTINFO>
        #  returned. For example, you cannot return two <BANKACCTINFO>
        #  aggregates.
        sortKey = operator.attrgetter("__class__.__name__")
        args_copy = sorted(args, key=sortKey)
        for tag, group in itertools.groupby(args_copy, key=sortKey):
            if len(list(group)) > 1:
                raise ValueError(f"{cls.__name__} contains multiple {tag} aggregates")

        super().validate_args(*args, **kwargs)

    @override
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} desc='{self.desc}' phone='{self.phone}' len={len(self)}>"


@final
class ACCTINFORQ(Aggregate):
    """OFX section 8.5.1"""

    dtacctup = DateTime(required=True)


@final
class ACCTINFORS(Aggregate[ACCTINFO]):
    """OFX section 8.5.2"""

    dtacctup = DateTime(required=True)
    acctinfo = ListAggregate(ACCTINFO)

    @override
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} dtacctup='{self.dtacctup}' len={len(self)}>"


@final
class ACCTINFOTRNRQ(TrnRq):
    """OFX section 8.5"""

    acctinforq = SubAggregate(ACCTINFORQ, required=True)


@final
class ACCTINFOTRNRS(TrnRs):
    """OFX section 8.5.2"""

    acctinfors = SubAggregate(ACCTINFORS)


@final
class SVCADD(Aggregate):
    """OFX section 8.6.1.1"""

    bankacctto = SubAggregate(BANKACCTTO)
    ccacctto = SubAggregate(CCACCTTO)
    invacctto = SubAggregate(INVACCTTO)

    requiredMutexes = [["bankacctto", "ccacctto", "invacctto"]]


@final
class SVCCHG(Aggregate):
    """OFX section 8.6.1.2"""

    bankacctfrom = SubAggregate(BANKACCTFROM)
    ccacctfrom = SubAggregate(CCACCTFROM)
    invacctfrom = SubAggregate(INVACCTFROM)
    bankacctto = SubAggregate(BANKACCTTO)
    ccacctto = SubAggregate(CCACCTTO)
    invacctto = SubAggregate(INVACCTTO)

    requiredMutexes = [
        ["bankacctfrom", "ccacctfrom", "invacctfrom"],
        ["bankacctto", "ccacctto", "invacctto"],
    ]


@final
class SVCDEL(Aggregate):
    """OFX section 8.6.1.1"""

    bankacctfrom = SubAggregate(BANKACCTFROM)
    ccacctfrom = SubAggregate(CCACCTFROM)
    invacctfrom = SubAggregate(INVACCTFROM)

    requiredMutexes = [["bankacctfrom", "ccacctfrom", "invacctfrom"]]


@final
class ACCTRQ(Aggregate):
    """OFX section 8.6.1"""

    svcadd = SubAggregate(SVCADD)
    svcchg = SubAggregate(SVCCHG)
    svcdel = SubAggregate(SVCDEL)
    svc = OneOf(*SVCS, required=True)

    requiredMutexes = [["svcadd", "svcchg", "svcdel"]]


@final
class ACCTRS(Aggregate):
    """OFX section 8.6.2"""

    svcadd = SubAggregate(SVCADD)
    svcchg = SubAggregate(SVCCHG)
    svcdel = SubAggregate(SVCDEL)
    svc = OneOf(*SVCS, required=True)
    svcstatus = OneOf(*SVCSTATUSES, required=True)

    requiredMutexes = [["svcadd", "svcchg", "svcdel"]]


@final
class ACCTTRNRQ(TrnRq):
    """OFX section 8.6.1"""

    acctrq = SubAggregate(ACCTRQ, required=True)


@final
class ACCTTRNRS(TrnRs):
    """OFX section 8.6.2"""

    acctrs = SubAggregate(ACCTRS)


@final
class ACCTSYNCRQ(SyncRqList[ACCTTRNRQ]):
    """OFX section 8.6.4.1"""

    accttrnrq = ListAggregate(ACCTTRNRQ)


@final
class ACCTSYNCRS(SyncRsList[ACCTTRNRS]):
    """OFX section 8.6.4.2"""

    accttrnrs = ListAggregate(ACCTTRNRS)


@final
class CHGUSERINFORQ(Aggregate):
    """OFX section 8.7.1"""

    firstname = String(32)
    middlename = String(32)
    lastname = String(32)
    addr1 = String(32)
    addr2 = String(32)
    addr3 = String(32)
    city = String(32)
    state = String(5)
    postalcode = String(11)
    country = OneOf(*COUNTRY_CODES)
    dayphone = String(32)
    evephone = String(32)
    email = String(80)


@final
class CHGUSERINFORS(Aggregate):
    """OFX section 8.7.2"""

    firstname = String(32)
    middlename = String(32)
    lastname = String(32)
    addr1 = String(32)
    addr2 = String(32)
    addr3 = String(32)
    city = String(32)
    state = String(5)
    postalcode = String(11)
    country = OneOf(*COUNTRY_CODES)
    dayphone = String(32)
    evephone = String(32)
    email = String(80)
    dtinfochg = DateTime(required=True)


@final
class CHGUSERINFOTRNRQ(TrnRq):
    """OFX section 8.7"""

    chguserinforq = SubAggregate(CHGUSERINFORQ, required=True)


@final
class CHGUSERINFOTRNRS(TrnRs):
    """OFX section 8.7"""

    chguserinfors = SubAggregate(CHGUSERINFORS)


@final
class CHGUSERINFOSYNCRQ(SyncRqList[CHGUSERINFOTRNRQ]):
    """OFX section 8.7.4.1"""

    chguserinfotrnrq = ListAggregate(CHGUSERINFOTRNRQ)


@final
class CHGUSERINFOSYNCRS(SyncRsList[CHGUSERINFOTRNRS]):
    """OFX section 8.7.4.2"""

    chguserinfotrnrs = ListAggregate(CHGUSERINFOTRNRS)


@final
class SIGNUPMSGSRQV1(
    Aggregate[ENROLLTRNRQ | ACCTINFOTRNRQ | ACCTTRNRQ | CHGUSERINFOTRNRQ]
):
    """OFX section 8.1"""

    enrolltrnrq = ListAggregate(ENROLLTRNRQ)
    acctinfotrnrq = ListAggregate(ACCTINFOTRNRQ)
    accttrnrq = ListAggregate(ACCTTRNRQ)
    chguserinfotrnrq = ListAggregate(CHGUSERINFOTRNRQ)


@final
class SIGNUPMSGSRSV1(
    Aggregate[ENROLLTRNRS | ACCTINFOTRNRS | ACCTTRNRS | CHGUSERINFOTRNRS]
):
    """OFX section 8.1"""

    enrolltrnrs = ListAggregate(ENROLLTRNRS)
    acctinfotrnrs = ListAggregate(ACCTINFOTRNRS)
    accttrnrs = ListAggregate(ACCTTRNRS)
    chguserinfotrnrs = ListAggregate(CHGUSERINFOTRNRS)


@final
class CLIENTENROLL(Aggregate):
    """OFX section 8.8"""

    acctrequired = Bool(required=True)


@final
class WEBENROLL(Aggregate):
    """OFX section 8.8"""

    url = String(255, required=True)


@final
class OTHERENROLL(Aggregate):
    """OFX section 8.8"""

    message = String(80, required=True)


@final
class SIGNUPMSGSETV1(Aggregate):
    """OFX section 8.8"""

    msgsetcore = SubAggregate(MSGSETCORE, required=True)
    clientenroll = SubAggregate(CLIENTENROLL)
    webenroll = SubAggregate(WEBENROLL)
    otherenroll = SubAggregate(OTHERENROLL)
    chguserinfo = Bool(required=True)
    availaccts = Bool(required=True)
    clientactreq = Bool(required=True)

    optionalMutexes = [
        ["clientenroll", "webenroll"],
        ["clientenroll", "otherenroll"],
        ["webenroll", "otherenroll"],
    ]


@final
class SIGNUPMSGSET(Aggregate):
    """OFX section 8.8"""

    signupmsgsetv1 = SubAggregate(SIGNUPMSGSETV1, required=True)
