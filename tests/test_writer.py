"""Unit tests for ofxtools.writer"""

# stdlib imports
import re
import xml.etree.ElementTree as ET
from datetime import datetime
from io import BytesIO

# 3rd party imports
import pytest
from timing import assert_linear

# local imports
from ofxtools.header import OFXHeaderError, OFXHeaderV2, make_header, parse_header
from ofxtools.models import FI, INVPOSLIST, OFX, SIGNONMSGSRSV1, SONRS, STATUS
from ofxtools.Parser import OFXTree
from ofxtools.utils import UTC, tostring_unclosed_elements
from ofxtools.writer import serialize

CAFE = "caf\N{LATIN SMALL LETTER E WITH ACUTE}"


def ofx(message=CAFE):
    """A sign-on response whose STATUS has message"""
    status = STATUS(code=0, severity="INFO", message=message)
    sonrs = SONRS(
        status=status,
        dtserver=datetime(2026, 1, 2, tzinfo=UTC),
        language="ENG",
        fi=FI(org="AT&T <Bank>", fid="1"),
    )
    return OFX(signonmsgsrsv1=SIGNONMSGSRSV1(sonrs=sonrs))


def read(data):
    """The OFX that data parses to, and its header"""
    tree = OFXTree()
    tree.parse(BytesIO(data))
    return tree.convert(), tree.header


@pytest.mark.parametrize(
    "header, body",
    [
        # OFX 1.6 section 5.1: "For USASCII, character set values are code
        # pages.  UTF-8 ignores the character set per se."
        pytest.param(
            make_header(102, encoding="USASCII", charset="1252"),
            CAFE.encode("cp1252"),
            id="v1 1252",
        ),
        pytest.param(
            make_header(102, encoding="USASCII", charset="ISO-8859-1"),
            CAFE.encode("latin_1"),
            id="v1 Latin-1",
        ),
        pytest.param(
            make_header(160, encoding="UTF-8", charset="1252"),
            CAFE.encode(),
            id="v1 UTF-8",
        ),
        pytest.param(
            make_header(102, encoding="UNICODE"), CAFE.encode(), id="v1 UNICODE"
        ),
        # OFX 2.2 section 5.1: "The encoding declaration of the standard XML
        # declaration specifies the character set being used."
        pytest.param(make_header(220), CAFE.encode(), id="v2 UTF-8"),
        # XML writes what ASCII doesn't have as a character reference
        pytest.param(
            make_header(220, encoding="USASCII"), b"caf&#233;", id="v2 USASCII"
        ),
        pytest.param(
            make_header(203, encoding="ISO-8859-1"),
            CAFE.encode("latin_1"),
            id="v2 Latin-1",
        ),
    ],
)
def test_encoding(header, body):
    # The body is in the encoding the header declares, and reads back
    data = serialize(ofx(), header)
    assert data.startswith(str(header).encode())
    assert b"<MESSAGE>" + body + b"<" in data
    response, read_header = read(data)
    assert response.signonmsgsrsv1.sonrs.status.message == CAFE
    assert str(read_header) == str(header)


@pytest.mark.parametrize(
    "header, message",
    [
        pytest.param(
            make_header(102),
            "ordinal not in range(128), in <MESSAGE>: the header declares ASCII "
            "(ENCODING:USASCII, CHARSET:NONE). Declare an encoding that has it, "
            "such as ENCODING:UTF-8",
            id="ASCII",
        ),
        pytest.param(
            make_header(102, charset="ISO-8859-1"),
            "ordinal not in range(256), in <MESSAGE>: the header declares "
            "iso8859-1 (ENCODING:USASCII, CHARSET:ISO-8859-1). Declare an "
            "encoding that has it, such as ENCODING:UTF-8",
            id="Latin-1",
        ),
    ],
)
def test_unencodable(header, message):
    # OFXv1 has no character references: a character its encoding doesn't
    # have can't be written.  The error says where, and what to do.
    with pytest.raises(UnicodeEncodeError, match=f"{re.escape(message)}$"):
        serialize(ofx("\N{EURO SIGN}5"), header)


def test_unencodable_v2():
    # XML has character references
    data = serialize(ofx("\N{EURO SIGN}5"), make_header(220, encoding="USASCII"))
    assert b"<MESSAGE>&#8364;5</MESSAGE>" in data


def test_cp1252_has_euro():
    data = serialize(ofx("\N{EURO SIGN}5"), make_header(102, charset="1252"))
    assert b"<MESSAGE>\x805<" in data


@pytest.mark.parametrize("version", [102, 160, 203, 220])
@pytest.mark.parametrize("prettyprint", [False, True])
@pytest.mark.parametrize("close_elements", [True, False])
def test_round_trip(version, prettyprint, close_elements):
    if version >= 200 and not close_elements:
        pytest.skip("OFXv2 requires end tags")
    header = make_header(version, encoding="UTF-8")
    data = serialize(
        ofx(), header, prettyprint=prettyprint, close_elements=close_elements
    )
    response, _ = read(data)
    assert ET.tostring(response.to_etree()) == ET.tostring(ofx().to_etree())
    # Entities are escaped, and leaves have end tags only if asked
    assert b"<ORG>AT&amp;T &lt;Bank&gt;" in data
    assert (b"</CODE>" in data) is close_elements
    assert (b"\n" in data[len(str(header)) :]) is prettyprint


def test_v2_requires_end_tags():
    with pytest.raises(ValueError, match="^OFX version 220 requires ending tags"):
        serialize(ofx(), make_header(220), close_elements=False)


@pytest.mark.parametrize("version", [102, 220])
def test_empty_aggregate(version):
    # Written with its end tag, not as <INVPOSLIST />, for OFXv1's SGML
    data = serialize(INVPOSLIST(), make_header(version))
    assert data.endswith(b"<INVPOSLIST></INVPOSLIST>")


def test_same_as_tostring_unclosed_elements():
    tree = ofx("ok").to_etree()
    header = make_header(102)
    assert serialize(ofx("ok"), header, close_elements=False) == str(
        header
    ).encode() + tostring_unclosed_elements(tree)


def test_unclosed_linear_time():
    # Each element was added to all that came before it
    def make(n):
        root = ET.Element("BANKTRANLIST")
        for i in range(n):
            ET.SubElement(root, "FITID").text = str(i)
        return root

    assert_linear(tostring_unclosed_elements, make, 5000)


###############################################################################
# Headers' encodings
###############################################################################
def test_make_header_v2_has_no_charset():
    with pytest.raises(OFXHeaderError, match="^OFXv2 has no CHARSET"):
        make_header(220, charset="1252")


@pytest.mark.parametrize(
    "encoding, message",
    [
        ("X-BOGUS", "^XML declaration has an unknown encoding 'X-BOGUS'"),
        ('UTF-8"?><X', "^XML declaration has an invalid encoding"),
    ],
)
def test_v2_invalid_encoding(encoding, message):
    with pytest.raises(OFXHeaderError, match=message):
        OFXHeaderV2(220, encoding=encoding)


@pytest.mark.parametrize(
    "declaration, encoding",
    [
        ('<?xml version="1.0" encoding="USASCII"?>', "USASCII"),
        ('<?xml version="1.0" encoding="utf-8"?>', "utf-8"),
        ('<?xml version="1.0"?>', "UTF-8"),
    ],
)
def test_v2_reads_encoding(declaration, encoding):
    # A server answering a request can make its header with the same encoding
    data = (
        declaration + '\n<?OFX OFXHEADER="200" VERSION="220" SECURITY="NONE" '
        'OLDFILEUID="NONE" NEWFILEUID="NONE"?>\n<OFX></OFX>'
    ).encode()
    header, _ = parse_header(BytesIO(data))
    assert header.encoding == encoding
    assert f'encoding="{encoding}"' in str(header)
