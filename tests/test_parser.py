"""Unit tests for ofxtools.Parser"""

# stdlib imports
import codecs
import re
import string
import subprocess
import sys
import xml.etree.ElementTree as ET
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from unittest.mock import MagicMock, Mock, sentinel
from xml.etree.ElementTree import Element, SubElement, fromstring, indent, tostring

# 3rd party imports
import pytest
from hypothesis import given, note, settings
from hypothesis import strategies as st
from timing import assert_linear

# local imports
import ofxtools
from ofxtools.header import OFXHeaderV1
from ofxtools.models import OFX, STATUS
from ofxtools.models.base import Aggregate
from ofxtools.Parser import OFXTree, ParseError, TreeBuilder
from ofxtools.Types import OFXTypeWarning
from ofxtools.utils import tostring_unclosed_elements

DATA = Path(__file__).parent / "data"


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


def leaf(text):
    """Return the shape of <A><B>text</B></A>."""
    return ("A", None, [("B", text, [])])


def raisesExactly(exception, message):
    """pytest.raises(), for exception with exactly message."""
    return pytest.raises(exception, match=f"^{re.escape(message)}$")


###############################################################################
# What TreeBuilder accepts, and the tree it builds
###############################################################################


@pytest.mark.parametrize(
    "body",
    [
        "<A><B>1<C>2</A>",
        "<A><B>1</B><C>2</C></A>",
        "<A>\n  <B> 1 \n  <C>2\n</C>\n</A>\n",
        "<A><B>1</B><C>2</A>",
    ],
)
def test_leaves(body):
    # An element with text is a leaf, whose end tag is optional
    assert shape(parse(body)) == ("A", None, [("B", "1", []), ("C", "2", [])])


@pytest.mark.parametrize(
    "body",
    [
        "<A><B></B><C>1</A>",
        "<A><B/><C>1</A>",
        "<A><B /><C>1</A>",
        "<A><B>  </B><C>1</A>",
        "<A><B><![CDATA[]]></B><C>1</A>",
    ],
)
def test_empty_elements(body):
    assert shape(parse(body)) == ("A", None, [("B", None, []), ("C", "1", [])])


@pytest.mark.parametrize(
    "body, expected",
    [
        # SGML lets a leaf have no value.  An element the models read as a
        # leaf ends at the next tag, with or without a value; others still
        # need their end tags (see test_errors)
        *(
            (body, ("OFX", None, [("MEMO", None, []), ("NAME", "x", [])]))
            for body in (
                "<OFX><MEMO><NAME>x</OFX>",
                "<OFX><MEMO>\n  <NAME>x</OFX>",
                "<OFX><MEMO></MEMO><NAME>x</OFX>",
                "<OFX><MEMO><![CDATA[]]><NAME>x</OFX>",
            )
        ),
        # Tags the models rename, from Python keywords
        (
            "<OFX><YIELD><FROM><NAME>x</OFX>",
            ("OFX", None, [("YIELD", None, []), ("FROM", None, []), ("NAME", "x", [])]),
        ),
        # Before its parent's end tag
        (
            "<OFX><NAME>x<MEMO></OFX>",
            ("OFX", None, [("NAME", "x", []), ("MEMO", None, [])]),
        ),
    ],
)
def test_empty_known_leaves(body, expected):
    assert shape(parse(body)) == expected


def test_empty_known_leaf_errors():
    # Before the end of the body
    with pytest.raises(
        ParseError, match="^Not closed by the end of the OFX body: <OFX>"
    ):
        parse("<OFX><MEMO>")
    # Its end tag, after the next tag, is an error, as for any leaf
    message = (
        "</MEMO> doesn't match <OFX> (<MEMO> is a leaf, so it ended at the "
        "next tag) (line 1, column 19)"
    )
    with raisesExactly(ParseError, message):
        parse("<OFX><MEMO><NAME>x</MEMO></OFX>")


def test_leaf_names():
    names = ofxtools.Parser._leafNames()
    assert {"MEMO", "NAME", "TRNAMT", "DTSERVER"} <= names
    # Renamed by the models, from Python keywords
    assert {"YIELD", "FROM"} <= names
    # Aggregates aren't leaves, even if a model has a leaf of that name
    aggregates = {"OFX", "STMTTRN", "BANKTRANLIST", "EARNINGS", "PRESDIRMSGSRQV1"}
    assert not aggregates & names


def test_names():
    assert shape(parse("<OFX><INTU.BID>3000<X_1.Y>2</OFX >")) == (
        "OFX",
        None,
        [("INTU.BID", "3000", []), ("X_1.Y", "2", [])],
    )


@pytest.mark.parametrize(
    "cdata", ["x", "  x  ", "line 1\nline 2", "<B>&amp;</B>", "]] >"]
)
def test_cdata(cdata):
    # CDATA isn't decoded, but like any value, it's stripped
    root = parse(f"<A><B>\n<![CDATA[{cdata}]]>\n</B><C>1</A>")
    assert root[0].text == cdata.strip()
    assert root[1].text == "1"


def test_comments():
    assert shape(
        parse("<!-- before --><A><!-- <B>1 --><C>2<!-- after C --></A><!---->")
    ) == ("A", None, [("C", "2", [])])


@pytest.mark.parametrize(
    "text, decoded",
    [
        # Named entities, as OFX section 2.3 and XML define them
        ("AT&amp;T", "AT&T"),
        ("&lt;3 &gt; &quot;q&quot; &apos;s", '<3 > "q" \'s'),
        ("splish&nbsp;splash", "splish splash"),
        ("&amp;lt;", "&lt;"),  # Decoded once
        # Character references
        ("caf&#233; caf&#xE9; caf&#Xe9;", "café café café"),
        ("&#128512;", "\U0001f600"),
        # A UTF-16 surrogate pair is one character; a lone half isn't
        ("&#xD83D;&#xDE00; &#55357;&#56832;", "\U0001f600 \U0001f600"),
        ("&#xD83D;x&#xDE00;", "&#xD83D;x&#xDE00;"),
        ("&#xDE00;&#xD83D;", "&#xDE00;&#xD83D;"),
        ("&#xD83D;&#xD83D;&#xDE00;", "&#xD83D;\U0001f600"),
        ("&#xD83D;&amp;", "&#xD83D;&"),
        # Not references, or not to characters: left as they are, as before
        *(
            pytest.param(text, text, id=text[:30])
            for text in (
                "AT&T",
                "A & B",
                "&copy; &foo; &#; &#x; &#12a; &#xG1;",
                "&amp",
                "&" + "x" * 20 + ";",
                "&#0; &#x0; &#xD800; &#xDFFF; &#x110000;",
                "&#" + "1" * 100 + ";",
            )
        ),
    ],
)
def test_references(text, decoded):
    assert parse(f"<A><B>{text}</A>")[0].text == decoded


@pytest.mark.parametrize(
    "body, expected",
    [
        # A leaf's text runs to the next tag, past comments and CDATA
        ("<A><B>a <![CDATA[ b]]></B></A>", leaf("a  b")),
        ("<A><B>a<!-- c -->b</B></A>", leaf("ab")),
        # Empty CDATA doesn't make an element a leaf
        ("<A><![CDATA[]]><B>1</B></A>", leaf("1")),
        # Leading zeros in a character reference
        ("<A><B>&#00000000065;</B></A>", leaf("A")),
    ],
)
def test_mixed_content(body, expected):
    # As XML allows; expat gives the same trees
    assert shape(parse(body)) == expected
    assert shape(fromstring(body)) == expected


@pytest.mark.parametrize(
    "body, text",
    [
        ("<A><B> 1 </B></A>", "1"),
        ("<A><B> <!--c--> 1</B></A>", "1"),
        ("<A><B>1 <!--c--> </B></A>", "1"),
        ("<A><B> <![CDATA[]]> 1 <![CDATA[]]>\n</B></A>", "1"),
        ("<A><B> <![CDATA[ 1 ]]> </B></A>", "1"),
        ("<A><B> <![CDATA[ ]]> </B><C>1</C></A>", None),
        ("<A><B> a <!--c--> b </B></A>", "a  b"),
    ],
)
def test_whitespace_around_value(body, text):
    # Stripped, as SGML does, past comments and CDATA, and in CDATA.
    # (XML keeps it, but OFX values never begin or end with it.)
    assert parse(body)[0].text == text


def test_whitespace_reference():
    # "&nbsp;" decodes to a space, which is stripped like any other: a value
    # that's only whitespace is no value, which SGML can write
    root = parse("<OFX><MEMO>&nbsp;<NAME>x</OFX>")
    assert root[0].text is None
    sgml = tostring_unclosed_elements(root).decode()
    assert sgml == "<OFX><MEMO></MEMO><NAME>x</OFX>"
    assert shape(parse(sgml)) == shape(root)


@pytest.mark.parametrize(
    "body, message",
    [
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
        pytest.param(
            "<A><B>1</B>" + "x" * 100 + "</A>",
            f"Text '{'x' * 39}…' doesn't follow a start tag (line 1, column 12)",
            id="long text",
        ),
        ("<![CDATA[x]]><A></A>", "CDATA doesn't follow a start tag (line 1, column 1)"),
        ("<A><b>1</b></A>", "Element names must be uppercase: <b> (line 1, column 4)"),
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
        pytest.param(
            "<A><B" + "x" * 100 + "-></A>",
            f"<B{'x' * 38}…> isn't a valid tag (line 1, column 4)",
            id="long tag",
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
        ("<A><B><![CDATA[x</A>", "CDATA section isn't terminated (line 1, column 7)"),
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
            "</A> comes before <B> is closed (<B> needs an end tag) (line 1, column 11)",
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
        ("<A><B>1</B><B>2</B></B></A>", "</B> doesn't match <A> (line 1, column 20)"),
        ("<A><B>1</B><X></B></X></A>", "</B> doesn't match <X> (line 1, column 15)"),
        ("<A><B>1</A></A>", "</A> doesn't end an open aggregate (line 1, column 12)"),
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
        pytest.param(
            "<A></A" + "B" * 100 + ">",
            f"</A{'B' * 38}…> doesn't match <A> (line 1, column 4)",
            id="long end tag",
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
    ],
)
def test_errors(body, message):
    with raisesExactly(ParseError, message):
        parse(body)


@pytest.mark.parametrize(
    "body, message",
    [
        ("", "No OFX elements (line 1, column 1)"),
        ("  \n <!-- x -->", "No OFX elements (line 2, column 12)"),
        (
            "<A><B><C>1",
            "Not closed by the end of the OFX body: <A>, <B> (line 1, column 11)",
        ),
        pytest.param(
            "<A>" * 100,
            f"Not closed by the end of the OFX body: {'<A>, ' * 15}<A>,…"
            " (line 1, column 301)",
            id="many open",
        ),
    ],
)
def test_close_errors(body, message):
    with raisesExactly(ParseError, message):
        parse(body)


def test_pure_python_elementtree():
    # Without the C accelerator, ElementTree's TreeBuilder is Python code, whose
    # attributes a subclass could clash with.  ElementTree has to be imported
    # that way before ofxtools, so in a fresh interpreter, which imports the
    # ofxtools being tested.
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
        [sys.executable, "-I", "-c", code], capture_output=True, text=True, check=True
    )
    imported, text, pure = result.stdout.splitlines()
    assert Path(imported).parent == package
    assert text == "1"
    assert pure == "True"  # A Python class, not the C one


def test_subclass_of_elementtree():
    # feed() builds the tree through start(), data() and end(), so a subclass
    # can override them; other keywords go to ElementTree's.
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
    assert isinstance(positional.close(), Factory)

    builder = Recorder(element_factory=Factory)
    assert isinstance(builder, ET.TreeBuilder)
    builder.feed("<OFX><A>1<B></B></OFX>")
    assert isinstance(builder.close(), Factory)
    assert builder.calls == [
        ("start", "OFX"),
        ("start", "A"),
        ("data", "1"),
        ("end", "A"),
        ("start", "B"),
        ("end", "B"),
        ("end", "OFX"),
    ]


def test_feed_once():
    builder = TreeBuilder()
    builder.feed("<A>")
    with pytest.raises(RuntimeError, match=r"^feed\(\) takes the whole OFX body"):
        builder.feed("</A>")


###############################################################################
# Whole OFX bodies, formatted in different ways
###############################################################################

SONRS = (
    "OFX",
    None,
    [
        (
            "SIGNONMSGSRSV1",
            None,
            [
                (
                    "SONRS",
                    None,
                    [
                        ("STATUS", None, [("CODE", "0", []), ("SEVERITY", "INFO", [])]),
                        ("DTSERVER", "20051029101003", []),
                        ("LANGUAGE", "ENG", []),
                        ("DTPROFUP", "19991029101003", []),
                        ("DTACCTUP", "20031029101003", []),
                        ("FI", None, [("ORG", "NCH", []), ("FID", "1001", [])]),
                    ],
                )
            ],
        )
    ],
)

# The SONRS above, with leaves' end tags
SONRS_CLOSED = """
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

# Without them, as OFXv1 writes it
SONRS_UNCLOSED = """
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


def unindented(body):
    return "".join(line.strip() for line in body.splitlines())


@pytest.mark.parametrize(
    "body",
    [
        pytest.param(SONRS_CLOSED, id="closed, indented"),
        pytest.param(SONRS_UNCLOSED, id="unclosed, indented"),
        pytest.param(unindented(SONRS_CLOSED), id="closed"),
        pytest.param(unindented(SONRS_UNCLOSED), id="unclosed"),
    ],
)
def test_sonrs(body):
    root = parse(body)
    assert shape(root) == SONRS
    # Whitespace between elements isn't an aggregate's text
    assert all(element.text is None for element in root.iter() if len(element))


def test_mail_cdata():
    body = (
        "<MAILTRNRS>"
        "<TRNUID>54321"
        "<STATUS><CODE>0<SEVERITY>INFO</STATUS>"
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
    msgbody = (
        "<HTML><BODY>"
        "I didn’t earn any interest this month. Can you please tell me "
        "what I need to do to earn interest on this account?"
        "</BODY></HTML>"
    )
    mail = [
        ("USERID", "123456789", []),
        ("FROM", "James Hackleman", []),
        ("TO", "Noelani Federal Savings", []),
        ("SUBJECT", "What do I need to earn interest?", []),
        ("DTCREATED", "19960305", []),
        ("MSGBODY", msgbody, []),
        ("INCIMAGES", "N", []),
        ("USEHTML", "Y", []),
    ]
    assert shape(parse(body)) == (
        "MAILTRNRS",
        None,
        [
            ("TRNUID", "54321", []),
            ("STATUS", None, [("CODE", "0", []), ("SEVERITY", "INFO", [])]),
            ("MAILRS", None, [("MAIL", None, mail)]),
        ],
    )


###############################################################################
# TreeBuilder on random trees, written as XML and as SGML
###############################################################################


# Characters that need escaping, whitespace that XML doesn't strip, and a
# line break that XML doesn't normalize
SPECIAL = " &<>\"';#\t\n\N{NO-BREAK SPACE}\N{LINE SEPARATOR}\N{IDEOGRAPHIC SPACE}\x85"

# Any character XML allows (XML 1.0 section 2.2), from anywhere in Unicode,
# except CR, which XML reads as LF and the parser doesn't
CHARACTERS = st.characters(
    exclude_categories=["Cs"],  # Surrogates
    exclude_characters=[chr(c) for c in range(0x20) if chr(c) not in "\t\n"]
    + [chr(0xFFFE), chr(0xFFFF)],
)

# Text with no XML whitespace at either end, which the parser strips.  Its
# ends are often special, where the parser's handling of whitespace matters.
EDGE = st.sampled_from(SPECIAL) | st.just("")
TEXT = (
    st.tuples(EDGE, st.text(st.sampled_from(SPECIAL) | CHARACTERS, max_size=10), EDGE)
    .map(lambda pieces: "".join(pieces).strip(" \t\n"))
    .filter(bool)
)

# Names as OFX's, but not those of leaves in the models, which can't be
# aggregates
NAMES = st.builds(
    str.__add__,
    st.sampled_from(string.ascii_uppercase),
    st.text(string.ascii_uppercase + string.digits + "._", max_size=5),
).filter(lambda name: name not in ofxtools.Parser._leafNames())


@st.composite
def elements(draw, parent="OFX", depth=0):
    """
    Return a random Element: an aggregate, or a leaf with random text, or an
    empty element.

    No element has its parent's name, which SGML can't always tell apart: in
    <A><A>1</A>, is </A> the leaf's end tag or its parent's?  (TreeBuilder
    reads it as the leaf's, as OFX never nests an element in its namesake.)
    """
    name = draw(NAMES.filter(lambda name: name != parent))
    element = Element(name)
    if depth < 3:
        element.extend(draw(st.lists(elements(name, depth + 1), max_size=3)))
    if len(element) == 0:
        element.text = draw(st.none() | TEXT)
    return element


def ofx(children):
    root = Element("OFX")
    root.extend(children)
    return root


TREES = st.lists(elements(), min_size=1, max_size=3).map(ofx)

# For each test on random trees: Hypothesis's 100 examples, with no time limit
# for one, which a slow CI machine could exceed.  Hypothesis prints a failing
# example's arguments, but an Element's repr is only its tag, so the tests
# note() the markup they parse.
RANDOM = settings(deadline=None)


@RANDOM
@given(TREES)
def test_xml_same_as_expat(root):
    # For well-formed XML, the tree is the one Python's XML parser builds
    xml = tostring(root, encoding="unicode")
    note(repr(xml))
    assert shape(parse(xml)) == shape(fromstring(xml)) == shape(root)


@pytest.mark.parametrize(
    "body, ours, expat",
    [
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
        # Not OFX: names are uppercase ASCII, without attributes, and the body
        # has no other markup, nor mixed content
        ("<A><b>1</b></A>", None, ("A", None, [("b", "1", [])])),
        ("<A><É>1</É></A>", None, ("A", None, [("É", "1", [])])),
        ("<A><B-C>1</B-C></A>", None, ("A", None, [("B-C", "1", [])])),
        ("<A><_B>1</_B></A>", None, ("A", None, [("_B", "1", [])])),
        ('<A><B c="1">1</B></A>', None, leaf("1")),
        ("<A><?pi x?><B>1</B></A>", None, leaf("1")),
        ("<!DOCTYPE A><A><B>1</B></A>", None, leaf("1")),
        ("<A><B>1</B>x</A>", None, leaf("1")),
    ],
)
@pytest.mark.parametrize("parser", [parse, fromstring])
def test_differences_from_xml(parser, body, ours, expat):
    # Where TreeBuilder and Python's XML parser differ, on purpose: OFX's
    # SGML, its names, and stripped values.  None is an error.
    expected = ours if parser is parse else expat
    if expected is None:
        with pytest.raises((ParseError, ET.ParseError)):
            parser(body)
    else:
        assert shape(parser(body)) == expected


@RANDOM
@given(TREES)
def test_sgml_round_trip(root):
    # Leaves without end tags, as OFXv1 writes them
    sgml = tostring_unclosed_elements(root).decode()
    note(repr(sgml))
    assert shape(parse(sgml)) == shape(root)


@RANDOM
@given(TREES)
def test_indented(root):
    expected = shape(root)
    indent(root)
    for body in (
        tostring(root, encoding="unicode"),
        tostring_unclosed_elements(root).decode(),
    ):
        note(repr(body))
        assert shape(parse(body)) == expected


PIECES = ["<", ">", "/", "&", ";", "#", "!", "[", "]", "-", "?", "a", "A", " "]


@settings(max_examples=300, deadline=None)
@given(TREES, st.data())
def test_mutations_raise_only_parse_error(root, data):
    # Corrupt a valid body at random: it either parses or raises ParseError,
    # never any other exception
    chars = list(tostring(root, encoding="unicode"))
    for _ in range(data.draw(st.integers(1, 3), label="mutations")):
        i = data.draw(st.integers(0, len(chars) - 1), label="position")
        piece = data.draw(st.sampled_from(PIECES), label="piece")
        match data.draw(st.sampled_from(["delete", "insert", "replace"])):
            case "delete":
                del chars[i]
            case "insert":
                chars.insert(i, piece)
            case "replace":
                chars[i] = piece
    body = "".join(chars)
    note(repr(body))
    try:
        parse(body)
    except ParseError:
        pass


@pytest.mark.parametrize(
    "make",
    [
        pytest.param(lambda n: "<A>" + "<" * n, id="<"),
        pytest.param(lambda n: "<A>" + "<B" * n, id="<B"),
        pytest.param(lambda n: "<A><B>" + "&" * n + "</A>", id="&"),
        pytest.param(lambda n: "<A><B>" + "&#" * n + "</A>", id="&#"),
        pytest.param(lambda n: "<A>" + "<![CDATA[" * n, id="<![CDATA["),
        pytest.param(lambda n: "<A>" + "<!--" * n, id="<!--"),
        pytest.param(lambda n: "<A>" + "<B>" * n, id="<B>"),
        pytest.param(lambda n: "<A>" + "</A>" * n, id="</A>"),
        pytest.param(lambda n: "<A>" + " " * n * 5 + "x", id="spaces"),
    ],
)
def test_linear_time(make):
    # Inputs that are slow for a backtracking parser, valid or not
    def run(body):
        try:
            parse(body)
        except ParseError:
            pass

    assert_linear(run, make, 10_000)


###############################################################################
# OFXTree
###############################################################################


@pytest.fixture
def tree():
    return OFXTree()


def test_parse(tree, monkeypatch):
    # OFXTree.parse() reads the source, strips the OFX header, feed()s the
    # OFX data to TreeBuilder, and stores what TreeBuilder.close() returns as
    # its _root
    read = MagicMock(return_value=(sentinel.header, sentinel.ofx, (1, 1)))
    monkeypatch.setattr(tree, "_read", read)
    parser = MagicMock()
    parser.close.return_value = sentinel.root

    tree.parse("/path/to/file.ofx", parser=parser)
    read.assert_called_once_with("/path/to/file.ofx", encoding=None)
    parser.feed.assert_called_once_with(sentinel.ofx)
    parser.close.assert_called_once()
    assert tree._root is sentinel.root


@pytest.mark.parametrize("sep", ["\r\n", "\n"])
def test_parse_v1_no_newline_between_header_and_body(sep):
    # End to end, for a multi-line OFXv1 header with no line break before
    # <OFX> (PR #218)
    header = str(OFXHeaderV1(102)).strip()
    data = (header.replace("\r\n", sep) + unindented(SONRS_UNCLOSED)).encode()
    tree = OFXTree()
    root = tree.parse(BytesIO(data))

    assert tree.header.ofxheader == 100
    assert tree.header.version == 102
    assert tree.header.newfileuid == "NONE"
    assert tree.getroot() is root
    assert shape(root) == SONRS

    ofx = tree.convert()
    assert isinstance(ofx, OFX)
    assert ofx.signon.status.code == 0
    assert ofx.signon.status.severity == "INFO"
    assert ofx.signon.fi.org == "NCH"
    assert ofx.signon.fi.fid == "1001"


V1_HEADER = str(OFXHeaderV1(version=102)).encode()
V2_HEADER = (
    b'<?xml version="1.0"?><?OFX OFXHEADER="200" VERSION="220" '
    b'SECURITY="NONE" OLDFILEUID="NONE" NEWFILEUID="NONE"?>'
)


@pytest.mark.parametrize(
    "data, position",
    [
        pytest.param(
            V1_HEADER + b"\r\n<OFX>\r\n<A>\r\n</B>", "line 14, column 1", id="v1"
        ),
        pytest.param(V1_HEADER + b"<OFX><A>\r</B>", "line 12, column 1", id="v1, CR"),
        pytest.param(
            b"\r\n\r\n  " + V1_HEADER + b"<OFX></B>",
            "line 13, column 6",
            id="v1, after blank lines",
        ),
        pytest.param(
            V2_HEADER + b"<OFX></B>", f"line 1, column {len(V2_HEADER) + 6}", id="v2"
        ),
        pytest.param(
            b"\n \t" + V2_HEADER + b"<OFX></B>",
            f"line 2, column {len(V2_HEADER) + 8}",
            id="v2, indented",
        ),
        pytest.param(
            codecs.BOM_UTF8 + V2_HEADER + b"\n\n <OFX></B>",
            "line 3, column 7",
            id="v2, BOM",
        ),
    ],
)
def test_error_position_in_file(data, position):
    # Errors give the line and column in the file, header included
    with pytest.raises(ParseError, match=re.escape(f"({position})")):
        OFXTree().parse(BytesIO(data))


def test_parse_encoding():
    # For a file that isn't in the encoding its header declares, OFXv2's UTF-8
    data = V2_HEADER + "<OFX><MEMO>caf\N{LATIN SMALL LETTER E WITH ACUTE}</OFX>".encode(
        "cp1252"
    )
    with pytest.raises(UnicodeDecodeError, match="at line 1, column "):
        OFXTree().parse(BytesIO(data))
    root = OFXTree().parse(BytesIO(data), encoding="cp1252")
    assert root[0].text == "caf\N{LATIN SMALL LETTER E WITH ACUTE}"


# An OFXv1 file whose body starts on line 12, after the header's 10 lines and a
# blank line
V1_FILE = V1_HEADER + b"\r\n<OFX></OFX>\r\n"


@pytest.fixture(params=["filename", "path", "file", "BytesIO", "after start"])
def source(request, tmp_path):
    """V1_FILE, as each kind of source OFXTree.parse() takes"""
    path = tmp_path / "file.ofx"
    path.write_bytes(V1_FILE)
    match request.param:
        case "filename":
            yield str(path)
        case "path":
            yield path
        case "file":
            with path.open("rb") as file:
                yield file
        case "BytesIO":  # PR #15
            yield BytesIO(V1_FILE)
        case "after start":  # Read from where it's positioned
            file = BytesIO(b"junk" + V1_FILE)
            file.seek(len(b"junk"))
            yield file


def test_read(tree, source):
    header, body, start = tree._read(source)
    assert isinstance(header, OFXHeaderV1)
    assert header.version == 102
    assert body == "<OFX></OFX>"
    assert start == (12, 1)


def test_read_not_bytes(tree, tmp_path):
    path = tmp_path / "file.ofx"
    path.write_text("a bunch of text")
    with path.open() as source, pytest.raises(ValueError):
        tree._read(source)


def test_read_missing(tree):
    with pytest.raises(FileNotFoundError):
        tree._read("a bunch of text")


def test_convert(tree, monkeypatch):
    # OFXTree.convert() returns an OFX instance made from the parsed root
    tree._root = Element("FAKE")
    fake_ofx = Mock(spec=OFX)
    from_etree = MagicMock(return_value=fake_ofx)
    monkeypatch.setattr(Aggregate, "from_etree", from_etree)
    assert tree.convert() is fake_ofx
    from_etree.assert_called_once_with(tree._root)


def test_convert_other_root(tree):
    # A root other than OFX needs its class passed to convert()
    tree._root = Element("STATUS")
    SubElement(tree._root, "CODE").text = "0"
    SubElement(tree._root, "SEVERITY").text = "INFO"
    with pytest.raises(TypeError, match="Expected OFX, got STATUS"):
        tree.convert()
    assert isinstance(tree.convert(STATUS), STATUS)
    with pytest.raises(TypeError, match="Expected OFX, got STATUS"):
        tree.convert(OFX)


def test_convert_unparsed(tree):
    with pytest.raises(ValueError):
        tree.convert()


def test_header_unparsed(tree):
    assert tree.header is None


###############################################################################
# The OFX files in tests/data
###############################################################################


@pytest.mark.parametrize(
    "name",
    [
        "br_nubank_cc.ofx",
        "invstmtrs.ofx",
        "profrs.ofx",
        "stmtrs.ofx",
        "stmtrs_euro.ofx",
    ],
)
def test_sample(name):
    assert OFXTree().parse(DATA / name).tag == "OFX"


def test_nubank():
    # Issue #182: Nubank's credit card statements have a UUID for ACCTID,
    # longer than the spec's 22 characters
    tree = OFXTree()
    tree.parse(DATA / "br_nubank_cc.ofx")
    with pytest.warns(OFXTypeWarning):
        ofx = tree.convert()
    statement = ofx.statements[0]
    assert statement.account.acctid == "11111111-UUID-UUID-UUID-111111111111"
    assert len(statement.banktranlist) == 6
    assert statement.ledgerbal.balamt == Decimal("-1280.91")


def test_empty_leaf_converts():
    # A transaction with an empty MEMO and no end tag, valid SGML
    sample = (DATA / "stmtrs.ofx").read_bytes()
    empty = sample.replace(b"</STMTTRN>", b"<MEMO></STMTTRN>", 1)
    assert empty != sample
    tree = OFXTree()
    tree.parse(BytesIO(empty))
    transactions = tree.convert().statements[0].banktranlist
    assert len(transactions) == 2
    assert transactions[0].memo is None


def test_missing_end_tag():
    # The sample in issue #182 had lost its </BANKTRANLIST>.  The old parser
    # let </CCSTMTRS> close it, which put LEDGERBAL in the transaction list,
    # and convert() failed for want of a LEDGERBAL.
    sample = (DATA / "br_nubank_cc.ofx").read_bytes()
    broken = sample.replace(b"</BANKTRANLIST>\n", b"", 1)
    assert broken != sample
    # The position is in the file, after its header
    message = (
        "</CCSTMTRS> comes before <BANKTRANLIST> is closed (<BANKTRANLIST> "
        "needs an end tag) (line 92, column 1)"
    )
    with raisesExactly(ParseError, message):
        OFXTree().parse(BytesIO(broken))
