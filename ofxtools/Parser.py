#!/usr/bin/env python
"""
A parser for Open Financial Exchange (OFX) messages,
both version 1 (SGML) and version 2 (XML) formats,
into standard Python `xml.etree.ElementTree.ElementTree` structures,
which interface it implements.

This module only parses the OFX message body, after the OFX header has been
processed and stripped by the `ofxtools.header` module, which is where the
call to `read()` occurs.

The body is read from start to end, one token at a time: a tag, text, CDATA or
a comment, as ``_TOKEN`` defines them.  Every character is part of one, and
anything else is a ``ParseError``.  ``TreeBuilder`` handles each token as it
comes, checking that the elements nest as OFX requires, and builds the tree
with ElementTree's ``TreeBuilder``.  (If we didn't need to parse OFXv1, which
is SGML, ElementTree's XML parser would do.)
"""

from __future__ import annotations

__all__ = ["OFXTree", "TreeBuilder", "ParseError"]


# stdlib imports
import argparse
import codecs
import contextlib
import functools
import logging
import os
import re
import xml.etree.ElementTree as ET
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, BinaryIO, Protocol, TypeVar, cast, overload

if TYPE_CHECKING:
    from _typeshed import FileDescriptorOrPath, SupportsRead

    # What ElementTree.parse() accepts as its source
    Source = FileDescriptorOrPath | SupportsRead[bytes] | SupportsRead[str]

# local imports
import ofxtools.models  # noqa: F401  # Defines every model, for _leafNames()
from ofxtools.header import OFXHeaderType, parse_header
from ofxtools.models.base import Aggregate
from ofxtools.models.ofx import OFX
from ofxtools.Types import Element, SubAggregate, Unsupported
from ofxtools.utils import _excerpt, override

_A = TypeVar("_A", bound=Aggregate)


class Feeder(Protocol):
    """A parser for OFXTree.parse(): e.g. ``TreeBuilder``, or ElementTree's ``XMLParser``"""

    def feed(self, data: str, /) -> None: ...
    def close(self) -> object: ...


logger = logging.getLogger(__name__)


class ParseError(SyntaxError):
    """Exception raised by parsing errors in this module"""


class OFXTree(ET.ElementTree):
    """
    OFX data represented as a hierarchy of `ElementTree.Element` instances.

    This class is an intermediate representation of OFX, focused on
    serialization/deserialization to/from XML/SGML.  By conforming to the
    ElementTree API, pretty much the full range of ElementTree operations are
    made available, including tag modification, branch pruning/grafting,
    XPath search, etc.

    Additionally provides a convert() method to transform this container of
    `ElementTree.Element` instances into a hierarchy of
    `ofxtools.models.base.Aggregate` and `ofxtools.Types.Element` instances,
    which are special-purpose data structures implementing validation, type
    conversion, and general conformance with the OFX specification.

    The inverse operation (i.e. `ofxtools.models` -> `ElementTree.Element`)
    is performed by calling `ofxtools.models.base.Aggregate.to_etree()` on
    the root node of the hierarchy.
    """

    # The OFX header, set by parse(); None until then
    header: OFXHeaderType | None = None

    # Set to None by ElementTree.__init__(), and to the root element by parse()
    _root: ET.Element | None = None

    @override
    def parse(self, source: Source, parser: Feeder | None = None) -> ET.Element:
        """
        Deserialize OFX document into tree of `ElementTree.Element` instances.

        *source* is a file name or file object, *parser* is an optional parser
        instance that defaults to `ofxtools.Parser.TreeBuilder`.

        Overrides ElementTree.ElementTree.parse().
        """
        logger.info("Parsing OFX from %s", source)
        # Stash the converted OFX header
        header, message, (line, column) = self._read(source)
        self.header = header
        logger.debug(f"Parsed OFX header: {self.header}")

        # If no parser specified, create default `ofxtools.Parser.TreeBuilder`
        if parser is None:
            parser = TreeBuilder(line=line, column=column)
        parser.feed(message)

        # The parser's close() returns the root.
        # Follow ElementTree API and stash as self._root (so all normal
        # ElementTree methods e.g. find() work normally on our subclass).
        root = cast(ET.Element, parser.close())
        self._root = root
        logger.debug(f"Parsed Element tree root: {root}")

        return root

    @staticmethod
    def _read(source: Source) -> tuple[OFXHeaderType, str, tuple[int, int]]:
        """
        Validate/convert OFX header and return it as an instance of
        `ofxtools.header.OFXHeader{V1, V2}`, along with message body as `str`,
        and the line and column where the body starts in the source, counted
        from where the source was positioned.

        Factored out from `parse()` to facilitate unit testing.
        """
        with contextlib.ExitStack() as stack:
            if isinstance(source, (str, bytes, os.PathLike, int)):
                source = stack.enter_context(open(source, "rb"))
            elif "b" not in getattr(source, "mode", "b"):
                raise ValueError("Source must be opened in binary mode")
            # A binary file object, as far as can be checked
            file = cast(BinaryIO, source)
            # parse_header() seeks, so the file can be read again
            begin = file.tell()
            header, message = parse_header(file)
            file.seek(begin)
            data = file.read()
        # The body is the end of the file, less any whitespace.  (Decoding it
        # was strict, so encoding it gives back the file's bytes.)
        start = data.rfind(message.encode(header.codec))
        before = data[:start].removeprefix(codecs.BOM_UTF8)
        return header, message, _advance((1, 1), before.decode(header.codec, "replace"))

    @overload
    def convert(self) -> OFX: ...
    @overload
    def convert(self, cls: type[_A]) -> _A: ...
    def convert(self, cls: type[Aggregate] = OFX) -> Aggregate:
        """
        Transform tree of `ElementTree.Element` instances into hierarchy of
        `ofxtools.models.base.Aggregate` & `ofxtools.Types.Element` instances.

        Returns an ``ofxtools.models.OFX`` instance, as a parsed OFX document
        yields.  To convert a tree with another root, pass the ``Aggregate``
        class expected, e.g. ``tree.convert(STMTRS)``.  Raises ``TypeError``
        if the result isn't an instance of that class.
        """
        if not isinstance(self._root, ET.Element):
            raise ValueError("Must first call parse() to have data to convert")
        instance = Aggregate.from_etree(self._root)
        if not isinstance(instance, cls):
            raise TypeError(
                f"Expected {cls.__name__}, got {type(instance).__name__}; "
                + "pass the expected class to convert()"
            )
        return instance


# An element's name: OFX's, and extensions' such as INTU.BID
_NAME = r"[A-Z][A-Z0-9._]*"

# The tokens of an OFX body.  feed() matches one at a time, from the start of
# the body to its end: where none matches, the body is malformed.  Every
# alternative is anchored where the token starts, and nothing repeats inside a
# repeat, so matching never backtracks far: the time is linear.
_TOKEN = re.compile(
    rf"""
      <!\[CDATA\[ (?P<cdata> .*? ) \]\]>
    | (?P<comment> <!-- .*? --> )
    | </ (?P<end> {_NAME} ) \s* >
    | <  (?P<start> {_NAME} ) \s* (?P<empty> / )? >
    | (?P<text> [^<]+ )
    """,
    re.VERBOSE | re.DOTALL | re.ASCII,
)

# The references decoded in text: OFX section 2.3's entities, XML's other two,
# and character references.  As before, "&nbsp;" is a plain space.  Any other
# "&" is text: SGML files often have a bare "&", as in AT&T.
_REFERENCE = re.compile(
    r"&(?:(?P<entity>amp|lt|gt|quot|apos|nbsp)|#(?P<decimal>[0-9]+)|#[xX](?P<hex>[0-9A-Fa-f]+));"
)
_ENTITIES = {"amp": "&", "lt": "<", "gt": ">", "quot": '"', "apos": "'", "nbsp": " "}


def _codepoint(reference: re.Match[str]) -> int:
    """Return a character reference's codepoint, or -1 if it's too large."""
    digits = reference["decimal"] or reference["hex"]
    # int() can't read thousands of digits, and a codepoint has at most 7
    digits = digits.lstrip("0") or "0"
    if len(digits) > 7:
        return -1
    return int(digits, 10 if reference["decimal"] else 16)


def _decode(text: str) -> str:
    """
    Return text with its references decoded.  A UTF-16 surrogate pair, as
    some encoders write a character past U+FFFF, is decoded as one
    character.  A reference that isn't to a character, such as "&#0;" or a
    lone surrogate, is left as it is, as before.
    """
    if "&" not in text:
        return text
    joined = -1  # Where a low surrogate joined to the reference before starts

    def decode(reference: re.Match[str]) -> str:
        nonlocal joined
        if entity := reference["entity"]:
            return _ENTITIES[entity]
        if reference.start() == joined:
            return ""
        codepoint = _codepoint(reference)
        if 0xD800 <= codepoint <= 0xDBFF:
            low = _REFERENCE.match(text, reference.end())
            if low and not low["entity"] and 0xDC00 <= _codepoint(low) <= 0xDFFF:
                joined = low.start()
                return chr(
                    0x10000 + ((codepoint - 0xD800) << 10) + _codepoint(low) - 0xDC00
                )
        if not 0 < codepoint <= 0x10FFFF or 0xD800 <= codepoint <= 0xDFFF:
            return reference[0]
        return chr(codepoint)

    return _REFERENCE.sub(decode, text)


# Whitespace, as XML 1.0 section 2.3 and SGML define it.  str.strip()'s
# default would also strip Unicode's, such as U+00A0 NO-BREAK SPACE.
_WHITESPACE = " \t\r\n"

# A line break, as XML 1.0 section 2.11 defines it, and as some banks send it
_LINE_BREAK = re.compile(r"\r\n?|\n")


@functools.cache
def _leafNames() -> frozenset[str]:
    """
    Return the names of the elements the models read as leaves.

    SGML lets a leaf have no value, as in ``<MEMO><NAME>x``: the parser can
    only tell that ``MEMO`` is a leaf, not an aggregate, by knowing its name.
    A name that's also an aggregate's, such as ``EARNINGS``, isn't included.
    """
    leaves: set[str] = set()
    aggregates: set[str] = set()
    classes: set[type] = set()
    pending: list[type] = [Aggregate]
    while pending:
        cls = pending.pop()
        pending.extend(cls.__subclasses__())
        if cls.__module__.startswith("ofxtools.models."):
            aggregates.add(cls.__name__)
            classes.update(cls.__mro__)  # Mixins' elements too
    for cls in classes:
        for name, attr in vars(cls).items():
            if isinstance(attr, (SubAggregate, Unsupported)):
                aggregates.add(name.upper())
            elif isinstance(attr, Element):
                leaves.add(name.upper())
    # The models' yld and frm, as yield and from are Python keywords: their
    # groom() methods rename the tags
    leaves |= {"YIELD", "FROM"}
    return frozenset(leaves - aggregates)


def _advance(start: tuple[int, int], text: str) -> tuple[int, int]:
    """Return the line and column after text, which begins at start."""
    line, column = start
    lines = _LINE_BREAK.split(text)
    if len(lines) > 1:
        line, column = line + len(lines) - 1, 1
    return line, column + len(lines[-1])


def _malformed(data: str, position: int) -> str:
    """Return why no token matches data at position, which is a "<"."""
    if data.startswith("<![CDATA[", position):
        return "CDATA section isn't terminated"
    if data.startswith("<!--", position):
        return "Comment isn't terminated"
    gt = data.find(">", position)
    if gt < 0 or data.find("<", position + 1, gt) >= 0:
        return "'<' doesn't start a tag"
    tag = data[position + 1 : gt]
    quoted = f"<{_excerpt(tag)}>"
    if tag.startswith(("?", "!")):
        return f"{quoted} isn't allowed in the OFX body"
    if tag.isascii() and tag != tag.upper() and _TOKEN.fullmatch(f"<{tag.upper()}>"):
        return f"Element names must be uppercase: {quoted}"
    name = tag.removeprefix("/").removesuffix("/").rstrip()
    if any(char.isspace() for char in name):
        return f"Tags can't have attributes, or a space before the name: {quoted}"
    return f"{quoted} isn't a valid tag"


class TreeBuilder(ET.TreeBuilder):
    """
    OFX parser, for both OFXv1 (SGML) and OFXv2 (XML).

    ``feed()`` reads the whole OFX message body, after the header, in one call;
    ``close()`` returns the root of the tree.  An element whose start tag is
    followed by text or CDATA is a leaf, which ends at the next tag; its end
    tag is optional, as SGML allows.  So is an element the models read as a
    leaf, even with no value, as in ``<MEMO><NAME>x``.  Any other element is
    an aggregate, which must be ended by its own end tag.  (So in
    ``<A><A>1</A>``, the end tag is the inner ``A``'s: OFX never nests an
    element in one with the same name.)
    Anything else raises ``ParseError``, which says where: *line* and
    *column* are where the body starts in its file, so that positions are in
    the file.  Without them, positions count from the start of the body.

    It's a subclass of ElementTree's ``TreeBuilder``, which builds the tree:
    other keywords, such as *element_factory*, are passed to it, and
    ``feed()`` calls ``start()``, ``data()`` and ``end()``, so a subclass can
    override them.
    """

    def __init__(
        self,
        element_factory: Callable[[str, dict[str, str]], ET.Element] | None = None,
        *,
        line: int = 1,
        column: int = 1,
        **kwargs: Any,
    ) -> None:
        super().__init__(element_factory, **kwargs)
        self._start = (line, column)  # Of the body, in its file
        self._body: str | None = None
        self._rootName: str | None = None  # The root's name, once it's started
        self._open: list[str] = []  # The names of the open elements
        # The text and CDATA right after the innermost open element's start
        # tag, or None if a tag has come since
        self._content: list[re.Match[str]] | None = None
        # The names of leaves ended without their end tags, for errors
        self._leaves: set[str] = set()

    def feed(self, data: str) -> None:
        """Parse data, a whole OFX message body."""
        if self._body is not None:
            raise RuntimeError("feed() takes the whole OFX body in one call")
        self._body = data
        logger.info("Building Element tree from markup body")

        position = 0
        while position < len(data):
            token = _TOKEN.match(data, position)
            if token is None:
                raise self._error(_malformed(data, position), position)
            match token.lastgroup:
                case "start":
                    self._startTag(token["start"], position)
                case "empty":
                    self._startTag(token["start"], position)
                    self._endTag(token["start"], position)
                case "end":
                    self._endTag(token["end"], position)
                case "text" | "cdata":
                    self._addContent(token)
                case "comment":
                    pass
            position = token.end()

    @override
    def close(self) -> ET.Element:
        """Return the root, or raise ParseError if any aggregate isn't closed."""
        self._endLeaf()
        end = len(self._body or "")
        if self._rootName is None:
            raise self._error("No OFX elements", end)
        if self._open:
            names = _excerpt(", ".join(f"<{name}>" for name in self._open), 80)
            raise self._error(f"Not closed by the end of the OFX body: {names}", end)
        return super().close()

    def _startTag(self, name: str, position: int) -> None:
        if leaf := self._endLeaf():
            self._leaves.add(leaf)  # Ended without its end tag
        if self._rootName is None:
            self._rootName = name
        elif not self._open:
            raise self._error(
                f"<{_excerpt(name)}> comes after the end of the root, "
                f"<{_excerpt(self._rootName)}>",
                position,
            )
        self.start(name, {})
        self._open.append(name)
        self._content = []

    def _endTag(self, name: str, position: int) -> None:
        started = self._content is not None  # No tag since the last start tag
        leaf = self._endLeaf()
        # Whether the innermost open element has nothing but whitespace
        noValue = started and leaf is None
        if leaf == name:
            return  # The leaf's optional end tag
        if leaf:
            self._leaves.add(leaf)  # Ended without its end tag
        tag = f"</{_excerpt(name)}>"
        if not self._open:
            raise self._error(f"{tag} doesn't end an open aggregate", position)
        innermost = _excerpt(self._open[-1])
        if self._open[-1] != name:
            if name in self._open:
                why = "has no value, so it needs" if noValue else "needs"
                message = (
                    f"{tag} comes before <{innermost}> is closed (<{innermost}> "
                    f"{why} an end tag)"
                )
            elif name in self._leaves:
                why = "is a leaf" if name in _leafNames() else "has a value"
                message = (
                    f"{tag} doesn't match <{innermost}> (<{_excerpt(name)}> {why}, "
                    "so it ended at the next tag)"
                )
            else:
                message = f"{tag} doesn't match <{innermost}>"
            raise self._error(message, position)
        self.end(self._open.pop())

    def _addContent(self, token: re.Match[str]) -> None:
        """Keep text or CDATA for the element just started."""
        if self._content is not None:
            self._content.append(token)
        elif token.lastgroup == "cdata":
            raise self._error("CDATA doesn't follow a start tag", token.start())
        elif text := token["text"].lstrip(_WHITESPACE):
            start = token.start() + len(token["text"]) - len(text)
            raise self._error(
                f"Text {_excerpt(text.rstrip(_WHITESPACE))!r} doesn't follow a "
                "start tag",
                start,
            )

    def _endLeaf(self) -> str | None:
        """
        If the element just started has text or CDATA, or is one the models
        read as a leaf, it's a leaf: end it and return its name.
        """
        content, self._content = self._content, None
        if content is None:
            return None
        value = self._value(content) if content else None
        if value is None and self._open[-1] not in _leafNames():
            return None  # An aggregate, or an unknown element, with no value
        name = self._open.pop()
        if value is not None:
            self.data(value)
        self.end(name)
        return name

    def _value(self, content: list[re.Match[str]]) -> str | None:
        """
        Return the value of a leaf with content, or None if it's only
        whitespace.  Like SGML, the value has no whitespace around it, even
        from CDATA or a reference such as "&nbsp;".
        """
        if len(content) == 1 and content[0].lastgroup == "text":
            # The usual leaf: one piece of text
            value = content[0]["text"]
            if "&" in value:
                value = _decode(value)
        else:
            value = "".join(
                token["cdata"] if token.lastgroup == "cdata" else _decode(token["text"])
                for token in content
            )
        return value.strip(_WHITESPACE) or None

    def _error(self, message: str, position: int) -> ParseError:
        """Return a ParseError for message, saying where in the file it is."""
        line, column = _advance(self._start, (self._body or "")[:position])
        return ParseError(f"{message} (line {line}, column {column})")


def main(*files: str) -> None:
    """
    Simple functional test for impatient developers.
    """
    for file in files:
        print(f"Parsing {file}..")
        ofxparser = OFXTree()
        ofxparser.parse(file)
        response = ofxparser.convert()
        print(response)
        print("=" * 79)


LOG_LEVELS = {0: logging.WARNING, 1: logging.INFO, 2: logging.DEBUG}


class _Args(argparse.Namespace):
    """Parsed command line of ``python -m ofxtools.Parser``"""

    # Set by ArgumentParser.parse_args()
    file: list[str]  # pyright: ignore[reportUninitializedInstanceVariable]
    verbose: int  # pyright: ignore[reportUninitializedInstanceVariable]


if __name__ == "__main__":
    from ofxtools.config import configure_logging

    argparser = argparse.ArgumentParser(description="Parse OFX data; dump transactions")
    argparser.add_argument("file", nargs="+", help="OFX file(s)")
    argparser.add_argument(
        "--verbose",
        "-v",
        action="count",
        default=0,
        help="Give more output (option can be repeated)",
    )
    args = argparser.parse_args(namespace=_Args())
    log_level = LOG_LEVELS.get(args.verbose, logging.DEBUG)
    configure_logging(log_level)
    main(*args.file)
