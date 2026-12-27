"""
Data synchronization for banking - OFX Section 11.12
"""

from __future__ import annotations

from typing import TYPE_CHECKING

__all__ = [
    "STPCHKSYNCRQ",
    "STPCHKSYNCRS",
    "INTRASYNCRQ",
    "INTRASYNCRS",
    "INTERSYNCRQ",
    "INTERSYNCRS",
    "WIRESYNCRQ",
    "WIRESYNCRS",
    "RECINTRASYNCRQ",
    "RECINTRASYNCRS",
    "RECINTERSYNCRQ",
    "RECINTERSYNCRS",
    "BANKMAILSYNCRQ",
    "BANKMAILSYNCRS",
]


from typing import ClassVar, final

# local imports
from ofxtools.models.bank.interxfer import INTERTRNRQ, INTERTRNRS
from ofxtools.models.bank.mail import BANKMAILTRNRQ, BANKMAILTRNRS
from ofxtools.models.bank.recur import (
    RECINTERTRNRQ,
    RECINTERTRNRS,
    RECINTRATRNRQ,
    RECINTRATRNRS,
)
from ofxtools.models.bank.stmt import BANKACCTFROM, CCACCTFROM
from ofxtools.models.bank.stpchk import STPCHKTRNRQ, STPCHKTRNRS
from ofxtools.models.bank.wire import WIRETRNRQ, WIRETRNRS
from ofxtools.models.bank.xfer import INTRATRNRQ, INTRATRNRS
from ofxtools.models.base import typed_init
from ofxtools.models.wrapperbases import SyncRqList, SyncRsList
from ofxtools.Types import ListAggregate


@final
@typed_init
class STPCHKSYNCRQ(SyncRqList[STPCHKTRNRQ]):
    """OFX section 11.12.1.1"""

    bankacctfrom: BANKACCTFROM
    stpchktrnrq: ClassVar = ListAggregate(STPCHKTRNRQ)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: STPCHKTRNRQ,
            token: str | None = None,
            tokenonly: bool | None = None,
            refresh: bool | None = None,
            rejectifmissing: bool,
            bankacctfrom: BANKACCTFROM,
        ) -> None: ...


@final
@typed_init
class STPCHKSYNCRS(SyncRsList[STPCHKTRNRS]):
    """OFX section 11.12.1.2"""

    bankacctfrom: BANKACCTFROM
    stpchktrnrs: ClassVar = ListAggregate(STPCHKTRNRS)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: STPCHKTRNRS,
            token: str,
            lostsync: bool | None = None,
            bankacctfrom: BANKACCTFROM,
        ) -> None: ...


@final
@typed_init
class INTRASYNCRQ(SyncRqList[INTRATRNRQ]):
    """OFX section 11.12.2.1"""

    bankacctfrom: BANKACCTFROM | None = None
    ccacctfrom: CCACCTFROM | None = None
    intratrnrq: ClassVar = ListAggregate(INTRATRNRQ)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: INTRATRNRQ,
            token: str | None = None,
            tokenonly: bool | None = None,
            refresh: bool | None = None,
            rejectifmissing: bool,
            bankacctfrom: BANKACCTFROM | None = None,
            ccacctfrom: CCACCTFROM | None = None,
        ) -> None: ...

    requiredMutexes = [*SyncRqList.requiredMutexes, ["bankacctfrom", "ccacctfrom"]]


@final
@typed_init
class INTRASYNCRS(SyncRsList[INTRATRNRS]):
    """OFX section 11.12.2.2"""

    bankacctfrom: BANKACCTFROM | None = None
    ccacctfrom: CCACCTFROM | None = None
    intratrnrs: ClassVar = ListAggregate(INTRATRNRS)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: INTRATRNRS,
            token: str,
            lostsync: bool | None = None,
            bankacctfrom: BANKACCTFROM | None = None,
            ccacctfrom: CCACCTFROM | None = None,
        ) -> None: ...

    requiredMutexes = [["bankacctfrom", "ccacctfrom"]]


@final
@typed_init
class INTERSYNCRQ(SyncRqList[INTERTRNRQ]):
    """OFX section 11.12.3.1"""

    bankacctfrom: BANKACCTFROM | None = None
    ccacctfrom: CCACCTFROM | None = None
    intertrnrq: ClassVar = ListAggregate(INTERTRNRQ)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: INTERTRNRQ,
            token: str | None = None,
            tokenonly: bool | None = None,
            refresh: bool | None = None,
            rejectifmissing: bool,
            bankacctfrom: BANKACCTFROM | None = None,
            ccacctfrom: CCACCTFROM | None = None,
        ) -> None: ...

    requiredMutexes = [*SyncRqList.requiredMutexes, ["bankacctfrom", "ccacctfrom"]]


@final
@typed_init
class INTERSYNCRS(SyncRsList[INTERTRNRS]):
    """OFX section 11.12.3.2"""

    bankacctfrom: BANKACCTFROM | None = None
    ccacctfrom: CCACCTFROM | None = None
    intertrnrs: ClassVar = ListAggregate(INTERTRNRS)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: INTERTRNRS,
            token: str,
            lostsync: bool | None = None,
            bankacctfrom: BANKACCTFROM | None = None,
            ccacctfrom: CCACCTFROM | None = None,
        ) -> None: ...

    requiredMutexes = [["bankacctfrom", "ccacctfrom"]]


@final
@typed_init
class WIRESYNCRQ(SyncRqList[WIRETRNRQ]):
    """OFX section 11.12.4.1"""

    bankacctfrom: BANKACCTFROM
    wiretrnrq: ClassVar = ListAggregate(WIRETRNRQ)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: WIRETRNRQ,
            token: str | None = None,
            tokenonly: bool | None = None,
            refresh: bool | None = None,
            rejectifmissing: bool,
            bankacctfrom: BANKACCTFROM,
        ) -> None: ...


@final
@typed_init
class WIRESYNCRS(SyncRsList[WIRETRNRS]):
    """OFX section 11.12.4.2"""

    bankacctfrom: BANKACCTFROM
    wiretrnrs: ClassVar = ListAggregate(WIRETRNRS)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: WIRETRNRS,
            token: str,
            lostsync: bool | None = None,
            bankacctfrom: BANKACCTFROM,
        ) -> None: ...


@final
@typed_init
class RECINTRASYNCRQ(SyncRqList[RECINTRATRNRQ]):
    """OFX section 11.12.5.1"""

    bankacctfrom: BANKACCTFROM | None = None
    ccacctfrom: CCACCTFROM | None = None
    recintratrnrq: ClassVar = ListAggregate(RECINTRATRNRQ)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: RECINTRATRNRQ,
            token: str | None = None,
            tokenonly: bool | None = None,
            refresh: bool | None = None,
            rejectifmissing: bool,
            bankacctfrom: BANKACCTFROM | None = None,
            ccacctfrom: CCACCTFROM | None = None,
        ) -> None: ...

    requiredMutexes = [*SyncRqList.requiredMutexes, ["bankacctfrom", "ccacctfrom"]]


@final
@typed_init
class RECINTRASYNCRS(SyncRsList[RECINTRATRNRS]):
    """OFX section 11.12.5.2"""

    bankacctfrom: BANKACCTFROM | None = None
    ccacctfrom: CCACCTFROM | None = None
    recintratrnrs: ClassVar = ListAggregate(RECINTRATRNRS)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: RECINTRATRNRS,
            token: str,
            lostsync: bool | None = None,
            bankacctfrom: BANKACCTFROM | None = None,
            ccacctfrom: CCACCTFROM | None = None,
        ) -> None: ...

    requiredMutexes = [["bankacctfrom", "ccacctfrom"]]


@final
@typed_init
class RECINTERSYNCRQ(SyncRqList[RECINTERTRNRQ]):
    """OFX section 11.12.5.1"""

    bankacctfrom: BANKACCTFROM | None = None
    ccacctfrom: CCACCTFROM | None = None
    recintertrnrq: ClassVar = ListAggregate(RECINTERTRNRQ)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: RECINTERTRNRQ,
            token: str | None = None,
            tokenonly: bool | None = None,
            refresh: bool | None = None,
            rejectifmissing: bool,
            bankacctfrom: BANKACCTFROM | None = None,
            ccacctfrom: CCACCTFROM | None = None,
        ) -> None: ...

    requiredMutexes = [*SyncRqList.requiredMutexes, ["bankacctfrom", "ccacctfrom"]]


@final
@typed_init
class RECINTERSYNCRS(SyncRsList[RECINTERTRNRS]):
    """OFX section 11.12.5.2"""

    bankacctfrom: BANKACCTFROM | None = None
    ccacctfrom: CCACCTFROM | None = None
    recintertrnrs: ClassVar = ListAggregate(RECINTERTRNRS)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: RECINTERTRNRS,
            token: str,
            lostsync: bool | None = None,
            bankacctfrom: BANKACCTFROM | None = None,
            ccacctfrom: CCACCTFROM | None = None,
        ) -> None: ...

    requiredMutexes = [["bankacctfrom", "ccacctfrom"]]


@final
@typed_init
class BANKMAILSYNCRQ(SyncRqList[BANKMAILTRNRQ]):
    """OFX section 11.12.7.1"""

    incimages: bool
    usehtml: bool
    bankacctfrom: BANKACCTFROM | None = None
    ccacctfrom: CCACCTFROM | None = None
    bankmailtrnrq: ClassVar = ListAggregate(BANKMAILTRNRQ)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: BANKMAILTRNRQ,
            token: str | None = None,
            tokenonly: bool | None = None,
            refresh: bool | None = None,
            rejectifmissing: bool,
            incimages: bool,
            usehtml: bool,
            bankacctfrom: BANKACCTFROM | None = None,
            ccacctfrom: CCACCTFROM | None = None,
        ) -> None: ...

    requiredMutexes = [*SyncRqList.requiredMutexes, ["bankacctfrom", "ccacctfrom"]]


@final
@typed_init
class BANKMAILSYNCRS(SyncRsList[BANKMAILTRNRS]):
    """OFX section 11.12.7.2"""

    bankacctfrom: BANKACCTFROM | None = None
    ccacctfrom: CCACCTFROM | None = None
    bankmailtrnrs: ClassVar = ListAggregate(BANKMAILTRNRS)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: BANKMAILTRNRS,
            token: str,
            lostsync: bool | None = None,
            bankacctfrom: BANKACCTFROM | None = None,
            ccacctfrom: CCACCTFROM | None = None,
        ) -> None: ...

    requiredMutexes = [["bankacctfrom", "ccacctfrom"]]
