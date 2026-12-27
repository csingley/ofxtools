"""Unit tests for ofxtools.Parser"""

# stdlib imports
import time
import unittest
from collections import namedtuple
from io import BytesIO
from tempfile import NamedTemporaryFile
from unittest import TestCase
from unittest.mock import MagicMock, Mock, call, patch, sentinel
from xml.etree.ElementTree import Element, SubElement

# local imports
from ofxtools.header import OFXHeaderV1
from ofxtools.models import OFX, STATUS
from ofxtools.Parser import OFXTree, ParseError, TreeBuilder

# Container for results of TreeBuilderRegexTestCase._parsetag()
TagParseResults = namedtuple(
    "TagParseResults", ["tag", "cdata", "text", "closetag", "tail"]
)


class TreeBuilderRegexTestCase(TestCase):
    """ """

    def setUp(self):
        self.builder = TreeBuilder()
        self.builder._feedmatch = MagicMock()
        self.regex = self.builder.regex

    def tearDown(self):
        del self.regex
        del self.builder

    def _parsetag(self, markup):
        """Call regex.match() on input string; return match groups"""
        m = self.regex.match(markup)
        self.assertIsNotNone(m)
        groupdict = m.groupdict()
        self.assertEqual(len(groupdict), 5)
        return TagParseResults(
            tag=groupdict["tag"],
            cdata=groupdict["cdata"],
            text=groupdict["text"],
            closetag=groupdict["closetag"],
            tail=groupdict["tail"],
        )

    def test_sgml_tag(self):
        markup = "<TAG>data"
        parsed = self._parsetag(markup)
        self.assertEqual(parsed.tag, "TAG")
        self.assertIsNone(parsed.cdata)
        self.assertEqual(parsed.text, "data")
        self.assertIsNone(parsed.closetag)
        self.assertIsNone(parsed.tail)

    def test_sgml_endtag(self):
        markup = "</TAG>data"
        parsed = self._parsetag(markup)
        self.assertEqual(parsed.tag, "/TAG")
        self.assertIsNone(parsed.cdata)
        self.assertEqual(parsed.text, "data")
        self.assertIsNone(parsed.closetag)
        self.assertIsNone(parsed.tail)

    def test_xml_tag(self):
        markup = "<TAG>data</TAG>"
        parsed = self._parsetag(markup)
        self.assertEqual(parsed.tag, "TAG")
        self.assertIsNone(parsed.cdata)
        self.assertEqual(parsed.text, "data")
        self.assertEqual(parsed.closetag, "TAG")
        self.assertIsNone(parsed.tail)

    def test_xml_mismatched_endtag(self):
        markup = "<TAG>data</GAT>"
        parsed = self._parsetag(markup)
        self.assertEqual(parsed.tag, "TAG")
        self.assertIsNone(parsed.cdata)
        self.assertEqual(parsed.text, "data")
        self.assertIsNone(parsed.closetag)
        self.assertIsNone(parsed.tail)

    def test_xml_selfclosing_tag(self):
        markup = "<TAG />"
        parsed = self._parsetag(markup)
        self.assertEqual(parsed.tag, "TAG /")
        self.assertIsNone(parsed.cdata)
        self.assertIsNone(parsed.text)
        self.assertIsNone(parsed.closetag)
        self.assertIsNone(parsed.tail)

    def test_cdata(self):
        markup = "<TAG><![CDATA[cdata]]>"
        parsed = self._parsetag(markup)
        self.assertEqual(parsed.tag, "TAG")
        self.assertEqual(parsed.cdata, "cdata")
        self.assertIsNone(parsed.text)
        self.assertIsNone(parsed.closetag)
        self.assertIsNone(parsed.tail)

    def test_cdata_closing_tag(self):
        markup = "<TAG><![CDATA[cdata]]></TAG>"
        parsed = self._parsetag(markup)
        self.assertEqual(parsed.tag, "TAG")
        self.assertEqual(parsed.cdata, "cdata")
        self.assertIsNone(parsed.text)
        self.assertEqual(parsed.closetag, "TAG")
        self.assertIsNone(parsed.tail)

    def test_cdata_spaces_after(self):
        markup = "<TAG><![CDATA[cdata  ]]></TAG>"
        parsed = self._parsetag(markup)
        self.assertEqual(parsed.tag, "TAG")
        self.assertEqual(parsed.cdata, "cdata  ")
        self.assertIsNone(parsed.text)
        self.assertEqual(parsed.closetag, "TAG")
        self.assertIsNone(parsed.tail)

    def test_cdata_spaces_before(self):
        markup = "<TAG><![CDATA[  cdata]]></TAG>"
        parsed = self._parsetag(markup)
        self.assertEqual(parsed.tag, "TAG")
        self.assertEqual(parsed.cdata, "  cdata")
        self.assertIsNone(parsed.text)
        self.assertEqual(parsed.closetag, "TAG")
        self.assertIsNone(parsed.tail)

    def test_cdata_html(self):
        markup = (
            "<TAG><![CDATA["
            "<HTML><BODY>"
            "I didn’t earn any interest this month. Can you please tell me "
            "what I need to do to earn interest on this account?"
            "</BODY></HTML>"
            "]]></TAG>"
        )
        parsed = self._parsetag(markup)
        self.assertEqual(parsed.tag, "TAG")
        self.assertEqual(
            parsed.cdata,
            (
                "<HTML><BODY>"
                "I didn’t earn any interest this month. Can you please tell me "
                "what I need to do to earn interest on this account?"
                "</BODY></HTML>"
            ),
        )

        self.assertIsNone(parsed.text)
        self.assertEqual(parsed.closetag, "TAG")
        self.assertIsNone(parsed.tail)

    def test_cdata_followed_by_cdata(self):
        markup = "<TAG><![CDATA[cdata]]></TAG><TAG2><![CDATA[more]]></TAG2>"
        parsed = self._parsetag(markup)
        self.assertEqual(parsed.cdata, "cdata")
        self.assertEqual(parsed.closetag, "TAG")

    def test_cdata_multiline(self):
        markup = "<TAG><![CDATA[line one\nline two]]></TAG>"
        parsed = self._parsetag(markup)
        self.assertEqual(parsed.cdata, "line one\nline two")
        self.assertEqual(parsed.closetag, "TAG")

    def test_cdata_empty(self):
        markup = "<TAG><![CDATA[]]></TAG><TAG2><![CDATA[more]]></TAG2>"
        parsed = self._parsetag(markup)
        self.assertEqual(parsed.cdata, "")
        self.assertEqual(parsed.closetag, "TAG")
        self.assertIsNone(parsed.tail)

    def test_finditer_empty_cdata(self):
        markup = "<TAG1><TAG2><![CDATA[]]></TAG2><TAG3><![CDATA[value]]></TAG3></TAG1>"
        self.builder.feed(markup)
        expected = [
            call("TAG1", None, None),
            call("TAG2", None, "TAG2"),
            call("TAG3", "value", "TAG3"),
            call("/TAG1", None, None),
        ]
        self.assertEqual(self.builder._feedmatch.mock_calls, expected)

    def test_finditer_sgml(self):
        markup = "<TAG1><TAG2>value"
        self.builder.feed(markup)
        expected = [call("TAG1", None, None), call("TAG2", "value", None)]
        self.assertEqual(self.builder._feedmatch.mock_calls, expected)

    def test_finditer_xml(self):
        markup = "<TAG1><TAG2>value</TAG2></TAG1>"
        self.builder.feed(markup)
        expected = [
            call("TAG1", None, None),
            call("TAG2", "value", "TAG2"),
            call("/TAG1", None, None),
        ]
        self.assertEqual(self.builder._feedmatch.mock_calls, expected)


class TreeBuilderUnitTestCase(TestCase):
    """Unit tests for ofxtools.Parser.Treebuilder"""

    def setUp(self):
        builder = TreeBuilder()
        builder.start = MagicMock()
        builder.data = MagicMock()
        builder.end = MagicMock()

        self.builder = builder

    def tearDown(self):
        del self.builder

    def test_groomstring(self):
        groom = self.builder._groomstring
        self.assertEqual(None, groom(None))
        self.assertEqual(None, groom(""))
        self.assertEqual(None, groom("   \n"))
        self.assertEqual("text", groom("text   \n"))
        self.assertEqual("text", groom("   \ntext"))

    def test_start_agg(self):
        (tag, text, closetag) = ("TAG", None, None)
        self.builder._start(tag, text, closetag)
        self.builder.start.assert_called_once_with("TAG", {})
        self.builder.data.assert_not_called()
        self.builder.end.assert_not_called()

    def test_empty_aggV2(self):
        (tag, text, closetag) = ("TAG", None, "TAG")
        self.builder._start(tag, text, closetag)
        self.builder.start.assert_called_once_with("TAG", {})
        self.builder.data.assert_not_called()
        self.builder.end.assert_called_once_with("TAG")

    def test_elemV1(self):
        (tag, text, closetag) = ("TAG", "value", None)
        self.builder._start(tag, text, closetag)
        self.builder.start.assert_called_once_with("TAG", {})
        self.builder.data.assert_called_once_with("value")
        self.builder.end.assert_called_once_with("TAG")

    def test_elemV2(self):
        (tag, text, closetag) = ("TAG", "value", "TAG")
        self.builder._start(tag, text, closetag)
        self.builder.start.assert_called_once_with("TAG", {})
        self.builder.data.assert_called_once_with("value")
        self.builder.end.assert_called_once_with("TAG")

    def test_feedmatch_empty_tag(self):
        (tag, text, closetag) = (None, "value", "TAG")
        with self.assertRaises(ParseError):
            self.builder._feedmatch(tag, text, closetag)

    def test_feedmatch_tag_mismatch(self):
        (tag, text, closetag) = ("TAG", "value", "GAT")
        with self.assertRaises(ParseError):
            self.builder._feedmatch(tag, text, closetag)

    def test_feedmatch_start(self):
        self.builder._start = MagicMock()
        (tag, text, closetag) = ("TAG", "value", "TAG")
        self.builder._feedmatch(tag, text, closetag)
        self.builder._start.assert_called_once_with("TAG", "value", "TAG")
        self.builder.end.assert_not_called()

    def test_feedmatch_end(self):
        self.builder._start = MagicMock()
        (tag, text, closetag) = ("/TAG", None, None)
        self.builder._feedmatch(tag, text, closetag)
        self.builder._start.assert_not_called()
        self.builder.end.assert_called_once_with("TAG")

    def test_feedmatch_end_tail(self):
        (tag, text, closetag) = ("/TAG", "value", None)
        with self.assertRaises(ParseError):
            self.builder._feedmatch(tag, text, closetag)

    def test_close_tail(self):
        data = "</FOO>illegal"
        with self.assertRaises(ParseError):
            self.builder.feed(data)

    def test_open_tail(self):
        data = "<FOO>bar</FOO>illegal"
        with self.assertRaises(ParseError):
            self.builder.feed(data)


class TreeBuilderUnitFunctionalTestCase(TestCase):
    """Functional tests for ofxtools.Parser.Treebuilder"""

    def _testElement(self, element, tag, text, length):
        self.assertIsInstance(element, Element)
        self.assertEqual(element.tag, tag)
        self.assertEqual(element.text, text)
        self.assertEqual(len(element), length)

    def _testFeedSonrs(self, body):
        """
        str -> Element tests reused to test responses with identical content
        but different formatting.
        """
        builder = TreeBuilder()
        builder.feed(body)
        root = builder.close()

        self._testElement(root, tag="OFX", text=None, length=1)

        msgsrs = root[0]
        self._testElement(msgsrs, tag="SIGNONMSGSRSV1", text=None, length=1)

        sonrs = msgsrs[0]
        self._testElement(sonrs, tag="SONRS", text=None, length=6)

        status, dtserver, language, dtprofup, dtacctup, fi = sonrs

        self._testElement(status, tag="STATUS", text=None, length=2)

        code, severity = status

        self._testElement(code, tag="CODE", text="0", length=0)
        self._testElement(severity, tag="SEVERITY", text="INFO", length=0)

        self._testElement(dtserver, tag="DTSERVER", text="20051029101003", length=0)
        self._testElement(language, tag="LANGUAGE", text="ENG", length=0)
        self._testElement(dtprofup, tag="DTPROFUP", text="19991029101003", length=0)
        self._testElement(dtacctup, tag="DTACCTUP", text="20031029101003", length=0)
        self._testElement(fi, tag="FI", text=None, length=2)

        org, fid = fi

        self._testElement(org, tag="ORG", text="NCH", length=0)
        self._testElement(fid, tag="FID", text="1001", length=0)

    def testFeedClosedTagsWhitespace(self):
        """
        TreeBuilder.feed() correctly parses soup with closing tags,
        interspersed whitepace.
        """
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
        """
        self._testFeedSonrs(body)

    def testFeedUnclosedTagsWhitespace(self):
        """
        TreeBuilder.feed() correctly parses soup with no closing element tags,
        interspersed whitepace.
        """
        body = """
        <OFX>
        \t<SIGNONMSGSRSV1>
        \t\t<SONRS>
        \t\t\t<STATUS>
        \t\t\t\t<CODE>0
        \t\t\t\t<SEVERITY>INFO
        \t\t\t</STATUS>
        \t\t\t<DTSERVER>20051029101003
        \t\t\t<LANGUAGE>ENG
        \t\t\t<DTPROFUP>19991029101003
        \t\t\t<DTACCTUP>20031029101003
        \t\t\t<FI>
        \t\t\t\t<ORG>NCH
        \t\t\t\t<FID>1001
        \t\t\t</FI>
        \t\t</SONRS>
        \t</SIGNONMSGSRSV1>
        </OFX>
        """
        self._testFeedSonrs(body)

    def testFeedClosedTagsNoWhitespace(self):
        """
        TreeBuilder.feed() correctly parses soup with closing tags,
        no interspersed whitepace.
        """
        body = (
            "<OFX>"
            "<SIGNONMSGSRSV1>"
            "<SONRS>"
            "<STATUS>"
            "<CODE>0</CODE>"
            "<SEVERITY>INFO</SEVERITY>"
            "</STATUS>"
            "<DTSERVER>20051029101003</DTSERVER>"
            "<LANGUAGE>ENG</LANGUAGE>"
            "<DTPROFUP>19991029101003</DTPROFUP>"
            "<DTACCTUP>20031029101003</DTACCTUP>"
            "<FI>"
            "<ORG>NCH</ORG>"
            "<FID>1001</FID>"
            "</FI>"
            "</SONRS>"
            "</SIGNONMSGSRSV1>"
            "</OFX>"
        )
        self._testFeedSonrs(body)

    def testFeedUnclosedTagsNoWhitespace(self):
        """
        TreeBuilder.feed() correctly parses soup with no closing element tags,
        no interspersed whitepace.
        """
        body = (
            "<OFX>"
            "<SIGNONMSGSRSV1>"
            "<SONRS>"
            "<STATUS>"
            "<CODE>0"
            "<SEVERITY>INFO"
            "</STATUS>"
            "<DTSERVER>20051029101003"
            "<LANGUAGE>ENG"
            "<DTPROFUP>19991029101003"
            "<DTACCTUP>20031029101003"
            "<FI>"
            "<ORG>NCH"
            "<FID>1001"
            "</FI>"
            "</SONRS>"
            "</SIGNONMSGSRSV1>"
            "</OFX>"
        )
        self._testFeedSonrs(body)

    def testCdata(self):
        """
        TreeBuilder.feed() correctly parses element value incorporating CDATA
        """
        body = (
            "<MAILTRNRS>"
            "<TRNUID>54321"
            "<STATUS>"
            "<CODE>0"
            "<SEVERITY>INFO"
            "</STATUS>"
            "<MAILRS>"
            "<MAIL>"
            "<USERID>123456789"
            "<FROM>James Hackleman"
            "<TO>Noelani Federal Savings"
            "<SUBJECT>What do I need to earn interest?"
            "<DTCREATED>19960305"
            "<MSGBODY><![CDATA[<HTML><BODY>I didn’t earn any interest this "
            "month. Can you please tell me what I need to do to earn interest on this "
            "account?</BODY></HTML>"
            "]]></MSGBODY>"
            "<INCIMAGES>N"
            "<USEHTML>Y"
            "</MAIL>"
            "</MAILRS>"
            "</MAILTRNRS>"
        )
        builder = TreeBuilder()
        builder.feed(body)
        root = builder.close()

        self._testElement(root, tag="MAILTRNRS", text=None, length=3)

        trnuid = root[0]
        self._testElement(trnuid, tag="TRNUID", text="54321", length=0)

        status = root[1]
        self._testElement(status, tag="STATUS", text=None, length=2)
        code, severity = status
        self._testElement(code, tag="CODE", text="0", length=0)
        self._testElement(severity, tag="SEVERITY", text="INFO", length=0)

        mailrs = root[2]
        self._testElement(mailrs, tag="MAILRS", text=None, length=1)
        mail = mailrs[0]
        self._testElement(mail, tag="MAIL", text=None, length=8)

        userid, from_, to, subject, dtcreated, msgbody, incimages, usehtml = mail
        self._testElement(userid, tag="USERID", text="123456789", length=0)
        self._testElement(from_, tag="FROM", text="James Hackleman", length=0)
        self._testElement(to, tag="TO", text="Noelani Federal Savings", length=0)
        self._testElement(
            subject, tag="SUBJECT", text="What do I need to earn interest?", length=0
        )
        self._testElement(dtcreated, tag="DTCREATED", text="19960305", length=0)
        self._testElement(
            msgbody,
            tag="MSGBODY",
            text=(
                "<HTML><BODY>"
                "I didn’t earn any interest this month. Can you please tell me "
                "what I need to do to earn interest on this account?"
                "</BODY></HTML>"
            ),
            length=0,
        )
        self._testElement(incimages, tag="INCIMAGES", text="N", length=0)
        self._testElement(usehtml, tag="USEHTML", text="Y", length=0)


class OFXTreeTestCase(TestCase):
    def setUp(self):
        self.tree = OFXTree()

    def tearDown(self):
        del self.tree

    def test_parse(self):
        # OFXTree.parse() reads the source, strips the OFX header, feed()s
        # the OFX data to TreeBuilder, and stores the return value from
        # TreeBuilder.close() as its _root
        self.tree._read = MagicMock()
        self.tree._read.return_value = (sentinel.header, sentinel.ofx)

        mockTreeBuilderClass = MagicMock()
        mockTreeBuilderInstance = mockTreeBuilderClass.return_value
        mockTreeBuilderInstance.close.return_value = sentinel.root

        source = "/path/to/file.ofx"
        self.tree.parse(source, parser=mockTreeBuilderInstance)
        self.tree._read.assert_called_once_with(source)
        mockTreeBuilderInstance.feed.assert_called_once_with(sentinel.ofx)
        # FIXME - Fails on Python 3.5 ???
        #  mockTreeBuilderInstance.close.assert_called_once()
        self.assertEqual(self.tree._root, sentinel.root)

    def test_parse_v1_no_newline_between_header_and_body(self):
        """
        End-to-end OFXTree.parse() and convert() for a multi-line OFXv1 header
        with no line break before <OFX> (PR #218).
        """
        header = str(OFXHeaderV1(102)).strip()
        body = (
            "<OFX>"
            "<SIGNONMSGSRSV1>"
            "<SONRS>"
            "<STATUS>"
            "<CODE>0"
            "<SEVERITY>INFO"
            "</STATUS>"
            "<DTSERVER>20051029101003"
            "<LANGUAGE>ENG"
            "<DTPROFUP>19991029101003"
            "<DTACCTUP>20031029101003"
            "<FI>"
            "<ORG>NCH"
            "<FID>1001"
            "</FI>"
            "</SONRS>"
            "</SIGNONMSGSRSV1>"
            "</OFX>"
        )
        for sep in ("\r\n", "\n"):
            with self.subTest(sep=sep):
                ofx_bytes = (header.replace("\r\n", sep) + body).encode("ascii")
                tree = OFXTree()
                root = tree.parse(BytesIO(ofx_bytes))

                self.assertEqual(tree.header.ofxheader, 100)
                self.assertEqual(tree.header.version, 102)
                self.assertEqual(tree.header.newfileuid, "NONE")

                self.assertIsInstance(root, Element)
                self.assertIs(tree.getroot(), root)
                self.assertEqual(root.tag, "OFX")
                self.assertIsNone(root.text)
                self.assertEqual(len(root), 1)

                ofx = tree.convert()
                self.assertIsInstance(ofx, OFX)
                self.assertEqual(ofx.signon.status.code, 0)
                self.assertEqual(ofx.signon.status.severity, "INFO")
                self.assertEqual(ofx.signon.fi.org, "NCH")
                self.assertEqual(ofx.signon.fi.fid, "1001")

    def test_read_filename(self):
        with patch("builtins.open") as fake_open:
            with patch("ofxtools.Parser.parse_header") as fake_parse_header:
                fake_file = MagicMock(spec=["read"])
                fake_open.return_value.__enter__ = lambda s: fake_file
                fake_open.return_value.__exit__ = MagicMock(return_value=False)

                fake_header = sentinel.header
                fake_body = sentinel.ofx
                fake_parse_header.return_value = (fake_header, fake_body)

                source = NamedTemporaryFile()
                source.write(b"a bunch of text")
                source.seek(0)

                output = self.tree._read(source.name)
                source.close()
                fake_open.assert_called_once_with(source.name, "rb")
                fake_parse_header.assert_called_once_with(fake_file)
                self.assertEqual(output, (fake_header, fake_body))

    def test_read_file(self):
        with patch("ofxtools.Parser.parse_header") as fake_parse_header:
            fake_header = sentinel.header
            fake_body = sentinel.ofx
            fake_parse_header.return_value = (fake_header, fake_body)

            source = NamedTemporaryFile()
            source.write(b"a bunch of text")
            source.seek(0)

            output = self.tree._read(source)
            source.close()
            fake_parse_header.assert_called_once_with(source)
            self.assertEqual(output, (fake_header, fake_body))

    def test_read_not_bytes(self):
        source = NamedTemporaryFile(mode="w+")
        source.write("a bunch of text")
        source.seek(0)

        with self.assertRaises(ValueError):
            self.tree._read(source)

    def test_read_byteslike(self):
        # PR #15
        with patch("ofxtools.Parser.parse_header") as fake_parse_header:
            fake_header = sentinel.header
            fake_body = sentinel.ofx
            fake_parse_header.return_value = (fake_header, fake_body)

            source = BytesIO(b"a bunch of text")
            source.seek(0)

            output = self.tree._read(source)
            source.close()
            fake_parse_header.assert_called_once_with(source)
            self.assertEqual(output, (fake_header, fake_body))

    def test_read_illegal(self):
        source = "a bunch of text"
        with self.assertRaises(FileNotFoundError):
            self.tree._read(source)

    def test_convert(self):
        # Fake the result of OFXTree.parse()
        self.tree._root = Element("FAKE")

        # OFXTree.convert() returns an OFX instance constructed from its root
        fake_ofx = Mock(spec=OFX)
        with patch(
            "ofxtools.Parser.Aggregate.from_etree", return_value=fake_ofx
        ) as from_etree:
            ofx = self.tree.convert()
            from_etree.assert_called_once_with(self.tree._root)
            self.assertIs(ofx, fake_ofx)

    def test_convert_other_root(self):
        # A root other than OFX needs its class passed to convert()
        self.tree._root = Element("STATUS")
        SubElement(self.tree._root, "CODE").text = "0"
        SubElement(self.tree._root, "SEVERITY").text = "INFO"
        with self.assertRaisesRegex(TypeError, "Expected OFX, got STATUS"):
            self.tree.convert()
        self.assertIsInstance(self.tree.convert(STATUS), STATUS)
        with self.assertRaisesRegex(TypeError, "Expected OFX, got STATUS"):
            self.tree.convert(OFX)

    def test_convert_unparsed(self):
        # Calling OFXTree.convert() without first calling OFXTree.parse()
        # raises ValueError
        with self.assertRaises(ValueError):
            self.tree.convert()

    def test_header_unparsed(self):
        # Before parse(), the header reads as None
        self.assertIsNone(OFXTree().header)


class TreeBuilderCDATATestCase(TestCase):
    """Unterminated CDATA sections (CWE-1333)."""

    def test_unterminated_cdata_raises(self):
        with self.assertRaises(ParseError):
            TreeBuilder().feed("<TAG><![CDATA[never closed")

    def test_unterminated_cdata_after_terminated_raises(self):
        with self.assertRaises(ParseError):
            TreeBuilder().feed("<A><![CDATA[ok]]></A><B><![CDATA[never closed")

    def test_unterminated_cdata_fast(self):
        # Formerly O(n**2): 192 KB took ~17s
        data = "<A><![CDATA[" * 20000
        start = time.perf_counter()
        with self.assertRaises(ParseError):
            TreeBuilder().feed(data)
        self.assertLess(time.perf_counter() - start, 1.0)


if __name__ == "__main__":
    unittest.main()
