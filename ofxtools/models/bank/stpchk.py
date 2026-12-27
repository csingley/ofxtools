"""
Bank stop check - OFX Section 11.6
"""

from __future__ import annotations

from typing import TYPE_CHECKING

__all__ = [
    "CHKRANGE",
    "CHKDESC",
    "STPCHKNUM",
    "STPCHKRQ",
    "STPCHKRS",
    "STPCHKTRNRQ",
    "STPCHKTRNRS",
]


import datetime
import decimal
from typing import Annotated, ClassVar, Literal, final

# local imports
from ofxtools.models.bank.stmt import BANKACCTFROM
from ofxtools.models.base import Aggregate, typed_init
from ofxtools.models.i18n import CURRENCY, ORIGCURRENCY, CurrencyCode, Origcurrency
from ofxtools.models.wrapperbases import TrnRq, TrnRs
from ofxtools.Types import Length, ListAggregate


@final
@typed_init
class CHKRANGE(Aggregate):
    """OFX section 11.6.1.1.1"""

    chknumstart: Annotated[str, Length(12)]
    chknumend: Annotated[str | None, Length(12)] = None


@final
@typed_init
class CHKDESC(Aggregate):
    """OFX section 11.6.1.1.2"""

    name: Annotated[str, Length(32)]
    chknum: Annotated[str | None, Length(12)] = None
    dtuser: datetime.datetime | None = None
    trnamt: decimal.Decimal | None = None


@final
@typed_init
class STPCHKRQ(Aggregate):
    """OFX section 11.6.1.1"""

    bankacctfrom: BANKACCTFROM
    chkrange: CHKRANGE | None = None
    chkdesc: CHKDESC | None = None

    requiredMutexes = [["chkrange", "chkdesc"]]


@final
@typed_init
class STPCHKNUM(Aggregate, Origcurrency):
    """OFX section 11.6.1.2.1"""

    checknum: Annotated[str, Length(12)]
    name: Annotated[str | None, Length(32)] = None
    dtuser: datetime.datetime | None = None
    trnamt: decimal.Decimal | None = None
    chkstatus: Literal["0", "1", "100", "101"]
    chkerror: Annotated[str | None, Length(255)] = None
    currency: CURRENCY | None = None
    origcurrency: ORIGCURRENCY | None = None

    optionalMutexes = [["currency", "origcurrency"]]


@final
@typed_init
class STPCHKRS(Aggregate[STPCHKNUM]):
    """OFX section 11.6.1.1"""

    curdef: CurrencyCode
    bankacctfrom: BANKACCTFROM
    stpchknum: ClassVar = ListAggregate(STPCHKNUM)
    fee: decimal.Decimal
    feemsg: Annotated[str, Length(80)]

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: STPCHKNUM,
            curdef: str,
            bankacctfrom: BANKACCTFROM,
            fee: decimal.Decimal,
            feemsg: str,
        ) -> None: ...


@final
@typed_init
class STPCHKTRNRQ(TrnRq):
    """OFX section 11.6.1.1"""

    stpchkrq: STPCHKRQ


@final
@typed_init
class STPCHKTRNRS(TrnRs):
    """OFX section 11.6.1.2"""

    stpchkrs: STPCHKRS | None = None
