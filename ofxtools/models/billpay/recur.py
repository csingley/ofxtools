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


import decimal
from typing import Annotated, final

from ofxtools.models.bank.recur import RECURRINST
from ofxtools.models.base import Aggregate, typed_init
from ofxtools.models.billpay.common import EXTDPAYEE, PMTINFO
from ofxtools.models.i18n import CurrencyCode
from ofxtools.models.wrapperbases import TrnRq, TrnRs
from ofxtools.Types import Length


@final
@typed_init
class RECPMTRQ(Aggregate):
    """OFX Section 12.7.1.1"""

    recurrinst: RECURRINST
    pmtinfo: PMTINFO
    initialamt: decimal.Decimal | None = None
    finalamt: decimal.Decimal | None = None


@final
@typed_init
class RECPMTRS(Aggregate):
    """OFX Section 12.7.1.2"""

    recsrvrtid: Annotated[str, Length(10)]
    payeelstid: Annotated[str, Length(12)]
    curdef: CurrencyCode
    recurrinst: RECURRINST
    pmtinfo: PMTINFO
    initialamt: decimal.Decimal | None = None
    finalamt: decimal.Decimal | None = None
    extdpayee: EXTDPAYEE | None = None


@final
@typed_init
class RECPMTMODRQ(Aggregate):
    """OFX Section 12.7.2.1"""

    recsrvrtid: Annotated[str, Length(10)]
    recurrinst: RECURRINST
    pmtinfo: PMTINFO
    initialamt: decimal.Decimal | None = None
    finalamt: decimal.Decimal | None = None
    modpending: bool


@final
@typed_init
class RECPMTMODRS(Aggregate):
    """OFX Section 12.7.2.1"""

    recsrvrtid: Annotated[str, Length(10)]
    recurrinst: RECURRINST
    pmtinfo: PMTINFO
    initialamt: decimal.Decimal | None = None
    finalamt: decimal.Decimal | None = None
    modpending: bool


@final
@typed_init
class RECPMTCANCRQ(Aggregate):
    """OFX Section 12.7.3.1"""

    recsrvrtid: Annotated[str, Length(10)]
    canpending: bool


@final
@typed_init
class RECPMTCANCRS(Aggregate):
    """OFX Section 12.7.3.2"""

    recsrvrtid: Annotated[str, Length(10)]
    canpending: bool


@final
@typed_init
class RECPMTTRNRQ(TrnRq):
    """OFX Section 12.7.1.1"""

    recpmtrq: RECPMTRQ | None = None
    recpmtmodrq: RECPMTMODRQ | None = None
    recpmtcancrq: RECPMTCANCRQ | None = None

    requiredMutexes = [["recpmtrq", "recpmtmodrq", "recpmtcancrq"]]


@final
@typed_init
class RECPMTTRNRS(TrnRs):
    """OFX Section 12.7.1.2"""

    recpmtrs: RECPMTRS | None = None
    recpmtmodrs: RECPMTMODRS | None = None
    recpmtcancrs: RECPMTCANCRS | None = None

    optionalMutexes = [["recpmtrs", "recpmtmodrs", "recpmtcancrs"]]
