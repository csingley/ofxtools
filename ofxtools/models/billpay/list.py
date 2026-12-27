"""
Payee lists - OFX Section 12.9
"""

from __future__ import annotations

from typing import TYPE_CHECKING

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


from typing import Annotated, ClassVar, final

from ofxtools.models.bank.stmt import BANKACCTTO, PAYEE
from ofxtools.models.base import Aggregate, ElementList, typed_init
from ofxtools.models.billpay.common import EXTDPAYEE
from ofxtools.models.wrapperbases import TrnRq, TrnRs
from ofxtools.Types import Length, ListElement, String


@final
@typed_init
class PAYEERQ(ElementList[str]):
    """OFX Section 12.9.1.1"""

    payeeid: Annotated[str | None, Length(12)] = None
    payee: PAYEE | None = None
    bankacctto: BANKACCTTO | None = None
    payacct: ClassVar = ListElement(String(32))

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: str,
            payeeid: str | None = None,
            payee: PAYEE | None = None,
            bankacctto: BANKACCTTO | None = None,
        ) -> None: ...

    requiredMutexes = [["payeeid", "payee"]]


@final
@typed_init
class PAYEERS(ElementList[str]):
    """OFX Section 12.9.1.2"""

    payeelstid: Annotated[str, Length(12)]
    payee: PAYEE | None = None
    bankacctto: BANKACCTTO | None = None
    extdpayee: EXTDPAYEE | None = None
    payacct: ClassVar = ListElement(String(32))

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: str,
            payeelstid: str,
            payee: PAYEE | None = None,
            bankacctto: BANKACCTTO | None = None,
            extdpayee: EXTDPAYEE | None = None,
        ) -> None: ...


@final
@typed_init
class PAYEEMODRQ(ElementList[str]):
    """OFX Section 12.9.2.1"""

    payeelstid: Annotated[str, Length(12)]
    payee: PAYEE | None = None
    bankacctto: BANKACCTTO | None = None
    payacct: ClassVar = ListElement(String(32))

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: str,
            payeelstid: str,
            payee: PAYEE | None = None,
            bankacctto: BANKACCTTO | None = None,
        ) -> None: ...


@final
@typed_init
class PAYEEMODRS(ElementList[str]):
    """OFX Section 12.9.2.2"""

    payeelstid: Annotated[str, Length(12)]
    payee: PAYEE | None = None
    bankacctto: BANKACCTTO | None = None
    payacct: ClassVar = ListElement(String(32))
    extdpayee: EXTDPAYEE | None = None

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: str,
            payeelstid: str,
            payee: PAYEE | None = None,
            bankacctto: BANKACCTTO | None = None,
            extdpayee: EXTDPAYEE | None = None,
        ) -> None: ...


@final
@typed_init
class PAYEEDELRQ(Aggregate):
    """OFX Section 12.9.3.1"""

    payeelstid: Annotated[str, Length(12)]


@final
@typed_init
class PAYEEDELRS(Aggregate):
    """OFX Section 12.9.3.1"""

    payeelstid: Annotated[str, Length(12)]


@final
@typed_init
class PAYEETRNRQ(TrnRq):
    payeerq: PAYEERQ | None = None
    payeemodrq: PAYEEMODRQ | None = None
    payeedelrq: PAYEEDELRQ | None = None

    requiredMutexes = [["payeerq", "payeemodrq", "payeedelrq"]]


@final
@typed_init
class PAYEETRNRS(TrnRs):
    payeers: PAYEERS | None = None
    payeemodrs: PAYEEMODRS | None = None
    payeedelrs: PAYEEDELRS | None = None

    optionalMutexes = [["payeers", "payeemodrs", "payeedelrs"]]
