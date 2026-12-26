"""
Bank email & customer notification - OFX Section 11.11
"""

__all__ = [
    "BANKMAILRQ",
    "BANKMAILRS",
    "DEPMAILRS",
    "CHKMAILRS",
    "BANKMAILTRNRQ",
    "BANKMAILTRNRS",
]


from typing import final

# local imports
from ofxtools.models.bank.stmt import BANKACCTFROM, CCACCTFROM
from ofxtools.models.base import Aggregate
from ofxtools.models.email import MAIL
from ofxtools.models.wrapperbases import TrnRq, TrnRs
from ofxtools.Types import DateTime, Decimal, String, SubAggregate


@final
class BANKMAILRQ(Aggregate):
    """OFX section 11.11.1.1"""

    bankacctfrom = SubAggregate(BANKACCTFROM)
    ccacctfrom = SubAggregate(CCACCTFROM)
    mail = SubAggregate(MAIL, required=True)

    requiredMutexes = [["bankacctfrom", "ccacctfrom"]]


@final
class BANKMAILRS(Aggregate):
    """OFX section 11.11.1.2"""

    bankacctfrom = SubAggregate(BANKACCTFROM)
    ccacctfrom = SubAggregate(CCACCTFROM)
    mail = SubAggregate(MAIL, required=True)

    requiredMutexes = [["bankacctfrom", "ccacctfrom"]]


@final
class CHKMAILRS(Aggregate):
    """OFX section 11.11.3.1"""

    bankacctfrom = SubAggregate(BANKACCTFROM, required=True)
    mail = SubAggregate(MAIL, required=True)
    checknum = String(12, required=True)
    trnamt = Decimal()
    dtuser = DateTime()
    fee = Decimal()


@final
class DEPMAILRS(Aggregate):
    """OFX section 11.11.3.2"""

    bankacctfrom = SubAggregate(BANKACCTFROM, required=True)
    mail = SubAggregate(MAIL, required=True)
    trnamt = Decimal(required=True)
    dtuser = DateTime()
    fee = Decimal()


@final
class BANKMAILTRNRQ(TrnRq):
    """OFX section 11.11.1.1"""

    bankmailrq = SubAggregate(BANKMAILRQ, required=True)


@final
class BANKMAILTRNRS(TrnRs):
    """OFX section 11.11.1.2"""

    bankmailrs = SubAggregate(BANKMAILRS)
    chkmailrs = SubAggregate(CHKMAILRS)
    depmailrs = SubAggregate(DEPMAILRS)

    optionalMutexes = [["bankmailrs", "chkmailrs", "depmailrs"]]
