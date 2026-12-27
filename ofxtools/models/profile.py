"""FI Profile - OFX Section 7"""

from __future__ import annotations

from typing import TYPE_CHECKING

__all__ = [
    "SIGNONINFO",
    "SIGNONINFOLIST",
    "PROFRQ",
    "PROFRS",
    "PROFTRNRQ",
    "PROFTRNRS",
    "PROFMSGSRQV1",
    "PROFMSGSRSV1",
    "PROFMSGSETV1",
    "PROFMSGSET",
    "MSGSETLIST",
]


import datetime
from typing import Annotated, ClassVar, Literal, final

# local imports
from ofxtools.models.bank.msgsets import (
    BANKMSGSET,
    CREDITCARDMSGSET,
    INTERXFERMSGSET,
    WIREXFERMSGSET,
)
from ofxtools.models.base import Aggregate, typed_init
from ofxtools.models.billpay.msgsets import BILLPAYMSGSET
from ofxtools.models.common import MSGSETCORE
from ofxtools.models.email import EMAILMSGSET
from ofxtools.models.i18n import CountryCode
from ofxtools.models.invest.msgsets import INVSTMTMSGSET, SECLISTMSGSET
from ofxtools.models.signon import SIGNONMSGSET
from ofxtools.models.signup import SIGNUPMSGSET
from ofxtools.models.tax1099 import TAX1099MSGSET
from ofxtools.models.wrapperbases import TrnRq, TrnRs
from ofxtools.Types import (
    Length,
    ListAggregate,
    Unsupported,
)
from ofxtools.utils import override


@final
@typed_init
class PROFMSGSETV1(Aggregate):
    """OFX section 7.3"""

    msgsetcore: MSGSETCORE


@final
@typed_init
class PROFMSGSET(Aggregate):
    """OFX section 7.3"""

    profmsgsetv1: PROFMSGSETV1


@final
@typed_init
class MSGSETLIST(
    Aggregate[
        SIGNONMSGSET
        | SIGNUPMSGSET
        | BANKMSGSET
        | CREDITCARDMSGSET
        | INVSTMTMSGSET
        | INTERXFERMSGSET
        | WIREXFERMSGSET
        | BILLPAYMSGSET
        | EMAILMSGSET
        | SECLISTMSGSET
        | PROFMSGSET
        | TAX1099MSGSET
    ]
):
    """OFX section 7.2"""

    signonmsgset: ClassVar = ListAggregate(SIGNONMSGSET)
    signupmsgset: ClassVar = ListAggregate(SIGNUPMSGSET)
    bankmsgset: ClassVar = ListAggregate(BANKMSGSET)
    creditcardmsgset: ClassVar = ListAggregate(CREDITCARDMSGSET)
    invstmtmsgset: ClassVar = ListAggregate(INVSTMTMSGSET)
    interxfermsgset: ClassVar = ListAggregate(INTERXFERMSGSET)
    wirexfermsgset: ClassVar = ListAggregate(WIREXFERMSGSET)
    billpaymsgset: ClassVar = ListAggregate(BILLPAYMSGSET)
    emailmsgset: ClassVar = ListAggregate(EMAILMSGSET)
    seclistmsgset: ClassVar = ListAggregate(SECLISTMSGSET)
    #  presdirmsgset = ListAggregate(PRESDIRMSGSET)
    presdirmsgset: ClassVar = Unsupported()
    #  presdlvmsgset = ListAggregate(PRESDLVMSGSET)
    presdlvmsgset: ClassVar = Unsupported()
    profmsgset: ClassVar = ListAggregate(PROFMSGSET)
    tax1099msgset: ClassVar = ListAggregate(TAX1099MSGSET)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: SIGNONMSGSET
            | SIGNUPMSGSET
            | BANKMSGSET
            | CREDITCARDMSGSET
            | INVSTMTMSGSET
            | INTERXFERMSGSET
            | WIREXFERMSGSET
            | BILLPAYMSGSET
            | EMAILMSGSET
            | SECLISTMSGSET
            | PROFMSGSET
            | TAX1099MSGSET,
        ) -> None: ...

    @classmethod
    @override
    def validate_args(cls, *args: object, **kwargs: object) -> None:
        #  "[MSGSETLIST contents] One or more message set aggregates"
        if len(args) == 0:
            raise ValueError(f"{cls.__name__} must contain at least one item")

        super().validate_args(*args, **kwargs)


@final
@typed_init
class SIGNONINFO(Aggregate):
    """OFX section 7.2.2"""

    signonrealm: Annotated[str, Length(32)]
    min: int
    max: int
    chartype: Literal["ALPHAONLY", "NUMERICONLY", "ALPHAORNUMERIC", "ALPHAANDNUMERIC"]
    casesen: bool
    special: bool
    spaces: bool
    pinch: bool
    chgpinfirst: bool | None = None
    usercred1label: Annotated[str | None, Length(64)] = None
    usercred2label: Annotated[str | None, Length(64)] = None
    clientuidreq: bool | None = None
    authtokenfirst: bool | None = None
    authtokenlabel: Annotated[str | None, Length(64)] = None
    authtokeninfourl: Annotated[str | None, Length(255)] = None
    mfachallengesupt: bool | None = None
    mfachallengefirst: bool | None = None
    accesstokenreq: bool | None = None


@final
@typed_init
class SIGNONINFOLIST(Aggregate[SIGNONINFO]):
    """OFX section 7.2"""

    signoninfo: ClassVar = ListAggregate(SIGNONINFO)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: SIGNONINFO,
        ) -> None: ...


@final
@typed_init
class PROFRQ(Aggregate):
    """OFX section 7.1.5"""

    clientrouting: Literal["NONE", "SERVICE", "MSGSET"]
    dtprofup: datetime.datetime


@final
@typed_init
class PROFRS(Aggregate):
    """OFX section 7.2"""

    msgsetlist: MSGSETLIST
    signoninfolist: SIGNONINFOLIST
    dtprofup: datetime.datetime
    finame: Annotated[str, Length(32)]
    addr1: Annotated[str, Length(32)]
    addr2: Annotated[str | None, Length(32)] = None
    addr3: Annotated[str | None, Length(32)] = None
    city: Annotated[str, Length(32)]
    state: Annotated[str, Length(5)]
    postalcode: Annotated[str, Length(11)]
    country: CountryCode
    csphone: Annotated[str | None, Length(32)] = None
    tsphone: Annotated[str | None, Length(32)] = None
    faxphone: Annotated[str | None, Length(32)] = None
    url: Annotated[str | None, Length(255)] = None
    email: Annotated[str | None, Length(80)] = None


@final
@typed_init
class PROFTRNRQ(TrnRq):
    """OFX section 7.1.5"""

    profrq: PROFRQ


@final
@typed_init
class PROFTRNRS(TrnRs):
    """OFX section 7.2"""

    profrs: PROFRS | None = None

    @property
    def profile(self) -> PROFRS | None:
        return self.profrs


@final
@typed_init
class PROFMSGSRQV1(Aggregate[PROFTRNRQ]):
    proftrnrq: ClassVar = ListAggregate(PROFTRNRQ)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: PROFTRNRQ,
        ) -> None: ...


@final
@typed_init
class PROFMSGSRSV1(Aggregate[PROFTRNRS]):
    proftrnrs: ClassVar = ListAggregate(PROFTRNRS)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: PROFTRNRS,
        ) -> None: ...
