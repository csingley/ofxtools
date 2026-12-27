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


import datetime
from typing import Annotated, final

# local imports
from ofxtools.models.bank.xfer import XFERINFO, XFERPRCSTS
from ofxtools.models.base import Aggregate, typed_init
from ofxtools.models.i18n import CurrencyCode
from ofxtools.models.wrapperbases import TrnRq, TrnRs
from ofxtools.Types import Length


@final
@typed_init
class INTERRQ(Aggregate):
    """OFX section 11.8.2.1"""

    xferinfo: XFERINFO


@final
@typed_init
class INTERRS(Aggregate):
    """OFX section 11.8.2.2"""

    curdef: CurrencyCode
    srvrtid: Annotated[str, Length(10)]
    xferinfo: XFERINFO
    dtxferprj: datetime.datetime | None = None
    dtposted: datetime.datetime | None = None
    refnum: Annotated[str | None, Length(32)] = None
    recsrvrtid: Annotated[str | None, Length(10)] = None
    xferprcsts: XFERPRCSTS | None = None

    optionalMutexes = [["dtxferprj", "dtposted"]]


@final
@typed_init
class INTERMODRQ(Aggregate):
    """OFX section 11.8.3.1"""

    srvrtid: Annotated[str, Length(10)]
    xferinfo: XFERINFO


@final
@typed_init
class INTERCANRQ(Aggregate):
    """OFX section 11.8.4.1"""

    srvrtid: Annotated[str, Length(10)]


@final
@typed_init
class INTERMODRS(Aggregate):
    """OFX section 11.8.3.2"""

    srvrtid: Annotated[str, Length(10)]
    xferinfo: XFERINFO
    xferprcsts: XFERPRCSTS | None = None


@final
@typed_init
class INTERCANRS(Aggregate):
    """OFX section 11.8.4.2"""

    srvrtid: Annotated[str, Length(10)]


@final
@typed_init
class INTERTRNRQ(TrnRq):
    """OFX section 11.8.2.1"""

    interrq: INTERRQ | None = None
    intermodrq: INTERMODRQ | None = None
    intercanrq: INTERCANRQ | None = None

    requiredMutexes = [["interrq", "intermodrq", "intercanrq"]]


@final
@typed_init
class INTERTRNRS(TrnRs):
    """OFX section 11.8.2.2"""

    interrs: INTERRS | None = None
    intermodrs: INTERMODRS | None = None
    intercanrs: INTERCANRS | None = None

    optionalMutexes = [["interrs", "intermodrs", "intercanrs"]]
