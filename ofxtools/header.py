"""
Open Financial Exchange (OFX) message header, both version 1 & version 2 (XML),
which precedes the OFX message body.

See section 2.2 of the OFX spec.

The main data classes - `OFXHeaderV1` and `OFXHeaderV2` - perform validation
and type conversion; see `ofxtools.Types` for details.  Their `parse()` method
constructs class instances from strings, which is used in deserialization.

This module provides the `parse_header()` function, which demarcates message
header from message body in serialized OFX data, and processes the header
portion.  See `ofxtools.Parser` for the rest of it.

Also provided is the `make_header()` utility function, which routes to the
appropriate header class based on OFX version #.  It's used by
`ofxtools.Client`.
"""

from __future__ import annotations

__all__ = [
    "OFXHeaderError",
    "OFXHeaderV1",
    "OFXHeaderV2",
    "parse_header",
    "make_header",
]


# stdlib imports
import codecs
import logging
import re
from typing import BinaryIO, ClassVar, Self, TypeAlias, final

# local imports
from ofxtools.Types import Integer, OneOf, String
from ofxtools.utils import _advance, _excerpt, override

logger = logging.getLogger(__name__)


class OFXHeaderError(SyntaxError):
    """Exception raised by parsing errors in this module"""


@final
class OFXHeaderV1:
    """Header for OFX version 1"""

    # All fields are required; __init__() supplies defaults for any omitted.
    ofxheader = OneOf(100, required=True)
    data = OneOf("OFXSGML", required=True)
    version = Integer(length=3, required=True)
    security = OneOf("NONE", "TYPE1", required=True)
    encoding = OneOf("USASCII", "UNICODE", "UTF-8", required=True)
    # DRY - mapping of CHARSET: codec used below in codec()
    #  https://docs.python.org/3/library/codecs.html#standard-encodings
    codecs = {"ISO-8859-1": "latin_1", "1252": "cp1252", "NONE": "utf_8"}
    charset = OneOf(*codecs, required=True)
    compression = OneOf("NONE", required=True)
    oldfileuid = String(36, required=True)
    newfileuid = String(36, required=True)

    # 1) Although the OFX spec requires formatting OFX headers as
    # "HEADER:VALUE", apparently some FIs are inserting whitespace between
    # the colon and the header value.  We'll allow this noncompliant
    # format, because it's pretty harmless.
    #
    # 2) The OFXv1 spec doesn't require line breaks between header fields,
    # and # apparently some FIs are sending OFX files (including header)
    # all as one line.
    #
    # 3) The OFXv1 spec requires a line break between the OFX header and
    # the SGML data, but some FIs disregard this requirement.  We allow it.
    # Therefore the regex doesn't capture whitespace at the end of the header;
    # instead ``parse_header()`` strips whitespace from the start of the data.
    regex: ClassVar[re.Pattern[str]] = re.compile(
        r"""OFXHEADER:\s*(?P<OFXHEADER>\d+)\s*
            DATA:\s*(?P<DATA>[A-Z]+)\s*
            VERSION:\s*(?P<VERSION>\d+)\s*
            SECURITY:\s*(?P<SECURITY>[\w]+)\s*
            ENCODING:\s*(?P<ENCODING>[A-Z0-9-]+)\s*
            CHARSET:\s*(?P<CHARSET>[\w-]+)\s*
            (?:COMPRESSION:\s*(?P<COMPRESSION>[A-Z]+)\s*)?
            OLDFILEUID:\s*(?P<OLDFILEUID>[\w-]+)\s*
            NEWFILEUID:\s*(?P<NEWFILEUID>[\w-]+)
        """,
        re.VERBOSE,
    )

    @classmethod
    def parse(cls, rawheader: str) -> tuple[Self, int]:
        """
        Instantiate from the header at the start of rawheader.

        Returns a tuple of:
            * class instance containing parsed header data, and
            * index of the end of the header in rawheader (type int).
        """
        headermatch = cls.regex.match(rawheader)
        if not headermatch:
            raise OFXHeaderError(f"OFX header is malformed: {_excerpt(rawheader)!r}")
        headerattrs = {k.lower(): v for k, v in headermatch.groupdict().items()}
        return cls(**headerattrs), headermatch.end()

    @property
    def codec(self) -> str:
        """
        String codec used to decode OFX message body, as OFX 1.6 section 5.1
        defines it.  For ENCODING:UTF-8, or UNICODE, its name before OFX 1.6,
        UTF-8: "UTF-8 ignores the character set per se".  For USASCII, the code
        page that CHARSET names, or for CHARSET:NONE, ASCII, which UTF-8 reads
        too, along with what isn't ASCII.
        """
        if self.encoding in ("UTF-8", "UNICODE"):
            return "utf_8"
        return self.codecs[self.charset]

    @property
    def _declared(self) -> str:
        """The encoding the header declares, for errors"""
        if self.encoding in ("UTF-8", "UNICODE"):
            return f"UTF-8, which its header declares (ENCODING:{self.encoding})"
        declared = (
            f"which its header declares (ENCODING:USASCII, CHARSET:{self.charset})"
        )
        if self.charset == "NONE":
            return f"ASCII, {declared}, nor in UTF-8"
        return f"{codecs.lookup(self.codec).name}, {declared}"

    def __init__(
        self,
        version: int | str,
        ofxheader: int | str | None = None,
        data: str | None = None,
        security: str | None = None,
        encoding: str | None = None,
        charset: str | None = None,
        compression: str | None = None,
        oldfileuid: str | None = None,
        newfileuid: str | None = None,
    ):
        try:
            self.ofxheader = int(ofxheader or 100)
            self.data = data or "OFXSGML"
            self.version = int(version or 102)
            self.security = security or "NONE"
            self.encoding = encoding or "USASCII"
            self.charset = charset or "NONE"
            self.compression = compression or "NONE"
            self.oldfileuid = oldfileuid or "NONE"
            self.newfileuid = newfileuid or "NONE"
        except ValueError as err:
            raise OFXHeaderError(
                f"Invalid OFX header - {_excerpt(str(err), 80)}"
            ) from err

    @override
    def __str__(self) -> str:
        # Flat text header
        fields = (
            ("OFXHEADER", str(self.ofxheader)),
            ("DATA", self.data),
            ("VERSION", str(self.version)),
            ("SECURITY", self.security),
            ("ENCODING", self.encoding),
            ("CHARSET", self.charset),
            ("COMPRESSION", self.compression),
            ("OLDFILEUID", self.oldfileuid),
            ("NEWFILEUID", self.newfileuid),
        )
        lines = "\r\n".join([":".join(field) for field in fields])
        # More recent versions of the OFXv1 spec require newlines to demarcate
        # the message header from the message body
        lines += "\r\n" * 2
        return lines


@final
class OFXHeaderV2:
    """Header for OFX version 2"""

    # All fields are required; __init__() supplies defaults for any omitted.
    ofxheader = OneOf(200, required=True)
    version = OneOf(200, 201, 202, 203, 210, 211, 220, required=True)
    security = OneOf("NONE", "TYPE1", required=True)
    oldfileuid = String(36, required=True)
    newfileuid = String(36, required=True)

    # The attributes of the <?OFX ... ?> declaration, all required, and what
    # each value may contain, in ASCII.  They may come in any order, with their values
    # in single or double quotes.
    _ATTRIBUTES: ClassVar[dict[str, re.Pattern[str]]] = {
        "OFXHEADER": re.compile(r"\d+", re.ASCII),
        "VERSION": re.compile(r"\d+", re.ASCII),
        "SECURITY": re.compile(r"\w+", re.ASCII),
        "OLDFILEUID": re.compile(r"[\w-]+", re.ASCII),
        "NEWFILEUID": re.compile(r"[\w-]+", re.ASCII),
    }
    # One attribute, after the whitespace that must precede it
    _ATTRIBUTE: ClassVar[re.Pattern[str]] = re.compile(
        r"""\s+(?P<name>[A-Z]+)\s*=\s*(?:"(?P<double>[^"]*)"|'(?P<single>[^']*)')""",
        re.ASCII,
    )

    # XML's encoding without an encoding declaration, which otherwise sets
    # the body's (OFX 2.2 section 5.1); parse_header() reads that.
    codec = "utf_8"

    # An XML encoding name (XML 1.0 section 4.3.3), as XML_REGEX reads it
    _ENCODING: ClassVar[re.Pattern[str]] = re.compile(r"[A-Za-z][\w-]*", re.ASCII)

    def __init__(
        self,
        version: int | str,
        ofxheader: int | str | None = None,
        security: str | None = None,
        oldfileuid: str | None = None,
        newfileuid: str | None = None,
        encoding: str | None = None,
    ):
        try:
            self.version = int(version)
            self.ofxheader = int(ofxheader or 200)
            self.security = security or "NONE"
            self.oldfileuid = oldfileuid or "NONE"
            self.newfileuid = newfileuid or "NONE"
        except ValueError as err:
            raise OFXHeaderError(
                f"Invalid OFX header - {_excerpt(str(err), 80)}"
            ) from err
        # The XML declaration's encoding, which OFX 2.2 section 2.8.3 limits to
        # USASCII and UTF-8, and XML's default
        self.encoding: str = encoding or "UTF-8"
        if not self._ENCODING.fullmatch(self.encoding):
            raise OFXHeaderError(
                f"XML declaration has an invalid encoding {_excerpt(self.encoding)!r}"
            )
        _xmlCodec(self.encoding)  # Raises OFXHeaderError if it's unknown

    @classmethod
    def parse(cls, rawheader: str) -> tuple[Self, int]:
        """
        Instantiate from the header at the start of rawheader: an optional XML
        declaration, then the OFX declaration ``<?OFX ... ?>``.

        Returns a tuple of:
            * class instance containing parsed header data, and
            * index of the end of the header in rawheader (type int).
        """
        pos = 0
        encoding = None
        if xml_match := XML_REGEX.match(rawheader):
            pos = xml_match.end()
            encoding = xml_match["encoding"]
        if not rawheader.startswith("<?OFX", pos):
            raise OFXHeaderError(
                "OFX header has no <?OFX declaration at "
                # Enough for _excerpt(), without copying the whole file
                f"{_excerpt(rawheader[pos : pos + 41])!r}"
            )
        end = rawheader.find("?>", pos)
        if end < 0:
            raise OFXHeaderError("OFX header's <?OFX declaration has no closing ?>")
        declaration = rawheader[pos + len("<?OFX") : end]

        attrs: dict[str, str] = {}
        offset = 0
        while match := cls._ATTRIBUTE.match(declaration, offset):
            name = match["name"]
            if name not in cls._ATTRIBUTES:
                raise OFXHeaderError(
                    f"OFX header has an unknown attribute {_excerpt(name)}"
                )
            if name in attrs:
                raise OFXHeaderError(f"OFX header has {name} twice")
            value = match["double"]
            if value is None:
                value = match["single"]
            if not cls._ATTRIBUTES[name].fullmatch(value):
                raise OFXHeaderError(
                    f"OFX header has an invalid {name}: {_excerpt(value)!r}"
                )
            attrs[name] = value
            offset = match.end()
        if rest := declaration[offset:].strip():
            raise OFXHeaderError(f"OFX header can't be read at {_excerpt(rest)!r}")
        if missing := [name for name in cls._ATTRIBUTES if name not in attrs]:
            raise OFXHeaderError(f"OFX header is missing {', '.join(missing)}")

        header = cls(
            **{name.lower(): value for name, value in attrs.items()}, encoding=encoding
        )
        return header, end + len("?>")

    @override
    def __str__(self) -> str:
        # XML header
        xml_decl = f'<?xml version="1.0" encoding="{self.encoding}" standalone="no"?>'
        fields = (
            ("OFXHEADER", str(self.ofxheader)),
            ("VERSION", str(self.version)),
            ("SECURITY", self.security),
            ("OLDFILEUID", self.oldfileuid),
            ("NEWFILEUID", self.newfileuid),
        )
        attrs = ["=".join((attr, f'"{val}"')) for attr, val in fields]
        ofx_decl = f"<?OFX {' '.join(attrs)}?>"
        return "\r\n".join((xml_decl, ofx_decl, ""))


# Either header class; both are final
OFXHeaderType: TypeAlias = OFXHeaderV1 | OFXHeaderV2


XML_REGEX = re.compile(
    r"""(<\?xml\s+
        (version=(?P<versionquote>[\"'])(?P<xmlversion>[\d.]+)(?P=versionquote)\s*)?
        (encoding=(?P<encodingquote>[\"'])(?P<encoding>[\w-]+)(?P=encodingquote)\s*)?
        (standalone=(?P<standalonequote>[\"'])(?P<standalone>[\w]+)(?P=standalonequote)\s*)?
        \?>)\s*""",
    re.VERBOSE,
)


def parse_header(
    source: BinaryIO, *, encoding: str | None = None
) -> tuple[OFXHeaderType, str]:
    """
    Consume source; feed to appropriate class constructor which performs
    validation/type conversion on OFX header.

    Using header, locate/read/decode (but do not parse) OFX data body: as the
    header declares, or as *encoding*, a Python codec such as ``"cp1252"``.
    A body that doesn't decode raises ``UnicodeDecodeError``, which says
    where.

    Returns a 2-tuple of:
        * instance of OFXHeaderV1/OFXHeaderV2 containing parsed data, and
        * decoded text of OFX data body
    """
    header, message, _ = _parse_header(source, encoding=encoding)
    return header, message


def _decode(data: bytes, codec: str, declared: str, before: str) -> str:
    """
    Return data decoded as codec.  If it doesn't decode, raise
    UnicodeDecodeError, saying where, after before, and what was declared.
    """
    try:
        return data.decode(codec)
    except UnicodeDecodeError as error:
        # What comes before the error decodes
        prefix = data[: error.start].decode(codec)
        line, column = _advance(_advance((1, 1), before), prefix)
        reason = (
            f"{error.reason}, at line {line}, column {column}: the file isn't in "
            f"{declared}. If it's in another encoding, pass that as encoding="
        )
        raise UnicodeDecodeError(
            error.encoding, error.object, error.start, error.end, reason
        ) from None


# Names for ASCII in an XML declaration.  OFX 2.2 allows only ASCII and UTF-8
# (section 2.8.3), and writes ASCII as USASCII, which Python doesn't know.
_ASCII = {"USASCII", "US-ASCII", "ASCII"}


def _xmlCodec(declared: str | None) -> tuple[str, str]:
    """
    Return the codec for an OFXv2 body, whose XML declaration has the
    encoding declared, and what that is, for errors.  As for an OFXv1
    header's ASCII, ASCII is read as UTF-8, along with what isn't ASCII.
    """
    if declared is None:
        return "utf_8", "UTF-8, which XML assumes without an encoding declaration"
    what = f'which its XML declaration declares (encoding="{declared}")'
    if declared.upper() in _ASCII:
        return "utf_8", f"ASCII, {what}, nor in UTF-8"
    try:
        codec = codecs.lookup(declared).name
    except LookupError:
        raise OFXHeaderError(
            f"XML declaration has an unknown encoding {_excerpt(declared)!r}; "
            "if you know the file's, pass it as encoding="
        ) from None
    if codec == "ascii":
        return "utf_8", f"ASCII, {what}, nor in UTF-8"
    return codec, f"{declared}, {what}"


def _given(encoding: str) -> str:
    """What encoding= gave, for errors"""
    return f"{codecs.lookup(encoding).name}, which encoding= gave"


def _parse_header(
    source: BinaryIO, encoding: str | None = None
) -> tuple[OFXHeaderType, str, str]:
    """
    Do the work of ``parse_header()``.  Also return the text before the body,
    from where source was positioned, less any byte order mark, so that the
    parser can tell the line and column where the body starts.  (The header
    is ASCII, so its text has a character for each byte.)
    """
    logger.info("Parsing OFX header")
    before = ""  # The text before the body

    # Skip empty lines at the beginning
    # If we can't find any content in the first 8 lines, there's
    # something wrong with the data.
    header_start = 0
    line = ""
    for _ in range(8):
        # Remember the position within the file where the header begins
        # We'll need this, plus the offset to the end of the regex, to seek() to the
        # start of the body tag soup when parsing OFXv1
        header_start = source.tell()

        # OFX header is read by nice clean machines, not meatbags -
        # should not contain 💩, 漢字, or what have you.
        raw = source.readline()
        if not raw:  # EOF — stop rather than blocking forever on a slow/broken FI
            break
        # Skip a UTF-8 byte order mark, which XML 1.0 section 4.3.3 allows
        # before the XML declaration
        if raw.startswith(codecs.BOM_UTF8):
            raw = raw[len(codecs.BOM_UTF8) :]
            header_start += len(codecs.BOM_UTF8)
        line = raw.decode("ascii", "replace")
        if line.strip():
            break
        before += line

    if not line.strip():
        raise OFXHeaderError(f"Invalid OFX header - {source}")
    # The header starts after any whitespace on its first line.  (ASCII
    # decoding maps each byte to one character, so offsets are the same.)
    indent = len(line) - len(line.lstrip())
    header_start += indent
    before += line[:indent]
    line = line[indent:]

    header: OFXHeaderType
    # If the first non-empty line contains an XML declaration, it's OFX v2
    xml_match = XML_REGEX.match(line)
    if xml_match:
        logger.debug("Found XML declaration - OFX version 2")
        # OFXv2 spec doesn't require newlines between XML declaration;
        # OFX declaration, and data elements; ``line`` may or may not
        # contain the latter two.
        #
        # Just rewind to the XML declaration, read the whole file in the
        # encoding the declaration gives, and slice the OFX data body from the
        # end of the OFX declaration
        source.seek(header_start)
        if encoding:
            codec, declared = encoding, _given(encoding)
        else:
            codec, declared = _xmlCodec(xml_match["encoding"])
        decoded_source = _decode(source.read(), codec, declared, before)
        header, header_end_index = OFXHeaderV2.parse(decoded_source)
        body = decoded_source[header_end_index:]
        message = body.lstrip()
        before += decoded_source[:header_end_index] + body[: len(body) - len(message)]
    else:
        logger.debug("No XML declaration - OFX version 1")
        rawheader = line
        # First line is OFXHEADER; need to read next 8 lines for a fixed
        # total of 9 fields required by OFX v1 spec.
        #
        # If the header omits optional fields (e.g. COMPRESSION), these reads
        # run past the header into the body, which may be encoded in a non-ASCII
        # charset.  Decode with errors="replace", which maps each byte to exactly
        # one character, so the regex match offset still equals the byte offset
        # used by seek() below.
        for _ in range(8):
            raw = source.readline()
            if not raw:  # EOF
                break
            rawheader += raw.decode("ascii", "replace")

        header, header_end_offset = OFXHeaderV1.parse(rawheader)

        #  Input source stream position should have advanced to the beginning of
        #  the OFX body tag soup, which is where subsequent calls
        #  to read()/readlines() will pick up.
        #
        #  The seek call will correct the position when \r newline character is used
        #  (Issue #84)
        source.seek(header_start + header_end_offset)

        #  Decode the OFX data body according to the encoding declared
        #  in the OFX header, unless the caller says otherwise
        before += rawheader[:header_end_offset]
        if encoding:
            codec, declared = encoding, _given(encoding)
        else:
            codec, declared = header.codec, header._declared
        body = _decode(source.read(), codec, declared, before)
        message = body.lstrip()
        before += body[: len(body) - len(message)]
        message = message.rstrip()

    return header, message, before


def make_header(
    version: int | str,
    security: str | None = None,
    oldfileuid: str | None = None,
    newfileuid: str | None = None,
    *,
    encoding: str | None = None,
    charset: str | None = None,
) -> OFXHeaderType:
    """
    Route to OFXHeaderV1 / OFXHeaderV2 according to the input OFX version #,
    and return an instance of the appropriate class.

    *encoding* is the header's ENCODING for OFXv1, such as ``"USASCII"`` or
    ``"UTF-8"``, and the XML declaration's encoding for OFXv2, such as
    ``"UTF-8"``.  *charset* is OFXv1's CHARSET, such as ``"1252"``; OFXv2
    has none.  Each defaults as the header classes do.

    Polymorphic convenience utility.
    """
    try:
        major_version = int(version) // 100
    except ValueError:
        raise OFXHeaderError(f"Invalid OFX version {version}") from None
    header: OFXHeaderType
    if major_version == 1:
        header = OFXHeaderV1(
            version,
            security=security,
            oldfileuid=oldfileuid,
            newfileuid=newfileuid,
            encoding=encoding,
            charset=charset,
        )
    elif major_version == 2:
        if charset is not None:
            raise OFXHeaderError(
                "OFXv2 has no CHARSET: its XML declaration's encoding gives it"
            )
        header = OFXHeaderV2(
            version,
            security=security,
            oldfileuid=oldfileuid,
            newfileuid=newfileuid,
            encoding=encoding,
        )
    else:
        raise OFXHeaderError(f"OFX version {version} not version 1 or version 2")
    logger.debug(f"Made OFX header {header}")
    return header
