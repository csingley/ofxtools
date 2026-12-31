"""Unit tests for ofxtools.header"""

# stdlib imports
import re
import unittest
import uuid
from collections.abc import Mapping
from io import BytesIO
from typing import Any
from unittest.mock import patch
from xml.etree.ElementTree import Element

# 3rd party imports
import pytest
from timing import assert_linear

# local imports
import ofxtools


class OFXHeaderTestMixin:
    # Override in subclass
    headerClass: (
        type[ofxtools.header.OFXHeaderV1] | type[ofxtools.header.OFXHeaderV2] | None
    ) = None
    defaultVersion: int | None = None
    valid: Mapping[str, Any] | None = None
    invalid: Mapping[str, Any] | None = None

    body = """
    <OFX>
        <SIGNONMSGSRSV1>
            <SONRS>
                <STATUS>
                    <CODE>0</CODE>
                    <SEVERITY>INFO</SEVERITY>
                </STATUS>
                <DTSERVER>20051029101003</DTSERVER>
                <LANGUAGE>ENG</LANGUAGE>
                <DTPROFUP>19991029101003</DTPROFUP>
                <DTACCTUP>20031029101003</DTACCTUP>
                <FI>
                    <ORG>NCH</ORG>
                    <FID>1001</FID>
                </FI>
            </SONRS>
        </SIGNONMSGSRSV1>
    </OFX>
    """.strip()

    def testValid(self):
        for attr, values in self.valid.items():
            for value in values:
                # Test class constructor with valid overrides
                kw = {attr: value}
                if attr != "version":
                    kw["version"] = self.defaultVersion
                header = self.headerClass(**kw)
                self.assertEqual(getattr(header, attr), value)

                # Test parse() with valid fields
                rawheader = str(header)
                (header_dupe, rest) = self.headerClass.parse(rawheader)
                for attrName, attr_ in self.headerClass.__dict__.items():
                    if hasattr(attr_, "convert"):
                        attr1 = getattr(header, attrName)
                        attr2 = getattr(header_dupe, attrName)
                        self.assertEqual(attr1, attr2)

    def testInvalid(self):
        for attr, values in self.invalid.items():
            for value in values:
                # Test class constructor with invalid overrides
                kw = {attr: value}
                if attr != "version":
                    kw["version"] = self.defaultVersion
                with self.assertRaises(ofxtools.header.OFXHeaderError):
                    self.headerClass(**kw)


class OFXHeaderV1TestCase(unittest.TestCase, OFXHeaderTestMixin):
    headerClass = ofxtools.header.OFXHeaderV1
    defaultVersion = 102
    valid = {
        "ofxheader": (100,),
        "data": ("OFXSGML",),
        # OFXHeader version 100 supports message sets from later versions
        "version": (102, 103, 151, 160, 200, 203),
        "security": ("NONE", "TYPE1"),
        "encoding": ("USASCII", "UNICODE", "UTF-8"),
        "charset": ("ISO-8859-1", "1252", "NONE"),
        "compression": ("NONE",),
        "oldfileuid": (str(uuid.uuid4()),),
        "newfileuid": (str(uuid.uuid4()),),
    }
    invalid = {
        "ofxheader": (200,),
        "data": ("XML",),
        "version": (1111,),
        "security": ("TYPE2",),
        "encoding": ("UTF-16",),
        "charset": ("ISO-8859-7",),
        "compression": ("GZIP",),
        "oldfileuid": ("abc" * 36,),
        "newfileuid": ("abc" * 36,),
    }
    body_utf8 = """
    <OFX>
        <SIGNONMSGSRSV1>
            <SONRS>
                <STATUS>
                    <CODE>0</CODE>
                    <SEVERITY>INFO</SEVERITY>
                </STATUS>
                <DTSERVER>20051029101003</DTSERVER>
                <LANGUAGE>ENG</LANGUAGE>
                <DTPROFUP>19991029101003</DTPROFUP>
                <DTACCTUP>20031029101003</DTACCTUP>
                <FI>
                    <ORG>漢字</ORG>
                    <FID>1001</FID>
                </FI>
            </SONRS>
        </SIGNONMSGSRSV1>
    </OFX>
    """.strip()
    body_cp1252 = """
    <OFX>
        <SIGNONMSGSRSV1>
            <SONRS>
                <STATUS>
                    <CODE>0</CODE>
                    <SEVERITY>INFO</SEVERITY>
                </STATUS>
                <DTSERVER>20051029101003</DTSERVER>
                <LANGUAGE>ENG</LANGUAGE>
                <DTPROFUP>19991029101003</DTPROFUP>
                <DTACCTUP>20031029101003</DTACCTUP>
                <FI>
                    <ORG>Motörhead</ORG>
                    <FID>1001</FID>
                </FI>
            </SONRS>
        </SIGNONMSGSRSV1>
    </OFX>
    """.strip()

    def testParseHeaderDefaults(self):
        """Test parse_header() with default values for OFXv1"""
        header = str(self.headerClass(self.defaultVersion))
        ofx = header + self.body
        ofx = BytesIO(ofx.encode("ascii"))
        ofxheader, body = ofxtools.header.parse_header(ofx)

        self.assertEqual(ofxheader.ofxheader, 100)
        self.assertEqual(ofxheader.data, "OFXSGML")
        self.assertEqual(ofxheader.version, self.defaultVersion)
        self.assertEqual(ofxheader.security, "NONE")
        self.assertEqual(ofxheader.encoding, "USASCII")
        self.assertEqual(ofxheader.charset, "NONE")
        self.assertEqual(ofxheader.compression, "NONE")
        self.assertEqual(ofxheader.oldfileuid, "NONE")
        self.assertEqual(ofxheader.newfileuid, "NONE")

        self.assertEqual(body, self.body)

    def testParseHeaderLatin1(self):
        """Test parse_header() with ISO-8859-1 charset"""
        header = str(
            self.headerClass(
                self.defaultVersion, encoding="USASCII", charset="ISO-8859-1"
            )
        )
        ofx = header + self.body
        ofx = BytesIO(ofx.encode("latin_1"))
        ofxheader, body = ofxtools.header.parse_header(ofx)

        self.assertEqual(ofxheader.ofxheader, 100)
        self.assertEqual(ofxheader.data, "OFXSGML")
        self.assertEqual(ofxheader.version, self.defaultVersion)
        self.assertEqual(ofxheader.security, "NONE")
        self.assertEqual(ofxheader.encoding, "USASCII")
        self.assertEqual(ofxheader.charset, "ISO-8859-1")
        self.assertEqual(ofxheader.compression, "NONE")
        self.assertEqual(ofxheader.oldfileuid, "NONE")
        self.assertEqual(ofxheader.newfileuid, "NONE")

        self.assertEqual(body, self.body)

    def testParseHeader1252(self):
        """Test parse_header() with 1252 charset"""
        # Issue #25, whose file declared ENCODING:USASCII, CHARSET:1252
        header = str(
            self.headerClass(self.defaultVersion, encoding="USASCII", charset="1252")
        )
        ofx = header + self.body_cp1252
        ofx = BytesIO(ofx.encode("cp1252"))
        ofxheader, body = ofxtools.header.parse_header(ofx)

        self.assertEqual(ofxheader.ofxheader, 100)
        self.assertEqual(ofxheader.data, "OFXSGML")
        self.assertEqual(ofxheader.version, self.defaultVersion)
        self.assertEqual(ofxheader.security, "NONE")
        self.assertEqual(ofxheader.encoding, "USASCII")
        self.assertEqual(ofxheader.charset, "1252")
        self.assertEqual(ofxheader.compression, "NONE")
        self.assertEqual(ofxheader.oldfileuid, "NONE")
        self.assertEqual(ofxheader.newfileuid, "NONE")

        self.assertEqual(body, self.body_cp1252)

    def testParseHeaderUnicode(self):
        """Test parse_header() with UTF-8 charset"""
        # Issue #49
        header = str(
            self.headerClass(self.defaultVersion, encoding="UTF-8", charset="NONE")
        )
        ofx = header + self.body_utf8
        ofx = BytesIO(ofx.encode("utf_8"))
        ofxheader, body = ofxtools.header.parse_header(ofx)

        self.assertEqual(ofxheader.ofxheader, 100)
        self.assertEqual(ofxheader.data, "OFXSGML")
        self.assertEqual(ofxheader.version, self.defaultVersion)
        self.assertEqual(ofxheader.security, "NONE")
        self.assertEqual(ofxheader.encoding, "UTF-8")
        self.assertEqual(ofxheader.charset, "NONE")
        self.assertEqual(ofxheader.compression, "NONE")
        self.assertEqual(ofxheader.oldfileuid, "NONE")
        self.assertEqual(ofxheader.newfileuid, "NONE")

        self.assertEqual(body, self.body_utf8)

    def testParseHeaderV1NoBlankLineBetweenHeaderAndBody(self):
        """
        Although it breaks the OFX v1 spec, we don't require an empty line
        between header and message body
        """
        header = str(self.headerClass(self.defaultVersion))
        ofx = header.strip() + "\r\n" + self.body
        ofx = BytesIO(ofx.encode("ascii"))
        ofxheader, body = ofxtools.header.parse_header(ofx)

        self.assertEqual(ofxheader.ofxheader, 100)
        self.assertEqual(ofxheader.data, "OFXSGML")
        self.assertEqual(ofxheader.version, self.defaultVersion)
        self.assertEqual(ofxheader.security, "NONE")
        self.assertEqual(ofxheader.encoding, "USASCII")
        self.assertEqual(ofxheader.charset, "NONE")
        self.assertEqual(ofxheader.compression, "NONE")
        self.assertEqual(ofxheader.oldfileuid, "NONE")
        self.assertEqual(ofxheader.newfileuid, "NONE")

        self.assertEqual(body, self.body)
        # Make sure body can actually be parsed
        builder = ofxtools.Parser.TreeBuilder()
        builder.feed(body)
        root = builder.close()
        self.assertIsInstance(root, Element)
        self.assertEqual(root.tag, "OFX")
        self.assertIsNone(root.text)
        self.assertEqual(len(root), 1)

    def testParseHeaderV1NoNewlineBetweenHeaderAndBody(self):
        """
        OFXv1 header without a trailing line break before the SGML body
        """
        header = str(self.headerClass(self.defaultVersion)).strip()
        for sep in ("\r\n", "\n"):
            with self.subTest(sep=sep):
                ofx = header.replace("\r\n", sep) + self.body
                ofxheader, body = ofxtools.header.parse_header(
                    BytesIO(ofx.encode("ascii"))
                )

                self.assertEqual(ofxheader.ofxheader, 100)
                self.assertEqual(ofxheader.version, self.defaultVersion)
                self.assertEqual(ofxheader.newfileuid, "NONE")
                self.assertEqual(body, self.body)

                builder = ofxtools.Parser.TreeBuilder()
                builder.feed(body)
                root = builder.close()
                self.assertIsInstance(root, Element)
                self.assertEqual(root.tag, "OFX")
                self.assertIsNone(root.text)
                self.assertEqual(len(root), 1)

    def testParseHeaderV1NoCompressionNonAsciiBody(self):
        """
        OFXv1 header omitting the optional COMPRESSION field, followed closely
        by non-ASCII body text.  Reading the fixed 9 header lines runs into the
        body, which must not be strictly decoded as ASCII.
        """
        header = str(
            self.headerClass(self.defaultVersion, encoding="USASCII", charset="1252")
        )
        # Drop COMPRESSION and the trailing blank line, leaving 8 header lines
        # so that the 9th line read is the first line of the body.
        header = header.replace("COMPRESSION:NONE\r\n", "").strip() + "\r\n"
        body = "".join(line.strip() for line in self.body_cp1252.splitlines())
        ofx = BytesIO((header + body).encode("cp1252"))
        ofxheader, parsed_body = ofxtools.header.parse_header(ofx)

        self.assertEqual(ofxheader.charset, "1252")
        self.assertEqual(ofxheader.newfileuid, "NONE")
        self.assertEqual(parsed_body, body)

    def testParseInvalid(self):
        header = str(self.headerClass(self.defaultVersion))
        with self.assertRaises(ofxtools.header.OFXHeaderError):
            self.headerClass.parse(header[1:])

    def testStr(self):
        # Test string representation of header for version 1
        headerStr = (
            "\r\n".join(
                (
                    "OFXHEADER:100",
                    "DATA:OFXSGML",
                    "VERSION:102",
                    "SECURITY:TYPE1",
                    "ENCODING:USASCII",
                    "CHARSET:1252",
                    "COMPRESSION:NONE",
                    "OLDFILEUID:p0rkyp1g",
                    "NEWFILEUID:d0n41dduck",
                )
            )
            + "\r\n" * 2
        )
        header = self.headerClass(
            version=102,
            security="TYPE1",
            encoding="USASCII",
            charset="1252",
            oldfileuid="p0rkyp1g",
            newfileuid="d0n41dduck",
        )
        self.assertEqual(str(header), headerStr)

    def testParseHeader(self):
        # Test parse_header() for version 1
        header = str(self.headerClass(self.defaultVersion))
        ofx = header + self.body
        ofx = BytesIO(ofx.encode("utf8"))
        ofxheader, body = ofxtools.header.parse_header(ofx)

        self.assertEqual(ofxheader.ofxheader, 100)
        self.assertEqual(ofxheader.data, "OFXSGML")
        self.assertEqual(ofxheader.version, self.defaultVersion)
        self.assertEqual(ofxheader.security, "NONE")
        self.assertEqual(ofxheader.encoding, "USASCII")
        self.assertEqual(ofxheader.charset, "NONE")
        self.assertEqual(ofxheader.compression, "NONE")
        self.assertEqual(ofxheader.oldfileuid, "NONE")
        self.assertEqual(ofxheader.newfileuid, "NONE")

        self.assertEqual(body, self.body)

    def testParseHeaderUTF8ByteOrderMark(self):
        header = str(self.headerClass(self.defaultVersion))
        ofx = BytesIO(b"\xef\xbb\xbf" + (header + self.body).encode("utf8"))
        ofxheader, body = ofxtools.header.parse_header(ofx)

        self.assertIsInstance(ofxheader, self.headerClass)
        self.assertEqual(ofxheader.version, self.defaultVersion)
        self.assertEqual(body, self.body)

    def testExtraWhitespaceHeaderDemarc(self):
        # Even though it breaks with the OFX spec, some FIs insert whitespace
        # after the colon demarc between an OFX header field and its value.
        # We allow this.
        header = (
            "OFXHEADER:  100\r\n"
            "DATA:  OFXSGML\r\n"
            "VERSION:  103\r\n"
            "SECURITY:  NONE\r\n"
            "ENCODING:  USASCII\r\n"
            "CHARSET:  NONE\r\n"
            "COMPRESSION:  NONE\r\n"
            "OLDFILEUID:  NONE\r\n"
            "NEWFILEUID:  NONE\r\n"
        )
        ofx = header + self.body
        ofx = BytesIO(ofx.encode("utf8"))
        ofxheader, body = ofxtools.header.parse_header(ofx)

        self.assertEqual(ofxheader.ofxheader, 100)
        self.assertEqual(ofxheader.data, "OFXSGML")
        self.assertEqual(ofxheader.version, 103)
        self.assertEqual(ofxheader.security, "NONE")
        self.assertEqual(ofxheader.encoding, "USASCII")
        self.assertEqual(ofxheader.charset, "NONE")
        self.assertEqual(ofxheader.compression, "NONE")
        self.assertEqual(ofxheader.oldfileuid, "NONE")
        self.assertEqual(ofxheader.newfileuid, "NONE")

        self.assertEqual(body, self.body)

    def testNoLineBreaksAnywhere(self):
        # Some FIs apparently return OFX data with no line breaks anywhere, not
        # even in the OFX header.  We're cool with that.
        #
        # Issue #89
        header = (
            "OFXHEADER:100"
            "DATA:OFXSGML"
            "VERSION:102"
            "SECURITY:NONE"
            "ENCODING:USASCII"
            "CHARSET:1252"
            "COMPRESSION:NONE"
            "OLDFILEUID:NONE"
            "NEWFILEUID:NONE"
        )
        body = (
            "<OFX><SIGNONMSGSRSV1><SONRS>"
            "<STATUS><CODE>0<SEVERITY>INFO<MESSAGE>SUCCESS</STATUS>"
            "<DTSERVER>20200818065106.132[-7:PDT]<LANGUAGE>ENG<FI><ORG>WF<FID>3000</FI>"
            "<SESSCOOKIE>a6a12496-682d-42b2-aafa-ed973c406a17-08182020075105922"
            "<INTU.BID>3000<INTU.USERID>jdoe</SONRS></SIGNONMSGSRSV1>"
            "<BANKMSGSRSV1><STMTTRNRS><TRNUID>0"
            "<STATUS><CODE>0<SEVERITY>INFO<MESSAGE>SUCCESS</STATUS>"
            "<STMTRS><CURDEF>USD<BANKACCTFROM><BANKID>121042882<ACCTID>5555555555"
            "<ACCTTYPE>CHECKING</BANKACCTFROM>"
            "<BANKTRANLIST><DTSTART>20200101120000.000[-8:PST]"
            "<DTEND>20200810110000.000[-7:PDT]"
            "<STMTTRN><TRNTYPE>CREDIT<DTPOSTED>20200403110000.000[-7:PDT]"
            "<TRNAMT>507500.00<FITID>202004031<NAME>TD AMERITRADE CLEARING"
            "<MEMO>WT SEQ555555 /ORG=JOHN DOE SRF# EC55555555555 TRN#55555555555 RFB# 55555555555"
            "</STMTTRN></BANKTRANLIST>"
            "<LEDGERBAL><BALAMT>56498.04<DTASOF>20200817110000.000[-7:PDT]</LEDGERBAL>"
            "<AVAILBAL><BALAMT>56498.04<DTASOF>20200817110000.000[-7:PDT]</AVAILBAL>"
            "</STMTRS></STMTTRNRS></BANKMSGSRSV1></OFX>"
        )
        ofx = header + body
        ofx = BytesIO(ofx.encode("utf8"))
        ofxheader, body_ = ofxtools.header.parse_header(ofx)

        self.assertEqual(ofxheader.ofxheader, 100)
        self.assertEqual(ofxheader.data, "OFXSGML")
        self.assertEqual(ofxheader.version, 102)
        self.assertEqual(ofxheader.security, "NONE")
        self.assertEqual(ofxheader.encoding, "USASCII")
        self.assertEqual(ofxheader.charset, "1252")
        self.assertEqual(ofxheader.compression, "NONE")
        self.assertEqual(ofxheader.oldfileuid, "NONE")
        self.assertEqual(ofxheader.newfileuid, "NONE")

        self.assertEqual(body, body_)

    def testHeaderlessDoomScroll(self):
        # Some FIs apparently send endless empty lines with no header.
        # To prevent that, we allow a maximum of 7 empty lines
        # before getting down to brass tacks.
        header = "\r\n" * 7
        header += (
            "OFXHEADER:  100\r\n"
            "DATA:  OFXSGML\r\n"
            "VERSION:  160\r\n"
            "SECURITY:  NONE\r\n"
            "ENCODING:  USASCII\r\n"
            "CHARSET:  NONE\r\n"
            "COMPRESSION:  NONE\r\n"
            "OLDFILEUID:  NONE\r\n"
            "NEWFILEUID:  NONE\r\n"
        )

        ofx = header + self.body
        ofx = BytesIO(ofx.encode("utf8"))
        ofxheader, body = ofxtools.header.parse_header(ofx)

        self.assertEqual(ofxheader.ofxheader, 100)
        self.assertEqual(ofxheader.data, "OFXSGML")
        self.assertEqual(ofxheader.version, 160)
        self.assertEqual(ofxheader.security, "NONE")
        self.assertEqual(ofxheader.encoding, "USASCII")
        self.assertEqual(ofxheader.charset, "NONE")
        self.assertEqual(ofxheader.compression, "NONE")
        self.assertEqual(ofxheader.oldfileuid, "NONE")
        self.assertEqual(ofxheader.newfileuid, "NONE")

        self.assertEqual(body, self.body)

        # 8 empty lines before header should fail
        header = "\r\n" + header
        ofx = header + self.body
        ofx = BytesIO(ofx.encode("utf8"))
        with self.assertRaises(ofxtools.header.OFXHeaderError):
            ofxtools.header.parse_header(ofx)


class OFXHeaderV2TestCase(unittest.TestCase, OFXHeaderTestMixin):
    headerClass = ofxtools.header.OFXHeaderV2
    defaultVersion = 200
    valid = {
        "version": (200, 201, 202, 203, 210, 211, 220),
        "ofxheader": (200,),
        "security": ("NONE", "TYPE1"),
        "oldfileuid": (str(uuid.uuid4()),),
        "newfileuid": (str(uuid.uuid4()),),
    }
    invalid = {
        "version": (123,),
        "ofxheader": (100,),
        "security": ("TYPE2",),
        "oldfileuid": ("abc" * 36,),
        "newfileuid": ("abc" * 36,),
    }

    def testParseHeaderV2NoNewlineBetweenHeaderAndBody(self):
        """OFXv2 doesn't need newline between header and message body"""
        # Issue #47
        header = str(self.headerClass(self.defaultVersion))
        ofx = header.strip() + self.body
        ofx = BytesIO(ofx.encode("ascii"))
        ofxheader, body = ofxtools.header.parse_header(ofx)

        self.assertEqual(ofxheader.ofxheader, 200)
        self.assertEqual(ofxheader.version, self.defaultVersion)
        self.assertEqual(ofxheader.security, "NONE")
        self.assertEqual(ofxheader.oldfileuid, "NONE")
        self.assertEqual(ofxheader.newfileuid, "NONE")

        self.assertEqual(body, self.body)
        # Make sure body can actually be parsed
        builder = ofxtools.Parser.TreeBuilder()
        builder.feed(body)
        root = builder.close()
        self.assertIsInstance(root, Element)
        self.assertEqual(root.tag, "OFX")
        self.assertIsNone(root.text)
        self.assertEqual(len(root), 1)

    def testParseHeaderV2NoNewlineBetweenHeaderAndBodyWithUnicode(self):
        """OFXv2 may contain non-ascii characters in the first line,
        if the header is not separated from the body by newlines."""
        ofxtools.header.parse_header(
            BytesIO(
                b'<?xml version="1.0" encoding="utf-8" ?>'
                b'<?OFX OFXHEADER="200" VERSION="202" SECURITY="NONE" OLDFILEUID="NONE" NEWFILEUID="NONE" ?>'
                b"Dummy unicode data: A:\xc3\x83\xe2\x80\x9e\xc3\x83\xc2\xa4, "
                b"O:\xc3\x83\xe2\x80\x93\xc3\x83\xc2\xb6, U:\xc3\x83\xc5\x93\xc3\x83\xc2\xbc"
            )
        )

    def testParseInvalid(self):
        header = str(self.headerClass(self.defaultVersion))
        with self.assertRaises(ofxtools.header.OFXHeaderError):
            self.headerClass.parse(header.replace("?", "!"))

    def testStr(self):
        headerStr = (
            '<?xml version="1.0" encoding="UTF-8" standalone="no"?>'
            + "\r\n"
            + "<?OFX {}?>".format(
                " ".join(
                    (
                        'OFXHEADER="200"',
                        'VERSION="200"',
                        'SECURITY="TYPE1"',
                        'OLDFILEUID="p0rkyp1g"',
                        'NEWFILEUID="d0n41dduck"',
                    )
                )
            )
            + "\r\n" * 2
        )
        header = self.headerClass(
            version=200,
            security="TYPE1",
            oldfileuid="p0rkyp1g",
            newfileuid="d0n41dduck",
        )
        self.assertEqual(str(header).strip(), headerStr.strip())

    def testParseHeader(self):
        # Test parse_header() for version 2
        header = str(self.headerClass(self.defaultVersion))
        ofx = header + self.body
        ofx = BytesIO(ofx.encode("utf8"))
        ofxheader, body = ofxtools.header.parse_header(ofx)

        self.assertEqual(ofxheader.ofxheader, 200)
        self.assertEqual(ofxheader.version, self.defaultVersion)
        self.assertEqual(ofxheader.security, "NONE")
        self.assertEqual(ofxheader.oldfileuid, "NONE")
        self.assertEqual(ofxheader.newfileuid, "NONE")

        self.assertEqual(body, self.body)

    def testParseHeaderSingleQuotedDeclarationData(self):
        # The XML spec allows data to be quoted within either single or double quotes
        # Make sure that single-quoted data in the XML declaration is captured by
        # ``ofxtools.header.XML_REGEX``
        header = str(self.headerClass(self.defaultVersion))
        header = (
            "<?xml version='1.0' encoding='UTF-8' standalone='no'?>"
            + header[header.find("<?OFX") :]
        )
        ofx = header + self.body
        ofx = BytesIO(ofx.encode("utf8"))
        ofxheader, body = ofxtools.header.parse_header(ofx)

        self.assertEqual(ofxheader.ofxheader, 200)
        self.assertEqual(ofxheader.version, self.defaultVersion)
        self.assertEqual(ofxheader.security, "NONE")
        self.assertEqual(ofxheader.oldfileuid, "NONE")
        self.assertEqual(ofxheader.newfileuid, "NONE")

        self.assertEqual(body, self.body)

    def testParseHeaderUTF8ByteOrderMark(self):
        # XML 1.0 section 4.3.3 allows a UTF-8 byte order mark before the
        # XML declaration
        header = str(self.headerClass(self.defaultVersion))
        ofx = BytesIO(b"\xef\xbb\xbf" + (header + self.body).encode("utf8"))
        ofxheader, body = ofxtools.header.parse_header(ofx)

        self.assertIsInstance(ofxheader, self.headerClass)
        self.assertEqual(ofxheader.version, self.defaultVersion)
        self.assertEqual(body, self.body)


class OFXDeclarationTestCase(unittest.TestCase):
    """The attributes of OFXv2's <?OFX ... ?> declaration"""

    xml = '<?xml version="1.0" encoding="UTF-8" standalone="no"?>\r\n'
    body = "<OFX></OFX>"

    def parse(self, declaration):
        source = BytesIO((self.xml + declaration + "\r\n" + self.body).encode())
        return ofxtools.header.parse_header(source)

    def assertHeaderError(self, declaration, message):
        with self.assertRaisesRegex(
            ofxtools.header.OFXHeaderError, f"^{re.escape(message)}$"
        ):
            self.parse(declaration)

    def test_any_order_and_quotes(self):
        for declaration in (
            '<?OFX OFXHEADER="200" VERSION="211" SECURITY="NONE" '
            'OLDFILEUID="NONE" NEWFILEUID="NONE"?>',
            '<?OFX NEWFILEUID="NONE" VERSION="211" OLDFILEUID="NONE" '
            'SECURITY="NONE" OFXHEADER="200"?>',
            "<?OFX OFXHEADER='200' VERSION='211' SECURITY='NONE' "
            "OLDFILEUID='NONE' NEWFILEUID='NONE'?>",
            '<?OFX  OFXHEADER="200"\r\n VERSION=\'211\' SECURITY="NONE" '
            'OLDFILEUID="NONE" NEWFILEUID="NONE"  ?>',
            # Spaces around "=", as XML allows
            '<?OFX OFXHEADER = "200" VERSION= "211" SECURITY ="NONE" '
            'OLDFILEUID="NONE" NEWFILEUID="NONE"?>',
        ):
            with self.subTest(declaration=declaration):
                header, body = self.parse(declaration)
                self.assertEqual(header.version, 211)
                self.assertEqual(header.ofxheader, 200)
                self.assertEqual(body, self.body)

    def test_indented_xml_declaration(self):
        for prefix in ("   ", "\t", "\r\n\r\n  ", "\ufeff  "):
            with self.subTest(prefix=prefix):
                declaration = (
                    '<?OFX OFXHEADER="200" VERSION="211" SECURITY="NONE" '
                    'OLDFILEUID="NONE" NEWFILEUID="NONE"?>'
                )
                data = prefix + self.xml + declaration + "\r\n" + self.body
                header, body = ofxtools.header.parse_header(BytesIO(data.encode()))
                self.assertEqual(header.version, 211)
                self.assertEqual(body, self.body)

    def test_invalid_values(self):
        # Each value is checked as before: digits for OFXHEADER and VERSION,
        # letters, digits, "_" and "-" for the others
        valid = {
            "OFXHEADER": "200",
            "VERSION": "211",
            "SECURITY": "NONE",
            "OLDFILEUID": "NONE",
            "NEWFILEUID": "NONE",
        }
        for name, value in (
            ("VERSION", "2_2_0"),
            ("VERSION", " 220 "),
            ("OFXHEADER", "+200"),
            ("SECURITY", "NO-NE"),
            ("OLDFILEUID", "<a b>"),
            ("OLDFILEUID", ""),
            ("NEWFILEUID", "a\nb"),
            # Digits and letters in ASCII only
            ("VERSION", "\uff12\uff12\uff10"),
            ("SECURITY", "N\u00d6NE"),
        ):
            attrs = " ".join(
                f'{n}="{value if n == name else v}"' for n, v in valid.items()
            )
            with self.subTest(name=name, value=value):
                self.assertHeaderError(
                    f"<?OFX {attrs}?>",
                    f"OFX header has an invalid {name}: {value!r}",
                )

    def test_long_value_cut_short(self):
        uid = "9" * 500
        with self.assertRaises(ofxtools.header.OFXHeaderError) as context:
            self.parse(
                '<?OFX OFXHEADER="200" VERSION="211" SECURITY="NONE" '
                f'OLDFILEUID="NONE" NEWFILEUID="{uid}"?>'
            )
        message = str(context.exception)
        self.assertTrue(message.startswith("Invalid OFX header - "), message)
        self.assertLessEqual(len(message), len("Invalid OFX header - ") + 80)

    def test_invalid(self):
        attrs = 'VERSION="211" SECURITY="NONE" OLDFILEUID="NONE" NEWFILEUID="NONE"'
        for declaration, message in (
            (
                f"<?OFX {attrs}?>",
                "OFX header is missing OFXHEADER",
            ),
            (
                '<?OFX VERSION="211"?>',
                "OFX header is missing OFXHEADER, SECURITY, OLDFILEUID, NEWFILEUID",
            ),
            (
                f'<?OFX OFXHEADER="200" {attrs} CHARSET="NONE"?>',
                "OFX header has an unknown attribute CHARSET",
            ),
            (
                f'<?OFX OFXHEADER="200" {attrs} {"ACCTNUMBER" * 10}="1"?>',
                "OFX header has an unknown attribute " + ("ACCTNUMBER" * 4)[:39] + "…",
            ),
            (
                # Separated by a no-break space, which isn't XML whitespace
                f'<?OFX OFXHEADER="200"\u00a0{attrs}?>',
                "OFX header can't be read at " + repr(attrs[:39] + "…"),
            ),
            (
                f'<?OFX OFXHEADER="200" {attrs} VERSION="220"?>',
                "OFX header has VERSION twice",
            ),
            (
                f"<?OFX OFXHEADER=200 {attrs}?>",
                "OFX header can't be read at "
                + repr(f"OFXHEADER=200 {attrs}"[:39] + "…"),
            ),
            (
                f'<?OFX OFXHEADER="200"{attrs}?>',  # No space between attributes
                "OFX header can't be read at " + repr(f"{attrs}"[:39] + "…"),
            ),
            (
                f'<?OFX OFXHEADER="200" {attrs}',
                "OFX header's <?OFX declaration has no closing ?>",
            ),
            (
                # Error messages quote at most 40 characters
                f'<?OFX OFXHEADER="200" {attrs} <OFX><BANKACCTFROM><ACCTID>123456789'
                "<ACCTTYPE>CHECKING?>",
                "OFX header can't be read at '<OFX><BANKACCTFROM><ACCTID>123456789<AC…'",
            ),
        ):
            with self.subTest(declaration=declaration):
                self.assertHeaderError(declaration, message)

    def test_values_validated(self):
        attrs = 'SECURITY="NONE" OLDFILEUID="NONE" NEWFILEUID="NONE"'
        with self.assertRaisesRegex(
            ofxtools.header.OFXHeaderError,
            r"^Invalid OFX header - '999' is not OneOf \(200, ",
        ):
            self.parse(f'<?OFX OFXHEADER="200" VERSION="999" {attrs}?>')

    def test_declaration_must_come_first(self):
        # Before, the <?OFX declaration was searched for anywhere in the file
        declaration = (
            '<?OFX OFXHEADER="200" VERSION="211" SECURITY="NONE" '
            'OLDFILEUID="NONE" NEWFILEUID="NONE"?>'
        )
        for source in (
            self.xml + self.body + declaration,
            self.xml + "<!-- comment -->" + declaration + self.body,
        ):
            with self.subTest(source=source):
                with self.assertRaisesRegex(
                    ofxtools.header.OFXHeaderError,
                    "^OFX header has no <\\?OFX declaration",
                ):
                    ofxtools.header.parse_header(BytesIO(source.encode()))

    def test_long_declaration_fast(self):
        # Rejected in linear time: long whitespace, and an unclosed quote
        def run(declaration):
            with self.assertRaises(ofxtools.header.OFXHeaderError):
                self.parse(declaration)

        for make in (
            lambda n: "<?OFX" + " " * n + "X?>",
            lambda n: '<?OFX OFXHEADER="' + "2" * n + "?>",
        ):
            with self.subTest(declaration=make(5)):
                assert_linear(run, make, 50_000)


class OFXHeaderV1StartTestCase(unittest.TestCase):
    """The OFXv1 header must be at the start of the file, after any blank lines"""

    header = (
        "OFXHEADER:100\r\nDATA:OFXSGML\r\nVERSION:102\r\nSECURITY:NONE\r\n"
        "ENCODING:USASCII\r\nCHARSET:NONE\r\nCOMPRESSION:NONE\r\n"
        "OLDFILEUID:NONE\r\nNEWFILEUID:NONE\r\n\r\n"
    )

    def test_leading_whitespace(self):
        source = BytesIO(("\r\n  " + self.header + "<OFX></OFX>").encode())
        header, body = ofxtools.header.parse_header(source)
        self.assertEqual(header.version, 102)
        self.assertEqual(body, "<OFX></OFX>")

    def test_text_before_header(self):
        # Before, the header was searched for anywhere in its first 9 lines
        for prefix in ("junk", "<OFX>"):
            with self.subTest(prefix=prefix):
                source = BytesIO((prefix + self.header + "<OFX></OFX>").encode())
                with self.assertRaisesRegex(
                    ofxtools.header.OFXHeaderError, "^OFX header is malformed"
                ):
                    ofxtools.header.parse_header(source)

    def test_error_cut_short(self):
        source = BytesIO(("x" * 100 + self.header + "<OFX></OFX>").encode())
        message = f"OFX header is malformed: {'x' * 39 + '…'!r}"
        with self.assertRaisesRegex(
            ofxtools.header.OFXHeaderError, f"^{re.escape(message)}$"
        ):
            ofxtools.header.parse_header(source)


class ParseHeaderEOFTestCase(unittest.TestCase):
    """parse_header() should raise OFXHeaderError on empty/truncated input rather
    than blocking on readline() indefinitely."""

    def testEmptySource(self):
        with self.assertRaises(ofxtools.header.OFXHeaderError):
            ofxtools.header.parse_header(BytesIO(b""))

    def testOnlyNewlines(self):
        with self.assertRaises(ofxtools.header.OFXHeaderError):
            ofxtools.header.parse_header(BytesIO(b"\n\n\n\n\n\n\n\n"))

    def testTruncatedV1Header(self):
        # Fewer than 9 header lines — should raise, not hang
        truncated = b"OFXHEADER:100\nDATA:OFXSGML\n"
        with self.assertRaises(ofxtools.header.OFXHeaderError):
            ofxtools.header.parse_header(BytesIO(truncated))


class MakeHeaderTestCase(unittest.TestCase):
    def testOfxV1(self):
        """
        For 100 <= version < 200, make_header() calls OFXHeaderV1 and
        passes through args.
        """
        valid_versions = (102, 103, 151, 160)
        oldfileuid = "p0rkyp1g"
        newfileuid = "d0n41dduck"
        with patch("ofxtools.header.OFXHeaderV1") as fake_OFXHeaderV1:
            for version in valid_versions:
                for security in ("NONE", "TYPE1"):
                    ofxtools.header.make_header(
                        version,
                        security=security,
                        oldfileuid=oldfileuid,
                        newfileuid=newfileuid,
                        encoding="USASCII",
                        charset="1252",
                    )
                    fake_OFXHeaderV1.assert_called_with(
                        version,
                        security=security,
                        oldfileuid=oldfileuid,
                        newfileuid=newfileuid,
                        encoding="USASCII",
                        charset="1252",
                    )

    def testOfxV2(self):
        """
        For 200 <= version < 300, make_header() calls OFXHeaderV2 and
        passes through args.
        """
        valid_versions = (200, 201, 202, 203, 210, 211, 220)
        oldfileuid = "p0rkyp1g"
        newfileuid = "d0n41dduck"
        with patch("ofxtools.header.OFXHeaderV2") as fake_OFXHeaderV2:
            for version in valid_versions:
                for security in ("NONE", "TYPE1"):
                    ofxtools.header.make_header(
                        version,
                        security=security,
                        oldfileuid=oldfileuid,
                        newfileuid=newfileuid,
                        encoding="USASCII",
                    )
                    fake_OFXHeaderV2.assert_called_with(
                        version,
                        security=security,
                        oldfileuid=oldfileuid,
                        newfileuid=newfileuid,
                        encoding="USASCII",
                    )

    def testInvalidVersion(self):
        with self.assertRaises(ofxtools.header.OFXHeaderError):
            ofxtools.header.make_header(0)
        with self.assertRaises(ofxtools.header.OFXHeaderError):
            ofxtools.header.make_header(301)
        with self.assertRaises(ofxtools.header.OFXHeaderError):
            ofxtools.header.make_header("horses")


class RegexComplexityTestCase(unittest.TestCase):
    """
    Malformed headers must be rejected in linear time
    (CWE-1333: inefficient regular expression complexity).
    """

    def test_unterminated_xml_declaration(self):
        # Formerly ~O(n**4): 617 bytes took ~20s
        def run(data):
            with self.assertRaises(ofxtools.header.OFXHeaderError):
                ofxtools.header.parse_header(BytesIO(data))

        assert_linear(run, lambda n: b"<?xml" + b" " * n + b"\n<OFX></OFX>", 5000)

    def test_xml_declaration_whitespace(self):
        # Whitespace between/around attributes is still accepted
        for decl in (
            '<?xml version="1.0" encoding="UTF-8" standalone="no"?>',
            '<?xml   version="1.0"   encoding="UTF-8"   standalone="no"   ?>',
            '<?xml version="1.0"encoding="UTF-8"standalone="no"?>',
            "<?xml  ?>",
            '<?xml  encoding="UTF-8" ?>',
            "<?xml standalone='no' ?>",
        ):
            with self.subTest(decl=decl):
                self.assertIsNotNone(ofxtools.header.XML_REGEX.match(decl))


###############################################################################
# Decoding the body
###############################################################################


def v1File(charset, body, encoding="USASCII"):
    """Return an OFXv1 file with the header fields given, then body."""
    header = (
        "OFXHEADER:100\r\nDATA:OFXSGML\r\nVERSION:102\r\nSECURITY:NONE\r\n"
        f"ENCODING:{encoding}\r\nCHARSET:{charset}\r\nCOMPRESSION:NONE\r\n"
        "OLDFILEUID:NONE\r\nNEWFILEUID:NONE\r\n\r\n"
    )
    return header.encode() + body


V2_HEADER = (
    b'<?xml version="1.0" encoding="UTF-8"?>\n<?OFX OFXHEADER="200" VERSION="220" '
    b'SECURITY="NONE" OLDFILEUID="NONE" NEWFILEUID="NONE"?>\n'
)
CAFE_1252 = "<OFX><MEMO>caf\N{LATIN SMALL LETTER E WITH ACUTE}".encode("cp1252")


CAFE = "<OFX><MEMO>caf\N{LATIN SMALL LETTER E WITH ACUTE}"


def v2File(declaration, body):
    """Return an OFXv2 file whose XML declaration has the attributes given."""
    return (
        f'<?xml version="1.0"{declaration}?>\n'.encode()
        + V2_HEADER.split(b"\n", 1)[1]
        + body
    )


@pytest.mark.parametrize(
    "data",
    [
        # OFX 1.6 section 5.1: "For USASCII, character set values are code
        # pages.  UTF-8 ignores the character set per se."
        pytest.param(v1File("1252", CAFE.encode("cp1252")), id="USASCII 1252"),
        pytest.param(
            v1File("ISO-8859-1", CAFE.encode("latin_1")),
            id="USASCII Latin-1",
        ),
        pytest.param(v1File("NONE", CAFE.encode()), id="USASCII NONE"),
        pytest.param(v1File("1252", CAFE.encode(), encoding="UTF-8"), id="UTF-8 1252"),
        pytest.param(v1File("NONE", CAFE.encode(), encoding="UNICODE"), id="UNICODE"),
        # OFX 2.2 section 5.1: "The encoding declaration of the standard XML
        # declaration specifies the character set being used."
        pytest.param(v2File("", CAFE.encode()), id="v2, no declaration"),
        pytest.param(v2File(' encoding="UTF-8"', CAFE.encode()), id="v2 UTF-8"),
        pytest.param(v2File(' encoding="USASCII"', CAFE.encode()), id="v2 USASCII"),
        pytest.param(
            v2File(' encoding="ISO-8859-1"', CAFE.encode("latin_1")),
            id="v2 Latin-1",
        ),
    ],
)
def test_declared_encoding(data):
    # ASCII is read as UTF-8, which reads any ASCII file the same way
    header, body = ofxtools.header.parse_header(BytesIO(data))
    assert body == CAFE


@pytest.mark.parametrize(
    "data, message",
    [
        pytest.param(
            v1File("NONE", CAFE_1252, encoding="UTF-8"),
            "at line 11, column 15: the file isn't in UTF-8, which its header "
            "declares (ENCODING:UTF-8). If it's in another encoding, pass that as "
            "encoding=",
            id="v1 UTF-8",
        ),
        pytest.param(
            v1File("NONE", CAFE_1252),
            "at line 11, column 15: the file isn't in ASCII, which its header "
            "declares (ENCODING:USASCII, CHARSET:NONE), nor in UTF-8. If it's in "
            "another encoding, pass that as encoding=",
            id="v1 ASCII",
        ),
        pytest.param(
            V2_HEADER + CAFE_1252,
            "at line 3, column 15: the file isn't in UTF-8, which its XML "
            'declaration declares (encoding="UTF-8"). If it\'s in another '
            "encoding, pass that as encoding=",
            id="v2 UTF-8",
        ),
        pytest.param(
            v2File("", CAFE_1252),
            "at line 3, column 15: the file isn't in UTF-8, which XML assumes "
            "without an encoding declaration. If it's in another encoding, pass "
            "that as encoding=",
            id="v2, no declaration",
        ),
        pytest.param(
            v2File(' encoding="US-ASCII"', CAFE_1252),
            "at line 3, column 15: the file isn't in ASCII, which its XML "
            'declaration declares (encoding="US-ASCII"), nor in UTF-8. If it\'s '
            "in another encoding, pass that as encoding=",
            id="v2 ASCII",
        ),
    ],
)
def test_undecodable_body(data, message):
    # The body is in the encoding the header declares.  If it isn't, the
    # error says where, and how to read it otherwise.
    with pytest.raises(UnicodeDecodeError, match=f"{re.escape(message)}$"):
        ofxtools.header.parse_header(BytesIO(data))


def test_unknown_xml_encoding():
    with pytest.raises(
        ofxtools.header.OFXHeaderError,
        match="^XML declaration has an unknown encoding 'X-BOGUS'; if you know",
    ):
        ofxtools.header.parse_header(BytesIO(v2File(' encoding="X-BOGUS"', b"<OFX>")))


@pytest.mark.parametrize(
    "data",
    [
        pytest.param(v1File("NONE", CAFE_1252, encoding="UTF-8"), id="v1"),
        pytest.param(V2_HEADER + CAFE_1252, id="v2"),
    ],
)
def test_encoding_override(data):
    header, body = ofxtools.header.parse_header(BytesIO(data), encoding="cp1252")
    assert body == "<OFX><MEMO>caf\N{LATIN SMALL LETTER E WITH ACUTE}"


def test_encoding_override_declared_charset():
    # A body in UTF-8 that its header declares cp1252 doesn't fail: it's read
    # wrongly, as the header says.  encoding= reads it as it is.
    data = v1File("1252", "<OFX><MEMO>caf\N{LATIN SMALL LETTER E WITH ACUTE}".encode())
    assert ofxtools.header.parse_header(BytesIO(data))[1] == "<OFX><MEMO>caf\xc3\xa9"
    header, body = ofxtools.header.parse_header(BytesIO(data), encoding="utf-8")
    assert header.charset == "1252"  # The header is still what the file says
    assert body == "<OFX><MEMO>caf\N{LATIN SMALL LETTER E WITH ACUTE}"


def test_encoding_override_undecodable():
    data = v1File("1252", CAFE_1252)
    message = (
        "at line 11, column 15: the file isn't in utf-8, which encoding= gave. "
        "If it's in another encoding, pass that as encoding="
    )
    with pytest.raises(UnicodeDecodeError, match=f"{re.escape(message)}$"):
        ofxtools.header.parse_header(BytesIO(data), encoding="utf-8")


def test_encoding_override_unknown():
    with pytest.raises(LookupError):
        ofxtools.header.parse_header(BytesIO(v1File("1252", b"<OFX>")), encoding="x")
