"""
Interbank fund transfers - OFX Section 11.8
"""

from __future__ import annotations

__all__ = [
    "INTERRQ",
    "INTERRS",
    "INTERMODRQ",
    "INTERCANRQ",
    "INTERMODRS",
    "INTERCANRS",
    "INTERTRNRQ",
    "INTERTRNRS",
]


from typing import final

# local imports
from ofxtools.models.bank.xfer import XFERINFO, XFERPRCSTS
from ofxtools.models.base import Aggregate
from ofxtools.models.i18n import CURRENCY_CODES
from ofxtools.models.wrapperbases import TrnRq, TrnRs
from ofxtools.Types import DateTime, OneOf, String, SubAggregate


@final
class INTERRQ(Aggregate):
    """OFX section 11.8.2.1"""

    xferinfo = SubAggregate(XFERINFO, required=True)


@final
class INTERRS(Aggregate):
    """OFX section 11.8.2.2"""

    curdef = OneOf(*CURRENCY_CODES, required=True)
    srvrtid = String(10, required=True)
    xferinfo = SubAggregate(XFERINFO, required=True)
    dtxferprj = DateTime()
    dtposted = DateTime()
    refnum = String(32)
    recsrvrtid = String(10)
    xferprcsts = SubAggregate(XFERPRCSTS)

    optionalMutexes = [["dtxferprj", "dtposted"]]


@final
class INTERMODRQ(Aggregate):
    """OFX section 11.8.3.1"""

    srvrtid = String(10, required=True)
    xferinfo = SubAggregate(XFERINFO, required=True)


@final
class INTERCANRQ(Aggregate):
    """OFX section 11.8.4.1"""

    srvrtid = String(10, required=True)


@final
class INTERMODRS(Aggregate):
    """OFX section 11.8.3.2"""

    srvrtid = String(10, required=True)
    xferinfo = SubAggregate(XFERINFO, required=True)
    xferprcsts = SubAggregate(XFERPRCSTS)


@final
class INTERCANRS(Aggregate):
    """OFX section 11.8.4.2"""

    srvrtid = String(10, required=True)


@final
class INTERTRNRQ(TrnRq):
    """OFX section 11.8.2.1"""

    interrq = SubAggregate(INTERRQ)
    intermodrq = SubAggregate(INTERMODRQ)
    intercanrq = SubAggregate(INTERCANRQ)

    requiredMutexes = [["interrq", "intermodrq", "intercanrq"]]


@final
class INTERTRNRS(TrnRs):
    """OFX section 11.8.2.2"""

    interrs = SubAggregate(INTERRS)
    intermodrs = SubAggregate(INTERMODRS)
    intercanrs = SubAggregate(INTERCANRS)

    optionalMutexes = [["interrs", "intermodrs", "intercanrs"]]
