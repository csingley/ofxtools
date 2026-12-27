"""
Recurring funds transfer - OFX Section 11.10
"""

from __future__ import annotations

__all__ = [
    "FREQUENCIES",
    "Frequency",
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


from typing import Annotated, Literal, final, get_args

# local imports
from ofxtools.models.bank.interxfer import INTERRQ, INTERRS
from ofxtools.models.bank.xfer import INTRARQ, INTRARS
from ofxtools.models.base import Aggregate, typed_init
from ofxtools.models.wrapperbases import TrnRq, TrnRs
from ofxtools.Types import Length

Frequency = Literal[
    "WEEKLY",
    "BIWEEKLY",
    "TWICEMONTHLY",
    "MONTHLY",
    "FOURWEEKS",
    "BIMONTHLY",
    "QUARTERLY",
    "SEMIANNUALLY",
    "ANNUALLY",
]
FREQUENCIES: tuple[Frequency, ...] = get_args(Frequency)


@final
@typed_init
class RECURRINST(Aggregate):
    """OFX section 10.2"""

    ninsts: Annotated[int | None, Length(3)] = None
    freq: Frequency


@final
@typed_init
class RECINTRARQ(Aggregate):
    """OFX section 11.10.1.1"""

    recurrinst: RECURRINST
    intrarq: INTRARQ


@final
@typed_init
class RECINTRARS(Aggregate):
    """OFX section 11.10.1.2"""

    recsrvrtid: Annotated[str, Length(10)]
    recurrinst: RECURRINST
    intrars: INTRARS


@final
@typed_init
class RECINTRAMODRQ(Aggregate):
    """OFX section 11.10.2.1"""

    recsrvrtid: Annotated[str, Length(10)]
    recurrinst: RECURRINST
    intrarq: INTRARQ
    modpending: bool


@final
@typed_init
class RECINTRAMODRS(Aggregate):
    """OFX section 11.10.2.2"""

    recsrvrtid: Annotated[str, Length(10)]
    recurrinst: RECURRINST
    intrars: INTRARS
    modpending: bool


@final
@typed_init
class RECINTRACANRQ(Aggregate):
    """OFX section 11.10.3.1"""

    recsrvrtid: Annotated[str, Length(10)]
    canpending: bool


@final
@typed_init
class RECINTRACANRS(Aggregate):
    """OFX section 11.10.3.2"""

    recsrvrtid: Annotated[str, Length(10)]
    canpending: bool


@final
@typed_init
class RECINTRATRNRQ(TrnRq):
    """OFX section 11.10.1.1"""

    recintrarq: RECINTRARQ | None = None
    recintramodrq: RECINTRAMODRQ | None = None
    recintracanrq: RECINTRACANRQ | None = None

    requiredMutexes = [["recintrarq", "recintramodrq", "recintracanrq"]]


@final
@typed_init
class RECINTRATRNRS(TrnRs):
    """OFX section 11.10.1.2"""

    recintrars: RECINTRARS | None = None
    recintramodrs: RECINTRAMODRS | None = None
    recintracanrs: RECINTRACANRS | None = None

    optionalMutexes = [["recintrars", "recintramodrs", "recintracanrs"]]


@final
@typed_init
class RECINTERRQ(Aggregate):
    """OFX section 11.10.4.1"""

    recurrinst: RECURRINST
    interrq: INTERRQ


@final
@typed_init
class RECINTERRS(Aggregate):
    """OFX section 11.10.4.2"""

    recsrvrtid: Annotated[str, Length(10)]
    recurrinst: RECURRINST
    interrs: INTERRS


@final
@typed_init
class RECINTERMODRQ(Aggregate):
    """OFX section 11.10.5.1"""

    recsrvrtid: Annotated[str, Length(10)]
    recurrinst: RECURRINST
    interrq: INTERRQ
    modpending: bool


@final
@typed_init
class RECINTERMODRS(Aggregate):
    """OFX section 11.10.5.2"""

    recsrvrtid: Annotated[str, Length(10)]
    recurrinst: RECURRINST
    interrs: INTERRS
    modpending: bool


@final
@typed_init
class RECINTERCANRQ(Aggregate):
    """OFX section 11.10.6.1"""

    recsrvrtid: Annotated[str, Length(10)]
    canpending: bool


@final
@typed_init
class RECINTERCANRS(Aggregate):
    """OFX section 11.10.6.2"""

    recsrvrtid: Annotated[str, Length(10)]
    canpending: bool


@final
@typed_init
class RECINTERTRNRQ(TrnRq):
    """OFX section 11.10.5.1"""

    recinterrq: RECINTERRQ | None = None
    recintermodrq: RECINTERMODRQ | None = None
    recintercanrq: RECINTERCANRQ | None = None

    requiredMutexes = [["recinterrq", "recintermodrq", "recintercanrq"]]


@final
@typed_init
class RECINTERTRNRS(TrnRs):
    """OFX section 11.10.5.2"""

    recinterrs: RECINTERRS | None = None
    recintermodrs: RECINTERMODRS | None = None
    recintercanrs: RECINTERCANRS | None = None

    optionalMutexes = [["recinterrs", "recintermodrs", "recintercanrs"]]
