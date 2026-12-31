"""Unit tests for ofxtools.Client"""

# stdlib imports
import re
import tempfile
import unittest
import xml.etree.ElementTree as ET
from datetime import datetime
from io import BytesIO
from pathlib import Path
from unittest.mock import DEFAULT, Mock, patch

# 3rd party imports
import pytest

# local imports
import test_models_msgsets as msgsets
import test_models_profile as profile

from ofxtools.Client import (
    CcStmtEndRq,
    CcStmtRq,
    InvStmtRq,
    OFXClient,
    StmtEndRq,
    StmtRq,
    _redact,
    wrap_stmtrq,
)
from ofxtools.header import make_header
from ofxtools.models.ofx import OFX
from ofxtools.models.profile import MSGSETLIST, PROFMSGSRSV1
from ofxtools.models.signon import SIGNONMSGSRQV1, SONRQ
from ofxtools.utils import UTC, indent, tostring_unclosed_elements

DEFAULT_APPID = "QWIN"
DEFAULT_APPVER = "2700"


class OFXClientV1TestCase(unittest.TestCase):
    @property
    def client(self):
        client = OFXClient(
            "https://example.com/ofx",
            userid="elmerfudd",
            org="FIORG",
            fid="FID",
            version=103,
            bankid="123456789",
            brokerid="example.com",
            persist_cookies=False,  # True is tested in test_client_http.py
        )
        # Mock out OFXClient._get_service_urls(), which hits the Internet.
        client._get_service_urls = Mock(
            return_value={StmtRq: "https://example.com/ofx"}
        )
        return client

    @property
    def stmtRq0(self):
        return StmtRq(
            acctid="111111",
            accttype="CHECKING",
            dtstart=datetime(2017, 1, 1, tzinfo=UTC),
            dtend=datetime(2017, 3, 31, tzinfo=UTC),
        )

    @property
    def stmtRq1(self):
        return StmtRq(
            acctid="222222",
            accttype="SAVINGS",
            dtstart=datetime(2017, 1, 1, tzinfo=UTC),
            dtend=datetime(2017, 3, 31, tzinfo=UTC),
        )

    @property
    def ccStmtRq(self):
        return CcStmtRq(
            acctid="333333",
            dtstart=datetime(2017, 1, 1, tzinfo=UTC),
            dtend=datetime(2017, 3, 31, tzinfo=UTC),
        )

    @property
    def invStmtRq(self):
        return InvStmtRq(
            acctid="444444",
            dtstart=datetime(2017, 1, 1, tzinfo=UTC),
            dtend=datetime(2017, 3, 31, tzinfo=UTC),
        )

    @property
    def stmtEndRq(self):
        return StmtEndRq(
            acctid="111111",
            accttype="CHECKING",
            dtstart=datetime(2017, 1, 1, tzinfo=UTC),
            dtend=datetime(2017, 3, 31, tzinfo=UTC),
        )

    @property
    def ccStmtEndRq(self):
        return CcStmtEndRq(
            acctid="222222",
            dtstart=datetime(2017, 1, 1, tzinfo=UTC),
            dtend=datetime(2017, 3, 31, tzinfo=UTC),
        )

    def testDtclient(self):
        now = datetime.now(UTC)
        then = self.client.dtclient()
        self.assertIsInstance(then, datetime)
        self.assertLess((then - now).seconds, 1)

    def testSignonEmptyFIORG(self):
        client = OFXClient("http://example.com", userid="porkypig")
        with patch("ofxtools.Client.OFXClient.dtclient") as mock_dtclient:
            mock_dtclient.return_value = datetime(2017, 4, 1, tzinfo=UTC)
            signon = client.signon("t0ps3kr1t")
            self.assertIsInstance(signon, SIGNONMSGSRQV1)
            signon = signon.sonrq
            self.assertIsInstance(signon, SONRQ)
            self.assertEqual(signon.dtclient, datetime(2017, 4, 1, tzinfo=UTC))
            self.assertEqual(signon.userid, "porkypig")
            self.assertEqual(signon.userpass, "t0ps3kr1t")
            self.assertEqual(signon.language, "ENG")
            self.assertIsNone(signon.fi)
            self.assertIsNone(signon.sesscookie)
            self.assertEqual(signon.appid, client.appid)
            self.assertEqual(signon.appver, client.appver)
            self.assertIsNone(signon.clientuid)

    def testSignonVersion102(self):
        # CLIENTUID wasn't defined until OFX version 1.0.3,
        # so it returns None if if initialized.
        client = OFXClient(
            "http://example.com", userid="porkypig", clientuid="DEADBEEF", version=102
        )
        signon = client.signon("t0ps3kr1t")
        self.assertIsInstance(signon, SIGNONMSGSRQV1)
        signon = signon.sonrq
        self.assertIsNone(signon.clientuid)

    def testRequestStatementsDryrun(self):
        with (
            patch.multiple("ofxtools.Client.OFXClient", dtclient=DEFAULT) as mock,
            patch("ofxtools.Client.uuid.uuid4", return_value="deadbeef"),
        ):
            mock["dtclient"].return_value = datetime(2017, 4, 1, tzinfo=UTC)

            dryrun = (
                self.client.request_statements("t0ps3kr1t", self.stmtRq0, dryrun=True)
                .read()
                .decode()
            )
            request = (
                "OFXHEADER:100\r\n"
                "DATA:OFXSGML\r\n"
                "VERSION:103\r\n"
                "SECURITY:NONE\r\n"
                "ENCODING:USASCII\r\n"
                "CHARSET:NONE\r\n"
                "COMPRESSION:NONE\r\n"
                "OLDFILEUID:NONE\r\n"
                "NEWFILEUID:DEADBEEF\r\n"
                "\r\n"
                "<OFX>"
                "<SIGNONMSGSRQV1>"
                "<SONRQ>"
                "<DTCLIENT>20170401000000.000[+0:UTC]</DTCLIENT>"
                "<USERID>elmerfudd</USERID>"
                "<USERPASS>t0ps3kr1t</USERPASS>"
                "<LANGUAGE>ENG</LANGUAGE>"
                "<FI>"
                "<ORG>FIORG</ORG>"
                "<FID>FID</FID>"
                "</FI>"
                f"<APPID>{DEFAULT_APPID}</APPID>"
                f"<APPVER>{DEFAULT_APPVER}</APPVER>"
                "</SONRQ>"
                "</SIGNONMSGSRQV1>"
                "<BANKMSGSRQV1>"
                "<STMTTRNRQ>"
                "<TRNUID>DEADBEEF</TRNUID>"
                "<STMTRQ>"
                "<BANKACCTFROM>"
                "<BANKID>123456789</BANKID>"
                "<ACCTID>111111</ACCTID>"
                "<ACCTTYPE>CHECKING</ACCTTYPE>"
                "</BANKACCTFROM>"
                "<INCTRAN>"
                "<DTSTART>20170101000000.000[+0:UTC]</DTSTART>"
                "<DTEND>20170331000000.000[+0:UTC]</DTEND>"
                "<INCLUDE>Y</INCLUDE>"
                "</INCTRAN>"
                "</STMTRQ>"
                "</STMTTRNRQ>"
                "</BANKMSGSRQV1>"
                "</OFX>"
            )
            self.assertEqual(dryrun, request)

    def _testRequest(self, fn, *args, **kwargs):
        """Mock out ``ofxtools.Client.OFXClient.post_request()``, which gets called by
        ``ofxtools.Client.OFXClient.download()``, then call the given function
        with the given arguments.

        Return the serialized data passed to ``ofxtools.Client.OFXClient.post_request()``
        by ``ofxtools.Client.OFXClient.download()`` (as a string, not bytes)
        """
        with patch("ofxtools.Client.OFXClient.post_request") as mock_post:
            with patch("uuid.uuid4") as mock_uuid:
                with patch("ofxtools.Client.OFXClient.dtclient") as mock_dtclient:
                    #  Mock out DTCLIENT/CLIENTUID to get static values, not dynamic
                    mock_dtclient.return_value = datetime(2017, 4, 1, tzinfo=UTC)
                    mock_uuid.return_value = "DEADBEEF"
                    #  Mock out OFXClient.post_request(), which gets called by
                    #  OFXClient.download()
                    mock_post.return_value = b"Some OFX Response"

                    #  post_request() itself, through urllib and requests, is
                    #  tested in test_client_http.py

                    #  With the necessary mocks in place, call the function with
                    #  the given arguments.
                    output = fn(*args, **kwargs)

                    # OFXClient.download() calls OFXClient.post_request() with these args:
                    #  self.url, serialized_request, timeout
                    rq_args = mock_post.call_args[0]

                    self.assertEqual(len(rq_args), 3)
                    self.assertEqual(rq_args[0], self.client.url)
                    self.assertEqual(rq_args[2], None)

                    # The tested function should return the output of download(),
                    # which itself returns the output of post_request()
                    self.assertEqual(output.read(), mock_post.return_value)

                    return rq_args[1].decode("utf_8")

    def testRequestStatements(self):
        data = self._testRequest(
            self.client.request_statements, "t0ps3kr1t", self.stmtRq0
        )

        request = (
            "OFXHEADER:100\r\n"
            "DATA:OFXSGML\r\n"
            "VERSION:103\r\n"
            "SECURITY:NONE\r\n"
            "ENCODING:USASCII\r\n"
            "CHARSET:NONE\r\n"
            "COMPRESSION:NONE\r\n"
            "OLDFILEUID:NONE\r\n"
            "NEWFILEUID:DEADBEEF\r\n"
            "\r\n"
            "<OFX>"
            "<SIGNONMSGSRQV1>"
            "<SONRQ>"
            "<DTCLIENT>20170401000000.000[+0:UTC]</DTCLIENT>"
            "<USERID>elmerfudd</USERID>"
            "<USERPASS>t0ps3kr1t</USERPASS>"
            "<LANGUAGE>ENG</LANGUAGE>"
            "<FI>"
            "<ORG>FIORG</ORG>"
            "<FID>FID</FID>"
            "</FI>"
            f"<APPID>{DEFAULT_APPID}</APPID>"
            f"<APPVER>{DEFAULT_APPVER}</APPVER>"
            "</SONRQ>"
            "</SIGNONMSGSRQV1>"
            "<BANKMSGSRQV1>"
            "<STMTTRNRQ>"
            "<TRNUID>DEADBEEF</TRNUID>"
            "<STMTRQ>"
            "<BANKACCTFROM>"
            "<BANKID>123456789</BANKID>"
            "<ACCTID>111111</ACCTID>"
            "<ACCTTYPE>CHECKING</ACCTTYPE>"
            "</BANKACCTFROM>"
            "<INCTRAN>"
            "<DTSTART>20170101000000.000[+0:UTC]</DTSTART>"
            "<DTEND>20170331000000.000[+0:UTC]</DTEND>"
            "<INCLUDE>Y</INCLUDE>"
            "</INCTRAN>"
            "</STMTRQ>"
            "</STMTTRNRQ>"
            "</BANKMSGSRQV1>"
            "</OFX>"
        )

        self.assertEqual(data, request)

    def testRequestStatementsEmpty(self):
        data = self._testRequest(self.client.request_statements, "t0ps3kr1t")

        request = (
            "OFXHEADER:100\r\n"
            "DATA:OFXSGML\r\n"
            "VERSION:103\r\n"
            "SECURITY:NONE\r\n"
            "ENCODING:USASCII\r\n"
            "CHARSET:NONE\r\n"
            "COMPRESSION:NONE\r\n"
            "OLDFILEUID:NONE\r\n"
            "NEWFILEUID:DEADBEEF\r\n"
            "\r\n"
            "<OFX>"
            "<SIGNONMSGSRQV1>"
            "<SONRQ>"
            "<DTCLIENT>20170401000000.000[+0:UTC]</DTCLIENT>"
            "<USERID>elmerfudd</USERID>"
            "<USERPASS>t0ps3kr1t</USERPASS>"
            "<LANGUAGE>ENG</LANGUAGE>"
            "<FI>"
            "<ORG>FIORG</ORG>"
            "<FID>FID</FID>"
            "</FI>"
            f"<APPID>{DEFAULT_APPID}</APPID>"
            f"<APPVER>{DEFAULT_APPVER}</APPVER>"
            "</SONRQ>"
            "</SIGNONMSGSRQV1>"
            "</OFX>"
        )

        self.assertEqual(data, request)

    def testRequestStatementsMultipleMixed(self):
        data = self._testRequest(
            self.client.request_statements,
            "t0ps3kr1t",
            self.stmtRq0,
            self.stmtRq1,
            self.ccStmtRq,
            self.invStmtRq,
            self.stmtEndRq,
            self.ccStmtEndRq,
        )

        self.maxDiff = None

        request = (
            "OFXHEADER:100\r\n"
            "DATA:OFXSGML\r\n"
            "VERSION:103\r\n"
            "SECURITY:NONE\r\n"
            "ENCODING:USASCII\r\n"
            "CHARSET:NONE\r\n"
            "COMPRESSION:NONE\r\n"
            "OLDFILEUID:NONE\r\n"
            "NEWFILEUID:DEADBEEF\r\n"
            "\r\n"
            "<OFX>"
            "<SIGNONMSGSRQV1>"
            "<SONRQ>"
            "<DTCLIENT>20170401000000.000[+0:UTC]</DTCLIENT>"
            "<USERID>elmerfudd</USERID>"
            "<USERPASS>t0ps3kr1t</USERPASS>"
            "<LANGUAGE>ENG</LANGUAGE>"
            "<FI>"
            "<ORG>FIORG</ORG>"
            "<FID>FID</FID>"
            "</FI>"
            f"<APPID>{DEFAULT_APPID}</APPID>"
            f"<APPVER>{DEFAULT_APPVER}</APPVER>"
            "</SONRQ>"
            "</SIGNONMSGSRQV1>"
            "<BANKMSGSRQV1>"
            "<STMTENDTRNRQ>"
            "<TRNUID>DEADBEEF</TRNUID>"
            "<STMTENDRQ>"
            "<BANKACCTFROM>"
            "<BANKID>123456789</BANKID>"
            "<ACCTID>111111</ACCTID>"
            "<ACCTTYPE>CHECKING</ACCTTYPE>"
            "</BANKACCTFROM>"
            "<DTSTART>20170101000000.000[+0:UTC]</DTSTART>"
            "<DTEND>20170331000000.000[+0:UTC]</DTEND>"
            "</STMTENDRQ>"
            "</STMTENDTRNRQ>"
            "<STMTTRNRQ>"
            "<TRNUID>DEADBEEF</TRNUID>"
            "<STMTRQ>"
            "<BANKACCTFROM>"
            "<BANKID>123456789</BANKID>"
            "<ACCTID>111111</ACCTID>"
            "<ACCTTYPE>CHECKING</ACCTTYPE>"
            "</BANKACCTFROM>"
            "<INCTRAN>"
            "<DTSTART>20170101000000.000[+0:UTC]</DTSTART>"
            "<DTEND>20170331000000.000[+0:UTC]</DTEND>"
            "<INCLUDE>Y</INCLUDE>"
            "</INCTRAN>"
            "</STMTRQ>"
            "</STMTTRNRQ>"
            "<STMTTRNRQ>"
            "<TRNUID>DEADBEEF</TRNUID>"
            "<STMTRQ>"
            "<BANKACCTFROM>"
            "<BANKID>123456789</BANKID>"
            "<ACCTID>222222</ACCTID>"
            "<ACCTTYPE>SAVINGS</ACCTTYPE>"
            "</BANKACCTFROM>"
            "<INCTRAN>"
            "<DTSTART>20170101000000.000[+0:UTC]</DTSTART>"
            "<DTEND>20170331000000.000[+0:UTC]</DTEND>"
            "<INCLUDE>Y</INCLUDE>"
            "</INCTRAN>"
            "</STMTRQ>"
            "</STMTTRNRQ>"
            "</BANKMSGSRQV1>"
            "<CREDITCARDMSGSRQV1>"
            "<CCSTMTENDTRNRQ>"
            "<TRNUID>DEADBEEF</TRNUID>"
            "<CCSTMTENDRQ>"
            "<CCACCTFROM>"
            "<ACCTID>222222</ACCTID>"
            "</CCACCTFROM>"
            "<DTSTART>20170101000000.000[+0:UTC]</DTSTART>"
            "<DTEND>20170331000000.000[+0:UTC]</DTEND>"
            "</CCSTMTENDRQ>"
            "</CCSTMTENDTRNRQ>"
            "<CCSTMTTRNRQ>"
            "<TRNUID>DEADBEEF</TRNUID>"
            "<CCSTMTRQ>"
            "<CCACCTFROM>"
            "<ACCTID>333333</ACCTID>"
            "</CCACCTFROM>"
            "<INCTRAN>"
            "<DTSTART>20170101000000.000[+0:UTC]</DTSTART>"
            "<DTEND>20170331000000.000[+0:UTC]</DTEND>"
            "<INCLUDE>Y</INCLUDE>"
            "</INCTRAN>"
            "</CCSTMTRQ>"
            "</CCSTMTTRNRQ>"
            "</CREDITCARDMSGSRQV1>"
            "<INVSTMTMSGSRQV1>"
            "<INVSTMTTRNRQ>"
            "<TRNUID>DEADBEEF</TRNUID>"
            "<INVSTMTRQ>"
            "<INVACCTFROM>"
            "<BROKERID>example.com</BROKERID>"
            "<ACCTID>444444</ACCTID>"
            "</INVACCTFROM>"
            "<INCTRAN>"
            "<DTSTART>20170101000000.000[+0:UTC]</DTSTART>"
            "<DTEND>20170331000000.000[+0:UTC]</DTEND>"
            "<INCLUDE>Y</INCLUDE>"
            "</INCTRAN>"
            "<INCOO>N</INCOO>"
            "<INCPOS>"
            "<INCLUDE>Y</INCLUDE>"
            "</INCPOS>"
            "<INCBAL>Y</INCBAL>"
            "</INVSTMTRQ>"
            "</INVSTMTTRNRQ>"
            "</INVSTMTMSGSRQV1>"
            "</OFX>"
        )

        self.assertEqual(data, request)

    def testRequestStatementsPrettyprint(self):
        client = OFXClient(
            "https://example.com/ofx",
            userid="elmerfudd",
            org="FIORG",
            fid="FID",
            version=103,
            prettyprint=True,
            bankid="123456789",
            brokerid="example.com",
            persist_cookies=False,
        )
        # Mock out OFXClient._get_service_urls(), which hits the Internet.
        client._get_service_urls = Mock(
            return_value={StmtRq: "https://example.com/ofx"}
        )
        data = self._testRequest(client.request_statements, "t0ps3kr1t", self.stmtRq0)

        request = (
            "OFXHEADER:100\r\n"
            "DATA:OFXSGML\r\n"
            "VERSION:103\r\n"
            "SECURITY:NONE\r\n"
            "ENCODING:USASCII\r\n"
            "CHARSET:NONE\r\n"
            "COMPRESSION:NONE\r\n"
            "OLDFILEUID:NONE\r\n"
            "NEWFILEUID:DEADBEEF\r\n"
            "\r\n"
            "<OFX>\n"
            "  <SIGNONMSGSRQV1>\n"
            "    <SONRQ>\n"
            "      <DTCLIENT>20170401000000.000[+0:UTC]</DTCLIENT>\n"
            "      <USERID>elmerfudd</USERID>\n"
            "      <USERPASS>t0ps3kr1t</USERPASS>\n"
            "      <LANGUAGE>ENG</LANGUAGE>\n"
            "      <FI>\n"
            "        <ORG>FIORG</ORG>\n"
            "        <FID>FID</FID>\n"
            "      </FI>\n"
            f"      <APPID>{DEFAULT_APPID}</APPID>\n"
            f"      <APPVER>{DEFAULT_APPVER}</APPVER>\n"
            "    </SONRQ>\n"
            "  </SIGNONMSGSRQV1>\n"
            "  <BANKMSGSRQV1>\n"
            "    <STMTTRNRQ>\n"
            "      <TRNUID>DEADBEEF</TRNUID>\n"
            "      <STMTRQ>\n"
            "        <BANKACCTFROM>\n"
            "          <BANKID>123456789</BANKID>\n"
            "          <ACCTID>111111</ACCTID>\n"
            "          <ACCTTYPE>CHECKING</ACCTTYPE>\n"
            "        </BANKACCTFROM>\n"
            "        <INCTRAN>\n"
            "          <DTSTART>20170101000000.000[+0:UTC]</DTSTART>\n"
            "          <DTEND>20170331000000.000[+0:UTC]</DTEND>\n"
            "          <INCLUDE>Y</INCLUDE>\n"
            "        </INCTRAN>\n"
            "      </STMTRQ>\n"
            "    </STMTTRNRQ>\n"
            "  </BANKMSGSRQV1>\n"
            "</OFX>"
        )

        self.assertEqual(data, request)

    def testRequestStatementsUnclosedTags(self):
        client = OFXClient(
            "https://example.com/ofx",
            userid="elmerfudd",
            org="FIORG",
            fid="FID",
            version=103,
            close_elements=False,
            bankid="123456789",
            brokerid="example.com",
            persist_cookies=False,
        )
        # Mock out OFXClient._get_service_urls(), which hits the Internet.
        client._get_service_urls = Mock(
            return_value={StmtRq: "https://example.com/ofx"}
        )
        data = self._testRequest(client.request_statements, "t0ps3kr1t", self.stmtRq0)

        request = (
            "OFXHEADER:100\r\n"
            "DATA:OFXSGML\r\n"
            "VERSION:103\r\n"
            "SECURITY:NONE\r\n"
            "ENCODING:USASCII\r\n"
            "CHARSET:NONE\r\n"
            "COMPRESSION:NONE\r\n"
            "OLDFILEUID:NONE\r\n"
            "NEWFILEUID:DEADBEEF\r\n"
            "\r\n"
            "<OFX>"
            "<SIGNONMSGSRQV1>"
            "<SONRQ>"
            "<DTCLIENT>20170401000000.000[+0:UTC]"
            "<USERID>elmerfudd"
            "<USERPASS>t0ps3kr1t"
            "<LANGUAGE>ENG"
            "<FI>"
            "<ORG>FIORG"
            "<FID>FID"
            "</FI>"
            f"<APPID>{DEFAULT_APPID}"
            f"<APPVER>{DEFAULT_APPVER}"
            "</SONRQ>"
            "</SIGNONMSGSRQV1>"
            "<BANKMSGSRQV1>"
            "<STMTTRNRQ>"
            "<TRNUID>DEADBEEF"
            "<STMTRQ>"
            "<BANKACCTFROM>"
            "<BANKID>123456789"
            "<ACCTID>111111"
            "<ACCTTYPE>CHECKING"
            "</BANKACCTFROM>"
            "<INCTRAN>"
            "<DTSTART>20170101000000.000[+0:UTC]"
            "<DTEND>20170331000000.000[+0:UTC]"
            "<INCLUDE>Y"
            "</INCTRAN>"
            "</STMTRQ>"
            "</STMTTRNRQ>"
            "</BANKMSGSRQV1>"
            "</OFX>"
        )

        self.assertEqual(data, request)

    def testRequestStatementsUnclosedTagsOFXv2(self):
        # OFX version 2 (XML) doesn't allow unclosed tags.
        # This is already checked by OFXClient.__init__(), so to test this
        # illegal state we have to be sneaky and change the attribute after
        # instantiation
        client = OFXClient(
            "https://example.com/ofx",
            userid="elmerfudd",
            org="FIORG",
            fid="FID",
            version=203,
            close_elements=True,
            bankid="123456789",
            brokerid="example.com",
        )
        client.close_elements = False
        with self.assertRaises(ValueError):
            self._testRequest(client.request_statements, "t0ps3kr1t", self.stmtRq0)

    def testRequestStatementsBadRequestType(self):
        # OFXClient.request_statements() pukes if you don't feed it one of the
        # special-purpose *STMTRQ/*STMTENDRQ NamedTuple instances
        with self.assertRaises(ValueError):
            self._testRequest(
                self.client.request_statements, "t0ps3kr1t", "I SHOULD BE A STMTRQ"
            )

    def testStmtRqRequiresAcct(self):
        # The account fields are required when the request is made, not
        # later when it's sent (where None fails validation)
        with self.assertRaises(TypeError):
            StmtRq(accttype="CHECKING")  # pyright: ignore[reportCallIssue]
        with self.assertRaises(TypeError):
            StmtEndRq(acctid="123")  # pyright: ignore[reportCallIssue]
        with self.assertRaises(TypeError):
            CcStmtRq()  # pyright: ignore[reportCallIssue]

    def testWrapStmtrqMixedGroup(self):
        # Every request wrapped together must be of the same type
        with self.assertRaises(TypeError):
            wrap_stmtrq(self.stmtRq0, [self.stmtRq0, self.ccStmtRq], self.client)

    def testRequestEndStatements(self):
        data = self._testRequest(
            self.client.request_statements, "t0ps3kr1t", self.stmtEndRq
        )

        request = (
            "OFXHEADER:100\r\n"
            "DATA:OFXSGML\r\n"
            "VERSION:103\r\n"
            "SECURITY:NONE\r\n"
            "ENCODING:USASCII\r\n"
            "CHARSET:NONE\r\n"
            "COMPRESSION:NONE\r\n"
            "OLDFILEUID:NONE\r\n"
            "NEWFILEUID:DEADBEEF\r\n"
            "\r\n"
            "<OFX>"
            "<SIGNONMSGSRQV1>"
            "<SONRQ>"
            "<DTCLIENT>20170401000000.000[+0:UTC]</DTCLIENT>"
            "<USERID>elmerfudd</USERID>"
            "<USERPASS>t0ps3kr1t</USERPASS>"
            "<LANGUAGE>ENG</LANGUAGE>"
            "<FI>"
            "<ORG>FIORG</ORG>"
            "<FID>FID</FID>"
            "</FI>"
            f"<APPID>{DEFAULT_APPID}</APPID>"
            f"<APPVER>{DEFAULT_APPVER}</APPVER>"
            "</SONRQ>"
            "</SIGNONMSGSRQV1>"
            "<BANKMSGSRQV1>"
            "<STMTENDTRNRQ>"
            "<TRNUID>DEADBEEF</TRNUID>"
            "<STMTENDRQ>"
            "<BANKACCTFROM>"
            "<BANKID>123456789</BANKID>"
            "<ACCTID>111111</ACCTID>"
            "<ACCTTYPE>CHECKING</ACCTTYPE>"
            "</BANKACCTFROM>"
            "<DTSTART>20170101000000.000[+0:UTC]</DTSTART>"
            "<DTEND>20170331000000.000[+0:UTC]</DTEND>"
            "</STMTENDRQ>"
            "</STMTENDTRNRQ>"
            "</BANKMSGSRQV1>"
            "</OFX>"
        )

        self.assertEqual(data, request)

    def testRequestEndStatementsMultipleMixed(self):
        data = self._testRequest(
            self.client.request_statements,
            "t0ps3kr1t",
            self.stmtEndRq,
            self.ccStmtEndRq,
        )

        request = (
            "OFXHEADER:100\r\n"
            "DATA:OFXSGML\r\n"
            "VERSION:103\r\n"
            "SECURITY:NONE\r\n"
            "ENCODING:USASCII\r\n"
            "CHARSET:NONE\r\n"
            "COMPRESSION:NONE\r\n"
            "OLDFILEUID:NONE\r\n"
            "NEWFILEUID:DEADBEEF\r\n"
            "\r\n"
            "<OFX>"
            "<SIGNONMSGSRQV1>"
            "<SONRQ>"
            "<DTCLIENT>20170401000000.000[+0:UTC]</DTCLIENT>"
            "<USERID>elmerfudd</USERID>"
            "<USERPASS>t0ps3kr1t</USERPASS>"
            "<LANGUAGE>ENG</LANGUAGE>"
            "<FI>"
            "<ORG>FIORG</ORG>"
            "<FID>FID</FID>"
            "</FI>"
            f"<APPID>{DEFAULT_APPID}</APPID>"
            f"<APPVER>{DEFAULT_APPVER}</APPVER>"
            "</SONRQ>"
            "</SIGNONMSGSRQV1>"
            "<BANKMSGSRQV1>"
            "<STMTENDTRNRQ>"
            "<TRNUID>DEADBEEF</TRNUID>"
            "<STMTENDRQ>"
            "<BANKACCTFROM>"
            "<BANKID>123456789</BANKID>"
            "<ACCTID>111111</ACCTID>"
            "<ACCTTYPE>CHECKING</ACCTTYPE>"
            "</BANKACCTFROM>"
            "<DTSTART>20170101000000.000[+0:UTC]</DTSTART>"
            "<DTEND>20170331000000.000[+0:UTC]</DTEND>"
            "</STMTENDRQ>"
            "</STMTENDTRNRQ>"
            "</BANKMSGSRQV1>"
            "<CREDITCARDMSGSRQV1>"
            "<CCSTMTENDTRNRQ>"
            "<TRNUID>DEADBEEF</TRNUID>"
            "<CCSTMTENDRQ>"
            "<CCACCTFROM>"
            "<ACCTID>222222</ACCTID>"
            "</CCACCTFROM>"
            "<DTSTART>20170101000000.000[+0:UTC]</DTSTART>"
            "<DTEND>20170331000000.000[+0:UTC]</DTEND>"
            "</CCSTMTENDRQ>"
            "</CCSTMTENDTRNRQ>"
            "</CREDITCARDMSGSRQV1>"
            "</OFX>"
        )

        self.assertEqual(data, request)

    def testRequestAccounts(self):
        data = self._testRequest(
            self.client.request_accounts,
            "t0ps3kr1t",
            datetime(1954, 10, 31, tzinfo=UTC),
        )

        request = (
            "OFXHEADER:100\r\n"
            "DATA:OFXSGML\r\n"
            "VERSION:103\r\n"
            "SECURITY:NONE\r\n"
            "ENCODING:USASCII\r\n"
            "CHARSET:NONE\r\n"
            "COMPRESSION:NONE\r\n"
            "OLDFILEUID:NONE\r\n"
            "NEWFILEUID:DEADBEEF\r\n"
            "\r\n"
            "<OFX>"
            "<SIGNONMSGSRQV1>"
            "<SONRQ>"
            "<DTCLIENT>20170401000000.000[+0:UTC]</DTCLIENT>"
            "<USERID>elmerfudd</USERID>"
            "<USERPASS>t0ps3kr1t</USERPASS>"
            "<LANGUAGE>ENG</LANGUAGE>"
            "<FI>"
            "<ORG>FIORG</ORG>"
            "<FID>FID</FID>"
            "</FI>"
            f"<APPID>{DEFAULT_APPID}</APPID>"
            f"<APPVER>{DEFAULT_APPVER}</APPVER>"
            "</SONRQ>"
            "</SIGNONMSGSRQV1>"
            "<SIGNUPMSGSRQV1>"
            "<ACCTINFOTRNRQ>"
            "<TRNUID>DEADBEEF</TRNUID>"
            "<ACCTINFORQ>"
            "<DTACCTUP>19541031000000.000[+0:UTC]</DTACCTUP>"
            "</ACCTINFORQ>"
            "</ACCTINFOTRNRQ>"
            "</SIGNUPMSGSRQV1>"
            "</OFX>"
        )

        self.assertEqual(data, request)

    def testRequestAccountsVersion(self):
        data = self._testRequest(
            self.client.request_accounts,
            "t0ps3kr1t",
            datetime(1954, 10, 31, tzinfo=UTC),
            version=102,
        )
        self.assertIn("VERSION:102\r\n", data)

    def testRequestProfile(self):
        # With no cached profile, ask for the FI's profile as of 1990
        data = self._testRequest(self.client._request_profile)

        request = (
            "OFXHEADER:100\r\n"
            "DATA:OFXSGML\r\n"
            "VERSION:103\r\n"
            "SECURITY:NONE\r\n"
            "ENCODING:USASCII\r\n"
            "CHARSET:NONE\r\n"
            "COMPRESSION:NONE\r\n"
            "OLDFILEUID:NONE\r\n"
            "NEWFILEUID:DEADBEEF\r\n"
            "\r\n"
            "<OFX>"
            "<SIGNONMSGSRQV1>"
            "<SONRQ>"
            "<DTCLIENT>20170401000000.000[+0:UTC]</DTCLIENT>"
            "<USERID>anonymous00000000000000000000000</USERID>"
            "<USERPASS>anonymous00000000000000000000000</USERPASS>"
            "<LANGUAGE>ENG</LANGUAGE>"
            "<FI>"
            "<ORG>FIORG</ORG>"
            "<FID>FID</FID>"
            "</FI>"
            f"<APPID>{DEFAULT_APPID}</APPID>"
            f"<APPVER>{DEFAULT_APPVER}</APPVER>"
            "</SONRQ>"
            "</SIGNONMSGSRQV1>"
            "<PROFMSGSRQV1>"
            "<PROFTRNRQ>"
            "<TRNUID>DEADBEEF</TRNUID>"
            "<PROFRQ>"
            "<CLIENTROUTING>NONE</CLIENTROUTING>"
            "<DTPROFUP>19900101000000.000[+0:UTC]</DTPROFUP>"
            "</PROFRQ>"
            "</PROFTRNRQ>"
            "</PROFMSGSRQV1>"
            "</OFX>"
        )
        self.assertEqual(data, request)

    def testRequestProfilePersist(self):
        # ``self.client`` makes a new client on each access; patch and call one
        client = self.client
        ofx = OFX(
            signonmsgsrsv1=msgsets.Signonmsgsrsv1TestCase.aggregate,
            profmsgsrsv1=msgsets.Profmsgsrsv1TestCase.aggregate,
        )
        profrs = (
            str(make_header(version=220))
            + ET.tostring(ofx.to_etree(), encoding="unicode")
        ).encode()
        with tempfile.TemporaryDirectory() as tmp:
            cachedir = Path(tmp) / "fiprofiles"
            with (
                patch("ofxtools.Client.DATADIR", Path(tmp)),
                patch(
                    "ofxtools.Client.OFXClient.post_request",
                    side_effect=AssertionError("unexpected network request"),
                ),
                patch.object(
                    client,
                    "_request_profile",
                    side_effect=lambda **kwargs: BytesIO(profrs),
                ),
            ):
                client.request_profile(persist=False)
                self.assertEqual(list(cachedir.iterdir()), [])

                client.request_profile()
                self.assertEqual(len(list(cachedir.iterdir())), 1)

    def _profile_markup(self, proftrnrs):
        ofx = OFX(
            signonmsgsrsv1=msgsets.Signonmsgsrsv1TestCase.aggregate,
            profmsgsrsv1=PROFMSGSRSV1(proftrnrs),
        )
        return (
            str(make_header(version=220))
            + ET.tostring(ofx.to_etree(), encoding="unicode")
        ).encode()

    def testGetServiceUrls(self):
        bank = msgsets.BankmsgsetTestCase.aggregate
        bank.bankmsgsetv1.msgsetcore.url = "https://bank.example.com"
        cc = msgsets.CreditcardmsgsetTestCase.aggregate
        cc.creditcardmsgsetv1.msgsetcore.url = "https://cc.example.com"
        cc.creditcardmsgsetv1.closingavail = False
        inv = msgsets.InvstmtmsgsetTestCase.aggregate
        inv.invstmtmsgsetv1.msgsetcore.url = "https://inv.example.com"
        proftrnrs = profile.ProftrnrsTestCase.aggregate
        proftrnrs.profrs.msgsetlist = MSGSETLIST(
            msgsets.SignonmsgsetTestCase.aggregate, bank, cc, inv
        )

        # Not self.client, which mocks out _get_service_urls()
        client = OFXClient("https://example.com/ofx")
        markup = self._profile_markup(proftrnrs)
        with patch.object(client, "request_profile", return_value=BytesIO(markup)):
            urls = client._get_service_urls()

        # CLOSINGAVAIL is Y for the bank but N for the credit card
        self.assertEqual(
            urls,
            {
                StmtRq: "https://bank.example.com",
                StmtEndRq: "https://bank.example.com",
                CcStmtRq: "https://cc.example.com",
                InvStmtRq: "https://inv.example.com",
            },
        )

    def testGetServiceUrlsMissingProfrs(self):
        proftrnrs = profile.ProftrnrsTestCase.aggregate
        proftrnrs.profrs = None

        # Not self.client, which mocks out _get_service_urls()
        client = OFXClient("https://example.com/ofx")
        markup = self._profile_markup(proftrnrs)
        with patch.object(client, "request_profile", return_value=BytesIO(markup)):
            with self.assertRaisesRegex(ValueError, "missing PROFRS"):
                client._get_service_urls()

    def testRequestTax1099Acctnum(self):
        data = self._testRequest(
            self.client.request_tax1099, "t0ps3kr1t", 2025, acctnum="12345"
        )
        self.assertIn(
            "<TAX1099RQ><ACCTNUM>12345</ACCTNUM><TAXYEAR>2025</TAXYEAR></TAX1099RQ>",
            data,
        )

    def testRequestTax1099IncludePdf(self):
        data = self._testRequest(
            self.client.request_tax1099, "t0ps3kr1t", 2025, include_pdf=True
        )
        self.assertIn(
            "<TAX1099RQ><TAXYEAR>2025</TAXYEAR>"
            "<INCLUDEPDFATTACHMENTS>Y</INCLUDEPDFATTACHMENTS></TAX1099RQ>",
            data,
        )


class OFXClientV2TestCase(unittest.TestCase):
    def testUnclosedTagsOFXv2(self):
        """OFXv2 (XML) doesn't support unclosed tags"""
        with self.assertRaises(ValueError):
            OFXClient(
                "https://example.com/ofx",
                userid="elmerfudd",
                org="FIORG",
                fid="FID",
                version=203,
                close_elements=False,
                bankid="123456789",
                brokerid="example.com",
            )


class RedactTestCase(unittest.TestCase):
    PASSWORD = "s3cr3t-PASSWORD"

    def test_redact(self):
        for ofx, redacted in (
            # XML, and SGML, whose elements needn't be closed
            ("<USERPASS>pw</USERPASS>", "<USERPASS>***</USERPASS>"),
            ("<USERPASS>pw<LANGUAGE>ENG", "<USERPASS>***<LANGUAGE>ENG"),
            # Whitespace before the next tag is kept, and so are empty elements
            ("<USERPASS>p w\n  <LANGUAGE>", "<USERPASS>***\n  <LANGUAGE>"),
            ("<USERPASS></USERPASS>", "<USERPASS>***</USERPASS>"),
            ("<USERPASS>pw", "<USERPASS>***"),
            ("<userpass>pw</userpass>", "<userpass>***</userpass>"),
            # Escaped markup is text
            ("<USERPASS>p&lt;w</USERPASS>", "<USERPASS>***</USERPASS>"),
            # Other elements are untouched
            (
                "<USERID>alice</USERID><USERPASS>pw</USERPASS><USERKEY>k</USERKEY>",
                "<USERID>alice</USERID><USERPASS>***</USERPASS><USERKEY>***</USERKEY>",
            ),
            ("<USERPASSWORD>x</USERPASSWORD>", "<USERPASSWORD>x</USERPASSWORD>"),
        ):
            with self.subTest(ofx=ofx):
                self.assertEqual(_redact(ofx), redacted)

    def test_redact_secret_elements(self):
        for tag in (
            "USERPASS",
            "NEWUSERPASS",
            "USERKEY",
            "AUTHTOKEN",
            "ACCESSKEY",
            "ACCESSTOKEN",
            "USERCRED1",
            "USERCRED2",
            "MFAPHRASEA",
        ):
            with self.subTest(tag=tag):
                self.assertEqual(
                    _redact(f"<{tag}>secret</{tag}>"), f"<{tag}>***</{tag}>"
                )

    def test_requests_log_no_password(self):
        # Every request that sends a password, in every format, at DEBUG
        client = OFXClientV1TestCase().client
        stmtrq = OFXClientV1TestCase().stmtRq0
        for version, prettyprint, close_elements in (
            (103, False, False),
            (103, True, True),
            (220, True, True),
        ):
            client.version = version
            client.prettyprint = prettyprint
            client.close_elements = close_elements
            for name, request in (
                (
                    "statements",
                    lambda: client.request_statements(
                        self.PASSWORD, stmtrq, dryrun=True
                    ),
                ),
                (
                    "accounts",
                    lambda: client.request_accounts(
                        self.PASSWORD, datetime(2017, 1, 1, tzinfo=UTC), dryrun=True
                    ),
                ),
                (
                    "tax1099",
                    lambda: client.request_tax1099(self.PASSWORD, 2017, dryrun=True),
                ),
            ):
                with self.subTest(name=name, version=version, pretty=prettyprint):
                    with self.assertLogs("ofxtools", "DEBUG") as logs:
                        sent = request().read().decode()
                    self.assertIn(self.PASSWORD, sent)  # The request still has it
                    log = "\n".join(logs.output)
                    self.assertNotIn(self.PASSWORD, log)
                    self.assertIn("<USERPASS>***", log)


class UtilitiesTestCase(unittest.TestCase):
    @property
    def root(self):
        root = ET.Element("ROOT")
        level1 = ET.SubElement(root, "LEVEL1")
        ET.SubElement(level1, "LEVEL2").text = "level2"
        ET.SubElement(root, "LEVEL1")
        return root

    def testIndent(self):
        root = self.root
        indent(root)
        result = ET.tostring(root).decode()
        self.assertEqual(
            result,
            (
                "<ROOT>\n"
                "  <LEVEL1>\n"
                "    <LEVEL2>level2</LEVEL2>\n"
                "  </LEVEL1>\n"
                "  <LEVEL1 />\n"
                "</ROOT>"
            ),
        )

    def testTostringUnclosedElements(self):
        result = tostring_unclosed_elements(self.root).decode()
        self.assertEqual(
            result,
            # The empty aggregate keeps its end tag, as SGML needs
            ("<ROOT><LEVEL1><LEVEL2>level2</LEVEL1><LEVEL1></LEVEL1></ROOT>"),
        )


###############################################################################
# Request encodings
###############################################################################
PASSWORD = "p\N{LATIN SMALL LETTER A WITH DIAERESIS}ss"


def dryrun(**kwargs):
    """The statement request an OFXClient made with kwargs sends"""
    client = OFXClient(
        "https://example.com/ofx", userid="elmerfudd", org="FIORG", fid="FID", **kwargs
    )
    return client.request_statements(
        PASSWORD,
        StmtRq(
            acctid="1", accttype="CHECKING", dtstart=datetime(2017, 1, 1, tzinfo=UTC)
        ),
        dryrun=True,
    ).read()


def test_request_ascii():
    # The OFXv1 header's default, ENCODING:USASCII and CHARSET:NONE, is ASCII
    with pytest.raises(
        UnicodeEncodeError,
        match=re.escape(
            "in <USERPASS>: the header declares ASCII (ENCODING:USASCII, "
            "CHARSET:NONE). Declare an encoding that has it, such as ENCODING:UTF-8"
        ),
    ):
        dryrun(version=103, bankid="123456789")


@pytest.mark.parametrize(
    "kwargs, header, password",
    [
        pytest.param(
            {"charset": "1252"},
            b"ENCODING:USASCII\r\nCHARSET:1252",
            PASSWORD.encode("cp1252"),
            id="v1 1252",
        ),
        pytest.param(
            {"encoding": "UTF-8"},
            b"ENCODING:UTF-8\r\nCHARSET:NONE",
            PASSWORD.encode(),
            id="v1 UTF-8",
        ),
        pytest.param(
            {"version": 220},
            b'encoding="UTF-8"',
            PASSWORD.encode(),
            id="v2",
        ),
        pytest.param(
            # OFXv2 has no CHARSET
            {"version": 220, "charset": "1252"},
            b'encoding="UTF-8"',
            PASSWORD.encode(),
            id="v2, CHARSET ignored",
        ),
        pytest.param(
            {"version": 220, "encoding": "USASCII"},
            b'encoding="USASCII"',
            b"p&#228;ss",
            id="v2 USASCII",
        ),
    ],
)
def test_request_encoding(kwargs, header, password, caplog):
    kwargs.setdefault("version", 103)
    with caplog.at_level("DEBUG", logger="ofxtools.Client"):
        data = dryrun(bankid="123456789", **kwargs)
    assert header in data
    assert b"<USERPASS>" + password + b"<" in data
    # The request is logged in any encoding, without the password
    assert "<USERPASS>***<" in caplog.text
    assert "ss<" not in caplog.text


if __name__ == "__main__":
    unittest.main()
