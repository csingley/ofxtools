"""
Bank stop check - OFX Section 11.6
"""

from __future__ import annotations

__all__ = [
    "CHKRANGE",
    "CHKDESC",
    "STPCHKNUM",
    "STPCHKRQ",
    "STPCHKRS",
    "STPCHKTRNRQ",
    "STPCHKTRNRS",
]


from typing import final

# local imports
from ofxtools.models.bank.stmt import BANKACCTFROM
from ofxtools.models.base import Aggregate
from ofxtools.models.i18n import CURRENCY, CURRENCY_CODES, ORIGCURRENCY, Origcurrency
from ofxtools.models.wrapperbases import TrnRq, TrnRs
from ofxtools.Types import DateTime, Decimal, ListAggregate, OneOf, String, SubAggregate


@final
class CHKRANGE(Aggregate):
    """OFX section 11.6.1.1.1"""

    chknumstart = String(12, required=True)
    chknumend = String(12)


@final
class CHKDESC(Aggregate):
    """OFX section 11.6.1.1.2"""

    name = String(32, required=True)
    chknum = String(12)
    dtuser = DateTime()
    trnamt = Decimal()


@final
class STPCHKRQ(Aggregate):
    """OFX section 11.6.1.1"""

    bankacctfrom = SubAggregate(BANKACCTFROM, required=True)
    chkrange = SubAggregate(CHKRANGE)
    chkdesc = SubAggregate(CHKDESC)

    requiredMutexes = [["chkrange", "chkdesc"]]


@final
class STPCHKNUM(Aggregate, Origcurrency):
    """OFX section 11.6.1.2.1"""

    checknum = String(12, required=True)
    name = String(32)
    dtuser = DateTime()
    trnamt = Decimal()
    chkstatus = OneOf("0", "1", "100", "101", required=True)
    chkerror = String(255)
    currency = SubAggregate(CURRENCY)
    origcurrency = SubAggregate(ORIGCURRENCY)

    optionalMutexes = [["currency", "origcurrency"]]


@final
class STPCHKRS(Aggregate[STPCHKNUM]):
    """OFX section 11.6.1.1"""

    curdef = OneOf(*CURRENCY_CODES, required=True)
    bankacctfrom = SubAggregate(BANKACCTFROM, required=True)
    stpchknum = ListAggregate(STPCHKNUM)
    fee = Decimal(required=True)
    feemsg = String(80, required=True)


@final
class STPCHKTRNRQ(TrnRq):
    """OFX section 11.6.1.1"""

    stpchkrq = SubAggregate(STPCHKRQ, required=True)


@final
class STPCHKTRNRS(TrnRs):
    """OFX section 11.6.1.2"""

    stpchkrs = SubAggregate(STPCHKRS)
