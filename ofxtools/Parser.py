#!/usr/bin/env python
"""
A parser for Open Financial Exchange (OFX) messages,
both version 1 (SGML) and version 2 (XML) formats,
into standard Python `xml.etree.ElementTree.ElementTree` structures,
which interface it implements.

This module only parses the OFX message body, after the OFX header has been
processed and stripped by the `ofxtools.header` module, which is where the
call to `read()` occurs.

Notwithstanding the fact that `ofxtools.TreeBuilder` subclasses the excellent
`xml.etree.ElementTree.Treebuilder` by overriding a fairly minimal set of
methods, the logic is completely different - less efficient and far slower.

If we didn't need to parse OFXv1 (SGML), we'd do better to skip it and
just feed plain XML to `ElementTree`.

The implementation employs re.finditer() and Perl extended regular expressions:
https://docs.python.org/3/howto/regex.html#non-capturing-and-named-groups

No ponies were harmed during the production of this parser:
https://stackoverflow.com/questions/1732348/regex-match-open-tags-except-xhtml-self-contained-tags/1732454#1732454
"""

from __future__ import annotations

__all__ = ["OFXTree", "TreeBuilder", "ParseError"]


# stdlib imports
import argparse
import contextlib
import logging
import os
import re
import xml.etree.ElementTree as ET
from typing import TYPE_CHECKING, BinaryIO, Protocol, TypeVar, cast, overload

if TYPE_CHECKING:
    from _typeshed import FileDescriptorOrPath, SupportsRead

    # What ElementTree.parse() accepts as its source
    Source = FileDescriptorOrPath | SupportsRead[bytes] | SupportsRead[str]

# local imports
from ofxtools.header import OFXHeaderType, parse_header
from ofxtools.models.base import Aggregate
from ofxtools.models.ofx import OFX
from ofxtools.utils import override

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
        header, message = self._read(source)
        self.header = header
        logger.debug(f"Parsed OFX header: {self.header}")

        # If no parser specified, create default `ofxtools.Parser.TreeBuilder`
        if parser is None:
            parser = TreeBuilder()
        parser.feed(message)

        # ElementTree.TreeBuilder.close() returns the root.
        # Follow ElementTree API and stash as self._root (so all normal
        # ElementTree methods e.g. find() work normally on our subclass).
        root = cast(ET.Element, parser.close())
        self._root = root
        logger.debug(f"Parsed Element tree root: {root}")

        return root

    @staticmethod
    def _read(source: Source) -> tuple[OFXHeaderType, str]:
        """
        Validate/convert OFX header and return it as an instance of
        `ofxtools.header.OFXHeader{V1, V2}`, along with message body as `str`.

        Factored out from `parse()` to facilitate unit testing.
        """
        with contextlib.ExitStack() as stack:
            if isinstance(source, (str, bytes, os.PathLike, int)):
                source = stack.enter_context(open(source, "rb"))
            elif "b" not in getattr(source, "mode", "b"):
                raise ValueError("Source must be opened in binary mode")
            # A binary file object, as far as can be checked
            header, message = parse_header(cast(BinaryIO, source))
        return header, message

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


class TreeBuilder(ET.TreeBuilder):
    """
    OFX parser.

    Overrides ElementTree.TreeBuilder.feed() with a regex-based parser that
    handles both OFXv1(SGML) and OFXv2(XML).
    """

    # The body of an OFX document consists of a series of tags.
    # Each start tag may be followed by text (if a data-bearing element)
    # and optionally an end tag (not mandatory for OFXv1 syntax).
    regex: re.Pattern[str] = re.compile(
        r"""<(?P<tag>[A-Z0-9./_ ]+?)>
                ((<!\[CDATA\[(?P<cdata>.*?)\]\]>)|(?P<text>[^<]+))?
            (</(?P<closetag>(?P=tag))>)?
            (?P<tail>[^<]+)?
        """,
        re.VERBOSE | re.DOTALL,
    )

    def feed(self, data: str) -> None:
        """
        Iterate through all tags matched by regex.
        """
        logger.info("Building Element tree from markup body")
        # An unterminated CDATA section makes the regex's lazy ``.*?`` scan
        # to the end of the data for every "<![CDATA[" that follows,
        # i.e. quadratic time.  If the last CDATA opener comes after the last
        # "]]>", some section is unterminated; reject it up front.
        cdata_start = data.rfind("<![CDATA[")
        if cdata_start > data.rfind("]]>"):
            raise ParseError(f"Unterminated CDATA section at position {cdata_start}")
        for match in self.regex.finditer(data):
            try:
                groupdict = match.groupdict()

                tail = self._groomstring(groupdict["tail"])
                if tail:
                    raise ParseError(f"Tail text '{tail}' in {match.string}")

                tag = groupdict["tag"]

                # Cf. discussion of element values including CDATA in issue #141.
                # The regex uses alternation so cdata and text are mutually
                # exclusive — only one can be non-None per match.
                cdata = groupdict["cdata"]
                text = self._groomstring(groupdict["text"])
                text = cdata or text

                closetag = groupdict["closetag"]
                logger.debug(
                    f"Regex match tag='{tag}', text='{text}', closetag='{closetag}'"
                )
                self._feedmatch(tag, text, closetag)
            except ParseError as err:
                # Report the position of the error
                msg = f"{err} - position=[{match.start()}:{match.end()}]"
                raise ParseError(msg) from err

    def _feedmatch(self, tag: str, text: str | None, closetag: str | None) -> None:
        """
        Route individual regex matches to _start()/_end() according to tag.

        This is factored out into a separate method to facilitate unit testing.
        """
        if not tag:
            raise ParseError("Empty tag")
        if closetag is not None and closetag != tag:
            raise ParseError(f"Mismatched tags: open='{tag}', close='{closetag}'")
        if tag.startswith("/"):
            if text:
                raise ParseError(f"Tail text '{text}' after <{tag}>")
            logger.debug(f"Popping tag '{tag[1:]}'")
            self.end(tag[1:])
        else:
            self._start(tag, text, closetag)

    def _start(self, tag: str, text: str | None, closetag: str | None) -> None:
        """
        Push a new Element to the stack.

        * If there's text data, it's a leaf.  Write the data and pop it.
        * If there's no text, it's a branch.
            - If regex captured closetag, it's an empty "aggregate"; pop it.
        """
        logger.debug(f"Pushing tag '{tag}'")
        self.start(tag, {})
        if text:
            # OFX "element" i.e. data-bearing leaf
            logger.debug(f"Data text '{text}'")
            self.data(text)
            # End tags are optional for OFXv1 data elements
            # End all elements, whether or not they're explicitly ended
            logger.debug(f"Popping tag '{tag}'")
            self.end(tag)
        elif closetag:
            # Empty OFX "aggregate" branch
            logger.debug(f"Popping tag '{closetag}'")
            self.end(tag)

    @staticmethod
    def _groomstring(string: str) -> str | None:
        """Strips whitespace and returns None for empty string"""
        # Can't strip() None
        string = (string or "").strip()
        if string:
            return string
        return None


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
