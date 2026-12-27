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


from typing import Annotated, final

from ofxtools.models.base import Aggregate, typed_init
from ofxtools.models.billpay.common import EXTDPAYEE, PMTINFO, PMTPRCSTS
from ofxtools.models.i18n import CurrencyCode
from ofxtools.models.wrapperbases import TrnRq, TrnRs
from ofxtools.Types import Length


@final
@typed_init
class PMTRQ(Aggregate):
    """OFX section 12.6.1.1"""

    pmtinfo: PMTINFO


@final
@typed_init
class PMTRS(Aggregate):
    """OFX section 12.6.1.2"""

    srvrtid: Annotated[str, Length(10)]
    payeelstid: Annotated[str, Length(12)]
    curdef: CurrencyCode
    pmtinfo: PMTINFO
    extdpayee: EXTDPAYEE | None = None
    checknum: Annotated[str | None, Length(12)] = None
    pmtprcsts: PMTPRCSTS
    recsrvrtid: Annotated[str | None, Length(10)] = None


@final
@typed_init
class PMTMODRQ(Aggregate):
    """OFX section 12.6.2.2"""

    srvrtid: Annotated[str, Length(10)]
    pmtinfo: PMTINFO


@final
@typed_init
class PMTMODRS(Aggregate):
    """OFX section 12.6.2.3"""

    srvrtid: Annotated[str, Length(10)]
    pmtinfo: PMTINFO
    pmtprcsts: PMTPRCSTS | None = None


@final
@typed_init
class PMTCANCRQ(Aggregate):
    """OFX section 12.6.3.1"""

    srvrtid: Annotated[str, Length(10)]


@final
@typed_init
class PMTCANCRS(Aggregate):
    """OFX section 12.6.3.2"""

    srvrtid: Annotated[str, Length(10)]


@final
@typed_init
class PMTTRNRQ(TrnRq):
    pmtrq: PMTRQ | None = None
    pmtmodrq: PMTMODRQ | None = None
    pmtcancrq: PMTCANCRQ | None = None

    requiredMutexes = [["pmtrq", "pmtmodrq", "pmtcancrq"]]


@final
@typed_init
class PMTTRNRS(TrnRs):
    pmtrs: PMTRS | None = None
    pmtmodrs: PMTMODRS | None = None
    pmtcancrs: PMTCANCRS | None = None

    optionalMutexes = [["pmtrs", "pmtmodrs", "pmtcancrs"]]


@final
@typed_init
class PMTINQRQ(Aggregate):
    """OFX section 12.6.4.1"""

    srvrtid: Annotated[str, Length(10)]


@final
@typed_init
class PMTINQRS(Aggregate):
    """OFX section 12.6.4.2"""

    srvrtid: Annotated[str, Length(10)]
    pmtprcsts: PMTPRCSTS
    checknum: Annotated[str | None, Length(12)] = None


@final
@typed_init
class PMTINQTRNRQ(TrnRq):
    pmtinqrq: PMTINQRQ


@final
@typed_init
class PMTINQTRNRS(TrnRs):
    pmtinqrs: PMTINQRS | None = None
