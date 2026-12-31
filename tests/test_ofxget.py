"""Unit tests for ofxtools.ofxget"""

# stdlib imports
import argparse
import collections
import concurrent.futures
import json
import os
import socket
import subprocess
import sys
import tempfile
import typing
import unittest
import urllib
import xml.etree.ElementTree as ET
from configparser import ConfigParser
from datetime import datetime
from io import BytesIO
from pathlib import Path
from unittest.mock import DEFAULT, Mock, patch
from urllib.error import HTTPError, URLError

# test imports
import base
import test_models_bank_stmt
import test_models_billpay_common
import test_models_invest
import test_models_msgsets
import test_models_signup

# local imports
from ofxtools import Parser, config, header, models, utils
from ofxtools.Client import (
    CcStmtEndRq,
    CcStmtRq,
    InvStmtRq,
    OFXClient,
    StmtEndRq,
    StmtRq,
)
from ofxtools.scripts import ofxget
from ofxtools.utils import UTC


class MakeArgParserTestCase(unittest.TestCase):
    def testMakeArgparser(self):
        # This is the lamest test ever
        argparser = ofxget.make_argparser()
        self.assertGreater(len(argparser._actions), 0)

    ###############################################################################
    # CLI METHODS
    ###############################################################################
    @property
    def args(self):
        return {
            "server": "2big2fail",
            "url": "http://example.com",
            "org": "Example",
            "fid": "666",
            "version": "103",
            "appid": "ofxtools",
            "appver": "0.7.0",
            "language": "ENG",
            "bankid": "1234567890",
            "brokerid": "example.com",
            "dtstart": "20070101000000",
            "dtend": "20071231000000",
            "dtasof": "20071231000000",
            "dtacctup": "",
            "checking": ["123", "234"],
            "savings": ["345", "456"],
            "moneymrkt": ["567", "678"],
            "creditline": ["789", "890"],
            "creditcard": ["111", "222"],
            "investment": ["333", "444"],
            "inctran": True,
            "incoo": False,
            "incpos": True,
            "incbal": True,
            "dryrun": True,
            "user": "porkypig",
            "clientuid": None,
            "unclosedelements": False,
            "pretty": False,
            "encoding": "",
            "charset": "",
            "unsafe": False,
            "all": False,
            "write": False,
            "savepass": False,
            "nonewfileuid": False,
            "useragent": "",
            "gen_newfileuid": True,
            "timeout": 2.0,
            "password": "",
            "skipprofile": False,
        }

    def testScanProfile(self):
        with patch("ofxtools.scripts.ofxget._scan_profile") as mock_scan_prof:
            with patch("builtins.print") as mock_print:
                ofxv1 = {
                    "versions": [102, 103],
                    "formats": [
                        {"pretty": False, "unclosedelements": True},
                        {"pretty": True, "unclosedelements": False},
                    ],
                }

                ofxv2 = {
                    "versions": [203],
                    "formats": [{"pretty": False}, {"pretty": True}],
                }

                signoninfo = {
                    "chgpinfirst": False,
                    "clientuidreq": False,
                    "authtokenfirst": False,
                    "mfachallengefirst": False,
                }

                mock_scan_prof.return_value = (ofxv1, ofxv2, signoninfo)
                args = self.args
                args["dryrun"] = False
                result = ofxget.scan_profile(args)
                self.assertIsNone(result, None)

                args, kwargs = mock_scan_prof.call_args

                self.assertEqual(len(args), 0)
                self.assertEqual(len(kwargs), 6)
                for arg in (
                    "url",
                    "org",
                    "fid",
                    "useragent",
                    "gen_newfileuid",
                    "timeout",
                ):
                    self.assertEqual(kwargs[arg], self.args[arg])

                args, kwargs = mock_print.call_args
                self.assertEqual(len(args), 1)
                self.assertEqual(json.loads(args[0]), [ofxv1, ofxv2, signoninfo])

    def testScanProfileNoResult(self):
        with patch("ofxtools.scripts.ofxget._scan_profile") as mock_scan_prof:
            with patch("builtins.print") as mock_print:
                mock_scan_prof.return_value = ({"versions": []}, {"versions": []}, {})
                args = self.args
                args["dryrun"] = False
                result = ofxget.scan_profile(args)
                self.assertIsNone(result, None)

                args, kwargs = mock_scan_prof.call_args

                self.assertEqual(len(args), 0)
                self.assertEqual(len(kwargs), 6)
                for arg in (
                    "url",
                    "org",
                    "fid",
                    "useragent",
                    "gen_newfileuid",
                    "timeout",
                ):
                    self.assertEqual(kwargs[arg], self.args[arg])

                args, kwargs = mock_print.call_args
                self.assertEqual(len(args), 1)

                self.maxDiff = None
                self.assertEqual(
                    args[0], f"Scan found no working formats for {self.args['url']}"
                )

    def testScanProfileWrite(self):
        with patch.multiple(
            "ofxtools.scripts.ofxget", _scan_profile=DEFAULT, write_config=DEFAULT
        ) as MOCKS:
            mock_scan_prof = MOCKS["_scan_profile"]
            mock_write_config = MOCKS["write_config"]

            ofxv1 = {
                "versions": [102, 103],
                "formats": [
                    {"pretty": False, "unclosedelements": True},
                    {"pretty": True, "unclosedelements": False},
                ],
            }

            ofxv2 = {
                "versions": [203],
                "formats": [{"pretty": False}, {"pretty": True}],
            }

            signoninfo = {
                "chgpinfirst": False,
                "clientuidreq": False,
                "authtokenfirst": False,
                "mfachallengefirst": False,
            }

            mock_scan_prof.return_value = (ofxv1, ofxv2, signoninfo)

            ARGS = collections.ChainMap({"write": True, "dryrun": False}, self.args)

            with patch("builtins.print"):
                result = ofxget.scan_profile(ARGS)

            self.assertEqual(result, None)

            args, kwargs = mock_scan_prof.call_args

            self.assertEqual(len(args), 0)
            self.assertEqual(len(kwargs), 6)
            for arg in ("url", "org", "fid", "useragent", "gen_newfileuid", "timeout"):
                self.assertEqual(kwargs[arg], self.args[arg])

            args, kwargs = mock_write_config.call_args
            self.assertEqual(len(args), 1)
            args = args[0]

            ARGS["version"] = 203  # best version
            self.assertEqual(dict(args), dict(ARGS))
            self.assertEqual(len(kwargs), 0)

    def testInitClient(self):
        args = self.args
        client = ofxget.init_client(args)
        self.assertIsInstance(client, OFXClient)
        self.assertEqual(str(client.version), args["version"])
        for arg in [
            "url",
            "org",
            "fid",
            "appid",
            "appver",
            "language",
            "bankid",
            "brokerid",
        ]:
            self.assertEqual(getattr(client, arg), args[arg])

    def testInitClientEncoding(self):
        # The header's encoding, for a request with characters ASCII lacks
        client = ofxget.init_client(self.args)
        self.assertIsNone(client.encoding)
        self.assertIsNone(client.charset)
        args = {**self.args, "encoding": "UTF-8", "charset": "1252"}
        client = ofxget.init_client(args)
        self.assertEqual(client.encoding, "UTF-8")
        self.assertEqual(client.charset, "1252")

    def testRequestProfile(self):
        with patch("ofxtools.Client.OFXClient.request_profile") as fake_rqprof:
            with patch("builtins.print") as mock_print:
                fake_rqprof.return_value = BytesIO(b"th-th-th-that's all folks!")

                output = ofxget.request_profile(self.args)
                self.assertEqual(output, None)

                args, kwargs = fake_rqprof.call_args
                self.assertEqual(len(args), 0)

                self.assertEqual(
                    kwargs,
                    {
                        "dryrun": self.args["dryrun"],
                        "gen_newfileuid": not self.args["nonewfileuid"],
                    },
                )

                args, kwargs = mock_print.call_args
                self.assertEqual(len(args), 1)
                self.assertEqual(args[0], "th-th-th-that's all folks!")
                self.assertEqual(len(kwargs), 0)

    def testRequestAcctinfo(self):
        """Unit test for ofxtools.scripts.ofxget.request_acctinfo()"""
        args = self.args
        args["dryrun"] = False

        with patch("ofxtools.scripts.ofxget._request_acctinfo") as fake_rq_acctinfo:
            with patch("getpass.getpass") as fake_getpass:
                with patch("builtins.print") as mock_print:
                    fake_getpass.return_value = "t0ps3kr1t"
                    fake_rq_acctinfo.return_value = BytesIO(
                        b"th-th-th-that's all folks!"
                    )

                    output = ofxget.request_acctinfo(self.args)
                    self.assertIsNone(output)

                    args, kwargs = fake_rq_acctinfo.call_args
                    self.assertEqual(len(args), 2)
                    args, passwd = args
                    self.assertEqual(args, self.args)
                    self.assertEqual(passwd, "anonymous00000000000000000000000")

                    self.assertEqual(len(kwargs), 0)

                    args, kwargs = mock_print.call_args
                    self.assertEqual(len(args), 1)
                    self.assertEqual(args[0], "th-th-th-that's all folks!")
                    self.assertEqual(len(kwargs), 0)

    def test_RequestAcctinfo(self):
        """Unit test for ofxtools.scripts.ofxget._request_acctinfo()"""
        args = self.args
        args["dryrun"] = False

        with patch("ofxtools.Client.OFXClient.request_accounts") as fake_rq_acctinfo:
            fake_rq_acctinfo.return_value = BytesIO(b"th-th-th-that's all folks!")

            output = ofxget._request_acctinfo(self.args, password="t0ps3kr1t")
            self.assertEqual(output.read(), (b"th-th-th-that's all folks!"))

            args, kwargs = fake_rq_acctinfo.call_args
            self.assertEqual(len(args), 2)
            passwd, dtacctup = args
            self.assertEqual(passwd, "t0ps3kr1t")
            self.assertEqual(dtacctup, datetime(1990, 1, 1, tzinfo=UTC))

            self.assertEqual(
                kwargs,
                {
                    "dryrun": self.args["dryrun"],
                    "gen_newfileuid": not self.args["nonewfileuid"],
                    "skip_profile": self.args["skipprofile"],
                },
            )

    def test_RequestAcctinfoOverrideDtacctup(self):
        """Nondefault `dtacctup` arg for ofxtools.scripts.ofxget._request_acctinfo()"""
        args = self.args
        args["dryrun"] = False
        args["dtacctup"] = "17760704"

        with patch("ofxtools.Client.OFXClient.request_accounts") as fake_rq_acctinfo:
            fake_rq_acctinfo.return_value = BytesIO(b"th-th-th-that's all folks!")

            output = ofxget._request_acctinfo(args, password="t0ps3kr1t")
            self.assertEqual(output.read(), (b"th-th-th-that's all folks!"))

            args, kwargs = fake_rq_acctinfo.call_args
            self.assertEqual(len(args), 2)
            passwd, dtacctup = args
            self.assertEqual(passwd, "t0ps3kr1t")
            self.assertEqual(dtacctup, datetime(1776, 7, 4, tzinfo=UTC))

            self.assertEqual(
                kwargs,
                {
                    "dryrun": False,
                    "gen_newfileuid": not self.args["nonewfileuid"],
                    "skip_profile": self.args["skipprofile"],
                },
            )

    def testMergeAcctinfo(self):
        """Unit test for ofxtools.scripts.ofxget._merge_acctinfo()"""
        cli = {"dryrun": True}
        config = {"pretty": False}
        args = collections.ChainMap(cli, config)

        markup = OFXClient("").serialize(ExtractAcctInfosTestCase.ofx)

        ofxget._merge_acctinfo(args, BytesIO(markup))

        # Have extracted bankid, brokerid, checking, creditcard, investment
        self.assertEqual(len(args), 7)
        self.assertEqual(args["dryrun"], True)
        self.assertEqual(args["pretty"], False)
        self.assertEqual(args["bankid"], "111000614")
        self.assertEqual(args["brokerid"], "111000614")
        self.assertEqual(args["checking"], ["123456789123456789"])
        self.assertEqual(args["creditcard"], ["123456789123456789"])
        self.assertEqual(args["investment"], ["123456789123456789"])

    def testRequestStmt(self):
        args = self.args
        args["dryrun"] = False

        with patch("getpass.getpass") as fake_getpass:
            fake_getpass.return_value = "t0ps3kr1t"
            with patch("ofxtools.Client.OFXClient.request_statements") as fake_rq_stmt:
                with patch("builtins.print") as mock_print:
                    fake_rq_stmt.return_value = BytesIO(b"th-th-th-that's all folks!")
                    output = ofxget.request_stmt(args)

                    self.assertEqual(output, None)

                    args, kwargs = fake_rq_stmt.call_args
                    password, *stmtrqs = args
                    self.assertEqual(password, "t0ps3kr1t")
                    self.assertEqual(
                        stmtrqs,
                        [
                            StmtRq(
                                acctid="123",
                                accttype="CHECKING",
                                dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                                dtend=datetime(2007, 12, 31, tzinfo=UTC),
                                inctran=True,
                            ),
                            StmtRq(
                                acctid="234",
                                accttype="CHECKING",
                                dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                                dtend=datetime(2007, 12, 31, tzinfo=UTC),
                                inctran=True,
                            ),
                            StmtRq(
                                acctid="345",
                                accttype="SAVINGS",
                                dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                                dtend=datetime(2007, 12, 31, tzinfo=UTC),
                                inctran=True,
                            ),
                            StmtRq(
                                acctid="456",
                                accttype="SAVINGS",
                                dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                                dtend=datetime(2007, 12, 31, tzinfo=UTC),
                                inctran=True,
                            ),
                            StmtRq(
                                acctid="567",
                                accttype="MONEYMRKT",
                                dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                                dtend=datetime(2007, 12, 31, tzinfo=UTC),
                                inctran=True,
                            ),
                            StmtRq(
                                acctid="678",
                                accttype="MONEYMRKT",
                                dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                                dtend=datetime(2007, 12, 31, tzinfo=UTC),
                                inctran=True,
                            ),
                            StmtRq(
                                acctid="789",
                                accttype="CREDITLINE",
                                dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                                dtend=datetime(2007, 12, 31, tzinfo=UTC),
                                inctran=True,
                            ),
                            StmtRq(
                                acctid="890",
                                accttype="CREDITLINE",
                                dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                                dtend=datetime(2007, 12, 31, tzinfo=UTC),
                                inctran=True,
                            ),
                            CcStmtRq(
                                acctid="111",
                                dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                                dtend=datetime(2007, 12, 31, tzinfo=UTC),
                                inctran=True,
                            ),
                            CcStmtRq(
                                acctid="222",
                                dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                                dtend=datetime(2007, 12, 31, tzinfo=UTC),
                                inctran=True,
                            ),
                            InvStmtRq(
                                acctid="333",
                                dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                                dtend=datetime(2007, 12, 31, tzinfo=UTC),
                                dtasof=datetime(2007, 12, 31, tzinfo=UTC),
                                inctran=True,
                                incoo=False,
                                incpos=True,
                                incbal=True,
                            ),
                            InvStmtRq(
                                acctid="444",
                                dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                                dtend=datetime(2007, 12, 31, tzinfo=UTC),
                                dtasof=datetime(2007, 12, 31, tzinfo=UTC),
                                inctran=True,
                                incoo=False,
                                incpos=True,
                                incbal=True,
                            ),
                        ],
                    )
                    self.assertEqual(
                        kwargs,
                        {
                            "dryrun": False,
                            "gen_newfileuid": True,
                            "skip_profile": False,
                        },
                    )

                    args, kwargs = mock_print.call_args
                    self.assertEqual(len(args), 1)
                    self.assertEqual(args[0], "th-th-th-that's all folks!")
                    self.assertEqual(len(kwargs), 0)

    def testRequestStmtDryrun(self):
        with patch("ofxtools.Client.OFXClient.request_statements") as fake_rq_stmt:
            with patch("builtins.print") as mock_print:
                fake_rq_stmt.return_value = BytesIO(b"th-th-th-that's all folks!")
                output = ofxget.request_stmt(self.args)

                self.assertEqual(output, None)

                args, kwargs = fake_rq_stmt.call_args
                password, *stmtrqs = args
                self.assertEqual(password, "anonymous00000000000000000000000")
                self.assertEqual(
                    stmtrqs,
                    [
                        StmtRq(
                            acctid="123",
                            accttype="CHECKING",
                            dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                            dtend=datetime(2007, 12, 31, tzinfo=UTC),
                            inctran=True,
                        ),
                        StmtRq(
                            acctid="234",
                            accttype="CHECKING",
                            dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                            dtend=datetime(2007, 12, 31, tzinfo=UTC),
                            inctran=True,
                        ),
                        StmtRq(
                            acctid="345",
                            accttype="SAVINGS",
                            dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                            dtend=datetime(2007, 12, 31, tzinfo=UTC),
                            inctran=True,
                        ),
                        StmtRq(
                            acctid="456",
                            accttype="SAVINGS",
                            dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                            dtend=datetime(2007, 12, 31, tzinfo=UTC),
                            inctran=True,
                        ),
                        StmtRq(
                            acctid="567",
                            accttype="MONEYMRKT",
                            dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                            dtend=datetime(2007, 12, 31, tzinfo=UTC),
                            inctran=True,
                        ),
                        StmtRq(
                            acctid="678",
                            accttype="MONEYMRKT",
                            dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                            dtend=datetime(2007, 12, 31, tzinfo=UTC),
                            inctran=True,
                        ),
                        StmtRq(
                            acctid="789",
                            accttype="CREDITLINE",
                            dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                            dtend=datetime(2007, 12, 31, tzinfo=UTC),
                            inctran=True,
                        ),
                        StmtRq(
                            acctid="890",
                            accttype="CREDITLINE",
                            dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                            dtend=datetime(2007, 12, 31, tzinfo=UTC),
                            inctran=True,
                        ),
                        CcStmtRq(
                            acctid="111",
                            dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                            dtend=datetime(2007, 12, 31, tzinfo=UTC),
                            inctran=True,
                        ),
                        CcStmtRq(
                            acctid="222",
                            dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                            dtend=datetime(2007, 12, 31, tzinfo=UTC),
                            inctran=True,
                        ),
                        InvStmtRq(
                            acctid="333",
                            dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                            dtend=datetime(2007, 12, 31, tzinfo=UTC),
                            dtasof=datetime(2007, 12, 31, tzinfo=UTC),
                            inctran=True,
                            incoo=False,
                            incpos=True,
                            incbal=True,
                        ),
                        InvStmtRq(
                            acctid="444",
                            dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                            dtend=datetime(2007, 12, 31, tzinfo=UTC),
                            dtasof=datetime(2007, 12, 31, tzinfo=UTC),
                            inctran=True,
                            incoo=False,
                            incpos=True,
                            incbal=True,
                        ),
                    ],
                )
                self.assertEqual(
                    kwargs,
                    {
                        "dryrun": True,
                        "gen_newfileuid": True,
                        "skip_profile": False,
                    },
                )

                args, kwargs = mock_print.call_args
                self.assertEqual(len(args), 1)
                self.assertEqual(args[0], "th-th-th-that's all folks!")
                self.assertEqual(len(kwargs), 0)

    def testRequestStmtEmpty(self):
        args = self.args
        args["dryrun"] = False
        for accttype in (
            "checking",
            "savings",
            "moneymrkt",
            "creditline",
            "creditcard",
            "investment",
        ):
            args[accttype] = []

        with patch("getpass.getpass") as fake_getpass:
            with patch("builtins.print"):
                fake_getpass.return_value = "t0ps3kr1t"
                with patch(
                    "ofxtools.Client.OFXClient.request_statements"
                ) as fake_rq_stmt:
                    fake_rq_stmt.return_value = BytesIO(b"th-th-th-that's all folks!")
                    with self.assertWarns(SyntaxWarning):
                        ofxget.request_stmt(args)

    def testRequestStmtend(self):
        args = self.args
        args["dryrun"] = False

        with patch("getpass.getpass") as fake_getpass:
            with patch("builtins.print") as mock_print:
                fake_getpass.return_value = "t0ps3kr1t"
                with patch(
                    "ofxtools.Client.OFXClient.request_statements"
                ) as fake_rq_stmtend:
                    fake_rq_stmtend.return_value = BytesIO(
                        b"th-th-th-that's all folks!"
                    )
                    output = ofxget.request_stmtend(args)

                    self.assertEqual(output, None)

                    args, kwargs = fake_rq_stmtend.call_args
                    password, *stmtrqs = args
                    self.assertEqual(password, "t0ps3kr1t")
                    self.assertEqual(
                        stmtrqs,
                        [
                            StmtEndRq(
                                acctid="123",
                                accttype="CHECKING",
                                dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                                dtend=datetime(2007, 12, 31, tzinfo=UTC),
                            ),
                            StmtEndRq(
                                acctid="234",
                                accttype="CHECKING",
                                dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                                dtend=datetime(2007, 12, 31, tzinfo=UTC),
                            ),
                            StmtEndRq(
                                acctid="345",
                                accttype="SAVINGS",
                                dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                                dtend=datetime(2007, 12, 31, tzinfo=UTC),
                            ),
                            StmtEndRq(
                                acctid="456",
                                accttype="SAVINGS",
                                dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                                dtend=datetime(2007, 12, 31, tzinfo=UTC),
                            ),
                            StmtEndRq(
                                acctid="567",
                                accttype="MONEYMRKT",
                                dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                                dtend=datetime(2007, 12, 31, tzinfo=UTC),
                            ),
                            StmtEndRq(
                                acctid="678",
                                accttype="MONEYMRKT",
                                dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                                dtend=datetime(2007, 12, 31, tzinfo=UTC),
                            ),
                            StmtEndRq(
                                acctid="789",
                                accttype="CREDITLINE",
                                dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                                dtend=datetime(2007, 12, 31, tzinfo=UTC),
                            ),
                            StmtEndRq(
                                acctid="890",
                                accttype="CREDITLINE",
                                dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                                dtend=datetime(2007, 12, 31, tzinfo=UTC),
                            ),
                            CcStmtEndRq(
                                acctid="111",
                                dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                                dtend=datetime(2007, 12, 31, tzinfo=UTC),
                            ),
                            CcStmtEndRq(
                                acctid="222",
                                dtstart=datetime(2007, 1, 1, tzinfo=UTC),
                                dtend=datetime(2007, 12, 31, tzinfo=UTC),
                            ),
                        ],
                    )
                    self.assertEqual(
                        kwargs,
                        {
                            "dryrun": False,
                            "gen_newfileuid": True,
                            "skip_profile": False,
                        },
                    )

                    args, kwargs = mock_print.call_args
                    self.assertEqual(len(args), 1)
                    self.assertEqual(args[0], "th-th-th-that's all folks!")
                    self.assertEqual(len(kwargs), 0)

    def testRequestTax1099(self):
        args = self.args
        args["dryrun"] = False
        args["years"] = [2017, 2018]
        args["acctnum"] = "12345"
        args["recid"] = "67890"
        args["pdf"] = True

        with patch("getpass.getpass") as fake_getpass:
            with patch("builtins.print") as mock_print:
                fake_getpass.return_value = "t0ps3kr1t"
                with patch(
                    "ofxtools.Client.OFXClient.request_tax1099"
                ) as fake_rq_tax1099:
                    fake_rq_tax1099.return_value = BytesIO(
                        b"th-th-th-that's all folks!"
                    )
                    output = ofxget.request_tax1099(args)

                    self.assertEqual(output, None)

                    args, kwargs = fake_rq_tax1099.call_args
                    password, *years = args
                    self.assertEqual(password, "t0ps3kr1t")
                    self.assertEqual(years, [2017, 2018])
                    self.assertEqual(
                        kwargs,
                        {
                            "acctnum": "12345",
                            "recid": "67890",
                            "include_pdf": True,
                            "dryrun": False,
                            "gen_newfileuid": True,
                            "skip_profile": False,
                        },
                    )

                    args, kwargs = mock_print.call_args
                    self.assertEqual(len(args), 1)
                    self.assertEqual(args[0], "th-th-th-that's all folks!")
                    self.assertEqual(len(kwargs), 0)


###############################################################################
# ARGUMENT/CONFIG HANDLERS
###############################################################################
class MkServerCfgTestCase(unittest.TestCase):
    """Unit tests for ofxtools.script.ofxget.mk_server_cfg()"""

    def testMkservercfg(self):
        with (
            patch("ofxtools.scripts.ofxget.USERCFG", new=ofxget.UserConfig()),
            patch("ofxtools.Client.OFXClient.uuid", return_value="DEADBEEF"),
        ):
            # Must have "server" arg
            with self.assertRaises(ValueError):
                ofxget.mk_server_cfg({"foo": "bar"})

            # "server" arg can't have been sourced from "url" arg
            with self.assertRaises(ValueError):
                ofxget.mk_server_cfg({"server": "foo", "url": "foo"})

            results = dict(
                ofxget.mk_server_cfg(
                    {
                        "server": "myserver",
                        "url": "https://ofxget.test.com",
                        "version": 203,
                        "org": "TEST",
                        "fid": "321",
                        "brokerid": "test.com",
                        "bankid": "11235813",
                        "user": "porkypig",
                        "pretty": True,
                        "unclosedelements": False,
                    }
                )
            )

            # A new CLIENTUID goes in the default section, for all servers;
            # configparser shows it in every section
            defaults = ofxget.USERCFG[ofxget.USERCFG.default_section]
            self.assertEqual(defaults["clientuid"], "DEADBEEF")
            self.assertEqual(results["clientuid"], "DEADBEEF")
            del results["clientuid"]

            # args equal to defaults are omitted from the results
            predicted = {
                "url": "https://ofxget.test.com",
                "org": "TEST",
                "fid": "321",
                "brokerid": "test.com",
                "bankid": "11235813",
                "user": "porkypig",
                "pretty": "true",
            }

            self.assertEqual(dict(results), predicted)

            for opt, val in predicted.items():
                self.assertEqual(ofxget.USERCFG["myserver"][opt], val)


class ArgConfigTestCase(unittest.TestCase):
    """
    Unit tests for ofxtools.scripts.ofxget.config2arg() and
    ofxtools.scripts.ofxget.arg2config()
    """

    def testList2config(self):
        for cfg in (
            "checking",
            "savings",
            "moneymrkt",
            "creditline",
            "creditcard",
            "investment",
            "years",
        ):
            self.assertEqual(ofxget.arg2config(cfg, list, ["123"]), "123")
            self.assertEqual(ofxget.arg2config(cfg, list, ["123", "456"]), "123, 456")

    def testBool2config(self):
        for cfg in (
            "dryrun",
            "unsafe",
            "unclosedelements",
            "pretty",
            "inctran",
            "incbal",
            "incpos",
            "incoo",
            "all",
            "write",
        ):
            self.assertEqual(ofxget.arg2config(cfg, bool, True), "true")
            self.assertEqual(ofxget.arg2config(cfg, bool, False), "false")

    def testInt2config(self):
        for cfg in ("version",):
            self.assertEqual(ofxget.arg2config(cfg, int, 1), "1")

    def testString2config(self):
        for cfg in (
            "url",
            "org",
            "fid",
            "appid",
            "appver",
            "bankid",
            "brokerid",
            "user",
            "clientuid",
            "language",
            "acctnum",
            "recid",
        ):
            self.assertEqual(ofxget.arg2config(cfg, str, "Something"), "Something")


class MergeConfigTestCase(unittest.TestCase):
    @property
    def args(self):
        return argparse.Namespace(
            server="2big2fail",
            dtstart="20070101000000",
            dtend="20071231000000",
            dtasof="20071231000000",
            checking=None,
            savings=["444"],
            moneymrkt=None,
            creditline=None,
            creditcard=["555"],
            investment=["666"],
            inctran=True,
            incoo=False,
            incpos=True,
            incbal=True,
            dryrun=True,
            user=None,
            clientuid=None,
            unclosedelements=False,
        )

    @classmethod
    def setUpClass(cls):
        # Monkey-patch ofxget.USERCFG
        default_cfg = """
        [2big2fail]
        version = 203
        pretty = true
        fid = 44
        org = 2big2fail
        """

        user_cfg = """
        [2big2fail]
        fid = 33
        user = porkypig
        savings = 111
        checking = 222, 333
        creditcard = 444, 555
        """

        cfg = ofxget.UserConfig()
        cfg.read_string(default_cfg)
        cfg.read_string(user_cfg)

        cls._USERCFG = ofxget.USERCFG
        ofxget.USERCFG = cfg

    @classmethod
    def tearDownClass(cls):
        # Undo monkey patches for ofxget.USERCFG
        #  ofxget.UserConfig = cls._UserConfig
        ofxget.USERCFG = cls._USERCFG

    def testMergeConfigUnknownFiArg(self):
        args = argparse.Namespace(server="3big4fail")
        with self.assertRaises(ValueError):
            ofxget.merge_config(args, ofxget.USERCFG)

    def testMergeConfig(self):
        # CLI args override the user config, which overrides the defaults
        merged = ofxget.merge_config(self.args, ofxget.USERCFG)
        self.assertEqual(merged["savings"], ["444"])  # CLI over config
        self.assertEqual(merged["creditcard"], ["555"])  # CLI over config
        self.assertEqual(merged["checking"], ["222", "333"])  # config, as a list
        self.assertEqual(merged["fid"], "33")  # later config file wins
        self.assertEqual(merged["org"], "2big2fail")
        self.assertEqual(merged["version"], 203)  # config, as an int
        self.assertIs(merged["pretty"], True)  # config, as a bool
        self.assertEqual(merged["user"], "porkypig")  # CLI user=None is unset
        self.assertEqual(merged["brokerid"], "")  # default
        self.assertEqual(merged["dtstart"], "20070101000000")

    def testMergeConfigUrlAsServer(self):
        # A URL passed in place of a server nickname is taken as the URL
        args = argparse.Namespace(server="https://ofx.example.com/ofx")
        merged = ofxget.merge_config(args, ofxget.USERCFG)
        self.assertEqual(merged["url"], "https://ofx.example.com/ofx")
        self.assertIsNone(merged["server"])

    def testMergeConfigNoUrlOrServer(self):
        # With neither, print the request's help and exit
        args = argparse.Namespace(request="stmt")
        with (
            patch("builtins.print") as fake_print,
            patch.object(ofxget, "make_argparser") as make_argparser,
        ):
            with self.assertRaises(SystemExit):
                ofxget.merge_config(args, ofxget.USERCFG)
        self.assertIn("Missing URL", fake_print.call_args.args[0])
        make_argparser().subparsers["stmt"].print_help.assert_called_once()

    def testMergeConfigListNeedsNoUrl(self):
        args = argparse.Namespace(request="list")
        merged = ofxget.merge_config(args, ofxget.USERCFG)
        self.assertEqual(merged["url"], "")


class ReadConfigTestCase(unittest.TestCase):
    def setUp(self):
        self.cfg = ofxget.UserConfig()
        self.cfg.read_string(
            """
            [myfi]
            url = https://ofx.example.com
            version = 103
            pretty = yes
            checking = 111, 222
            notasetting = whatever
            """
        )

    def testReadConfig(self):
        # Each setting is converted to the type of its default
        self.assertEqual(
            ofxget.read_config(self.cfg, "myfi"),
            {
                "url": "https://ofx.example.com",
                "version": 103,
                "pretty": True,
                "checking": ["111", "222"],
            },
        )

    def testReadConfigMissingSection(self):
        self.assertEqual(ofxget.read_config(self.cfg, "otherfi"), {})


class WriteConfigTestCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "ofxtools" / "ofxget.cfg"
        for patcher in (
            patch.object(ofxget, "USERCONFIGPATH", self.path),
            patch.object(ofxget.config, "USERCONFIGDIR", self.path.parent),
            patch.object(ofxget, "USERCFG", ofxget.UserConfig()),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)

    def args(self, **kwargs):
        args = {"server": "myfi", "url": "https://ofx.example.com", "dryrun": False}
        args.update(kwargs)
        return ofxget.ArgsType(args, ofxget.DEFAULTS)

    def testWriteConfig(self):
        ofxget.write_config(self.args(checking=["111", "222"]))
        cfg = ofxget.UserConfig()
        cfg.read(self.path)
        self.assertEqual(cfg["myfi"]["url"], "https://ofx.example.com")
        self.assertEqual(cfg["myfi"]["checking"], "111, 222")
        # A CLIENTUID is generated once, in the default section for all servers.
        # (configparser shows default keys in every section, so check the file.)
        self.assertIn("clientuid", cfg[cfg.default_section])
        self.assertEqual(self.path.read_text().count("clientuid"), 1)

    def testWriteConfigKeepsOtherServers(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text("[otherfi]\nurl = https://other.example.com\n")
        ofxget.write_config(self.args())
        cfg = ofxget.UserConfig()
        cfg.read(self.path)
        self.assertEqual(cfg["otherfi"]["url"], "https://other.example.com")
        self.assertEqual(cfg["myfi"]["url"], "https://ofx.example.com")

    def writeOver(self, old, **kwargs):
        """Write args over an existing config; return what's then read back"""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(old)
        ofxget.write_config(self.args(**kwargs))
        cfg = ofxget.UserConfig()
        cfg.read(self.path)
        return ofxget.read_config(cfg, "myfi")

    def testWriteConfigReplacesWithDefault(self):
        """Values equal to the defaults replace different ones already in the file"""
        old = "[myfi]\nversion = 102\npretty = true\nunclosedelements = true\n"
        cfg = self.writeOver(old, version=203, pretty=False, unclosedelements=False)
        self.assertEqual(cfg["version"], 203)
        self.assertIs(cfg["pretty"], False)
        self.assertIs(cfg["unclosedelements"], False)

        # Likewise for a value set for all servers
        cfg = self.writeOver("[DEFAULT]\nversion = 102\n", version=203)
        self.assertEqual(cfg["version"], 203)

    def testWriteConfigReplacesWithLibraryDefault(self):
        """The same, for a default that comes from the library's fi.cfg"""
        libcfg = ofxget.LibraryConfig()
        libcfg.read_string("[myfi]\nversion = 103\n")
        with patch.object(ofxget, "LIBCFG", libcfg):
            cfg = self.writeOver("[myfi]\nversion = 220\n", version=103)
        self.assertEqual(cfg["version"], 103)

    def testWriteConfigReplacesClientuid(self):
        """The global CLIENTUID replaces a different one set for the server"""
        old = "[DEFAULT]\nclientuid = GLOBAL\n[myfi]\nclientuid = MINE\n"
        cfg = self.writeOver(old, clientuid="GLOBAL")
        self.assertEqual(cfg["clientuid"], "GLOBAL")

    def testWriteConfigOmitsDefaults(self):
        """Values equal to the defaults aren't added to the file"""
        old = "[DEFAULT]\nclientuid = GLOBAL\n[myfi]\nuser = porkypig\n"
        cfg = self.writeOver(old, user="porkypig", clientuid="GLOBAL")
        self.assertEqual(
            cfg,
            {
                "clientuid": "GLOBAL",
                "user": "porkypig",
                "url": "https://ofx.example.com",
            },
        )
        self.assertEqual(self.path.read_text().count("clientuid"), 1)

    def testWriteConfigComparesParsedValues(self):
        """A value spelled differently in the file isn't a different value"""
        old = "[DEFAULT]\nclientuid = GLOBAL\npretty = no\n[myfi]\nuser = porkypig\n"
        cfg = self.writeOver(old, user="porkypig", clientuid="GLOBAL", pretty=False)
        self.assertIs(cfg["pretty"], False)
        # Not copied to the server's section, which still follows [DEFAULT]
        self.assertEqual(self.path.read_text().count("pretty"), 1)

    def testWriteConfigScan(self):
        """A scan's best format replaces all of an older one"""
        v1 = {"versions": [], "formats": []}
        v2 = {"versions": [203, 220], "formats": [{"pretty": False}]}
        best = ofxget._best_scan_format((v1, v2, {}))
        old = "[myfi]\nversion = 102\npretty = true\nunclosedelements = true\n"
        # scan_profile() puts the best format before the merged args
        merged = {"version": 102, "pretty": True, "unclosedelements": True}
        cfg = self.writeOver(old, **{**merged, **best})
        self.assertEqual(cfg["version"], 220)
        self.assertIs(cfg["pretty"], False)
        self.assertIs(cfg["unclosedelements"], False)

    def writeFromCli(self, old, *cli, lib=""):
        """
        Merge cli with an existing config, as ofxget does, and write it; return
        what's then read back, and the file
        """
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(old)
        libcfg = ofxget.LibraryConfig()
        libcfg.read_string(lib)
        # ofxget reads fi.cfg, then the user's config, into USERCFG
        ofxget.USERCFG.read_string(lib)
        ofxget.USERCFG.read(self.path)
        ns = ofxget.make_argparser().parse_args(["prof", "myfi", "--write", *cli])
        with patch.object(ofxget, "LIBCFG", libcfg):
            ofxget.write_config(ofxget.merge_config(ns, ofxget.USERCFG))
        cfg = ofxget.UserConfig()
        cfg.read_string(lib)
        cfg.read(self.path)
        return ofxget.read_config(cfg, "myfi"), self.path.read_text()

    def testWriteConfigClearsValue(self):
        """An empty value on the command line clears the one in the file"""
        old = "[myfi]\nurl = https://ofx.example.com\norg = MYFI\nfid = 1234\n"
        cfg, text = self.writeFromCli(old, "--org", "")
        self.assertEqual(cfg["org"], "")
        # Values not given on the command line are kept
        self.assertEqual(cfg["fid"], "1234")

        # Likewise for a value set for all servers
        old = "[DEFAULT]\norg = ALL\n[myfi]\nurl = https://ofx.example.com\n"
        cfg, text = self.writeFromCli(old, "--org", "")
        self.assertEqual(cfg["org"], "")

    def testWriteConfigClearsLibraryValue(self):
        """The same, for a value that comes from the library's fi.cfg"""
        lib = "[myfi]\nurl = https://ofx.example.com\norg = MYFI\n"
        cfg, text = self.writeFromCli("", "--org", "", lib=lib)
        self.assertEqual(cfg["org"], "")

    def testWriteConfigEmptyOmitted(self):
        """An empty value with nothing to clear isn't added to the file"""
        old = "[myfi]\nurl = https://ofx.example.com\n"
        cfg, text = self.writeFromCli(old, "--org", "")
        self.assertNotIn("org", text)
        # Nor is an empty value that wasn't given on the command line
        old = "[myfi]\nurl = https://ofx.example.com\norg = MYFI\n"
        cfg, text = self.writeFromCli(old, "--fid", "1234")
        self.assertEqual(cfg["org"], "MYFI")
        self.assertNotIn("clientuid =\n", text)

    def testWriteConfigDryrun(self):
        with self.assertWarns(SyntaxWarning):
            ofxget.write_config(self.args(dryrun=True))
        self.assertFalse(self.path.exists())


###############################################################################
# PROFILE SCAN
###############################################################################
class ScanProfileTestCase(unittest.TestCase):
    """Unit tests for ofxtools.scripts.ofxget._scan_profile() and helpers"""

    ofx = models.OFX(
        signonmsgsrsv1=test_models_msgsets.Signonmsgsrsv1TestCase.aggregate,
        profmsgsrsv1=test_models_msgsets.Profmsgsrsv1TestCase.aggregate,
    )

    @property
    def client(self):
        return OFXClient("https://ofx.test.com")

    errcount = 0

    def prof_result(self, version, prettyprint, close_elements, **kwargs):
        # Sequence of errors caught for futures.result() in _scan_profile()
        errors = (
            urllib.error.URLError(None, None),
            urllib.error.HTTPError(None, None, None, None, None),
            ConnectionError(),
            OSError(),
        )
        accept = [
            (102, False, False),
            (102, True, True),
            (103, False, False),
            (103, True, True),
            (203, False, True),
            (203, True, True),
        ]
        if (version, prettyprint, close_elements) in accept:
            ofx = self.client.serialize(
                ofx=self.ofx,
                version=version,
                prettyprint=prettyprint,
                close_elements=close_elements,
            )
            return BytesIO(ofx)
        else:
            error = errors[self.errcount % len(errors)]
            self.errcount += 1
            raise error

    def test_scanProfile(self):
        with patch("ofxtools.Client.OFXClient.request_profile") as mock_profrq:
            mock_profrq.side_effect = self.prof_result
            results = ofxget._scan_profile(None, None, None, None, None)

        ofxv1 = {
            "versions": [102, 103],
            "formats": [
                {"pretty": False, "unclosedelements": True},
                {"pretty": True, "unclosedelements": False},
            ],
        }

        ofxv2 = {"versions": [203], "formats": [{"pretty": False}, {"pretty": True}]}

        signoninfo = {
            "chgpinfirst": False,
            "clientuidreq": False,
            "authtokenfirst": False,
            "mfachallengefirst": False,
        }

        self.assertEqual(len(results), 3)
        self.assertEqual(results[0], ofxv1)
        self.assertEqual(results[1], ofxv2)
        self.assertEqual(results[2], signoninfo)

    def test_scanProfileNoResult(self):
        with patch("ofxtools.Client.OFXClient.request_profile") as mock_profrq:
            mock_profrq.side_effect = urllib.error.URLError(None, None)
            results = ofxget._scan_profile(None, None, None, None, None)

        self.assertEqual(len(results), 3)
        self.assertEqual(results[0], {"versions": [], "formats": []})
        self.assertEqual(results[1], {"versions": [], "formats": []})
        self.assertEqual(results[2], {})

    def testQueueScanResponse(self):
        """Test ofxget._queue_scans()"""
        with patch("ofxtools.Client.OFXClient.request_profile") as mock_profrq:
            mock_profrq.side_effect = self.prof_result

            futures = ofxget._queue_scans(
                self.client, gen_newfileuid=True, max_workers=1, timeout=1.0
            )

        # OFXv1: pretty, unclosed True/False for 6 versions; 4 * 4 = 16
        # OFXv2: pretty True/False for 7 versions ; 7 * 2 = 12
        self.assertEqual(len(futures), 30)

        for future, format in futures.items():
            self.assertIsInstance(future, concurrent.futures.Future)
            self.assertEqual(len(format), 2)
            version, format = format
            self.assertIn(
                version, [102, 103, 151, 160, 200, 201, 202, 203, 210, 211, 220]
            )
            self.assertEqual(len(format), 2)
            self.assertIsInstance(format["pretty"], bool)
            self.assertIsInstance(format["unclosedelements"], bool)
            if version >= 200:
                self.assertFalse(format["unclosedelements"])


class ReadScanResponseTestCase(unittest.TestCase):
    ofx = models.OFX(
        signonmsgsrsv1=test_models_msgsets.Signonmsgsrsv1TestCase.aggregate,
        profmsgsrsv1=test_models_msgsets.Profmsgsrsv1TestCase.aggregate,
    )

    @property
    def client(self):
        return OFXClient("https://ofx.test.com")

    def testReadScanResponse(self):
        markup = self.client.serialize(self.ofx)

        # Connection error: return False, empty SIGNONINFO parameters
        rq_errors = [
            URLError(""),
            HTTPError(None, None, None, None, None),
            ConnectionError(""),
            OSError(""),
            socket.timeout,
        ]

        for error in rq_errors:
            with patch("concurrent.futures.Future.result") as mock_result:
                mock_result.side_effect = error

                future = concurrent.futures.Future()
                result = ofxget._read_scan_response(future)

            self.assertEqual(len(result), 2)
            self.assertFalse(result[0])
            self.assertEqual(result[1], {})

        # No valid OFX: return False, empty SIGNONINFO parameters
        ofx_errors = [
            ET.ParseError(),
            Parser.ParseError(),
            header.OFXHeaderError(),
        ]
        for error in ofx_errors:
            with patch("concurrent.futures.Future.result") as mock_result:
                mock_result.return_value = BytesIO(markup)
                with patch(
                    "ofxtools.scripts.ofxget.extract_signoninfos"
                ) as mock_extract_signoninfos:
                    mock_extract_signoninfos.side_effect = error

                    future = concurrent.futures.Future()
                    result = ofxget._read_scan_response(future, read_signoninfo=True)

            self.assertEqual(len(result), 2)
            self.assertFalse(result[0])
            self.assertEqual(result[1], {})

        # Valid OFX with no good SIGNONINFO: return True, empty SIGNONINFO
        with patch("concurrent.futures.Future.result") as mock_result:
            mock_result.return_value = BytesIO(markup)
            with patch(
                "ofxtools.scripts.ofxget.extract_signoninfos"
            ) as mock_extract_signoninfos:
                mock_extract_signoninfos.side_effect = ValueError()

                future = concurrent.futures.Future()
                result = ofxget._read_scan_response(future, read_signoninfo=True)

            self.assertEqual(len(result), 2)
            self.assertTrue(result[0])
            self.assertEqual(result[1], {})

        # Valid OFX with good SIGNONINFO: return True, SIGNONINFO parameters
        with patch("concurrent.futures.Future.result") as mock_result:
            mock_result.return_value = BytesIO(markup)

            future = concurrent.futures.Future()
            result = ofxget._read_scan_response(future, read_signoninfo=True)

            self.assertEqual(len(result), 2)
            self.assertTrue(result[0])
            signoninfo = result[1]
            self.assertEqual(len(signoninfo), 4)
            self.assertEqual(
                set(signoninfo.keys()),
                set(
                    [
                        "chgpinfirst",
                        "clientuidreq",
                        "authtokenfirst",
                        "mfachallengefirst",
                    ]
                ),
            )


class CollateScanResultsTestCase(unittest.TestCase):
    def testCollateScanResults(self):
        formats_in = [
            {"pretty": True, "unclosedelements": True},
            {"pretty": False, "unclosedelements": True},
            {"pretty": False, "unclosedelements": False},
        ]

        v1 = [(160, formats_in), (102, formats_in), (103, formats_in)]
        v1_result = ofxget.collate_scan_results(v1)
        self.assertEqual(list(v1_result.keys()), ["versions", "formats"])
        self.assertEqual(v1_result["versions"], [102, 103, 160])

        self.assertEqual(
            v1_result["formats"],
            [
                {"pretty": False, "unclosedelements": False},
                {"pretty": False, "unclosedelements": True},
                {"pretty": True, "unclosedelements": True},
            ],
        )


###############################################################################
# OFX PARSING
###############################################################################
class VerifyStatusTestCase(unittest.TestCase):
    """Unit tests for ofxtools.scripts.ofxget.verify_status()"""

    status_good = models.STATUS(code=0, severity="INFO")
    status_bad = models.STATUS(code=1500, severity="ERROR")
    dtserver = datetime(2012, 5, 31, tzinfo=UTC)

    def test_verify_status(self):
        sonrs_good = models.SONRS(
            status=self.status_good, dtserver=self.dtserver, language="ENG"
        )

        ofxget.verify_status(sonrs_good)
        sonrs_bad = models.SONRS(
            status=self.status_bad, dtserver=self.dtserver, language="ENG"
        )
        with self.assertRaises(ValueError):
            ofxget.verify_status(sonrs_bad)


class AcctIsActiveTestCase(unittest.TestCase):
    """Unit tests for ofxtools.scripts.ofxget._acctIsActive()"""

    bankacctinfo = test_models_bank_stmt.BankacctinfoTestCase.aggregate
    ccacctinfo = test_models_bank_stmt.CcacctinfoTestCase.aggregate
    invacctinfo = test_models_invest.InvacctinfoTestCase.aggregate
    bpacctinfo = test_models_billpay_common.BpacctinfoTestCase.aggregate

    def testAcctIsActive(self):
        for acctinfo in (
            self.bankacctinfo,
            self.ccacctinfo,
            self.invacctinfo,
            self.bpacctinfo,
        ):
            acctinfo.svcstatus = "ACTIVE"
            self.assertTrue(ofxget._acctIsActive(acctinfo))
            for svcstatus in "PEND", "AVAIL":
                acctinfo.svcstatus = svcstatus
                self.assertFalse(ofxget._acctIsActive(acctinfo))


class ExtractSignonInfosTestCase(unittest.TestCase):
    """Unit tests for ofxtools.scripts.ofxget.extract_signoninfos()"""

    ofx = models.OFX(
        signonmsgsrsv1=test_models_msgsets.Signonmsgsrsv1TestCase.aggregate,
        profmsgsrsv1=test_models_msgsets.Profmsgsrsv1TestCase.aggregate,
    )

    @property
    def client(self):
        return OFXClient("https://ofx.test.com")

    def testExtractSignonInfos(self):
        markup = BytesIO(self.client.serialize(self.ofx))
        signoninfos = list(ofxget.extract_signoninfos(markup))
        self.assertEqual(len(signoninfos), 4)
        self.assertTrue(utils.all_equal(signoninfos))
        info = signoninfos[0]
        self.assertEqual(info.signonrealm, "AMERITRADE")
        self.assertEqual(info.min, 4)
        self.assertEqual(info.max, 32)
        self.assertEqual(info.chartype, "ALPHAORNUMERIC")
        self.assertTrue(info.casesen)
        self.assertFalse(info.special)
        self.assertFalse(info.spaces)
        self.assertFalse(info.pinch)
        self.assertFalse(info.chgpinfirst)


class ExtractAcctInfosTestCase(unittest.TestCase):
    """Unit tests for ofxtools.scripts.ofxget.extract_acctinfos()"""

    ofx = models.OFX(
        signonmsgsrsv1=test_models_msgsets.Signonmsgsrsv1TestCase.aggregate,
        signupmsgsrsv1=models.SIGNUPMSGSRSV1(
            test_models_signup.AcctinfotrnrsTestCase.aggregate
        ),
    )

    @property
    def client(self):
        return OFXClient("https://ofx.test.com")

    def test_extract_acctinfos(self):
        ofx = self.client.serialize(self.ofx)
        results = ofxget.extract_acctinfos(BytesIO(ofx))
        # results is an iterator - sorted by *ACCTINFO classname
        results = list(results)

        acctinfo = test_models_signup.AcctinfoTestCase.aggregate

        # HACK - Reuse base.OfxTestCase._eqAggregate to determine that
        # our results are the same as the children of
        # test_models_signup.AcctinfoTestCase, which was used to construct
        # self.ofx
        class Foo(unittest.TestCase, base.OfxTestCase): ...

        tc = Foo()

        for n in range(3):
            tc._eqAggregate(results[n], acctinfo[n])


###############################################################################
# CLI UTILITIES
###############################################################################
class FiIndexTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        parser = ConfigParser()
        parser["NAMES"] = {"server0": "0th Server", "server1": "1st Server"}
        parser["server0"] = {"url": "https://ofx.test.com"}
        parser["server1"] = {"url": "https://ofx.test.com"}

        cls.USERCFG = parser

    def testFiIndex(self):
        with patch("ofxtools.scripts.ofxget.USERCFG", new=self.USERCFG):
            servers = ofxget.fi_index()

        self.assertEqual(
            servers, [("0th Server", "server0"), ("1st Server", "server1")]
        )

    def testFiIndexMixedCaseNickname(self):
        # configparser lowercases [NAMES] keys, but not section names
        parser = ConfigParser()
        parser.read_string(
            "[NAMES]\nOakmark = Oakmark Funds\n[Oakmark]\nurl = https://ofx.test.com\n"
        )
        with patch("ofxtools.scripts.ofxget.USERCFG", new=parser):
            servers = ofxget.fi_index()

        self.assertEqual(servers, [("Oakmark Funds", "Oakmark")])

    def testFiCfgNames(self):
        # Every server in the shipped fi.cfg has a name for ``ofxget list``
        parser = ConfigParser()
        parser.read(ofxget.CONFIGPATH)
        with patch("ofxtools.scripts.ofxget.USERCFG", new=parser):
            servers = ofxget.fi_index()

        self.assertTrue(servers)
        self.assertEqual([nick for name, nick in servers if not name], [])

    def testListFisNoServer(self):
        # Page a table of every FI's name and nickname
        with patch("ofxtools.scripts.ofxget.USERCFG", new=self.USERCFG):
            with patch("pydoc.pager") as pager:
                ofxget.list_fis({"server": ""})

        lines = pager.call_args.args[0].splitlines()
        self.assertEqual(lines[0].split(), ["Name", "Nickname"])
        self.assertEqual(
            [line.split() for line in lines[2:]],
            [["0th", "Server", "server0"], ["1st", "Server", "server1"]],
        )

    def testListFisWithUnknownServer(self):
        with patch("ofxtools.scripts.ofxget.USERCFG", new=self.USERCFG):
            with self.assertRaises(ValueError):
                ofxget.list_fis({"server": "server2"})

    def testListFisWithKnownServer(self):
        # Print the FI's name and its config
        with patch("ofxtools.scripts.ofxget.USERCFG", new=self.USERCFG):
            with patch("builtins.print") as fake_print:
                ofxget.list_fis({"server": "server0"})

        printed = [call.args for call in fake_print.call_args_list]
        self.assertIn(("0th Server",), printed)
        self.assertIn(("url = https://ofx.test.com",), printed)


class SavePasswdTestCase(unittest.TestCase):
    def testSavePasswdDryRun(self):
        with self.assertWarns(SyntaxWarning):
            ofxget.save_passwd({"dryrun": True}, "t0ps3kr1t")

    def testSavePasswdEmptyPassword(self):
        with self.assertWarns(SyntaxWarning):
            ofxget.save_passwd({"dryrun": False, "nokeyring": False}, "")

    def testSavePasswdNoKeyring(self):
        HAS_KEYRING = ofxget.HAS_KEYRING
        try:
            ofxget.HAS_KEYRING = False
            with self.assertRaises(RuntimeError):
                ofxget.save_passwd({"dryrun": False, "nokeyring": False}, "t0ps3kr1t")
        finally:
            ofxget.HAS_KEYRING = HAS_KEYRING

    def testSavePasswdNoServer(self):
        # A URL passed in place of a server nickname leaves server=None
        with (
            patch.object(ofxget, "HAS_KEYRING", True),
            patch.object(ofxget, "keyring", create=True) as fake_keyring,
        ):
            with self.assertWarns(SyntaxWarning):
                ofxget.save_passwd(
                    {"dryrun": False, "nokeyring": False, "server": None}, "t0ps3kr1t"
                )
            fake_keyring.set_password.assert_not_called()

    def testSavePasswdDisabled(self):
        with self.assertWarns(SyntaxWarning):
            ofxget.save_passwd({"dryrun": False, "nokeyring": True}, "t0ps3kr1t")

    def testSavePasswd(self):
        with (
            patch.object(ofxget, "HAS_KEYRING", True),
            patch.object(ofxget, "keyring", create=True) as fake_keyring,
        ):
            ofxget.save_passwd(
                {"dryrun": False, "nokeyring": False, "server": "myserver"},
                "t0ps3kr1t",
            )
        fake_keyring.set_password.assert_called_once_with(
            "ofxtools", "myserver", "t0ps3kr1t"
        )


class RedactedTestCase(unittest.TestCase):
    def test_redacted(self):
        args = {"user": "alice", "password": "s3cr3t", "verbose": 2}
        self.assertEqual(
            ofxget._redacted(args), {"user": "alice", "password": "***", "verbose": 2}
        )
        self.assertEqual(args["password"], "s3cr3t")  # A copy; args is unchanged
        # No password to hide
        self.assertEqual(ofxget._redacted({"password": ""}), {"password": ""})
        self.assertEqual(ofxget._redacted({"user": "alice"}), {"user": "alice"})


class OutputStreamsTestCase(unittest.TestCase):
    """Run ofxget itself: the log goes to stderr, and never has the password."""

    PASSWORD = "s3cr3t-PASSWORD"

    def run_ofxget(self, *args):
        with tempfile.TemporaryDirectory() as home:
            env = dict(os.environ)
            for var in ("HOME", "USERPROFILE", "APPDATA"):
                env[var] = home
            env["XDG_CONFIG_HOME"] = os.path.join(home, ".config")
            env["XDG_CACHE_HOME"] = os.path.join(home, ".cache")
            env["XDG_DATA_HOME"] = os.path.join(home, ".local", "share")
            return subprocess.run(
                [sys.executable, "-m", "ofxtools.scripts.ofxget", *args],
                capture_output=True,
                text=True,
                env=env,
                cwd=home,
                timeout=60,
                check=True,
            )

    def test_stmt_dryrun_verbose(self):
        result = self.run_ofxget(
            "stmt",
            "--url", "https://example.invalid/ofx",
            "--org", "X",
            "--fid", "1",
            "--bankid", "123456789",
            "--user", "alice",
            "--password", self.PASSWORD,
            "--checking", "111",
            "--dryrun",
            "--skipprofile",
            "--nokeyring",
            "-vv",
        )  # fmt: skip
        # stdout is just the OFX request; the log is on stderr
        self.assertTrue(result.stdout.startswith("<?xml"), result.stdout[:200])
        self.assertNotIn("[DEBUG]", result.stdout)
        self.assertIn("[DEBUG]", result.stderr)
        self.assertIn("'password': '***'", result.stderr)
        self.assertNotIn(self.PASSWORD, result.stdout + result.stderr)


class LoggingConfigTestCase(unittest.TestCase):
    def configure(self, saved):
        """Run configure_logging() with saved as the user's config file."""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "logging.json"
            if saved is not None:
                path.write_text(json.dumps(saved))
            with (
                patch("ofxtools.config.LOGCONFIGPATH", path),
                patch("logging.config.dictConfig") as dictConfig,
            ):
                config.configure_logging()
            return dictConfig.call_args.args[0], json.loads(path.read_text())

    def test_default_logs_to_stderr(self):
        used, saved = self.configure(None)
        self.assertEqual(used["handlers"]["console"]["stream"], "ext://sys.stderr")
        self.assertEqual(saved, config.DEFAULTLOGCONFIG)

    def test_old_default_replaced(self):
        # A config file saved by an earlier version, logging to stdout
        used, saved = self.configure(config._STDOUT_LOGCONFIG)
        self.assertEqual(used["handlers"]["console"]["stream"], "ext://sys.stderr")
        self.assertEqual(saved, config.DEFAULTLOGCONFIG)

    def test_customized_config_kept(self):
        custom = json.loads(json.dumps(config._STDOUT_LOGCONFIG))
        custom["loggers"][""]["level"] = "INFO"
        used, saved = self.configure(custom)
        self.assertEqual(used, custom)
        self.assertEqual(saved, custom)


class MainTestCase(unittest.TestCase):
    def testMain(self):
        args = argparse.Namespace(verbose=1, request="list")
        mock_parser = Mock()
        mock_parser.parse_args.return_value = args

        def _merge_config(*args):
            return {"verbose": 1, "request": "list", "server": "server0"}

        _USERCFG = ConfigParser()
        _USERCFG["NAMES"] = {"0": "0th server"}
        _USERCFG["server0"] = {"url": "https://ofx.test.com"}

        with patch.multiple(
            "ofxtools.scripts.ofxget",
            make_argparser=mock_parser,
            merge_config=_merge_config,
            list_fis=DEFAULT,
            USERCFG=_USERCFG,
        ):
            # Don't reconfigure logging for the rest of the test run
            with patch("ofxtools.config.configure_logging") as configure_logging:
                ofxget.main()
            configure_logging.assert_called_once()


class ConvertDatetimeTestCase(unittest.TestCase):
    def _make_args(self, **kwargs):
        defaults = {"dtstart": "", "dtend": "", "dtasof": ""}
        defaults.update(kwargs)
        return collections.ChainMap(defaults)

    def test_all_empty(self):
        args = self._make_args()
        result = ofxget.convert_datetime(args)
        self.assertIsNone(result["start"])
        self.assertIsNone(result["end"])
        self.assertIsNone(result["asof"])

    def test_with_values(self):
        from ofxtools.utils import UTC

        args = self._make_args(dtstart="20070101", dtend="20071231", dtasof="20071231")
        result = ofxget.convert_datetime(args)
        self.assertEqual(result["start"], datetime(2007, 1, 1, tzinfo=UTC))
        self.assertEqual(result["end"], datetime(2007, 12, 31, tzinfo=UTC))
        self.assertEqual(result["asof"], datetime(2007, 12, 31, tzinfo=UTC))

    def test_mixed(self):
        from ofxtools.utils import UTC

        args = self._make_args(dtstart="20070101")
        result = ofxget.convert_datetime(args)
        self.assertEqual(result["start"], datetime(2007, 1, 1, tzinfo=UTC))
        self.assertIsNone(result["end"])
        self.assertIsNone(result["asof"])


class GetPasswdTestCase(unittest.TestCase):
    class KeyringError(Exception):
        """Stands in for keyring.errors.KeyringError"""

    def args(self, **kwargs):
        args = {
            "dryrun": False,
            "password": "",
            "nokeyring": False,
            "savepass": False,
            "server": "myserver",
        }
        args.update(kwargs)
        return args

    def get_passwd(self, args, keyring_password=None, keyring_error=None):
        """
        Call get_passwd(args) with a fake keyring and terminal prompt.
        Return the password, and the fake keyring and prompt.
        """
        with (
            patch.object(ofxget, "HAS_KEYRING", True),
            patch.object(ofxget, "keyring", create=True) as fake_keyring,
            patch("getpass.getpass", return_value="pr0mpt3d") as fake_getpass,
        ):
            fake_keyring.errors.KeyringError = self.KeyringError
            fake_keyring.get_password.return_value = keyring_password
            if keyring_error:
                fake_keyring.get_password.side_effect = keyring_error
            password = ofxget.get_passwd(args)
        return password, fake_keyring, fake_getpass

    def testGetPasswdDryrun(self):
        # The OFX spec's dummy password
        password, keyring, getpass_ = self.get_passwd(self.args(dryrun=True))
        self.assertEqual(password, "anonymous" + "0" * 23)
        keyring.get_password.assert_not_called()
        getpass_.assert_not_called()

    def testGetPasswdFromArgs(self):
        password, keyring, getpass_ = self.get_passwd(self.args(password="s3kr1t"))
        self.assertEqual(password, "s3kr1t")
        keyring.get_password.assert_not_called()
        getpass_.assert_not_called()

    def testGetPasswdFromKeyring(self):
        password, keyring, getpass_ = self.get_passwd(
            self.args(), keyring_password="k3yr1ng"
        )
        self.assertEqual(password, "k3yr1ng")
        keyring.get_password.assert_called_once_with("ofxtools", "myserver")
        getpass_.assert_not_called()

    def testGetPasswdNotInKeyring(self):
        password, _, getpass_ = self.get_passwd(self.args(), keyring_password=None)
        self.assertEqual(password, "pr0mpt3d")
        getpass_.assert_called_once()

    def testGetPasswdKeyringError(self):
        # A keyring failure is logged, and the user is prompted instead
        with self.assertLogs(ofxget.logger, "ERROR"):
            password, _, getpass_ = self.get_passwd(
                self.args(), keyring_error=self.KeyringError("locked")
            )
        self.assertEqual(password, "pr0mpt3d")
        getpass_.assert_called_once()

    def testGetPasswdKeyringSkipped(self):
        # --nokeyring, and --savepass (which asks for a new password), skip it
        for kwargs in ({"nokeyring": True}, {"savepass": True}):
            with self.subTest(**kwargs):
                password, keyring, _ = self.get_passwd(
                    self.args(**kwargs), keyring_password="k3yr1ng"
                )
                self.assertEqual(password, "pr0mpt3d")
                keyring.get_password.assert_not_called()

    def testGetPasswdNoServer(self):
        # A URL passed in place of a server nickname leaves server=None:
        # don't look up the keyring, just prompt
        args = {
            "dryrun": False,
            "password": "",
            "nokeyring": False,
            "savepass": False,
            "server": None,
        }
        with (
            patch.object(ofxget, "HAS_KEYRING", True),
            patch.object(ofxget, "keyring", create=True) as fake_keyring,
            patch("getpass.getpass", return_value="t0ps3kr1t"),
        ):
            self.assertEqual(ofxget.get_passwd(args), "t0ps3kr1t")
            fake_keyring.get_password.assert_not_called()


class SettingTypesTestCase(unittest.TestCase):
    """The setting-name groups that type ArgsType agree with DEFAULTS"""

    groups = {
        bool: ofxget.BoolSetting,
        int: ofxget.IntSetting,
        str: ofxget.StrSetting,
        list: ofxget.StrListSetting | ofxget.IntListSetting,
    }
    # Typed separately (str | None), or not in DEFAULTS
    others = {"server", "request"}

    @staticmethod
    def names(group):
        """Setting names in a Literal, or in a union of Literals"""
        if typing.get_origin(group) is typing.Literal:
            return set(typing.get_args(group))
        return set().union(*(typing.get_args(lit) for lit in typing.get_args(group)))

    def testDefaultsInMatchingGroup(self):
        for key, value in ofxget.DEFAULTS.items():
            if key in self.others:
                continue
            with self.subTest(key=key):
                self.assertIn(key, self.names(self.groups[type(value)]))

    def testGroupsOnlyKnownSettings(self):
        grouped = set().union(*(self.names(group) for group in self.groups.values()))
        self.assertEqual(grouped - set(ofxget.DEFAULTS), self.others - {"server"})


if __name__ == "__main__":
    unittest.main()
