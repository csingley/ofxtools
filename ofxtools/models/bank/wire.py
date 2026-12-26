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


from typing import final

# local imports
from ofxtools.models.bank.stmt import BANKACCTFROM, BANKACCTTO
from ofxtools.models.base import Aggregate
from ofxtools.models.i18n import COUNTRY_CODES, CURRENCY_CODES
from ofxtools.models.wrapperbases import TrnRq, TrnRs
from ofxtools.Types import DateTime, Decimal, OneOf, String, SubAggregate


@final
class WIREBENEFICIARY(Aggregate):
    """OFX section 11.9.1.1.1"""

    name = String(32, required=True)
    bankacctto = SubAggregate(BANKACCTTO, required=True)
    memo = String(255)


@final
class EXTBANKDESC(Aggregate):
    """OFX section 11.9.1.1.2"""

    name = String(32, required=True)
    bankid = String(9, required=True)
    addr1 = String(32, required=True)
    addr2 = String(32)
    addr3 = String(32)
    city = String(32, required=True)
    state = String(5, required=True)
    postalcode = String(11, required=True)
    country = OneOf(*COUNTRY_CODES)
    phone = String(32)


@final
class WIREDESTBANK(Aggregate):
    """OFX section 11.9.1.1.1"""

    extbankdesc = SubAggregate(EXTBANKDESC, required=True)


@final
class WIRERQ(Aggregate):
    """OFX section 11.9.1.1.1"""

    bankacctfrom = SubAggregate(BANKACCTFROM, required=True)
    wirebeneficiary = SubAggregate(WIREBENEFICIARY, required=True)
    wiredestbank = SubAggregate(WIREDESTBANK)
    trnamt = Decimal(required=True)
    dtdue = DateTime()
    payinstruct = String(255)


@final
class WIRERS(Aggregate):
    """OFX section 11.9.1.2"""

    curdef = OneOf(*CURRENCY_CODES, required=True)
    srvrtid = String(10, required=True)
    bankacctfrom = SubAggregate(BANKACCTFROM, required=True)
    wirebeneficiary = SubAggregate(WIREBENEFICIARY, required=True)
    wiredestbank = SubAggregate(WIREDESTBANK)
    trnamt = Decimal(required=True)
    dtdue = DateTime()
    payinstruct = String(255)
    dtxferprj = DateTime()
    dtposted = DateTime()
    fee = Decimal()
    confmsg = String(255)

    optionalMutexes = [["dtxferprj", "dtposted"]]


@final
class WIRECANRQ(Aggregate):
    """OFX section 11.9.2.1"""

    srvrtid = String(10, required=True)


@final
class WIRECANRS(Aggregate):
    """OFX section 11.9.2.2"""

    srvrtid = String(10, required=True)


@final
class WIRETRNRQ(TrnRq):
    """OFX section 11.9.2.1"""

    wirerq = SubAggregate(WIRERQ)
    wirecanrq = SubAggregate(WIRECANRQ)

    requiredMutexes = [["wirerq", "wirecanrq"]]


@final
class WIRETRNRS(TrnRs):
    """OFX section 11.9.2.2"""

    wirers = SubAggregate(WIRERS)
    wirecanrs = SubAggregate(WIRECANRS)

    optionalMutexes = [["wirers", "wirecanrs"]]
