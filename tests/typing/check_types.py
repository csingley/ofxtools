"""
Static type checks for ``ofxtools.Types`` descriptors and model properties.

This module isn't run by pytest; mypy checks it (see ``[tool.mypy]`` in
pyproject.toml).  ``assert_type()`` fails type checking if the inferred type
doesn't match exactly.  Lines marked ``# type: ignore[...]`` assert that mypy
reports that error, since ``warn_unused_ignores`` (part of ``strict``) flags
any ignore comment that suppresses nothing.
"""

from __future__ import annotations

import datetime
import decimal
from typing import Any, Literal, assert_type

from ofxtools.header import OFXHeaderV1, OFXHeaderV2
from ofxtools.models import (
    BANKACCTFROM,
    BANKTRANLIST,
    BUYSTOCK,
    CCACCTFROM,
    CCSTMTRS,
    CCSTMTTRNRS,
    FI,
    INVACCTFROM,
    INVBAL,
    INVBANKTRAN,
    INVBUY,
    INVPOSLIST,
    INVSTMTRS,
    INVTRANLIST,
    LEDGERBAL,
    MSGSETCORE,
    OO,
    POSSTOCK,
    PROFRS,
    PROFTRNRS,
    SECLIST,
    SELLMF,
    SONRQ,
    SONRS,
    STATUS,
    STMTRS,
    STMTTRN,
    STMTTRNRS,
    STOCKINFO,
    TAX1099RQ,
    TRANSFER,
    XFERPROF,
)
from ofxtools.models.bank.msgsets import BANKMSGSRSV1, CREDITCARDMSGSRSV1
from ofxtools.models.bank.stmt import STMTRQ, STMTTRNRQ, TrnType
from ofxtools.models.bank.stmtend import CCSTMTENDRS, STMTENDRS
from ofxtools.models.bank.sync import INTRASYNCRQ
from ofxtools.models.invest.msgsets import INVSTMTMSGSRSV1, SECLISTMSGSRSV1, SecInfo
from ofxtools.models.invest.transactions import BuyType
from ofxtools.models.ofx import OFX, Statement, StatementRequest


def check_elements(
    status: STATUS,
    sonrs: SONRS,
    stmtrs: STMTRS,
    stmttrn: STMTTRN,
    invbuy: INVBUY,
    xferprof: XFERPROF,
) -> None:
    # Required elements are non-optional; optional elements may be None
    assert_type(status.code, int)
    assert_type(status.severity, Literal["INFO", "WARN", "ERROR"])
    assert_type(status.message, str | None)
    assert_type(sonrs.dtserver, datetime.datetime)
    assert_type(sonrs.tskeyexpire, datetime.datetime | None)
    assert_type(stmtrs.curdef, str)
    assert_type(stmtrs.cashadvbalamt, decimal.Decimal | None)
    assert_type(stmttrn.trnamt, decimal.Decimal)
    assert_type(stmttrn.fitid, str)
    # NagString
    assert_type(stmttrn.name, str | None)
    assert_type(invbuy.units, decimal.Decimal)
    assert_type(invbuy.markup, decimal.Decimal | None)
    # Time
    assert_type(xferprof.procendtm, datetime.time)
    # Unsupported
    assert_type(stmtrs.banktranlistp, None)


def check_subaggregates(stmtrs: STMTRS, sonrs: SONRS) -> None:
    assert_type(stmtrs.bankacctfrom, BANKACCTFROM)
    assert_type(stmtrs.banktranlist, BANKTRANLIST | None)
    assert_type(stmtrs.ledgerbal.balamt, decimal.Decimal)
    assert_type(sonrs.fi, FI | None)
    # Optional SubAggregates must be checked for None before use
    sonrs.fi.org  # type: ignore[union-attr]
    if sonrs.fi is not None:
        assert_type(sonrs.fi.org, str)


def check_class_access() -> None:
    # Elements declared by annotation read as their annotated type, even on
    # the class, where they're descriptors at runtime (use ``spec`` for those)
    assert_type(STMTRS.cashadvbalamt, decimal.Decimal | None)
    assert_type(SONRS.dtserver, datetime.datetime)


def check_typed_init(now: datetime.datetime, ledgerbal: LEDGERBAL) -> None:
    # typed_init() checks constructor arguments against the annotations
    stmttrn = STMTTRN(
        trntype="CREDIT", dtposted=now, trnamt=decimal.Decimal("1"), fitid="1"
    )
    assert_type(stmttrn.trntype, TrnType)
    assert_type(stmttrn.dtuser, datetime.datetime | None)
    # Missing required element
    STMTTRN(trntype="CREDIT", dtposted=now, fitid="1")  # type: ignore[call-arg]
    # Not one of the Literal choices
    STMTTRN(trntype="BOGUS", dtposted=now, trnamt=decimal.Decimal("1"), fitid="1")  # type: ignore[arg-type]
    # Not converted from a string, for type checkers (it is at runtime)
    LEDGERBAL(balamt="1.00", dtasof=now)  # type: ignore[arg-type]
    # Misspelled element
    STMTTRN(trntype="CREDIT", dtposted=now, trnamt=decimal.Decimal("1"), fitd="1")  # type: ignore[call-arg]
    # Transaction wrappers inherit TRNUID etc. from TrnRq/TrnRs, which are
    # decorated too
    stmtrq = STMTRQ(
        bankacctfrom=BANKACCTFROM(bankid="1", acctid="2", accttype="CHECKING")
    )
    STMTTRNRQ(trnuid="1", stmtrq=stmtrq)
    STMTTRNRQ(stmtrq=stmtrq)  # type: ignore[call-arg]
    # A model holding list items takes them positionally, checked against the
    # list item type, from the signature tools/gen_signatures.py writes out
    banktranlist = BANKTRANLIST(stmttrn, stmttrn, dtstart=now, dtend=now)
    assert_type(banktranlist[0], STMTTRN)
    BANKTRANLIST(dtstart=now, dtend=now)
    BANKTRANLIST(ledgerbal, dtstart=now, dtend=now)  # type: ignore[arg-type]
    BANKTRANLIST(stmttrn, dtstart=now)  # type: ignore[call-arg]
    BANKTRANLIST(stmttrn, dtstart="now", dtend=now)  # type: ignore[arg-type]
    BANKTRANLIST(stmttrn, dtstart=now, dtend=now, bogus=1)  # type: ignore[call-arg]
    # Inherited elements too
    INTRASYNCRQ(token="1", rejectifmissing=False)
    INTRASYNCRQ(token="1")  # type: ignore[call-arg]
    # ElementList items
    TAX1099RQ(2019, 2020, acctnum="1")
    TAX1099RQ("2019")  # type: ignore[arg-type]
    STMTRS(
        curdef="USD",
        bankacctfrom=BANKACCTFROM(bankid="1", acctid="2", accttype="CHECKING"),
        ledgerbal=ledgerbal,
    )


def check_header(v1: OFXHeaderV1, v2: OFXHeaderV2) -> None:
    assert_type(v1.ofxheader, int)
    assert_type(v1.version, int)
    assert_type(v1.charset, str)
    assert_type(v1.codec, str)
    assert_type(v2.version, int)


def check_properties(
    stmtrs: STMTRS,
    ccstmtrs: CCSTMTRS,
    invstmtrs: INVSTMTRS,
    stmttrnrs: STMTTRNRS,
    ccstmttrnrs: CCSTMTTRNRS,
    proftrnrs: PROFTRNRS,
    sonrs: SONRS,
    stmttrn: STMTTRN,
) -> None:
    assert_type(stmtrs.account, BANKACCTFROM)
    assert_type(stmtrs.transactions, BANKTRANLIST | None)
    assert_type(stmtrs.balance, LEDGERBAL)
    assert_type(stmtrs.trnuid, str | None)
    assert_type(stmtrs.cltcookie, str | None)
    assert_type(ccstmtrs.account, CCACCTFROM)
    assert_type(invstmtrs.account, INVACCTFROM)
    assert_type(invstmtrs.transactions, INVTRANLIST | None)
    assert_type(invstmtrs.positions, INVPOSLIST | None)
    assert_type(invstmtrs.balances, INVBAL | None)
    assert_type(stmttrnrs.statement, STMTRS | None)
    assert_type(ccstmttrnrs.statement, CCSTMTRS | None)
    assert_type(proftrnrs.profile, PROFRS | None)
    assert_type(sonrs.org, str)
    assert_type(sonrs.fid, str | None)
    # Origcurrency mixin
    assert_type(stmttrn.cursym, str | None)
    assert_type(stmttrn.currate, decimal.Decimal | None)
    assert_type(stmttrn.curtype, str | None)


def check_statements(
    ofx: OFX,
    bankmsgs: BANKMSGSRSV1,
    ccmsgs: CREDITCARDMSGSRSV1,
    invmsgs: INVSTMTMSGSRSV1,
    seclistmsgs: SECLISTMSGSRSV1,
) -> None:
    assert_type(bankmsgs.statements, list[STMTRS | STMTENDRS])
    assert_type(ccmsgs.statements, list[CCSTMTRS | CCSTMTENDRS])
    assert_type(invmsgs.statements, list[INVSTMTRS])
    assert_type(seclistmsgs.securities, list[SecInfo])
    assert_type(ofx.signon, SONRQ | SONRS)
    assert_type(ofx.securities, list[SecInfo])
    assert_type(ofx.statements, list[StatementRequest | Statement])


def check_list_items(
    stmtrs: STMTRS,
    invtranlist: INVTRANLIST,
    seclist: SECLIST,
    msgsetcore: MSGSETCORE,
    tax1099rq: TAX1099RQ,
) -> None:
    # ListAggregate items
    if stmtrs.banktranlist is not None:
        for stmttrn in stmtrs.banktranlist:
            assert_type(stmttrn, STMTTRN)
            assert_type(stmttrn.trnamt, decimal.Decimal)
        assert_type(stmtrs.banktranlist[0], STMTTRN)
    for invtran in invtranlist:
        if isinstance(invtran, BUYSTOCK):
            assert_type(invtran.buytype, BuyType)
        elif isinstance(invtran, INVBANKTRAN):
            assert_type(invtran.stmttrn, STMTTRN)
    assert_type(seclist[0], SecInfo)
    # ListElement items
    assert_type(msgsetcore[0], str)
    assert_type(tax1099rq[0], int)
    # Aggregates without list items are still list[Any]
    assert_type(stmtrs[0], Any)


def check_aliases(
    buystock: BUYSTOCK,
    sellmf: SELLMF,
    transfer: TRANSFER,
    invbanktran: INVBANKTRAN,
    posstock: POSSTOCK,
    stockinfo: STOCKINFO,
    oo: OO,
) -> None:
    # Typed shortcuts to SubAggregate attributes
    assert_type(buystock.fitid, str)
    assert_type(buystock.dttrade, datetime.datetime)
    assert_type(buystock.memo, str | None)
    assert_type(buystock.uniqueid, str)
    assert_type(buystock.units, decimal.Decimal)
    assert_type(buystock.total, decimal.Decimal)
    assert_type(buystock.subacctsec, str)
    assert_type(buystock.cursym, str | None)
    assert_type(sellmf.unitprice, decimal.Decimal)
    assert_type(sellmf.curtype, str | None)
    assert_type(transfer.dttrade, datetime.datetime)
    assert_type(transfer.uniqueidtype, str)
    assert_type(invbanktran.trnamt, decimal.Decimal)
    assert_type(invbanktran.dtposted, datetime.datetime)
    assert_type(posstock.mktval, decimal.Decimal)
    assert_type(posstock.dtpriceasof, datetime.datetime)
    assert_type(posstock.heldinacct, str)
    assert_type(posstock.currate, decimal.Decimal | None)
    assert_type(stockinfo.uniqueid, str)
    assert_type(oo.uniqueid, str)
    assert_type(oo.cursym, str | None)


def check_misspelled_attributes(stmtrs: STMTRS, buystock: BUYSTOCK) -> None:
    # Unknown attributes are errors, not Any
    stmtrs.ledgerbal.balamtt  # type: ignore[attr-defined]
    buystock.uniqeid  # type: ignore[attr-defined]
    # Proxy access without a typed shortcut works at runtime, but isn't typed
    stmtrs.balamt  # type: ignore[attr-defined]
