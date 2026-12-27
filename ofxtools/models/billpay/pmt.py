"""
Payments Functions - OFX Section 12.6
"""

from __future__ import annotations

__all__ = [
    "PMTRQ",
    "PMTRS",
    "PMTMODRQ",
    "PMTMODRS",
    "PMTCANCRQ",
    "PMTCANCRS",
    "PMTTRNRQ",
    "PMTTRNRS",
    "PMTINQRQ",
    "PMTINQRS",
    "PMTINQTRNRQ",
    "PMTINQTRNRS",
]


from typing import final

from ofxtools.models.base import Aggregate
from ofxtools.models.billpay.common import EXTDPAYEE, PMTINFO, PMTPRCSTS
from ofxtools.models.i18n import CURRENCY_CODES
from ofxtools.models.wrapperbases import TrnRq, TrnRs
from ofxtools.Types import OneOf, String, SubAggregate


@final
class PMTRQ(Aggregate):
    """OFX section 12.6.1.1"""

    pmtinfo = SubAggregate(PMTINFO, required=True)


@final
class PMTRS(Aggregate):
    """OFX section 12.6.1.2"""

    srvrtid = String(10, required=True)
    payeelstid = String(12, required=True)
    curdef = OneOf(*CURRENCY_CODES, required=True)
    pmtinfo = SubAggregate(PMTINFO, required=True)
    extdpayee = SubAggregate(EXTDPAYEE)
    checknum = String(12)
    pmtprcsts = SubAggregate(PMTPRCSTS, required=True)
    recsrvrtid = String(10)


@final
class PMTMODRQ(Aggregate):
    """OFX section 12.6.2.2"""

    srvrtid = String(10, required=True)
    pmtinfo = SubAggregate(PMTINFO, required=True)


@final
class PMTMODRS(Aggregate):
    """OFX section 12.6.2.3"""

    srvrtid = String(10, required=True)
    pmtinfo = SubAggregate(PMTINFO, required=True)
    pmtprcsts = SubAggregate(PMTPRCSTS)


@final
class PMTCANCRQ(Aggregate):
    """OFX section 12.6.3.1"""

    srvrtid = String(10, required=True)


@final
class PMTCANCRS(Aggregate):
    """OFX section 12.6.3.2"""

    srvrtid = String(10, required=True)


@final
class PMTTRNRQ(TrnRq):
    pmtrq = SubAggregate(PMTRQ)
    pmtmodrq = SubAggregate(PMTMODRQ)
    pmtcancrq = SubAggregate(PMTCANCRQ)

    requiredMutexes = [["pmtrq", "pmtmodrq", "pmtcancrq"]]


@final
class PMTTRNRS(TrnRs):
    pmtrs = SubAggregate(PMTRS)
    pmtmodrs = SubAggregate(PMTMODRS)
    pmtcancrs = SubAggregate(PMTCANCRS)

    optionalMutexes = [["pmtrs", "pmtmodrs", "pmtcancrs"]]


@final
class PMTINQRQ(Aggregate):
    """OFX section 12.6.4.1"""

    srvrtid = String(10, required=True)


@final
class PMTINQRS(Aggregate):
    """OFX section 12.6.4.2"""

    srvrtid = String(10, required=True)
    pmtprcsts = SubAggregate(PMTPRCSTS, required=True)
    checknum = String(12)


@final
class PMTINQTRNRQ(TrnRq):
    pmtinqrq = SubAggregate(PMTINQRQ, required=True)


@final
class PMTINQTRNRS(TrnRs):
    pmtinqrs = SubAggregate(PMTINQRS)
