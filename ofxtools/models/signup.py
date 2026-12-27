"""
Activation and Account Information - OFX Section 8
"""

from __future__ import annotations

from typing import TYPE_CHECKING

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
import datetime
import itertools
import operator
from typing import Annotated, ClassVar, Literal, final, get_args

from ofxtools.models.bank import (
    BANKACCTFROM,
    BANKACCTINFO,
    BANKACCTTO,
    CCACCTFROM,
    CCACCTINFO,
    CCACCTTO,
)
from ofxtools.models.base import Aggregate, typed_init
from ofxtools.models.billpay import BPACCTINFO
from ofxtools.models.common import MSGSETCORE, SvcStatus
from ofxtools.models.i18n import CountryCode
from ofxtools.models.invest import INVACCTFROM, INVACCTINFO, INVACCTTO
from ofxtools.models.wrapperbases import SyncRqList, SyncRsList, TrnRq, TrnRs

# local imports
from ofxtools.Types import Length, ListAggregate
from ofxtools.utils import override

# Enums used in aggregate validation
Svc = Literal["BANKSVC", "BPSVC", "INVSVC", "PRESSVC"]
SVCS: tuple[Svc, ...] = get_args(Svc)


@final
@typed_init
class ENROLLRQ(Aggregate):
    """OFX section 8.4.2"""

    firstname: Annotated[str, Length(32)]
    middlename: Annotated[str | None, Length(32)] = None
    lastname: Annotated[str, Length(32)]
    addr1: Annotated[str, Length(32)]
    addr2: Annotated[str | None, Length(32)] = None
    addr3: Annotated[str | None, Length(32)] = None
    city: Annotated[str, Length(32)]
    state: Annotated[str, Length(5)]
    postalcode: Annotated[str, Length(11)]
    country: CountryCode | None = None
    dayphone: Annotated[str | None, Length(32)] = None
    evephone: Annotated[str | None, Length(32)] = None
    email: Annotated[str, Length(80)]
    userid: Annotated[str | None, Length(32)] = None
    taxid: Annotated[str | None, Length(32)] = None
    securityname: Annotated[str | None, Length(32)] = None
    datebirth: datetime.datetime | None = None
    bankacctfrom: BANKACCTFROM | None = None
    ccacctfrom: CCACCTFROM | None = None
    invacctfrom: INVACCTFROM | None = None

    optionalMutexes = [
        ["bankacctfrom", "ccacctfrom"],
        ["bankacctfrom", "invacctfrom"],
        ["ccacctfrom", "invacctfrom"],
    ]


@final
@typed_init
class ENROLLRS(Aggregate):
    """OFX section 8.4.3"""

    temppass: Annotated[str | None, Length(32)] = None
    userid: Annotated[str | None, Length(32)] = None
    dtexpire: datetime.datetime | None = None


@final
@typed_init
class ENROLLTRNRQ(TrnRq):
    """OFX section 8.4.2"""

    enrollrq: ENROLLRQ


@final
@typed_init
class ENROLLTRNRS(TrnRs):
    """OFX section 8.4.3"""

    enrollrs: ENROLLRS | None = None


@final
@typed_init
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

    desc: Annotated[str | None, Length(80)] = None
    phone: Annotated[str | None, Length(32)] = None
    bankacctinfo: ClassVar = ListAggregate(BANKACCTINFO)
    ccacctinfo: ClassVar = ListAggregate(CCACCTINFO)
    bpacctinfo: ClassVar = ListAggregate(BPACCTINFO)
    invacctinfo: ClassVar = ListAggregate(INVACCTINFO)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: BANKACCTINFO | CCACCTINFO | BPACCTINFO | INVACCTINFO,
            desc: str | None = None,
            phone: str | None = None,
        ) -> None: ...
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
@typed_init
class ACCTINFORQ(Aggregate):
    """OFX section 8.5.1"""

    dtacctup: datetime.datetime


@final
@typed_init
class ACCTINFORS(Aggregate[ACCTINFO]):
    """OFX section 8.5.2"""

    dtacctup: datetime.datetime
    acctinfo: ClassVar = ListAggregate(ACCTINFO)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: ACCTINFO,
            dtacctup: datetime.datetime,
        ) -> None: ...

    @override
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} dtacctup='{self.dtacctup}' len={len(self)}>"


@final
@typed_init
class ACCTINFOTRNRQ(TrnRq):
    """OFX section 8.5"""

    acctinforq: ACCTINFORQ


@final
@typed_init
class ACCTINFOTRNRS(TrnRs):
    """OFX section 8.5.2"""

    acctinfors: ACCTINFORS | None = None


@final
@typed_init
class SVCADD(Aggregate):
    """OFX section 8.6.1.1"""

    bankacctto: BANKACCTTO | None = None
    ccacctto: CCACCTTO | None = None
    invacctto: INVACCTTO | None = None

    requiredMutexes = [["bankacctto", "ccacctto", "invacctto"]]


@final
@typed_init
class SVCCHG(Aggregate):
    """OFX section 8.6.1.2"""

    bankacctfrom: BANKACCTFROM | None = None
    ccacctfrom: CCACCTFROM | None = None
    invacctfrom: INVACCTFROM | None = None
    bankacctto: BANKACCTTO | None = None
    ccacctto: CCACCTTO | None = None
    invacctto: INVACCTTO | None = None

    requiredMutexes = [
        ["bankacctfrom", "ccacctfrom", "invacctfrom"],
        ["bankacctto", "ccacctto", "invacctto"],
    ]


@final
@typed_init
class SVCDEL(Aggregate):
    """OFX section 8.6.1.1"""

    bankacctfrom: BANKACCTFROM | None = None
    ccacctfrom: CCACCTFROM | None = None
    invacctfrom: INVACCTFROM | None = None

    requiredMutexes = [["bankacctfrom", "ccacctfrom", "invacctfrom"]]


@final
@typed_init
class ACCTRQ(Aggregate):
    """OFX section 8.6.1"""

    svcadd: SVCADD | None = None
    svcchg: SVCCHG | None = None
    svcdel: SVCDEL | None = None
    svc: Svc

    requiredMutexes = [["svcadd", "svcchg", "svcdel"]]


@final
@typed_init
class ACCTRS(Aggregate):
    """OFX section 8.6.2"""

    svcadd: SVCADD | None = None
    svcchg: SVCCHG | None = None
    svcdel: SVCDEL | None = None
    svc: Svc
    svcstatus: SvcStatus

    requiredMutexes = [["svcadd", "svcchg", "svcdel"]]


@final
@typed_init
class ACCTTRNRQ(TrnRq):
    """OFX section 8.6.1"""

    acctrq: ACCTRQ


@final
@typed_init
class ACCTTRNRS(TrnRs):
    """OFX section 8.6.2"""

    acctrs: ACCTRS | None = None


@final
@typed_init
class ACCTSYNCRQ(SyncRqList[ACCTTRNRQ]):
    """OFX section 8.6.4.1"""

    accttrnrq: ClassVar = ListAggregate(ACCTTRNRQ)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: ACCTTRNRQ,
            token: str | None = None,
            tokenonly: bool | None = None,
            refresh: bool | None = None,
            rejectifmissing: bool,
        ) -> None: ...


@final
@typed_init
class ACCTSYNCRS(SyncRsList[ACCTTRNRS]):
    """OFX section 8.6.4.2"""

    accttrnrs: ClassVar = ListAggregate(ACCTTRNRS)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: ACCTTRNRS,
            token: str,
            lostsync: bool | None = None,
        ) -> None: ...


@final
@typed_init
class CHGUSERINFORQ(Aggregate):
    """OFX section 8.7.1"""

    firstname: Annotated[str | None, Length(32)] = None
    middlename: Annotated[str | None, Length(32)] = None
    lastname: Annotated[str | None, Length(32)] = None
    addr1: Annotated[str | None, Length(32)] = None
    addr2: Annotated[str | None, Length(32)] = None
    addr3: Annotated[str | None, Length(32)] = None
    city: Annotated[str | None, Length(32)] = None
    state: Annotated[str | None, Length(5)] = None
    postalcode: Annotated[str | None, Length(11)] = None
    country: CountryCode | None = None
    dayphone: Annotated[str | None, Length(32)] = None
    evephone: Annotated[str | None, Length(32)] = None
    email: Annotated[str | None, Length(80)] = None


@final
@typed_init
class CHGUSERINFORS(Aggregate):
    """OFX section 8.7.2"""

    firstname: Annotated[str | None, Length(32)] = None
    middlename: Annotated[str | None, Length(32)] = None
    lastname: Annotated[str | None, Length(32)] = None
    addr1: Annotated[str | None, Length(32)] = None
    addr2: Annotated[str | None, Length(32)] = None
    addr3: Annotated[str | None, Length(32)] = None
    city: Annotated[str | None, Length(32)] = None
    state: Annotated[str | None, Length(5)] = None
    postalcode: Annotated[str | None, Length(11)] = None
    country: CountryCode | None = None
    dayphone: Annotated[str | None, Length(32)] = None
    evephone: Annotated[str | None, Length(32)] = None
    email: Annotated[str | None, Length(80)] = None
    dtinfochg: datetime.datetime


@final
@typed_init
class CHGUSERINFOTRNRQ(TrnRq):
    """OFX section 8.7"""

    chguserinforq: CHGUSERINFORQ


@final
@typed_init
class CHGUSERINFOTRNRS(TrnRs):
    """OFX section 8.7"""

    chguserinfors: CHGUSERINFORS | None = None


@final
@typed_init
class CHGUSERINFOSYNCRQ(SyncRqList[CHGUSERINFOTRNRQ]):
    """OFX section 8.7.4.1"""

    chguserinfotrnrq: ClassVar = ListAggregate(CHGUSERINFOTRNRQ)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: CHGUSERINFOTRNRQ,
            token: str | None = None,
            tokenonly: bool | None = None,
            refresh: bool | None = None,
            rejectifmissing: bool,
        ) -> None: ...


@final
@typed_init
class CHGUSERINFOSYNCRS(SyncRsList[CHGUSERINFOTRNRS]):
    """OFX section 8.7.4.2"""

    chguserinfotrnrs: ClassVar = ListAggregate(CHGUSERINFOTRNRS)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: CHGUSERINFOTRNRS,
            token: str,
            lostsync: bool | None = None,
        ) -> None: ...


@final
@typed_init
class SIGNUPMSGSRQV1(
    Aggregate[ENROLLTRNRQ | ACCTINFOTRNRQ | ACCTTRNRQ | CHGUSERINFOTRNRQ]
):
    """OFX section 8.1"""

    enrolltrnrq: ClassVar = ListAggregate(ENROLLTRNRQ)
    acctinfotrnrq: ClassVar = ListAggregate(ACCTINFOTRNRQ)
    accttrnrq: ClassVar = ListAggregate(ACCTTRNRQ)
    chguserinfotrnrq: ClassVar = ListAggregate(CHGUSERINFOTRNRQ)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: ENROLLTRNRQ | ACCTINFOTRNRQ | ACCTTRNRQ | CHGUSERINFOTRNRQ,
        ) -> None: ...


@final
@typed_init
class SIGNUPMSGSRSV1(
    Aggregate[ENROLLTRNRS | ACCTINFOTRNRS | ACCTTRNRS | CHGUSERINFOTRNRS]
):
    """OFX section 8.1"""

    enrolltrnrs: ClassVar = ListAggregate(ENROLLTRNRS)
    acctinfotrnrs: ClassVar = ListAggregate(ACCTINFOTRNRS)
    accttrnrs: ClassVar = ListAggregate(ACCTTRNRS)
    chguserinfotrnrs: ClassVar = ListAggregate(CHGUSERINFOTRNRS)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: ENROLLTRNRS | ACCTINFOTRNRS | ACCTTRNRS | CHGUSERINFOTRNRS,
        ) -> None: ...


@final
@typed_init
class CLIENTENROLL(Aggregate):
    """OFX section 8.8"""

    acctrequired: bool


@final
@typed_init
class WEBENROLL(Aggregate):
    """OFX section 8.8"""

    url: Annotated[str, Length(255)]


@final
@typed_init
class OTHERENROLL(Aggregate):
    """OFX section 8.8"""

    message: Annotated[str, Length(80)]


@final
@typed_init
class SIGNUPMSGSETV1(Aggregate):
    """OFX section 8.8"""

    msgsetcore: MSGSETCORE
    clientenroll: CLIENTENROLL | None = None
    webenroll: WEBENROLL | None = None
    otherenroll: OTHERENROLL | None = None
    chguserinfo: bool
    availaccts: bool
    clientactreq: bool

    optionalMutexes = [
        ["clientenroll", "webenroll"],
        ["clientenroll", "otherenroll"],
        ["webenroll", "otherenroll"],
    ]


@final
@typed_init
class SIGNUPMSGSET(Aggregate):
    """OFX section 8.8"""

    signupmsgsetv1: SIGNUPMSGSETV1
