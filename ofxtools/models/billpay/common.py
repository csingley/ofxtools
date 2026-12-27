"""
Common payments aggregates - OFX Section 12.5

PAYEE is defined in ``ofxtools.models.bank.stmt`` to avoid circular imports.
"""

from __future__ import annotations

__all__ = [
    "BPACCTINFO",
    "BILLPUBINFO",
    "PMTINFO",
    "DISCOUNT",
    "ADJUSTMENT",
    "LINEITEM",
    "INVOICE",
    "EXTDPMTINV",
    "EXTDPMT",
    "EXTDPAYEE",
    "PMTPRCSTS",
]


import datetime
import decimal
from typing import Annotated, ClassVar, Literal, final

from ofxtools.models.bank.stmt import BANKACCTFROM, BANKACCTTO, PAYEE
from ofxtools.models.base import Aggregate, AggregateList, typed_init
from ofxtools.models.common import SvcStatus
from ofxtools.Types import (
    Length,
    ListAggregate,
)
from ofxtools.utils import override

#  PAYEE is defined in ``ofxtools.models.bank.stmt`` to avoid circular imports.


@final
@typed_init
class BPACCTINFO(Aggregate):
    """OFX Section 12.5.1"""

    bankacctfrom: BANKACCTFROM
    svcstatus: SvcStatus


@final
@typed_init
class BILLPUBINFO(Aggregate):
    """OFX Section 12.5.2"""

    billpub: Annotated[str, Length(32)]
    billid: Annotated[str, Length(32)]


@final
@typed_init
class DISCOUNT(Aggregate):
    """OFX Section 12.5.2.3"""

    dscrate: decimal.Decimal
    dscamt: decimal.Decimal
    dscdate: datetime.datetime | None = None
    dscdesc: Annotated[str, Length(80)]


@final
@typed_init
class ADJUSTMENT(Aggregate):
    """OFX Section 12.5.2.4"""

    adjno: Annotated[str | None, Length(32)] = None
    adjdesc: Annotated[str, Length(80)]
    adjamt: decimal.Decimal
    adjdate: datetime.datetime | None = None


@final
@typed_init
class LINEITEM(Aggregate):
    """OFX Section 12.5.2.5"""

    litmamt: decimal.Decimal
    litmdesc: Annotated[str, Length(80)]


@final
@typed_init
class INVOICE(AggregateList[LINEITEM]):
    """OFX Section 12.5.2.3"""

    invno: Annotated[str, Length(32)]
    invtotalamt: decimal.Decimal
    invpaidamt: decimal.Decimal
    invdate: datetime.datetime
    invdesc: Annotated[str, Length(80)]
    discount: DISCOUNT | None = None
    adjustment: ADJUSTMENT | None = None
    lineitem: ClassVar = ListAggregate(LINEITEM)


@final
@typed_init
class EXTDPMTINV(AggregateList[INVOICE]):
    """OFX Section 12.5.2.2"""

    invoice: ClassVar = ListAggregate(INVOICE)


@final
@typed_init
class EXTDPMT(AggregateList[EXTDPMTINV]):
    """OFX Section 12.5.2.2"""

    extdpmtfor: Literal["INDIVIDUAL", "BUSINESS"] | None = None
    extdpmtchk: Annotated[int | None, Length(10)] = None
    extdpmtdsc: Annotated[str | None, Length(255)] = None
    extdpmtinv: ClassVar = ListAggregate(EXTDPMTINV)

    @classmethod
    @override
    def validate_args(cls, *args: object, **kwargs: object) -> None:
        # "At least one of the following: <EXTDPMTDSC>, or <EXTDPMTINV>"
        listitems = [arg.__class__.__name__ for arg in args]
        if "EXTDPMTINV" not in listitems and "extdpmtdsc" not in kwargs:
            raise ValueError(
                f"{cls.__name__} must contain at least one of [EXTDPMTDSC, EXTPMTINV]"
            )

        super().validate_args(*args, **kwargs)


@final
@typed_init
class PMTINFO(AggregateList[EXTDPMT]):
    """OFX Section 12.5.2"""

    bankacctfrom: BANKACCTFROM
    trnamt: decimal.Decimal
    payeeid: Annotated[str | None, Length(12)] = None
    payee: PAYEE | None = None
    payeelstid: Annotated[str | None, Length(12)] = None
    bankacctto: BANKACCTTO | None = None
    extdpmt: ClassVar = ListAggregate(EXTDPMT)
    payacct: Annotated[str, Length(32)]
    dtdue: datetime.datetime
    memo: Annotated[str | None, Length(255)] = None
    billrefinfo: Annotated[str | None, Length(80)] = None
    billpubinfo: BILLPUBINFO | None = None

    requiredMutexes = [["payeeid", "payee"]]


@final
@typed_init
class EXTDPAYEE(Aggregate):
    """OFX Section 12.5.2.6"""

    payeeid: Annotated[str | None, Length(12)] = None
    idscope: Literal["GLOBAL", "USER"] | None = (
        None  # Required if <PAYEEID> is present.
    )
    name: Annotated[str | None, Length(32)] = None  # Required if <PAYEEID> is present.
    daystopay: Annotated[int, Length(3)]

    @classmethod
    @override
    def validate_args(cls, *args: object, **kwargs: object) -> None:
        # "If <PAYEEID> is present, <IDSCOPE> and <NAME> are required."
        payeeid = kwargs.get("payeeid", None)
        if payeeid:
            requiredGroup = ("idscope", "name")
            if not all(kwargs.get(attr, None) for attr in requiredGroup):
                raise ValueError(
                    f"{cls.__name__}(payeeid={payeeid}) must contain all of {requiredGroup}"
                )

        super().validate_args(*args, **kwargs)


@final
@typed_init
class PMTPRCSTS(Aggregate):
    """OFX Section 12.5.2.7"""

    pmtprccode: Literal[
        "WILLPROCESSON", "PROCESSEDON", "NOFUNDSON", "FAILEDON", "CANCELEDON"
    ]
    dtpmtprc: datetime.datetime
