"""
Investment accounts - OFX Section 13.6
"""

from __future__ import annotations

__all__ = [
    "INVACCTTYPES",
    "InvAcctType",
    "USPRODUCTTYPES",
    "UsProductType",
    "INVSUBACCTS",
    "InvSubAcct",
    "INVACCTFROM",
    "INVACCTTO",
    "INVACCTINFO",
]


from typing import Annotated, Literal, final, get_args

# Local imports
from ofxtools.models.base import Aggregate, typed_init
from ofxtools.models.common import SvcStatus
from ofxtools.Types import Length

# Section 13.6.2
InvAcctType = Literal["INDIVIDUAL", "JOINT", "TRUST", "CORPORATE"]
INVACCTTYPES: tuple[InvAcctType, ...] = get_args(InvAcctType)
# Section 13.6.2.1
UsProductType = Literal[
    "401K",
    "403B",
    "IRA",
    "KEOGH",
    "OTHER",
    "SARSEP",
    "SIMPLE",
    "NORMAL",
    "TDA",
    "TRUST",
    "UGMA",
]
USPRODUCTTYPES: tuple[UsProductType, ...] = get_args(UsProductType)
InvSubAcct = Literal["CASH", "MARGIN", "SHORT", "OTHER"]
INVSUBACCTS: tuple[InvSubAcct, ...] = get_args(InvSubAcct)


@final
@typed_init
class INVACCTFROM(Aggregate):
    """OFX section 13.6.1"""

    brokerid: Annotated[str, Length(22)]
    acctid: Annotated[str, Length(22, strict=False)]


@final
@typed_init
class INVACCTTO(Aggregate):
    """OFX section 13.6.1"""

    brokerid: Annotated[str, Length(22)]
    acctid: Annotated[str, Length(22, strict=False)]


@final
@typed_init
class INVACCTINFO(Aggregate):
    """OFX section 13.6.2"""

    invacctfrom: INVACCTFROM
    usproducttype: UsProductType
    checking: bool
    svcstatus: SvcStatus
    invaccttype: InvAcctType | None = None
    optionlevel: Annotated[str | None, Length(40)] = None
