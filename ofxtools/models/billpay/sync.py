"""
Data synchronization for payments - OFX Section 12.10
"""

from __future__ import annotations

from typing import TYPE_CHECKING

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

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: PMTTRNRQ,
            token: str | None = None,
            tokenonly: bool | None = None,
            refresh: bool | None = None,
            rejectifmissing: bool,
            bankacctfrom: BANKACCTFROM,
        ) -> None: ...


@final
@typed_init
class PMTSYNCRS(SyncRsList[PMTTRNRS]):
    """OFX Section 12.10.1.2"""

    bankacctfrom: BANKACCTFROM
    pmttrnrs: ClassVar = ListAggregate(PMTTRNRS)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: PMTTRNRS,
            token: str,
            lostsync: bool | None = None,
            bankacctfrom: BANKACCTFROM,
        ) -> None: ...


@final
@typed_init
class RECPMTSYNCRQ(SyncRqList[RECPMTTRNRQ]):
    """OFX Section 12.10.2.1"""

    bankacctfrom: BANKACCTFROM
    recpmttrnrq: ClassVar = ListAggregate(RECPMTTRNRQ)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: RECPMTTRNRQ,
            token: str | None = None,
            tokenonly: bool | None = None,
            refresh: bool | None = None,
            rejectifmissing: bool,
            bankacctfrom: BANKACCTFROM,
        ) -> None: ...


@final
@typed_init
class RECPMTSYNCRS(SyncRsList[RECPMTTRNRS]):
    """OFX Section 12.10.2.2"""

    bankacctfrom: BANKACCTFROM
    recpmttrnrs: ClassVar = ListAggregate(RECPMTTRNRS)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: RECPMTTRNRS,
            token: str,
            lostsync: bool | None = None,
            bankacctfrom: BANKACCTFROM,
        ) -> None: ...


@final
@typed_init
class PAYEESYNCRQ(SyncRqList[PAYEETRNRQ]):
    """OFX Section 12.9.4.1"""

    payeetrnrq: ClassVar = ListAggregate(PAYEETRNRQ)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: PAYEETRNRQ,
            token: str | None = None,
            tokenonly: bool | None = None,
            refresh: bool | None = None,
            rejectifmissing: bool,
        ) -> None: ...


@final
@typed_init
class PAYEESYNCRS(SyncRsList[PAYEETRNRS]):
    """OFX Section 12.9.4.2"""

    payeetrnrs: ClassVar = ListAggregate(PAYEETRNRS)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: PAYEETRNRS,
            token: str,
            lostsync: bool | None = None,
        ) -> None: ...
