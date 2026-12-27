"""
Bank email & customer notification - OFX Section 11.11
"""

from __future__ import annotations

__all__ = [
    "BANKMAILRQ",
    "BANKMAILRS",
    "DEPMAILRS",
    "CHKMAILRS",
    "BANKMAILTRNRQ",
    "BANKMAILTRNRS",
]


import datetime
import decimal
from typing import Annotated, final

# local imports
from ofxtools.models.bank.stmt import BANKACCTFROM, CCACCTFROM
from ofxtools.models.base import Aggregate, typed_init
from ofxtools.models.email import MAIL
from ofxtools.models.wrapperbases import TrnRq, TrnRs
from ofxtools.Types import Length


@final
@typed_init
class BANKMAILRQ(Aggregate):
    """OFX section 11.11.1.1"""

    bankacctfrom: BANKACCTFROM | None = None
    ccacctfrom: CCACCTFROM | None = None
    mail: MAIL

    requiredMutexes = [["bankacctfrom", "ccacctfrom"]]


@final
@typed_init
class BANKMAILRS(Aggregate):
    """OFX section 11.11.1.2"""

    bankacctfrom: BANKACCTFROM | None = None
    ccacctfrom: CCACCTFROM | None = None
    mail: MAIL

    requiredMutexes = [["bankacctfrom", "ccacctfrom"]]


@final
@typed_init
class CHKMAILRS(Aggregate):
    """OFX section 11.11.3.1"""

    bankacctfrom: BANKACCTFROM
    mail: MAIL
    checknum: Annotated[str, Length(12)]
    trnamt: decimal.Decimal | None = None
    dtuser: datetime.datetime | None = None
    fee: decimal.Decimal | None = None


@final
@typed_init
class DEPMAILRS(Aggregate):
    """OFX section 11.11.3.2"""

    bankacctfrom: BANKACCTFROM
    mail: MAIL
    trnamt: decimal.Decimal
    dtuser: datetime.datetime | None = None
    fee: decimal.Decimal | None = None


@final
@typed_init
class BANKMAILTRNRQ(TrnRq):
    """OFX section 11.11.1.1"""

    bankmailrq: BANKMAILRQ


@final
@typed_init
class BANKMAILTRNRS(TrnRs):
    """OFX section 11.11.1.2"""

    bankmailrs: BANKMAILRS | None = None
    chkmailrs: CHKMAILRS | None = None
    depmailrs: DEPMAILRS | None = None

    optionalMutexes = [["bankmailrs", "chkmailrs", "depmailrs"]]
