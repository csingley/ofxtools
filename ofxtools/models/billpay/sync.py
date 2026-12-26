"""
Data synchronization for payments - OFX Section 12.10
"""

__all__ = [
    "PMTSYNCRQ",
    "PMTSYNCRS",
    "RECPMTSYNCRQ",
    "RECPMTSYNCRS",
    "PAYEESYNCRQ",
    "PAYEESYNCRS",
]


from typing import final

# local imports
from ofxtools.models.bank.stmt import BANKACCTFROM
from ofxtools.models.billpay.list import PAYEETRNRQ, PAYEETRNRS
from ofxtools.models.billpay.pmt import PMTTRNRQ, PMTTRNRS
from ofxtools.models.billpay.recur import RECPMTTRNRQ, RECPMTTRNRS
from ofxtools.models.wrapperbases import SyncRqList, SyncRsList
from ofxtools.Types import ListAggregate, SubAggregate


@final
class PMTSYNCRQ(SyncRqList[PMTTRNRQ]):
    """OFX Section 12.10.1.1"""

    bankacctfrom = SubAggregate(BANKACCTFROM, required=True)
    pmttrnrq = ListAggregate(PMTTRNRQ)


@final
class PMTSYNCRS(SyncRsList[PMTTRNRS]):
    """OFX Section 12.10.1.2"""

    bankacctfrom = SubAggregate(BANKACCTFROM, required=True)
    pmttrnrs = ListAggregate(PMTTRNRS)


@final
class RECPMTSYNCRQ(SyncRqList[RECPMTTRNRQ]):
    """OFX Section 12.10.2.1"""

    bankacctfrom = SubAggregate(BANKACCTFROM, required=True)
    recpmttrnrq = ListAggregate(RECPMTTRNRQ)


@final
class RECPMTSYNCRS(SyncRsList[RECPMTTRNRS]):
    """OFX Section 12.10.2.2"""

    bankacctfrom = SubAggregate(BANKACCTFROM, required=True)
    recpmttrnrs = ListAggregate(RECPMTTRNRS)


@final
class PAYEESYNCRQ(SyncRqList[PAYEETRNRQ]):
    """OFX Section 12.9.4.1"""

    payeetrnrq = ListAggregate(PAYEETRNRQ)


@final
class PAYEESYNCRS(SyncRsList[PAYEETRNRS]):
    """OFX Section 12.9.4.2"""

    payeetrnrs = ListAggregate(PAYEETRNRS)
