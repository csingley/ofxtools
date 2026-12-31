"""
Write OFX: a header, then a model as the header says, in the encoding it
declares.

OFX 1.6 section 5.1: "Servers must respond with the encoding and character
set requested by the client."  To answer a request, make the response's header
with the request's ENCODING and CHARSET, or its XML declaration's encoding.
"""

__all__ = ["serialize"]

# stdlib imports
import codecs
import xml.etree.ElementTree as ET

# local imports
from ofxtools.header import _ASCII, OFXHeaderType, OFXHeaderV1
from ofxtools.models.base import Aggregate
from ofxtools.utils import _unclosed

# OFXv1 CHARSET for ENCODING:USASCII: a code page, or for NONE, ASCII
_CHARSETS = {"ISO-8859-1": "latin_1", "1252": "cp1252", "NONE": "ascii"}


def serialize(
    ofx: Aggregate,
    header: OFXHeaderType,
    *,
    prettyprint: bool = False,
    close_elements: bool = True,
) -> bytes:
    """
    Return the OFX file for *ofx*, usually a ``models.OFX``, under *header*,
    from ``header.make_header()``.  The body is in the encoding the header
    declares.

    For OFXv2, a character that encoding doesn't have is written as an XML
    character reference, such as ``&#233;``.  For OFXv1, it raises
    ``UnicodeEncodeError``: declare an encoding that has it, such as
    ``ENCODING:UTF-8``.

    *prettyprint* puts each element on its own line, indented.  With
    *close_elements* false, OFXv1 leaves are written without end tags, as some
    servers want; OFXv2 requires them.
    """
    tree = ofx.to_etree()
    if prettyprint:
        ET.indent(tree)

    if isinstance(header, OFXHeaderV1):
        codec, declared = _v1Codec(header)
        if close_elements:
            text = ET.tostring(tree, encoding="unicode", short_empty_elements=False)
        else:
            text = _unclosed(tree)
        body = _encode(text, codec, declared)
    else:
        if not close_elements:
            raise ValueError(
                f"OFX version {header.version} requires ending tags for elements"
            )
        # ElementTree writes what the codec doesn't have as character references
        body = ET.tostring(
            tree,
            encoding=_v2Codec(header.encoding),
            xml_declaration=False,
            short_empty_elements=False,
        )

    # The header's values are checked to be ASCII
    return str(header).encode("ascii") + body


def _v1Codec(header: OFXHeaderV1) -> tuple[str, str]:
    """The codec for an OFXv1 body, and what the header declares, for errors"""
    if header.encoding in ("UTF-8", "UNICODE"):
        return "utf_8", f"UTF-8 (ENCODING:{header.encoding})"
    codec = _CHARSETS[header.charset]
    name = "ASCII" if codec == "ascii" else codecs.lookup(codec).name
    return codec, f"{name} (ENCODING:USASCII, CHARSET:{header.charset})"


def _v2Codec(encoding: str) -> str:
    """The codec for an OFXv2 body whose XML declaration has *encoding*"""
    if encoding.upper() in _ASCII:
        return "ascii"
    return codecs.lookup(encoding).name


def _encode(text: str, codec: str, declared: str) -> bytes:
    """
    Return text encoded as codec.  If it can't be, raise UnicodeEncodeError,
    saying which element has the character, and what the header declared.
    """
    try:
        return text.encode(codec)
    except UnicodeEncodeError as error:
        # The character is in a leaf's text, which starts at its start tag:
        # its text has no "<", which is escaped
        start = text.rfind("<", 0, error.start) + 1
        tag = text[start : text.index(">", start)]
        reason = (
            f"{error.reason}, in <{tag}>: the header declares {declared}. "
            "Declare an encoding that has it, such as ENCODING:UTF-8"
        )
        raise UnicodeEncodeError(
            error.encoding, error.object, error.start, error.end, reason
        ) from None
