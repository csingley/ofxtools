"""
Intrabank funds transfer  - OFX Section 11.6
"""

from __future__ import annotations

__all__ = [
    "XFERINFO",
    "XFERPRCSTS",
    "INTRARQ",
    "INTRARS",
    "INTRAMODRQ",
    "INTRACANRQ",
    "INTRAMODRS",
    "INTRACANRS",
    "INTRATRNRQ",
    "INTRATRNRS",
]


import datetime
import decimal
from typing import Annotated, Literal, final

# local imports
from ofxtools.models.bank.stmt import BANKACCTFROM, BANKACCTTO, CCACCTFROM, CCACCTTO
from ofxtools.models.base import Aggregate, typed_init
from ofxtools.models.i18n import CurrencyCode
from ofxtools.models.wrapperbases import TrnRq, TrnRs
from ofxtools.Types import Length


@final
@typed_init
class XFERINFO(Aggregate):
    """OFX section 11.3.5"""

    bankacctfrom: BANKACCTFROM | None = None
    ccacctfrom: CCACCTFROM | None = None
    bankacctto: BANKACCTTO | None = None
    ccacctto: CCACCTTO | None = None
    trnamt: decimal.Decimal
    dtdue: datetime.datetime | None = None

    requiredMutexes = [["bankacctfrom", "ccacctfrom"], ["bankacctto", "ccacctto"]]


@final
@typed_init
class INTRARQ(Aggregate):
    """OFX section 11.7.1.1"""

    xferinfo: XFERINFO


@final
@typed_init
class XFERPRCSTS(Aggregate):
    """OFX section 11.3.6"""

    xferprccode: Literal[
        "WILLPROCESSON", "POSTEDON", "NOFUNDSON", "CANCELEDON", "FAILEDON"
    ]
    dtxferprc: datetime.datetime


@final
@typed_init
class INTRARS(Aggregate):
    """OFX section 11.7.1.2"""

    curdef: CurrencyCode
    srvrtid: Annotated[str, Length(10)]
    xferinfo: XFERINFO
    dtxferprj: datetime.datetime | None = None
    dtposted: datetime.datetime | None = None
    recsrvrtid: Annotated[str | None, Length(10)] = None
    xferprcsts: XFERPRCSTS | None = None

    optionalMutexes = [["dtxferprj", "dtposted"]]


@final
@typed_init
class INTRAMODRQ(Aggregate):
    """OFX section 11.7.2.1"""

    srvrtid: Annotated[str, Length(10)]
    xferinfo: XFERINFO


@final
@typed_init
class INTRACANRQ(Aggregate):
    """OFX section 11.7.3.1"""

    srvrtid: Annotated[str, Length(10)]


@final
@typed_init
class INTRAMODRS(Aggregate):
    """OFX section 11.7.2.2"""

    srvrtid: Annotated[str, Length(10)]
    xferinfo: XFERINFO
    xferprcsts: XFERPRCSTS | None = None


@final
@typed_init
class INTRACANRS(Aggregate):
    """OFX section 11.7.3.2"""

    srvrtid: Annotated[str, Length(10)]


@final
@typed_init
class INTRATRNRQ(TrnRq):
    """OFX section 11.7.1.1"""

    intrarq: INTRARQ | None = None
    intramodrq: INTRAMODRQ | None = None
    intracanrq: INTRACANRQ | None = None

    requiredMutexes = [["intrarq", "intramodrq", "intracanrq"]]


@final
@typed_init
class INTRATRNRS(TrnRs):
    """OFX section 11.7.1.2"""

    intrars: INTRARS | None = None
    intramodrs: INTRAMODRS | None = None
    intracanrs: INTRACANRS | None = None

    optionalMutexes = [["intrars", "intramodrs", "intracanrs"]]
