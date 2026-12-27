"""
Data synchronization for payments - OFX Section 12.10
"""

from __future__ import annotations

__all__ = [
    "PMTSYNCRQ",
    "PMTSYNCRS",
    "RECPMTSYNCRQ",
    "RECPMTSYNCRS",
    "PAYEESYNCRQ",
    "PAYEESYNCRS",
]


from typing import ClassVar, final

# local imports
from ofxtools.models.bank.stmt import BANKACCTFROM
from ofxtools.models.base import typed_init
from ofxtools.models.billpay.list import PAYEETRNRQ, PAYEETRNRS
from ofxtools.models.billpay.pmt import PMTTRNRQ, PMTTRNRS
from ofxtools.models.billpay.recur import RECPMTTRNRQ, RECPMTTRNRS
from ofxtools.models.wrapperbases import SyncRqList, SyncRsList
from ofxtools.Types import ListAggregate


@final
@typed_init
class PMTSYNCRQ(SyncRqList[PMTTRNRQ]):
    """OFX Section 12.10.1.1"""

    bankacctfrom: BANKACCTFROM
    pmttrnrq: ClassVar = ListAggregate(PMTTRNRQ)


@final
@typed_init
class PMTSYNCRS(SyncRsList[PMTTRNRS]):
    """OFX Section 12.10.1.2"""

    bankacctfrom: BANKACCTFROM
    pmttrnrs: ClassVar = ListAggregate(PMTTRNRS)


@final
@typed_init
class RECPMTSYNCRQ(SyncRqList[RECPMTTRNRQ]):
    """OFX Section 12.10.2.1"""

    bankacctfrom: BANKACCTFROM
    recpmttrnrq: ClassVar = ListAggregate(RECPMTTRNRQ)


@final
@typed_init
class RECPMTSYNCRS(SyncRsList[RECPMTTRNRS]):
    """OFX Section 12.10.2.2"""

    bankacctfrom: BANKACCTFROM
    recpmttrnrs: ClassVar = ListAggregate(RECPMTTRNRS)


@final
@typed_init
class PAYEESYNCRQ(SyncRqList[PAYEETRNRQ]):
    """OFX Section 12.9.4.1"""

    payeetrnrq: ClassVar = ListAggregate(PAYEETRNRQ)


@final
@typed_init
class PAYEESYNCRS(SyncRsList[PAYEETRNRS]):
    """OFX Section 12.9.4.2"""

    payeetrnrs: ClassVar = ListAggregate(PAYEETRNRS)
