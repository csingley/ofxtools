"""
Recurring funds transfer - OFX Section 11.10
"""

__all__ = [
    "FREQUENCIES",
    "RECURRINST",
    "RECINTRARQ",
    "RECINTRARS",
    "RECINTRAMODRQ",
    "RECINTRAMODRS",
    "RECINTRACANRQ",
    "RECINTRACANRS",
    "RECINTRATRNRQ",
    "RECINTRATRNRS",
    "RECINTERRQ",
    "RECINTERRS",
    "RECINTERMODRQ",
    "RECINTERMODRS",
    "RECINTERCANRQ",
    "RECINTERCANRS",
    "RECINTERTRNRQ",
    "RECINTERTRNRS",
]


from typing import final

# local imports
from ofxtools.models.bank.interxfer import INTERRQ, INTERRS
from ofxtools.models.bank.xfer import INTRARQ, INTRARS
from ofxtools.models.base import Aggregate
from ofxtools.models.wrapperbases import TrnRq, TrnRs
from ofxtools.Types import Bool, Integer, OneOf, String, SubAggregate

FREQUENCIES = (
    "WEEKLY",
    "BIWEEKLY",
    "TWICEMONTHLY",
    "MONTHLY",
    "FOURWEEKS",
    "BIMONTHLY",
    "QUARTERLY",
    "SEMIANNUALLY",
    "ANNUALLY",
)


@final
class RECURRINST(Aggregate):
    """OFX section 10.2"""

    ninsts = Integer(3)
    freq = OneOf(*FREQUENCIES, required=True)


@final
class RECINTRARQ(Aggregate):
    """OFX section 11.10.1.1"""

    recurrinst = SubAggregate(RECURRINST, required=True)
    intrarq = SubAggregate(INTRARQ, required=True)


@final
class RECINTRARS(Aggregate):
    """OFX section 11.10.1.2"""

    recsrvrtid = String(10, required=True)
    recurrinst = SubAggregate(RECURRINST, required=True)
    intrars = SubAggregate(INTRARS, required=True)


@final
class RECINTRAMODRQ(Aggregate):
    """OFX section 11.10.2.1"""

    recsrvrtid = String(10, required=True)
    recurrinst = SubAggregate(RECURRINST, required=True)
    intrarq = SubAggregate(INTRARQ, required=True)
    modpending = Bool(required=True)


@final
class RECINTRAMODRS(Aggregate):
    """OFX section 11.10.2.2"""

    recsrvrtid = String(10, required=True)
    recurrinst = SubAggregate(RECURRINST, required=True)
    intrars = SubAggregate(INTRARS, required=True)
    modpending = Bool(required=True)


@final
class RECINTRACANRQ(Aggregate):
    """OFX section 11.10.3.1"""

    recsrvrtid = String(10, required=True)
    canpending = Bool(required=True)


@final
class RECINTRACANRS(Aggregate):
    """OFX section 11.10.3.2"""

    recsrvrtid = String(10, required=True)
    canpending = Bool(required=True)


@final
class RECINTRATRNRQ(TrnRq):
    """OFX section 11.10.1.1"""

    recintrarq = SubAggregate(RECINTRARQ)
    recintramodrq = SubAggregate(RECINTRAMODRQ)
    recintracanrq = SubAggregate(RECINTRACANRQ)

    requiredMutexes = [["recintrarq", "recintramodrq", "recintracanrq"]]


@final
class RECINTRATRNRS(TrnRs):
    """OFX section 11.10.1.2"""

    recintrars = SubAggregate(RECINTRARS)
    recintramodrs = SubAggregate(RECINTRAMODRS)
    recintracanrs = SubAggregate(RECINTRACANRS)

    optionalMutexes = [["recintrars", "recintramodrs", "recintracanrs"]]


@final
class RECINTERRQ(Aggregate):
    """OFX section 11.10.4.1"""

    recurrinst = SubAggregate(RECURRINST, required=True)
    interrq = SubAggregate(INTERRQ, required=True)


@final
class RECINTERRS(Aggregate):
    """OFX section 11.10.4.2"""

    recsrvrtid = String(10, required=True)
    recurrinst = SubAggregate(RECURRINST, required=True)
    interrs = SubAggregate(INTERRS, required=True)


@final
class RECINTERMODRQ(Aggregate):
    """OFX section 11.10.5.1"""

    recsrvrtid = String(10, required=True)
    recurrinst = SubAggregate(RECURRINST, required=True)
    interrq = SubAggregate(INTERRQ, required=True)
    modpending = Bool(required=True)


@final
class RECINTERMODRS(Aggregate):
    """OFX section 11.10.5.2"""

    recsrvrtid = String(10, required=True)
    recurrinst = SubAggregate(RECURRINST, required=True)
    interrs = SubAggregate(INTERRS, required=True)
    modpending = Bool(required=True)


@final
class RECINTERCANRQ(Aggregate):
    """OFX section 11.10.6.1"""

    recsrvrtid = String(10, required=True)
    canpending = Bool(required=True)


@final
class RECINTERCANRS(Aggregate):
    """OFX section 11.10.6.2"""

    recsrvrtid = String(10, required=True)
    canpending = Bool(required=True)


@final
class RECINTERTRNRQ(TrnRq):
    """OFX section 11.10.5.1"""

    recinterrq = SubAggregate(RECINTERRQ)
    recintermodrq = SubAggregate(RECINTERMODRQ)
    recintercanrq = SubAggregate(RECINTERCANRQ)

    requiredMutexes = [["recinterrq", "recintermodrq", "recintercanrq"]]


@final
class RECINTERTRNRS(TrnRs):
    """OFX section 11.10.5.2"""

    recinterrs = SubAggregate(RECINTERRS)
    recintermodrs = SubAggregate(RECINTERMODRS)
    recintercanrs = SubAggregate(RECINTERCANRS)

    optionalMutexes = [["recinterrs", "recintermodrs", "recintercanrs"]]
