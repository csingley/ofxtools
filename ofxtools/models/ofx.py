"""
Python object model for fundamental data aggregates such as transactions,
balances, and securities.
"""

from __future__ import annotations

__all__ = ["OFX"]


from typing import ClassVar, final

# local imports
from ofxtools.models.bank.msgsets import (
    BANKMSGSRQV1,
    BANKMSGSRSV1,
    CREDITCARDMSGSRQV1,
    CREDITCARDMSGSRSV1,
    INTERXFERMSGSRQV1,
    INTERXFERMSGSRSV1,
    WIREXFERMSGSRQV1,
    WIREXFERMSGSRSV1,
)
from ofxtools.models.bank.stmt import CCSTMTRQ, CCSTMTRS, STMTRQ, STMTRS
from ofxtools.models.bank.stmtend import CCSTMTENDRQ, CCSTMTENDRS, STMTENDRQ, STMTENDRS
from ofxtools.models.base import Aggregate, typed_init
from ofxtools.models.billpay.msgsets import BILLPAYMSGSRQV1, BILLPAYMSGSRSV1
from ofxtools.models.email import EMAILMSGSRQV1, EMAILMSGSRSV1
from ofxtools.models.invest.msgsets import (
    INVSTMTMSGSRQV1,
    INVSTMTMSGSRSV1,
    SECLISTMSGSRQV1,
    SECLISTMSGSRSV1,
    SecInfo,
)
from ofxtools.models.invest.stmt import INVSTMTRQ, INVSTMTRS
from ofxtools.models.profile import PROFMSGSRQV1, PROFMSGSRSV1
from ofxtools.models.signon import SIGNONMSGSRQV1, SIGNONMSGSRSV1, SONRQ, SONRS
from ofxtools.models.signup import SIGNUPMSGSRQV1, SIGNUPMSGSRSV1
from ofxtools.models.tax1099 import TAX1099MSGSRQV1, TAX1099MSGSRSV1
from ofxtools.Types import Unsupported
from ofxtools.utils import all_equal, override

# Statement requests/responses returned by ``OFX.statements``
StatementRequest = STMTRQ | STMTENDRQ | CCSTMTRQ | CCSTMTENDRQ | INVSTMTRQ
Statement = STMTRS | STMTENDRS | CCSTMTRS | CCSTMTENDRS | INVSTMTRS


@final
@typed_init
class OFX(Aggregate):
    """OFX Section 2.4.3"""

    signonmsgsrqv1: SIGNONMSGSRQV1 | None = None
    signonmsgsrsv1: SIGNONMSGSRSV1 | None = None
    signupmsgsrqv1: SIGNUPMSGSRQV1 | None = None
    signupmsgsrsv1: SIGNUPMSGSRSV1 | None = None
    bankmsgsrqv1: BANKMSGSRQV1 | None = None
    bankmsgsrsv1: BANKMSGSRSV1 | None = None
    creditcardmsgsrqv1: CREDITCARDMSGSRQV1 | None = None
    creditcardmsgsrsv1: CREDITCARDMSGSRSV1 | None = None
    invstmtmsgsrqv1: INVSTMTMSGSRQV1 | None = None
    invstmtmsgsrsv1: INVSTMTMSGSRSV1 | None = None
    interxfermsgsrqv1: INTERXFERMSGSRQV1 | None = None
    interxfermsgsrsv1: INTERXFERMSGSRSV1 | None = None
    wirexfermsgsrqv1: WIREXFERMSGSRQV1 | None = None
    wirexfermsgsrsv1: WIREXFERMSGSRSV1 | None = None
    billpaymsgsrqv1: BILLPAYMSGSRQV1 | None = None
    billpaymsgsrsv1: BILLPAYMSGSRSV1 | None = None
    emailmsgsrqv1: EMAILMSGSRQV1 | None = None
    emailmsgsrsv1: EMAILMSGSRSV1 | None = None
    seclistmsgsrqv1: SECLISTMSGSRQV1 | None = None
    seclistmsgsrsv1: SECLISTMSGSRSV1 | None = None
    presdirmsgsrqv1: ClassVar = Unsupported()
    presdirmsgsrsv1: ClassVar = Unsupported()
    presdlvmsgsrqv1: ClassVar = Unsupported()
    presdlvmsgsrsv1: ClassVar = Unsupported()
    profmsgsrqv1: PROFMSGSRQV1 | None = None
    profmsgsrsv1: PROFMSGSRSV1 | None = None

    loanmsgsrqv1: ClassVar = Unsupported()
    loanmsgsrsv1: ClassVar = Unsupported()
    tax1098msgsrqv1: ClassVar = Unsupported()
    tax1098msgsrsv1: ClassVar = Unsupported()
    tax1099msgsrqv1: TAX1099MSGSRQV1 | None = None
    tax1099msgsrsv1: TAX1099MSGSRSV1 | None = None
    taxw2msgsrqv1: ClassVar = Unsupported()
    taxw2msgsrsv1: ClassVar = Unsupported()
    tax1095msgsrqv1: ClassVar = Unsupported()
    tax1095msgsrsv1: ClassVar = Unsupported()

    requiredMutexes = [["signonmsgsrqv1", "signonmsgsrsv1"]]

    @classmethod
    @override
    def validate_args(cls, *args: object, **kwargs: object) -> None:
        # Don't allow mixed *RQ and *RS in the same OFX
        if not all_equal(key[-7:] for key in kwargs):
            msg = f"{cls.__name__}: mixed *MSGRQV1 and *MSGSRSV1 are invalid"
            raise ValueError(msg)

        super().validate_args(*args, **kwargs)

    @override
    def __repr__(self) -> str:
        s = f"<{self.__class__.__name__} "
        signon = self.signon
        if signon.fi is not None:
            s += f"fid='{signon.fi.fid}' org='{signon.fi.org}' "
        s += f"len(statements)={len(self.statements)} "
        s += f"len(securities)={len(self.securities)}>"
        return s

    # Human-friendly attribute aliases
    @property
    def signon(self) -> SONRQ | SONRS:
        if self.signonmsgsrqv1 is not None:
            return self.signonmsgsrqv1.sonrq
        else:
            if self.signonmsgsrsv1 is None:
                raise ValueError("OFX has neither signonmsgsrqv1 nor signonmsgsrsv1")
            return self.signonmsgsrsv1.sonrs

    @property
    def securities(self) -> list[SecInfo]:
        seclist: list[SecInfo] = []
        msgs = self.seclistmsgsrsv1
        if msgs:
            seclist = msgs.securities
        return seclist

    @property
    def statements(self) -> list[StatementRequest | Statement]:
        stmts: list[StatementRequest | Statement] = []
        msgsets: tuple[
            BANKMSGSRQV1
            | CREDITCARDMSGSRQV1
            | INVSTMTMSGSRQV1
            | BANKMSGSRSV1
            | CREDITCARDMSGSRSV1
            | INVSTMTMSGSRSV1
            | None,
            ...,
        ] = (
            self.bankmsgsrqv1,
            self.creditcardmsgsrqv1,
            self.invstmtmsgsrqv1,
            self.bankmsgsrsv1,
            self.creditcardmsgsrsv1,
            self.invstmtmsgsrsv1,
        )
        for msg in msgsets:
            if msg:
                stmts.extend(msg.statements)
        return stmts
