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


from typing import final

# local imports
from ofxtools.models.bank.stmt import BANKACCTFROM, BANKACCTTO, CCACCTFROM, CCACCTTO
from ofxtools.models.base import Aggregate
from ofxtools.models.i18n import CURRENCY_CODES
from ofxtools.models.wrapperbases import TrnRq, TrnRs
from ofxtools.Types import DateTime, Decimal, OneOf, String, SubAggregate


@final
class XFERINFO(Aggregate):
    """OFX section 11.3.5"""

    bankacctfrom = SubAggregate(BANKACCTFROM)
    ccacctfrom = SubAggregate(CCACCTFROM)
    bankacctto = SubAggregate(BANKACCTTO)
    ccacctto = SubAggregate(CCACCTTO)
    trnamt = Decimal(required=True)
    dtdue = DateTime()

    requiredMutexes = [["bankacctfrom", "ccacctfrom"], ["bankacctto", "ccacctto"]]


@final
class INTRARQ(Aggregate):
    """OFX section 11.7.1.1"""

    xferinfo = SubAggregate(XFERINFO, required=True)


@final
class XFERPRCSTS(Aggregate):
    """OFX section 11.3.6"""

    xferprccode = OneOf(
        "WILLPROCESSON",
        "POSTEDON",
        "NOFUNDSON",
        "CANCELEDON",
        "FAILEDON",
        required=True,
    )
    dtxferprc = DateTime(required=True)


@final
class INTRARS(Aggregate):
    """OFX section 11.7.1.2"""

    curdef = OneOf(*CURRENCY_CODES, required=True)
    srvrtid = String(10, required=True)
    xferinfo = SubAggregate(XFERINFO, required=True)
    dtxferprj = DateTime()
    dtposted = DateTime()
    recsrvrtid = String(10)
    xferprcsts = SubAggregate(XFERPRCSTS)

    optionalMutexes = [["dtxferprj", "dtposted"]]


@final
class INTRAMODRQ(Aggregate):
    """OFX section 11.7.2.1"""

    srvrtid = String(10, required=True)
    xferinfo = SubAggregate(XFERINFO, required=True)


@final
class INTRACANRQ(Aggregate):
    """OFX section 11.7.3.1"""

    srvrtid = String(10, required=True)


@final
class INTRAMODRS(Aggregate):
    """OFX section 11.7.2.2"""

    srvrtid = String(10, required=True)
    xferinfo = SubAggregate(XFERINFO, required=True)
    xferprcsts = SubAggregate(XFERPRCSTS)


@final
class INTRACANRS(Aggregate):
    """OFX section 11.7.3.2"""

    srvrtid = String(10, required=True)


@final
class INTRATRNRQ(TrnRq):
    """OFX section 11.7.1.1"""

    intrarq = SubAggregate(INTRARQ)
    intramodrq = SubAggregate(INTRAMODRQ)
    intracanrq = SubAggregate(INTRACANRQ)

    requiredMutexes = [["intrarq", "intramodrq", "intracanrq"]]


@final
class INTRATRNRS(TrnRs):
    """OFX section 11.7.1.2"""

    intrars = SubAggregate(INTRARS)
    intramodrs = SubAggregate(INTRAMODRS)
    intracanrs = SubAggregate(INTRACANRS)

    optionalMutexes = [["intrars", "intramodrs", "intracanrs"]]
