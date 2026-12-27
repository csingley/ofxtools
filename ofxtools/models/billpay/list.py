"""
Payee lists - OFX Section 12.9
"""

__all__ = [
    "PAYEERQ",
    "PAYEERS",
    "PAYEEMODRQ",
    "PAYEEMODRS",
    "PAYEEDELRQ",
    "PAYEEDELRS",
    "PAYEETRNRQ",
    "PAYEETRNRS",
]


from typing import final

from ofxtools.models.bank.stmt import BANKACCTTO, PAYEE
from ofxtools.models.base import Aggregate, ElementList
from ofxtools.models.billpay.common import EXTDPAYEE
from ofxtools.models.wrapperbases import TrnRq, TrnRs
from ofxtools.Types import ListElement, String, SubAggregate


@final
class PAYEERQ(ElementList[str]):
    """OFX Section 12.9.1.1"""

    payeeid = String(12)
    payee = SubAggregate(PAYEE)
    bankacctto = SubAggregate(BANKACCTTO)
    payacct = ListElement(String(32))

    requiredMutexes = [["payeeid", "payee"]]


@final
class PAYEERS(ElementList[str]):
    """OFX Section 12.9.1.2"""

    payeelstid = String(12, required=True)
    payee = SubAggregate(PAYEE)
    bankacctto = SubAggregate(BANKACCTTO)
    extdpayee = SubAggregate(EXTDPAYEE)
    payacct = ListElement(String(32))


@final
class PAYEEMODRQ(ElementList[str]):
    """OFX Section 12.9.2.1"""

    payeelstid = String(12, required=True)
    payee = SubAggregate(PAYEE)
    bankacctto = SubAggregate(BANKACCTTO)
    payacct = ListElement(String(32))


@final
class PAYEEMODRS(ElementList[str]):
    """OFX Section 12.9.2.2"""

    payeelstid = String(12, required=True)
    payee = SubAggregate(PAYEE)
    bankacctto = SubAggregate(BANKACCTTO)
    payacct = ListElement(String(32))
    extdpayee = SubAggregate(EXTDPAYEE)


@final
class PAYEEDELRQ(Aggregate):
    """OFX Section 12.9.3.1"""

    payeelstid = String(12, required=True)


@final
class PAYEEDELRS(Aggregate):
    """OFX Section 12.9.3.1"""

    payeelstid = String(12, required=True)


@final
class PAYEETRNRQ(TrnRq):
    payeerq = SubAggregate(PAYEERQ)
    payeemodrq = SubAggregate(PAYEEMODRQ)
    payeedelrq = SubAggregate(PAYEEDELRQ)

    requiredMutexes = [["payeerq", "payeemodrq", "payeedelrq"]]


@final
class PAYEETRNRS(TrnRs):
    payeers = SubAggregate(PAYEERS)
    payeemodrs = SubAggregate(PAYEEMODRS)
    payeedelrs = SubAggregate(PAYEEDELRS)

    optionalMutexes = [["payeers", "payeemodrs", "payeedelrs"]]
