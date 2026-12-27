"""
Wire fund transfers - OFX Section 11.9
"""

from __future__ import annotations

__all__ = [
    "WIREBENEFICIARY",
    "EXTBANKDESC",
    "WIREDESTBANK",
    "WIRERQ",
    "WIRERS",
    "WIRECANRQ",
    "WIRECANRS",
    "WIRETRNRQ",
    "WIRETRNRS",
]


import datetime
import decimal
from typing import Annotated, final

# local imports
from ofxtools.models.bank.stmt import BANKACCTFROM, BANKACCTTO
from ofxtools.models.base import Aggregate, typed_init
from ofxtools.models.i18n import CountryCode, CurrencyCode
from ofxtools.models.wrapperbases import TrnRq, TrnRs
from ofxtools.Types import Length


@final
@typed_init
class WIREBENEFICIARY(Aggregate):
    """OFX section 11.9.1.1.1"""

    name: Annotated[str, Length(32)]
    bankacctto: BANKACCTTO
    memo: Annotated[str | None, Length(255)] = None


@final
@typed_init
class EXTBANKDESC(Aggregate):
    """OFX section 11.9.1.1.2"""

    name: Annotated[str, Length(32)]
    bankid: Annotated[str, Length(9)]
    addr1: Annotated[str, Length(32)]
    addr2: Annotated[str | None, Length(32)] = None
    addr3: Annotated[str | None, Length(32)] = None
    city: Annotated[str, Length(32)]
    state: Annotated[str, Length(5)]
    postalcode: Annotated[str, Length(11)]
    country: CountryCode | None = None
    phone: Annotated[str | None, Length(32)] = None


@final
@typed_init
class WIREDESTBANK(Aggregate):
    """OFX section 11.9.1.1.1"""

    extbankdesc: EXTBANKDESC


@final
@typed_init
class WIRERQ(Aggregate):
    """OFX section 11.9.1.1.1"""

    bankacctfrom: BANKACCTFROM
    wirebeneficiary: WIREBENEFICIARY
    wiredestbank: WIREDESTBANK | None = None
    trnamt: decimal.Decimal
    dtdue: datetime.datetime | None = None
    payinstruct: Annotated[str | None, Length(255)] = None


@final
@typed_init
class WIRERS(Aggregate):
    """OFX section 11.9.1.2"""

    curdef: CurrencyCode
    srvrtid: Annotated[str, Length(10)]
    bankacctfrom: BANKACCTFROM
    wirebeneficiary: WIREBENEFICIARY
    wiredestbank: WIREDESTBANK | None = None
    trnamt: decimal.Decimal
    dtdue: datetime.datetime | None = None
    payinstruct: Annotated[str | None, Length(255)] = None
    dtxferprj: datetime.datetime | None = None
    dtposted: datetime.datetime | None = None
    fee: decimal.Decimal | None = None
    confmsg: Annotated[str | None, Length(255)] = None

    optionalMutexes = [["dtxferprj", "dtposted"]]


@final
@typed_init
class WIRECANRQ(Aggregate):
    """OFX section 11.9.2.1"""

    srvrtid: Annotated[str, Length(10)]


@final
@typed_init
class WIRECANRS(Aggregate):
    """OFX section 11.9.2.2"""

    srvrtid: Annotated[str, Length(10)]


@final
@typed_init
class WIRETRNRQ(TrnRq):
    """OFX section 11.9.2.1"""

    wirerq: WIRERQ | None = None
    wirecanrq: WIRECANRQ | None = None

    requiredMutexes = [["wirerq", "wirecanrq"]]


@final
@typed_init
class WIRETRNRS(TrnRs):
    """OFX section 11.9.2.2"""

    wirers: WIRERS | None = None
    wirecanrs: WIRECANRS | None = None

    optionalMutexes = [["wirers", "wirecanrs"]]
