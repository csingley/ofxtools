"""Unit tests for ofxtools.Parser"""

# stdlib imports
import codecs
import random
import re
import string
import subprocess
import sys
import time
import unittest
import xml.etree.ElementTree as ET
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from unittest import TestCase
from unittest.mock import MagicMock, Mock, patch, sentinel
from xml.etree.ElementTree import Element, SubElement, fromstring, indent, tostring

# local imports
import ofxtools
from ofxtools.header import OFXHeaderV1
from ofxtools.models import OFX, STATUS
from ofxtools.Parser import OFXTree, ParseError, TreeBuilder
from ofxtools.Types import OFXTypeWarning
from ofxtools.utils import tostring_unclosed_elements


def parse(body):
    """Return the root of the tree TreeBuilder builds from body."""
    builder = TreeBuilder()
    builder.feed(body)
    return builder.close()


def shape(element):
    """
    Return a tree as nested (tag, text, children) tuples, to compare trees.
    A leaf's text is exact; an aggregate's, which is only whitespace between
    its children, is ignored.
    """
    text = element.text if len(element) == 0 else None
    return (element.tag, text or None, [shape(child) for child in element])


class TreeBuilderTestCase(TestCase):
    """What TreeBuilder accepts, and the tree it builds"""

    def assertShape(self, body, expected):
        self.assertEqual(shape(parse(body)), expected)

    def test_leaves(self):
        # An element with text is a leaf, whose end tag is optional
        leaf = ("A", None, [("B", "1", []), ("C", "2", [])])
        for body in (
            "<A><B>1<C>2</A>",
            "<A><B>1</B><C>2</C></A>",
            "<A>\n  <B> 1 \n  <C>2\n</C>\n</A>\n",
            "<A><B>1</B><C>2</A>",
        ):
            with self.subTest(body=body):
                self.assertShape(body, leaf)

    def test_empty_elements(self):
        empty = ("A", None, [("B", None, []), ("C", "1", [])])
        for body in (
            "<A><B></B><C>1</A>",
            "<A><B/><C>1</A>",
            "<A><B /><C>1</A>",
            "<A><B>  </B><C>1</A>",
            "<A><B><![CDATA[]]></B><C>1</A>",
        ):
            with self.subTest(body=body):
                self.assertShape(body, empty)

    def test_empty_known_leaves(self):
        # SGML lets a leaf have no value.  An element the models read as a
        # leaf ends at the next tag, with or without a value; others still
        # need their end tags (see test_errors)
        empty = ("OFX", None, [("MEMO", None, []), ("NAME", "x", [])])
        for body in (
            "<OFX><MEMO><NAME>x</OFX>",
            "<OFX><MEMO>\n  <NAME>x</OFX>",
            "<OFX><MEMO></MEMO><NAME>x</OFX>",
            "<OFX><MEMO><![CDATA[]]><NAME>x</OFX>",
        ):
            with self.subTest(body=body):
                self.assertShape(body, empty)
        # Tags the models rename, from Python keywords
        self.assertShape(
            "<OFX><YIELD><FROM><NAME>x</OFX>",
            ("OFX", None, [("YIELD", None, []), ("FROM", None, []), ("NAME", "x", [])]),
        )
        # Before its parent's end tag, and before the end of the body
        self.assertShape(
            "<OFX><NAME>x<MEMO></OFX>",
            ("OFX", None, [("NAME", "x", []), ("MEMO", None, [])]),
        )
        with self.assertRaisesRegex(
            ParseError, "^Not closed by the end of the OFX body: <OFX>"
        ):
            parse("<OFX><MEMO>")
        # Its end tag, after the next tag, is an error, as for any leaf
        message = (
            "</MEMO> doesn't match <OFX> (<MEMO> is a leaf, so it ended at the "
            "next tag) (line 1, column 19)"
        )
        with self.assertRaisesRegex(ParseError, f"^{re.escape(message)}$"):
            parse("<OFX><MEMO><NAME>x</MEMO></OFX>")

    def test_leaf_names(self):
        names = ofxtools.Parser._leafNames()
        self.assertTrue({"MEMO", "NAME", "TRNAMT", "DTSERVER"} <= names)
        # Renamed by the models, from Python keywords
        self.assertTrue({"YIELD", "FROM"} <= names)
        # Aggregates aren't leaves, even if a model has a leaf of that name
        for name in ("OFX", "STMTTRN", "BANKTRANLIST", "EARNINGS", "PRESDIRMSGSRQV1"):
            with self.subTest(name=name):
                self.assertNotIn(name, names)

    def test_names(self):
        self.assertShape(
            "<OFX><INTU.BID>3000<X_1.Y>2</OFX >",
            ("OFX", None, [("INTU.BID", "3000", []), ("X_1.Y", "2", [])]),
        )

    def test_cdata(self):
        # CDATA isn't decoded, but like any value, it's stripped
        for cdata in ("x", "  x  ", "line 1\nline 2", "<B>&amp;</B>", "]] >"):
            with self.subTest(cdata=cdata):
                root = parse(f"<A><B>\n<![CDATA[{cdata}]]>\n</B><C>1</A>")
                self.assertEqual(root[0].text, cdata.strip())
                self.assertEqual(root[1].text, "1")

    def test_comments(self):
        self.assertShape(
            "<!-- before --><A><!-- <B>1 --><C>2<!-- after C --></A><!---->",
            ("A", None, [("C", "2", [])]),
        )

    def test_references(self):
        for text, decoded in (
            # Named entities, as OFX section 2.3 and XML define them
            ("AT&amp;T", "AT&T"),
            ("&lt;3 &gt; &quot;q&quot; &apos;s", '<3 > "q" \'s'),
            ("splish&nbsp;splash", "splish splash"),
            ("&amp;lt;", "&lt;"),  # Decoded once
            # Character references
            ("caf&#233; caf&#xE9; caf&#Xe9;", "café café café"),
            ("&#128512;", "\U0001f600"),
            # Not references: left as they are
            ("AT&T", "AT&T"),
            ("A & B", "A & B"),
            (
                "&copy; &foo; &#; &#x; &#12a; &#xG1;",
                "&copy; &foo; &#; &#x; &#12a; &#xG1;",
            ),
            ("&amp", "&amp"),
            # Not characters: left as they are, as before
            (
                "&#0; &#x0; &#xD800; &#xDFFF; &#x110000;",
                "&#0; &#x0; &#xD800; &#xDFFF; &#x110000;",
            ),
            ("&#" + "1" * 100 + ";", "&#" + "1" * 100 + ";"),
            # A UTF-16 surrogate pair is one character; a lone half isn't
            ("&#xD83D;&#xDE00; &#55357;&#56832;", "\U0001f600 \U0001f600"),
            ("&#xD83D;x&#xDE00;", "&#xD83D;x&#xDE00;"),
            ("&#xDE00;&#xD83D;", "&#xDE00;&#xD83D;"),
            ("&#xD83D;&#xD83D;&#xDE00;", "&#xD83D;\U0001f600"),
            ("&#xD83D;&amp;", "&#xD83D;&"),
            ("&" + "x" * 20 + ";", "&" + "x" * 20 + ";"),
        ):
            with self.subTest(text=text):
                self.assertEqual(parse(f"<A><B>{text}</A>")[0].text, decoded)

    def test_mixed_content(self):
        # As XML allows; expat gives the same trees
        for body, expected in (
            # A leaf's text runs to the next tag, past comments and CDATA
            ("<A><B>a <![CDATA[ b]]></B></A>", ("A", None, [("B", "a  b", [])])),
            ("<A><B>a<!-- c -->b</B></A>", ("A", None, [("B", "ab", [])])),
            # Empty CDATA doesn't make an element a leaf
            ("<A><![CDATA[]]><B>1</B></A>", ("A", None, [("B", "1", [])])),
            # Leading zeros in a character reference
            ("<A><B>&#00000000065;</B></A>", ("A", None, [("B", "A", [])])),
        ):
            with self.subTest(body=body):
                self.assertShape(body, expected)
                self.assertEqual(shape(fromstring(body)), expected)

    def test_whitespace_around_value(self):
        # Stripped, as SGML does, past comments and CDATA, and in CDATA.
        # (XML keeps it, but OFX values never begin or end with it.)
        for body, text in (
            ("<A><B> 1 </B></A>", "1"),
            ("<A><B> <!--c--> 1</B></A>", "1"),
            ("<A><B>1 <!--c--> </B></A>", "1"),
            ("<A><B> <![CDATA[]]> 1 <![CDATA[]]>\n</B></A>", "1"),
            ("<A><B> <![CDATA[ 1 ]]> </B></A>", "1"),
            ("<A><B> <![CDATA[ ]]> </B><C>1</C></A>", None),
            ("<A><B> a <!--c--> b </B></A>", "a  b"),
        ):
            with self.subTest(body=body):
                self.assertEqual(parse(body)[0].text, text)

    def test_whitespace_reference(self):
        # "&nbsp;" decodes to a space, which is stripped like any other: a
        # value that's only whitespace is no value, which SGML can write
        root = parse("<OFX><MEMO>&nbsp;<NAME>x</OFX>")
        self.assertIsNone(root[0].text)
        sgml = tostring_unclosed_elements(root).decode()
        self.assertEqual(sgml, "<OFX><MEMO></MEMO><NAME>x</OFX>")
        self.assertEqual(shape(parse(sgml)), shape(root))

    def test_errors(self):
        for body, message in (
            (
                "junk<A><B>1</A>",
                "Text 'junk' doesn't follow a start tag (line 1, column 1)",
            ),
            (
                "<A><B>1</B>junk</A>",
                "Text 'junk' doesn't follow a start tag (line 1, column 12)",
            ),
            (
                "<A>\n<B>1</B>\n    junk\n</A>",
                "Text 'junk' doesn't follow a start tag (line 3, column 5)",
            ),
            (
                "<A><B>1</B>" + "x" * 100 + "</A>",
                f"Text '{'x' * 39}…' doesn't follow a start tag (line 1, column 12)",
            ),
            (
                "<![CDATA[x]]><A></A>",
                "CDATA doesn't follow a start tag (line 1, column 1)",
            ),
            (
                "<A><b>1</b></A>",
                "Element names must be uppercase: <b> (line 1, column 4)",
            ),
            (
                "<A><B x='1'>1</A>",
                "Tags can't have attributes, or a space before the name: <B x='1'> "
                "(line 1, column 4)",
            ),
            (
                "<A>< B>1</A>",
                "Tags can't have attributes, or a space before the name: < B> "
                "(line 1, column 4)",
            ),
            ("<A><1B>1</A>", "<1B> isn't a valid tag (line 1, column 4)"),
            ("<A><B-C>1</A>", "<B-C> isn't a valid tag (line 1, column 4)"),
            (
                "<A><B" + "x" * 100 + "-></A>",
                f"<B{'x' * 38}…> isn't a valid tag (line 1, column 4)",
            ),
            ("<A><>1</A>", "<> isn't a valid tag (line 1, column 4)"),
            (
                "<A><?PI x?></A>",
                "<?PI x?> isn't allowed in the OFX body (line 1, column 4)",
            ),
            (
                "<A><!DOCTYPE x></A>",
                "<!DOCTYPE x> isn't allowed in the OFX body (line 1, column 4)",
            ),
            ("<A><B>a < b</A>", "'<' doesn't start a tag (line 1, column 9)"),
            ("<A><B>1</A><C", "'<' doesn't start a tag (line 1, column 12)"),
            (
                "<A><B><![CDATA[x</A>",
                "CDATA section isn't terminated (line 1, column 7)",
            ),
            (
                "<A><B><![CDATA[ok]]></B><C><![CDATA[x",
                "CDATA section isn't terminated (line 1, column 28)",
            ),
            ("<A><!-- x</A>", "Comment isn't terminated (line 1, column 4)"),
            ("<A></B>", "</B> doesn't match <A> (line 1, column 4)"),
            (
                "<A><B><C></B></A>",
                "</B> comes before <C> is closed (<C> has no value, so it needs an "
                "end tag) (line 1, column 10)",
            ),
            # The innermost element has a leaf in it, so it does have a value
            (
                "<A><B><C>x</A>",
                "</A> comes before <B> is closed (<B> needs an end tag) "
                "(line 1, column 11)",
            ),
            (
                "<O><A>x<B>1</B></A></O>",
                "</A> doesn't match <O> (<A> has a value, so it ended at the next "
                "tag) (line 1, column 16)",
            ),
            (
                "<A><B><C><D>1</D></B></A>",
                "</B> comes before <C> is closed (<C> needs an end tag) "
                "(line 1, column 18)",
            ),
            # Leaves closed by their own end tags get no hint
            (
                "<A><B>1</B><B>2</B></B></A>",
                "</B> doesn't match <A> (line 1, column 20)",
            ),
            (
                "<A><B>1</B><X></B></X></A>",
                "</B> doesn't match <X> (line 1, column 15)",
            ),
            (
                "<A><B>1</A></A>",
                "</A> doesn't end an open aggregate (line 1, column 12)",
            ),
            ("</A>", "</A> doesn't end an open aggregate (line 1, column 1)"),
            (
                "<A></A><A></A>",
                "<A> comes after the end of the root, <A> (line 1, column 8)",
            ),
            (
                "<A><B>1<C>2</C></B></A>",
                "</B> doesn't match <A> (<B> has a value, so it ended at the next "
                "tag) (line 1, column 16)",
            ),
            (
                "<A></A" + "B" * 100 + ">",
                f"</A{'B' * 38}…> doesn't match <A> (line 1, column 4)",
            ),
            # Uppercase names that are invalid for some other reason
            ("<A></A/></A>", "</A/> isn't a valid tag (line 1, column 4)"),
            ("<A><ß>1</A>", "<ß> isn't a valid tag (line 1, column 4)"),
            ("<A></b/></A>", "</b/> isn't a valid tag (line 1, column 4)"),
            # Whitespace in tags is ASCII
            ("<A><B\u3000>1</A>", "<B\u3000> isn't a valid tag (line 1, column 4)"),
            ("<A>\n  <B>1\n  </C>\n</A>", "</C> doesn't match <A> (line 3, column 3)"),
            # Lines end with CR LF, LF, or CR alone
            ("<A>\r\n<B>1\r<C>2\n</D>", "</D> doesn't match <A> (line 4, column 1)"),
        ):
            with self.subTest(body=body):
                with self.assertRaisesRegex(ParseError, f"^{re.escape(message)}$"):
                    parse(body)

    def test_close_errors(self):
        for body, message in (
            ("", "No OFX elements (line 1, column 1)"),
            ("  \n <!-- x -->", "No OFX elements (line 2, column 12)"),
            (
                "<A><B><C>1",
                "Not closed by the end of the OFX body: <A>, <B> (line 1, column 11)",
            ),
            (
                "<A>" * 100,
                f"Not closed by the end of the OFX body: {'<A>, ' * 15}<A>,…"
                " (line 1, column 301)",
            ),
        ):
            with self.subTest(body=body):
                with self.assertRaisesRegex(ParseError, f"^{re.escape(message)}$"):
                    parse(body)

    def test_pure_python_elementtree(self):
        # Without the C accelerator, ElementTree's TreeBuilder is Python code,
        # whose attributes a subclass could clash with.  ElementTree has to be
        # imported that way before ofxtools, so in a fresh interpreter, which
        # imports the ofxtools being tested.
        package = Path(ofxtools.__file__).parent
        code = (
            "import sys; sys.modules['_elementtree'] = None\n"
            f"sys.path.insert(0, {str(package.parent)!r})\n"
            "import ofxtools; print(ofxtools.__file__)\n"
            "from ofxtools.Parser import TreeBuilder\n"
            "builder = TreeBuilder(); builder.feed('<OFX><A>1</A></OFX>')\n"
            "root = builder.close(); print(root[0].text)\n"
            "import xml.etree.ElementTree as ET, types\n"
            "print(isinstance(ET.Element.__init__, types.FunctionType))"
        )
        result = subprocess.run(
            [sys.executable, "-I", "-c", code],
            capture_output=True,
            text=True,
            check=True,
        )
        imported, text, pure = result.stdout.splitlines()
        self.assertEqual(Path(imported).parent, package)
        self.assertEqual(text, "1")
        self.assertEqual(pure, "True")  # A Python class, not the C one

    def test_subclass_of_elementtree(self):
        # feed() builds the tree through start(), data() and end(), so a
        # subclass can override them; other keywords go to ElementTree's.
        class Recorder(TreeBuilder):
            def __init__(self, **kwargs):
                super().__init__(**kwargs)
                self.calls = []

            def start(self, tag, attrs):
                self.calls.append(("start", tag))
                return super().start(tag, attrs)

            def data(self, data):
                self.calls.append(("data", data))
                return super().data(data)

            def end(self, tag):
                self.calls.append(("end", tag))
                return super().end(tag)

        class Factory(Element):
            pass

        # As ElementTree's TreeBuilder takes it, by name or position
        positional = TreeBuilder(Factory)
        positional.feed("<A></A>")
        self.assertIsInstance(positional.close(), Factory)
        builder = Recorder(element_factory=Factory)
        self.assertIsInstance(builder, ET.TreeBuilder)
        builder.feed("<OFX><A>1<B></B></OFX>")
        root = builder.close()
        self.assertIsInstance(root, Factory)
        self.assertEqual(
            builder.calls,
            [
                ("start", "OFX"),
                ("start", "A"),
                ("data", "1"),
                ("end", "A"),
                ("start", "B"),
                ("end", "B"),
                ("end", "OFX"),
            ],
        )

    def test_feed_once(self):
        builder = TreeBuilder()
        builder.feed("<A>")
        with self.assertRaisesRegex(
            RuntimeError, "^feed\\(\\) takes the whole OFX body"
        ):
            builder.feed("</A>")


def randomTree(rng, depth=0, parent="OFX"):
    """
    Return a random Element: an aggregate, or a leaf with random text.

    No element has its parent's name, which SGML can't always tell apart: in
    <A><A>1</A>, is </A> the leaf's end tag or its parent's?  (TreeBuilder
    reads it as the leaf's, as OFX never nests an element in its namesake.)
    """
    name = parent
    # Nor the name of a leaf in the models, which can't be an aggregate
    while name == parent or name in ofxtools.Parser._leafNames():
        name = rng.choice(string.ascii_uppercase) + "".join(
            rng.choices(
                string.ascii_uppercase + string.digits + "._", k=rng.randrange(6)
            )
        )
    element = Element(name)
    if depth < 4 and rng.random() < 0.5:
        for _ in range(rng.randrange(4)):
            element.append(randomTree(rng, depth + 1, name))
    if len(element) == 0 and rng.random() < 0.9:
        # Text with no XML whitespace at either end, which the parser strips.
        # (Nor CR, which XML reads as LF and the parser doesn't.)
        text = "".join(randomChar(rng) for _ in range(rng.randrange(1, 12)))
        element.text = text.strip(" \t\n") or "x"
    return element


# Characters that need escaping, whitespace that XML doesn't strip, and a
# line break that XML doesn't normalize
SPECIAL = " &<>\"';#\t\n\xa0\u2028\u3000\x85"


def randomChar(rng):
    """Return a random character that XML allows, from anywhere in Unicode."""
    match rng.randrange(6):
        case 0:
            return rng.choice(SPECIAL)
        case 1:
            return chr(rng.randrange(0x20, 0x7F))
        case 2:
            return chr(rng.randrange(0xA0, 0x100))
        case 3:
            return chr(rng.randrange(0x100, 0xD800))
        case 4:
            return chr(rng.randrange(0xE000, 0xFFFE))
        case _:
            return chr(rng.randrange(0x10000, 0x110000))


class TreeBuilderPropertyTestCase(TestCase):
    """TreeBuilder, on random trees written as XML and as SGML"""

    def setUp(self):
        self.random = random.Random(20261230)

    def trees(self, count=300):
        for _ in range(count):
            root = Element("OFX")
            for _ in range(self.random.randrange(1, 4)):
                root.append(randomTree(self.random))
            yield root

    def test_xml_same_as_expat(self):
        # For well-formed XML, the tree is the one Python's XML parser builds
        for root in self.trees():
            xml = tostring(root, encoding="unicode")
            with self.subTest(xml=xml):
                self.assertEqual(shape(parse(xml)), shape(fromstring(xml)))
                self.assertEqual(shape(parse(xml)), shape(root))

    def test_differences_from_xml(self):
        # Where TreeBuilder and Python's XML parser differ, on purpose: OFX's
        # SGML, its names, and stripped values.  None is an error.
        leaf = lambda text: ("A", None, [("B", text, [])])  # noqa: E731
        for body, ours, expat in (
            # SGML: a leaf's end tag is optional, and an "&" can be text
            ("<A><B>1</A>", leaf("1"), None),
            ("<A><B>AT&T</B></A>", leaf("AT&T"), None),
            ("<A><B>&copy;</B></A>", leaf("&copy;"), None),
            # References to no character are text; a surrogate pair is one
            ("<A><B>&#0;</B></A>", leaf("&#0;"), None),
            ("<A><B>&#xD800;</B></A>", leaf("&#xD800;"), None),
            ("<A><B>&#xD83D;&#xDE00;</B></A>", leaf("\U0001f600"), None),
            # A value is stripped of XML whitespace, as SGML does
            ("<A><B> x </B></A>", leaf("x"), leaf(" x ")),
            ("<A><B>&nbsp;</B></A>", leaf(None), None),
            # The bank's own data, kept
            ("<A><B>x\x01y</B></A>", leaf("x\x01y"), None),
            ("<A><!-- a -- b --><B>1</B></A>", leaf("1"), None),
            # Line breaks in a value aren't normalized (yet)
            ("<A><B>x\r\ny</B></A>", leaf("x\r\ny"), leaf("x\ny")),
            # Not OFX: names are uppercase ASCII, without attributes, and the
            # body has no other markup, nor mixed content
            ("<A><b>1</b></A>", None, ("A", None, [("b", "1", [])])),
            ("<A><É>1</É></A>", None, ("A", None, [("É", "1", [])])),
            ("<A><B-C>1</B-C></A>", None, ("A", None, [("B-C", "1", [])])),
            ("<A><_B>1</_B></A>", None, ("A", None, [("_B", "1", [])])),
            ('<A><B c="1">1</B></A>', None, leaf("1")),
            ("<A><?pi x?><B>1</B></A>", None, leaf("1")),
            ("<!DOCTYPE A><A><B>1</B></A>", None, leaf("1")),
            ("<A><B>1</B>x</A>", None, leaf("1")),
        ):
            for parser, expected in ((parse, ours), (fromstring, expat)):
                with self.subTest(body=body, parser=parser.__name__):
                    if expected is None:
                        with self.assertRaises((ParseError, ET.ParseError)):
                            parser(body)
                    else:
                        self.assertEqual(shape(parser(body)), expected)

    def test_sgml_round_trip(self):
        # Leaves without end tags, as OFXv1 writes them
        for root in self.trees():
            sgml = tostring_unclosed_elements(root).decode()
            with self.subTest(sgml=sgml):
                self.assertEqual(shape(parse(sgml)), shape(root))

    def test_indented(self):
        for root in self.trees(50):
            indent(root)
            for body in (
                tostring(root, encoding="unicode"),
                tostring_unclosed_elements(root).decode(),
            ):
                with self.subTest(body=body):
                    self.assertEqual(shape(parse(body)), shape(root))

    def test_mutations_raise_only_parse_error(self):
        # Corrupt valid bodies at random: each either parses or raises
        # ParseError, never any other exception
        pieces = ["<", ">", "/", "&", ";", "#", "!", "[", "]", "-", "?", "a", "A", " "]
        for root in self.trees(200):
            body = tostring(root, encoding="unicode")
            for _ in range(10):
                chars = list(body)
                for _ in range(self.random.randrange(1, 4)):
                    i = self.random.randrange(len(chars))
                    match self.random.randrange(3):
                        case 0:
                            del chars[i]
                        case 1:
                            chars.insert(i, self.random.choice(pieces))
                        case 2:
                            chars[i] = self.random.choice(pieces)
                mutated = "".join(chars)
                with self.subTest(body=mutated):
                    try:
                        parse(mutated)
                    except ParseError:
                        pass

    def test_linear_time(self):
        # Inputs that are slow for a backtracking parser, valid or not
        n = 200_000
        for body in (
            "<A>" + "<" * n,
            "<A>" + "<B" * n,
            "<A><B>" + "&" * n + "</A>",
            "<A><B>" + "&#" * n + "</A>",
            "<A>" + "<![CDATA[" * n,
            "<A>" + "<!--" * n,
            "<A>" + "<B>" * n,
            "<A>" + "</A>" * n,
            "<A>" + " " * n * 5 + "x",
        ):
            with self.subTest(body=body[:20]):
                start = time.perf_counter()
                try:
                    parse(body)
                except ParseError:
                    pass
                self.assertLess(time.perf_counter() - start, 2.0)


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
        self.tree._read.return_value = (sentinel.header, sentinel.ofx, (1, 1))

        mockTreeBuilderClass = MagicMock()
        mockTreeBuilderInstance = mockTreeBuilderClass.return_value
        mockTreeBuilderInstance.close.return_value = sentinel.root

        source = "/path/to/file.ofx"
        self.tree.parse(source, parser=mockTreeBuilderInstance)
        self.tree._read.assert_called_once_with(source)
        mockTreeBuilderInstance.feed.assert_called_once_with(sentinel.ofx)
        mockTreeBuilderInstance.close.assert_called_once()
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

    def test_error_position_in_file(self):
        # Errors give the line and column in the file, header included
        header = str(OFXHeaderV1(version=102)).encode()
        v2 = (
            b'<?xml version="1.0"?><?OFX OFXHEADER="200" VERSION="220" '
            b'SECURITY="NONE" OLDFILEUID="NONE" NEWFILEUID="NONE"?>'
        )
        for data, position in (
            (header + b"\r\n<OFX>\r\n<A>\r\n</B>", "line 14, column 1"),
            (header + b"<OFX><A>\r</B>", "line 12, column 1"),
            (v2 + b"<OFX></B>", f"line 1, column {len(v2) + 6}"),
            (codecs.BOM_UTF8 + v2 + b"\n\n <OFX></B>", "line 3, column 7"),
        ):
            with self.subTest(data=data):
                with self.assertRaisesRegex(ParseError, re.escape(f"({position})")):
                    OFXTree().parse(BytesIO(data))

    # An OFXv1 file whose body starts on line 12, after the header's 10 lines
    # and a blank line
    data = str(OFXHeaderV1(version=102)).encode() + b"\r\n<OFX></OFX>\r\n"

    def assertRead(self, output):
        header, body, start = output
        self.assertIsInstance(header, OFXHeaderV1)
        self.assertEqual(header.version, 102)
        self.assertEqual(body, "<OFX></OFX>")
        self.assertEqual(start, (12, 1))

    def test_read_filename(self):
        with NamedTemporaryFile() as source:
            source.write(self.data)
            source.flush()
            self.assertRead(self.tree._read(source.name))

    def test_read_file(self):
        with NamedTemporaryFile() as source:
            source.write(self.data)
            source.seek(0)
            self.assertRead(self.tree._read(source))

    def test_read_not_bytes(self):
        source = NamedTemporaryFile(mode="w+")
        source.write("a bunch of text")
        source.seek(0)

        with self.assertRaises(ValueError):
            self.tree._read(source)

    def test_read_byteslike(self):
        # PR #15
        self.assertRead(self.tree._read(BytesIO(self.data)))

    def test_read_after_start(self):
        # A file read from where it's positioned
        source = BytesIO(b"junk" + self.data)
        source.seek(len(b"junk"))
        self.assertRead(self.tree._read(source))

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


class SampleFilesTestCase(TestCase):
    """The OFX files in tests/data"""

    data = Path(__file__).parent / "data"

    def test_parse(self):
        for name in (
            "br_nubank_cc.ofx",
            "invstmtrs.ofx",
            "profrs.ofx",
            "stmtrs.ofx",
            "stmtrs_euro.ofx",
        ):
            with self.subTest(name=name):
                root = OFXTree().parse(self.data / name)
                self.assertEqual(root.tag, "OFX")

    def test_nubank(self):
        # Issue #182: Nubank's credit card statements have a UUID for ACCTID,
        # longer than the spec's 22 characters
        tree = OFXTree()
        tree.parse(self.data / "br_nubank_cc.ofx")
        with self.assertWarns(OFXTypeWarning):
            ofx = tree.convert()
        statement = ofx.statements[0]
        self.assertEqual(
            statement.account.acctid, "11111111-UUID-UUID-UUID-111111111111"
        )
        self.assertEqual(len(statement.banktranlist), 6)
        self.assertEqual(statement.ledgerbal.balamt, Decimal("-1280.91"))

    def test_empty_leaf_converts(self):
        # A transaction with an empty MEMO and no end tag, valid SGML
        sample = (self.data / "stmtrs.ofx").read_bytes()
        empty = sample.replace(b"</STMTTRN>", b"<MEMO></STMTTRN>", 1)
        self.assertNotEqual(empty, sample)
        tree = OFXTree()
        tree.parse(BytesIO(empty))
        ofx = tree.convert()
        transactions = ofx.statements[0].banktranlist
        self.assertEqual(len(transactions), 2)
        self.assertIsNone(transactions[0].memo)

    def test_missing_end_tag(self):
        # The sample in issue #182 had lost its </BANKTRANLIST>.  The old
        # parser let </CCSTMTRS> close it, which put LEDGERBAL in the
        # transaction list, and convert() failed for want of a LEDGERBAL.
        sample = (self.data / "br_nubank_cc.ofx").read_bytes()
        broken = sample.replace(b"</BANKTRANLIST>\n", b"", 1)
        self.assertNotEqual(broken, sample)
        # The position is in the file, after its header
        message = (
            "</CCSTMTRS> comes before <BANKTRANLIST> is closed (<BANKTRANLIST> "
            "needs an end tag) (line 92, column 1)"
        )
        with self.assertRaisesRegex(ParseError, f"^{re.escape(message)}$"):
            OFXTree().parse(BytesIO(broken))


if __name__ == "__main__":
    unittest.main()
