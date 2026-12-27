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


from typing import final

from ofxtools.models.bank.stmt import BANKACCTFROM, BANKACCTTO, PAYEE
from ofxtools.models.base import Aggregate
from ofxtools.models.common import SVCSTATUSES
from ofxtools.Types import (
    DateTime,
    Decimal,
    Integer,
    ListAggregate,
    OneOf,
    String,
    SubAggregate,
)
from ofxtools.utils import override

#  PAYEE is defined in ``ofxtools.models.bank.stmt`` to avoid circular imports.


@final
class BPACCTINFO(Aggregate):
    """OFX Section 12.5.1"""

    bankacctfrom = SubAggregate(BANKACCTFROM, required=True)
    svcstatus = OneOf(*SVCSTATUSES, required=True)


@final
class BILLPUBINFO(Aggregate):
    """OFX Section 12.5.2"""

    billpub = String(32, required=True)
    billid = String(32, required=True)


@final
class DISCOUNT(Aggregate):
    """OFX Section 12.5.2.3"""

    dscrate = Decimal(required=True)
    dscamt = Decimal(required=True)
    dscdate = DateTime()
    dscdesc = String(80, required=True)


@final
class ADJUSTMENT(Aggregate):
    """OFX Section 12.5.2.4"""

    adjno = String(32)
    adjdesc = String(80, required=True)
    adjamt = Decimal(required=True)
    adjdate = DateTime()


@final
class LINEITEM(Aggregate):
    """OFX Section 12.5.2.5"""

    litmamt = Decimal(required=True)
    litmdesc = String(80, required=True)


@final
class INVOICE(Aggregate[LINEITEM]):
    """OFX Section 12.5.2.3"""

    invno = String(32, required=True)
    invtotalamt = Decimal(required=True)
    invpaidamt = Decimal(required=True)
    invdate = DateTime(required=True)
    invdesc = String(80, required=True)
    discount = SubAggregate(DISCOUNT)
    adjustment = SubAggregate(ADJUSTMENT)
    lineitem = ListAggregate(LINEITEM)


@final
class EXTDPMTINV(Aggregate[INVOICE]):
    """OFX Section 12.5.2.2"""

    invoice = ListAggregate(INVOICE)


@final
class EXTDPMT(Aggregate[EXTDPMTINV]):
    """OFX Section 12.5.2.2"""

    extdpmtfor = OneOf("INDIVIDUAL", "BUSINESS")
    extdpmtchk = Integer(10)
    extdpmtdsc = String(255)
    extdpmtinv = ListAggregate(EXTDPMTINV)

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
class PMTINFO(Aggregate[EXTDPMT]):
    """OFX Section 12.5.2"""

    bankacctfrom = SubAggregate(BANKACCTFROM, required=True)
    trnamt = Decimal(required=True)
    payeeid = String(12)
    payee = SubAggregate(PAYEE)
    payeelstid = String(12)
    bankacctto = SubAggregate(BANKACCTTO)
    extdpmt = ListAggregate(EXTDPMT)
    payacct = String(32, required=True)
    dtdue = DateTime(required=True)
    memo = String(255)
    billrefinfo = String(80)
    billpubinfo = SubAggregate(BILLPUBINFO)

    requiredMutexes = [["payeeid", "payee"]]


@final
class EXTDPAYEE(Aggregate):
    """OFX Section 12.5.2.6"""

    payeeid = String(12)
    idscope = OneOf("GLOBAL", "USER")  # Required if <PAYEEID> is present.
    name = String(32)  # Required if <PAYEEID> is present.
    daystopay = Integer(3, required=True)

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
class PMTPRCSTS(Aggregate):
    """OFX Section 12.5.2.7"""

    pmtprccode = OneOf(
        "WILLPROCESSON",
        "PROCESSEDON",
        "NOFUNDSON",
        "FAILEDON",
        "CANCELEDON",
        required=True,
    )
    dtpmtprc = DateTime(required=True)
