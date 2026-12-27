"""
Common Aggregates (OFX Section 3.1); message extensions (OFX Section 2.7)
"""

from __future__ import annotations

from typing import TYPE_CHECKING

__all__ = [
    "SVCSTATUSES",
    "SvcStatus",
    "STATUS",
    "BAL",
    "OFXELEMENT",
    "OFXEXTENSION",
    "MSGSETCORE",
]


import datetime
import decimal
from typing import Annotated, ClassVar, Literal, final, get_args

# local imports
from ofxtools.models.base import Aggregate, ElementList, typed_init
from ofxtools.models.i18n import CURRENCY, LANG_CODES
from ofxtools.Types import (
    Length,
    ListAggregate,
    ListElement,
    OneOf,
)
from ofxtools.utils import override

SvcStatus = Literal["AVAIL", "PEND", "ACTIVE"]
SVCSTATUSES: list[SvcStatus] = list(get_args(SvcStatus))


@final
@typed_init
class STATUS(Aggregate):
    """OFX section 3.1.5"""

    code: Annotated[int, Length(6)]
    severity: Literal["INFO", "WARN", "ERROR"]
    message: Annotated[str | None, Length(255)] = None


@final
@typed_init
class BAL(Aggregate):
    """OFX section 3.1.4"""

    name: Annotated[str, Length(32)]
    desc: Annotated[str, Length(80)]
    baltype: Literal["DOLLAR", "PERCENT", "NUMBER"]
    value: decimal.Decimal
    dtasof: datetime.datetime | None = None
    currency: CURRENCY | None = None


@final
@typed_init
class OFXELEMENT(Aggregate):
    """OFX section 2.7.2"""

    tagname: Annotated[str, Length(32)]
    name: Annotated[str | None, Length(32)] = None
    tagtype: Annotated[str | None, Length(20)] = None
    tagvalue: Annotated[str, Length(1000)]


@final
@typed_init
class OFXEXTENSION(Aggregate[OFXELEMENT]):
    """OFX section 2.7.2"""

    ofxelement: ClassVar = ListAggregate(OFXELEMENT)

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: OFXELEMENT,
        ) -> None: ...


@final
@typed_init
class MSGSETCORE(ElementList[str]):
    """OFX section 7.2.1"""

    ver: int
    url: Annotated[str, Length(255)]
    ofxsec: Literal["NONE", "TYPE1"]
    transpsec: bool
    signonrealm: Annotated[str, Length(32)]
    language: ClassVar = ListElement(OneOf(*LANG_CODES))
    syncmode: Literal["FULL", "LITE"]
    refreshsupt: bool | None = None
    respfileer: bool
    spname: Annotated[str | None, Length(32)] = None
    ofxextension: OFXEXTENSION | None = None

    if TYPE_CHECKING:
        # Written by tools/gen_signatures.py
        def __init__(
            self,
            *items: str,
            ver: int,
            url: str,
            ofxsec: Literal["NONE", "TYPE1"],
            transpsec: bool,
            signonrealm: str,
            syncmode: Literal["FULL", "LITE"],
            refreshsupt: bool | None = None,
            respfileer: bool,
            spname: str | None = None,
            ofxextension: OFXEXTENSION | None = None,
        ) -> None: ...

    @classmethod
    @override
    def validate_args(cls, *args: object, **kwargs: object) -> None:
        if len(args) == 0:
            raise ValueError(f"{cls.__name__} must contain at least one item")

        super().validate_args(*args, **kwargs)
