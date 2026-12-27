"""
Recurring payments - OFX Section 12.7
"""

from __future__ import annotations

__all__ = [
    "RECPMTRQ",
    "RECPMTRS",
    "RECPMTMODRQ",
    "RECPMTMODRS",
    "RECPMTCANCRQ",
    "RECPMTCANCRS",
    "RECPMTTRNRQ",
    "RECPMTTRNRS",
]


from typing import final

from ofxtools.models.bank.recur import RECURRINST
from ofxtools.models.base import Aggregate
from ofxtools.models.billpay.common import EXTDPAYEE, PMTINFO
from ofxtools.models.i18n import CURRENCY_CODES
from ofxtools.models.wrapperbases import TrnRq, TrnRs
from ofxtools.Types import Bool, Decimal, OneOf, String, SubAggregate


@final
class RECPMTRQ(Aggregate):
    """OFX Section 12.7.1.1"""

    recurrinst = SubAggregate(RECURRINST, required=True)
    pmtinfo = SubAggregate(PMTINFO, required=True)
    initialamt = Decimal()
    finalamt = Decimal()


@final
class RECPMTRS(Aggregate):
    """OFX Section 12.7.1.2"""

    recsrvrtid = String(10, required=True)
    payeelstid = String(12, required=True)
    curdef = OneOf(*CURRENCY_CODES, required=True)
    recurrinst = SubAggregate(RECURRINST, required=True)
    pmtinfo = SubAggregate(PMTINFO, required=True)
    initialamt = Decimal()
    finalamt = Decimal()
    extdpayee = SubAggregate(EXTDPAYEE)


@final
class RECPMTMODRQ(Aggregate):
    """OFX Section 12.7.2.1"""

    recsrvrtid = String(10, required=True)
    recurrinst = SubAggregate(RECURRINST, required=True)
    pmtinfo = SubAggregate(PMTINFO, required=True)
    initialamt = Decimal()
    finalamt = Decimal()
    modpending = Bool(required=True)


@final
class RECPMTMODRS(Aggregate):
    """OFX Section 12.7.2.1"""

    recsrvrtid = String(10, required=True)
    recurrinst = SubAggregate(RECURRINST, required=True)
    pmtinfo = SubAggregate(PMTINFO, required=True)
    initialamt = Decimal()
    finalamt = Decimal()
    modpending = Bool(required=True)


@final
class RECPMTCANCRQ(Aggregate):
    """OFX Section 12.7.3.1"""

    recsrvrtid = String(10, required=True)
    canpending = Bool(required=True)


@final
class RECPMTCANCRS(Aggregate):
    """OFX Section 12.7.3.2"""

    recsrvrtid = String(10, required=True)
    canpending = Bool(required=True)


@final
class RECPMTTRNRQ(TrnRq):
    """OFX Section 12.7.1.1"""

    recpmtrq = SubAggregate(RECPMTRQ)
    recpmtmodrq = SubAggregate(RECPMTMODRQ)
    recpmtcancrq = SubAggregate(RECPMTCANCRQ)

    requiredMutexes = [["recpmtrq", "recpmtmodrq", "recpmtcancrq"]]


@final
class RECPMTTRNRS(TrnRs):
    """OFX Section 12.7.1.2"""

    recpmtrs = SubAggregate(RECPMTRS)
    recpmtmodrs = SubAggregate(RECPMTMODRS)
    recpmtcancrs = SubAggregate(RECPMTCANCRS)

    optionalMutexes = [["recpmtrs", "recpmtmodrs", "recpmtcancrs"]]
