"""Utility functions and classes"""

from __future__ import annotations

# stdlib imports
import calendar
import datetime
import functools
import math
import os
import re
import string
import sys
import warnings
import xml.etree.ElementTree as ET
from collections.abc import Callable, Hashable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from itertools import filterfalse, groupby, tee
from itertools import pairwise as pairwise
from typing import TYPE_CHECKING, Any, TypeVar, final
from xml.etree.ElementTree import indent as indent
from xml.sax.saxutils import escape

# local imports
from ofxtools.lib import NUMBERING_AGENCIES

if sys.version_info >= (3, 12):
    from typing import override as override
elif TYPE_CHECKING:
    from typing_extensions import override as override
else:

    def override(method):
        """Stand-in for ``typing.override`` (Python 3.12+), which only marks
        methods for type checkers and does nothing at runtime."""
        return method


_T = TypeVar("_T")


class classproperty(property):
    """Descriptor that makes a classmethod behave like a property."""

    # Unlike property, also returns the value when read from the class
    @override
    def __get__(self, cls: Any, owner: type) -> Any:  # type: ignore[override]  # pyright: ignore[reportIncompatibleMethodOverride]
        fget = self.fget
        if fget is None:
            raise AttributeError("classproperty has no getter")
        return fget.__get__(None, owner)()


def fixpath(path: str) -> str:
    """Makes paths do the right thing."""
    path = os.path.expanduser(path)
    path = os.path.normpath(path)
    path = os.path.normcase(path)
    path = os.path.abspath(path)
    return path


# Item type for collapseToSingle(), which puts the items in a set
_H = TypeVar("_H", bound=Hashable)


def collapseToSingle(items: Sequence[_H], label: str) -> _H:
    """
    Given a sequence of repeated items, return the item that's repeated.
    Throw an error if sequence is empty or contains >1 distinct item.

    ``label`` is the name used in error reporting.
    """
    items_ = set(items)
    if len(items_) == 0:
        raise ValueError(f"{label} is empty")
    if len(items_) > 1:
        raise ValueError(
            f"Multiple {label} {list(items)}; can't configure automatically"
        )
    return items_.pop()


###############################################################################
#  date/time utilities
###############################################################################
def gmt_offset(hours: int, minutes: int) -> datetime.timedelta:
    if hours not in range(-12, 15):
        raise ValueError(f"Invalid UTC offset hours: {hours}")
    if minutes < 0:
        raise ValueError(f"Invalid UTC offset minutes: {minutes}")
    offset_minutes = math.copysign(60 * abs(hours) + minutes, hours)
    return datetime.timedelta(minutes=offset_minutes)


TZS = {
    "EST": -5,
    "EDT": -4,
    "CST": -6,
    "CDT": -5,
    "MST": -7,
    "MDT": -6,
    "PST": -8,
    "PDT": -7,
}


def all_equal(iterable: Iterable[Any]) -> bool:
    """Returns True if all the elements are equal to each other"""
    g = groupby(iterable)
    next(g, None)  # consume first group (if any)
    return next(g, None) is None  # True iff no second group exists


def partition(
    pred: Callable[[_T], object], iterable: Iterable[_T]
) -> tuple[Iterator[_T], Iterator[_T]]:
    """
    Use a predicate to partition entries into false entries and true entries
    """
    # partition(is_odd, range(10)) --> 0 2 4 6 8   and  1 3 5 7 9
    t1, t2 = tee(iterable)
    return filterfalse(pred, t1), filter(pred, t2)


###############################################################################
#  ElementTree utilities
###############################################################################
# A line break, as XML 1.0 section 2.11 defines it, and as some banks send it
_LINE_BREAK = re.compile(r"\r\n?|\n")


def _advance(start: tuple[int, int], text: str) -> tuple[int, int]:
    """Return the line and column after text, which begins at start."""
    line, column = start
    lines = _LINE_BREAK.split(text)
    if len(lines) > 1:
        line, column = line + len(lines) - 1, 1
    return line, column + len(lines[-1])


def _excerpt(text: str, limit: int = 40) -> str:
    """
    Return text, cut short at limit characters, for an error message.  OFX is
    financial data, and error messages end up in logs and bug reports.
    """
    return text if len(text) <= limit else text[: limit - 1] + "…"


def tostring_unclosed_elements(elem: ET.Element) -> bytes:
    """
    SGML-style string representation of xml.etree.ElementTree, without
    closing tags on leaf elements, in UTF-8.

    In OFX v1 (SGML), aggregate elements retain closing tags but leaf
    (data-bearing) elements do not: <ACCTID>12345 rather than
    <ACCTID>12345</ACCTID>.

    An element with no children and no text, or only whitespace, is written
    with its closing tag, <MEMO></MEMO>: SGML would read what follows a bare
    start tag as its contents, and leaves' text has its whitespace stripped.

    Drop-in replacement for xml.etree.ElementTree.tostring().
    ``ofxtools.writer.serialize()`` writes it in the encoding an OFX header
    declares.
    """
    return _unclosed(elem).encode("utf_8")


def _unclosed(elem: ET.Element) -> str:
    """tostring_unclosed_elements(), as str"""
    parts: list[str] = []
    _writeUnclosed(elem, parts.append)
    # Joined once: adding each part to the whole would take quadratic time
    return "".join(parts)


def _writeUnclosed(elem: ET.Element, write: Callable[[str], object]) -> None:
    # Whitespace as XML and SGML define it, not Unicode's: the parser keeps
    # U+00A0, for example
    if len(elem) == 0 and elem.text and elem.text.strip(" \t\r\n"):
        # Leaf element: emit value, no closing tag
        write(f"<{elem.tag}>{escape(elem.text)}{elem.tail or ''}")
    elif len(elem) == 0:
        # Empty element: written with its closing tag
        write(f"<{elem.tag}></{elem.tag}>{elem.tail or ''}")
    else:
        # Container element: emit children between opening/closing tags.
        # elem.text is whitespace between the start tag and the first child
        # (set by ET.indent() when prettyprint=True).
        # elem.tail is whitespace after the closing tag (between siblings).
        write(f"<{elem.tag}>{elem.text or ''}")
        for child in elem:
            _writeUnclosed(child, write)
        write(f"</{elem.tag}>{elem.tail or ''}")


###############################################################################
#  Securities identifier utilities (CUSIP, ISIN, etc.)
###############################################################################
# The standards allow only uppercase letters, but lowercase is accepted too.
# str.upper() won't do: it also changes non-ASCII characters, such as "\ufb06"
# (the "st" ligature) into "ST".
_UPPERCASE = str.maketrans(string.ascii_lowercase, string.ascii_uppercase)


class SecurityIdentifierWarning(UserWarning):
    """A CUSIP, ISIN, SEDOL or country code had lowercase letters, converted to uppercase."""


def _uppercase(text: str, what: str, strict: bool) -> str:
    """
    Return text with its ASCII letters uppercased, as the standards require.

    If any were lowercase, raise ValueError if strict; otherwise issue a
    SecurityIdentifierWarning.  what names text in the messages.
    """
    upper = text.translate(_UPPERCASE)  # ASCII only, so the length is unchanged
    if upper != text:
        if strict:
            raise ValueError(f"{what} can't contain lowercase letters")
        warn_caller(
            f"{what} {text!r} has lowercase letters, converted to uppercase",
            SecurityIdentifierWarning,
        )
    return upper


# The value of each character for check digits: 0-9 are 0-9, and A-Z are
# 10-35.  Lookup tables, not int(char, 36), which also accepts digits such as
# the full-width "\uff10".
_ALNUM_VALUES = {
    char: value for value, char in enumerate(string.digits + string.ascii_uppercase)
}
# CUSIPs for private placements can also contain "*", "@" and "#"
_CUSIP_VALUES = _ALNUM_VALUES | {"*": 36, "@": 37, "#": 38}


def _cusipCheckDigit(base: str) -> str:
    """
    Return the check digit for a CUSIP base: 8 characters, already checked.

    https://en.wikipedia.org/wiki/CUSIP#Check_digit_pseudocode
    """
    total = 0
    for position, char in enumerate(base, start=1):
        value = _CUSIP_VALUES[char]
        if position % 2 == 0:  # Double the value of every second character
            value *= 2
        total += value // 10 + value % 10  # Add its digits
    return str((10 - total % 10) % 10)


def _isinCheckDigit(base: str) -> str:
    """
    Return the check digit for an ISIN base: 11 characters, already checked.

    https://en.wikipedia.org/wiki/International_Securities_Identification_Number#Examples
    """
    if base[:2] not in NUMBERING_AGENCIES:
        raise ValueError(f"ISIN country code '{base[:2]}' not recognized")
    # Replace each letter by the two digits of its value ("A" is "10"), then
    # apply the Luhn algorithm to the digits.
    digits = "".join(str(_ALNUM_VALUES[char]) for char in base)
    total = 0
    for position, digit in enumerate(reversed(digits)):
        value = int(digit)
        if position % 2 == 0:  # Double every second digit, starting at the right
            value *= 2
        total += value // 10 + value % 10  # Add its digits
    return str((10 - total % 10) % 10)


def _sedolCheckDigit(base: str) -> str:
    """
    Return the check digit for a SEDOL base: 6 characters, already checked.

    https://en.wikipedia.org/wiki/SEDOL#Description
    """
    for vowel in "AEIOU":  # Never used, though they have values
        if vowel in base:
            raise ValueError(f"SEDOL base must not contain vowel '{vowel}'")
    weights = (1, 3, 1, 7, 3, 9)
    total = sum(_ALNUM_VALUES[char] * weight for char, weight in zip(base, weights))
    return str((10 - total % 10) % 10)


@final
@dataclass(frozen=True)
class _SecurityIdentifier:
    """
    A kind of securities identifier: a base, followed by one check digit.

    Use the instances CUSIP, ISIN and SEDOL.
    """

    name: str
    baseLength: int  # The identifier without its check digit
    # The characters the base can contain, and their values
    values: Mapping[str, int] = field(repr=False)
    # Return the check digit for a base that has passed checksum()'s checks.
    # Raise ValueError for any rule of the standard those checks don't cover.
    algorithm: Callable[[str], str] = field(repr=False)

    def checksum(self, base: str, *, strict: bool = False) -> str:
        """
        Return the check digit for base, or raise ValueError if it's invalid.

        Lowercase letters are converted to uppercase, with a
        SecurityIdentifierWarning; with strict=True, they're invalid.
        """
        base = _uppercase(base, f"{self.name} base", strict)
        if len(base) != self.baseLength:
            raise ValueError(
                f"{self.name} base must be {self.baseLength} characters, "
                f"got {len(base)}"
            )
        if bad := set(base) - self.values.keys():
            raise ValueError(f"{self.name} base can't contain {''.join(sorted(bad))!r}")
        return self.algorithm(base)

    def validate(self, code: str, *, strict: bool = False) -> bool:
        """
        Return whether code is valid: a base followed by its check digit.

        Any str that isn't one gives False rather than raising.  Lowercase
        letters are converted to uppercase, with a SecurityIdentifierWarning; with
        strict=True, they're invalid.
        """
        return self._problem(code, strict=strict) is None

    def _problem(self, code: str, *, strict: bool = False) -> str | None:
        """Return why code isn't valid, or None if it is."""
        try:
            code = _uppercase(code, self.name, strict)
        except ValueError as error:
            return str(error)
        if len(code) != self.baseLength + 1:
            return (
                f"{self.name} must be {self.baseLength + 1} characters, got {len(code)}"
            )
        try:
            check = self.checksum(code[:-1])
        except ValueError as error:
            return str(error)
        if code[-1] != check:
            return f"its check digit should be {check}"
        return None


CUSIP = _SecurityIdentifier(
    "CUSIP", baseLength=8, values=_CUSIP_VALUES, algorithm=_cusipCheckDigit
)
ISIN = _SecurityIdentifier(
    "ISIN", baseLength=11, values=_ALNUM_VALUES, algorithm=_isinCheckDigit
)
SEDOL = _SecurityIdentifier(
    "SEDOL", baseLength=6, values=_ALNUM_VALUES, algorithm=_sedolCheckDigit
)


def cusip_checksum(base: str, *, strict: bool = False) -> str:
    """Return the check digit for an 8-character CUSIP base.  See CUSIP.checksum()."""
    return CUSIP.checksum(base, strict=strict)


def validate_cusip(cusip: str, *, strict: bool = False) -> bool:
    """
    Return whether cusip is a valid CUSIP.

    Any str that isn't one (wrong length, bad character or wrong check digit)
    gives False rather than raising.  See CUSIP.validate() for strict.
    """
    return CUSIP.validate(cusip, strict=strict)


def sedol_checksum(base: str, *, strict: bool = False) -> str:
    """Return the check digit for a 6-character SEDOL base.  See SEDOL.checksum()."""
    return SEDOL.checksum(base, strict=strict)


def validate_sedol(sedol: str, *, strict: bool = False) -> bool:
    """
    Return whether sedol is a valid SEDOL.

    Any str that isn't one (wrong length, bad character, vowel or wrong check
    digit) gives False rather than raising.  See SEDOL.validate() for strict.
    """
    return SEDOL.validate(sedol, strict=strict)


def isin_checksum(base: str, *, strict: bool = False) -> str:
    """Return the check digit for an 11-character ISIN base.  See ISIN.checksum()."""
    return ISIN.checksum(base, strict=strict)


def validate_isin(isin: str, *, strict: bool = False) -> bool:
    """
    Return whether isin is a valid ISIN.

    Any str that isn't one (wrong length, unknown country, bad character or
    wrong check digit) gives False rather than raising.  See ISIN.validate()
    for strict.
    """
    return ISIN.validate(isin, strict=strict)


# Countries whose ISINs contain a CUSIP: those whose numbering agency issues
# CUSIPs, per NUMBERING_AGENCIES.  The US and Canada, and the countries and
# territories CUSIP Global Services numbers.
_CUSIP_COUNTRIES = frozenset(
    "US CA AG AI AS AW BL BM BS BZ CW DM FM GD GS GY HT KN KY LC MF MH MP PR PW "
    "SR SX TT UM VC VG VI YT".split()
)

# Countries whose ISINs contain a SEDOL: those numbered by the London Stock
# Exchange, per NUMBERING_AGENCIES.  The ISIN's national number is "00" and
# the SEDOL.
_SEDOL_COUNTRIES = frozenset({"GB", "GG", "IM", "JE"})


def _countryCode(
    nation: str, countries: frozenset[str], kind: str, strict: bool
) -> str:
    """
    Return nation uppercased, as _uppercase() does.

    Raise ValueError if it isn't a country code, or not one of countries: the
    countries whose ISINs contain a kind (CUSIP or SEDOL).
    """
    upper = _uppercase(nation, "country code", strict)
    if upper not in NUMBERING_AGENCIES:
        raise ValueError(f"'{nation}' is not a valid country code")
    if upper not in countries:
        raise ValueError(f"{upper} ISINs don't use {kind}s")
    return upper


def cusip2isin(cusip: str, nation: str | None = None, *, strict: bool = False) -> str:
    """
    Return the ISIN for a CUSIP, in uppercase.

    nation defaults to "US".  Pass it for any other security: a CUSIP doesn't
    record its country, and the US and Canada share them, so a Canadian CUSIP
    gives a valid but wrong ISIN without nation="CA".

    Raise ValueError if the CUSIP isn't valid or is for a private placement,
    which has no ISIN, or if nation isn't a country whose ISINs use CUSIPs.

    Lowercase letters, in the identifier or nation, are converted to uppercase with
    a SecurityIdentifierWarning; with strict=True, they're invalid.
    """
    if problem := CUSIP._problem(cusip, strict=strict):
        raise ValueError(f"'{cusip}' is not a valid CUSIP: {problem}")
    if set(cusip) & set("*@#"):
        raise ValueError(f"'{cusip}' is a private placement CUSIP, which has no ISIN")
    country = _countryCode(nation or "US", _CUSIP_COUNTRIES, "CUSIP", strict)
    base = country + cusip.translate(_UPPERCASE)
    return base + ISIN.checksum(base)


def sedol2isin(sedol: str, nation: str | None = None, *, strict: bool = False) -> str:
    """
    Return the ISIN for a SEDOL, in uppercase.

    nation defaults to "GB".  Pass it for a security from Jersey ("JE"),
    Guernsey ("GG") or the Isle of Man ("IM"): a SEDOL doesn't record its
    country.

    Raise ValueError if the SEDOL isn't valid, or if nation isn't a country
    whose ISINs use SEDOLs.

    Lowercase letters, in the identifier or nation, are converted to uppercase with
    a SecurityIdentifierWarning; with strict=True, they're invalid.
    """
    if problem := SEDOL._problem(sedol, strict=strict):
        raise ValueError(f"'{sedol}' is not a valid SEDOL: {problem}")
    country = _countryCode(nation or "GB", _SEDOL_COUNTRIES, "SEDOL", strict)
    base = country + sedol.translate(_UPPERCASE).zfill(9)
    return base + ISIN.checksum(base)


def isin2cusip(isin: str, *, strict: bool = False) -> str:
    """
    Return the CUSIP in an ISIN, in uppercase.

    Raise ValueError if the ISIN isn't valid, or if its country doesn't use
    CUSIPs, so it has none.

    Lowercase letters are converted to uppercase with a SecurityIdentifierWarning;
    with strict=True, they're invalid.
    """
    if problem := ISIN._problem(isin, strict=strict):
        raise ValueError(f"'{isin}' is not a valid ISIN: {problem}")
    isin = isin.translate(_UPPERCASE)
    if isin[:2] not in _CUSIP_COUNTRIES:
        raise ValueError(f"'{isin}' has no CUSIP: {isin[:2]} ISINs don't use CUSIPs")
    cusip = isin[2:11]
    if problem := CUSIP._problem(cusip):
        raise ValueError(f"'{isin}' has no valid CUSIP: {problem}")
    return cusip


def isin2sedol(isin: str, *, strict: bool = False) -> str:
    """
    Return the SEDOL in an ISIN, in uppercase.

    Raise ValueError if the ISIN isn't valid, or if its country doesn't use
    SEDOLs, so it has none.

    Lowercase letters are converted to uppercase with a SecurityIdentifierWarning;
    with strict=True, they're invalid.
    """
    if problem := ISIN._problem(isin, strict=strict):
        raise ValueError(f"'{isin}' is not a valid ISIN: {problem}")
    isin = isin.translate(_UPPERCASE)
    if isin[:2] not in _SEDOL_COUNTRIES:
        raise ValueError(f"'{isin}' has no SEDOL: {isin[:2]} ISINs don't use SEDOLs")
    nsin = isin[2:11]  # The national number: "00", then the SEDOL
    if not nsin.startswith("00"):
        raise ValueError(f"'{isin}' has no SEDOL: it doesn't start with '{isin[:2]}00'")
    sedol = nsin[2:]
    if problem := SEDOL._problem(sedol):
        raise ValueError(f"'{isin}' has no valid SEDOL: {problem}")
    return sedol


# The standard library's UTC.  (ofxtools used pytz's UTC when pytz was installed,
# and its own tzinfo class otherwise.)
UTC = datetime.UTC


# Directory of the ofxtools package, with a trailing separator
_PACKAGE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "")


def warn_caller(message: str, category: type[Warning]) -> None:
    """
    Issue a warning attributed to the first caller outside ofxtools, rather
    than to the ofxtools code that noticed the problem, which may be several
    calls deep (e.g. in parsing nested aggregates).  This is what
    ``warnings.warn(skip_file_prefixes=...)`` does, from Python 3.12.
    """
    stacklevel = 2  # The caller of warn_caller()
    frame = sys._getframe(1)
    while frame.f_back is not None and frame.f_code.co_filename.startswith(
        _PACKAGE_DIR
    ):
        frame = frame.f_back
        stacklevel += 1
    warnings.warn(message, category, stacklevel=stacklevel)


def findEaster(year: int) -> datetime.date:
    """
    Compute the date of Easter Sunday for the given Gregorian calendar year
    (valid 1583–4099).

    Copyright (c) 2003  Gustavo Niemeyer <niemeyer@conectiva.com>
    Licensed under the PSF license.
    Ported from GM Arts / Claus Tondering algorithm (Ouding 1940), as quoted
    in "Explanatory Supplement to the Astronomical Almanac", P. Kenneth
    Seidelmann, editor.
    """
    # g - Golden year - 1
    # c - Century
    # h - (23 - Epact) mod 30
    # i - Number of days from March 21 to Paschal Full Moon
    # j - Weekday for PFM (0=Sunday, etc)
    # p - Number of days from March 21 to Sunday on or before PFM (-6 to 28)
    y = year
    g = y % 19
    c = y // 100
    h = (c - c // 4 - (8 * c + 13) // 25 + 19 * g + 15) % 30
    i = h - (h // 28) * (1 - (h // 28) * (29 // (h + 1)) * ((21 - g) // 11))
    j = (y + y // 4 + i + 2 - c + c // 4) % 7
    p = i - j
    d = 1 + (p + 27 + (p + 6) // 40) % 31
    m = 3 + (p + 26) // 30
    return datetime.date(y, m, d)


@final
class NYSEcalendar:
    """
    NYSE holiday calendar.

    The Exchange is closed on: New Year's Day, Martin Luther King Jr. Day,
    Washington's Birthday, Good Friday, Memorial Day, Juneteenth (since 2022),
    Independence Day, Labor Day, Thanksgiving Day, and Christmas Day.

    When a fixed-date holiday falls on Saturday, the preceding Friday is
    observed — except New Year's Day, where Dec 31 is the year-end accounting
    close and the holiday is simply skipped that year.  When a fixed-date
    holiday falls on Sunday, the following Monday is observed.
    """

    _cal = calendar.Calendar()

    @classmethod
    def _weekdays(cls, year: int, month: int, weekday: int) -> list[datetime.date]:
        """Return all dates in (year, month) falling on the given weekday (0=Mon)."""
        return [
            datetime.date(year, month, day)
            for day, wkday in cls._cal.itermonthdays2(year, month)
            if day > 0 and wkday == weekday
        ]

    @classmethod
    def mondays(cls, year: int, month: int) -> list[datetime.date]:
        return cls._weekdays(year, month, weekday=0)

    @classmethod
    def thursdays(cls, year: int, month: int) -> list[datetime.date]:
        return cls._weekdays(year, month, weekday=3)

    @classmethod
    def _observed(cls, date: datetime.date) -> datetime.date:
        """Return the NYSE-observed date for a fixed holiday falling on a weekend."""
        if date.weekday() == 5:  # Saturday → preceding Friday
            return date - datetime.timedelta(days=1)
        if date.weekday() == 6:  # Sunday → following Monday
            return date + datetime.timedelta(days=1)
        return date

    @classmethod
    def holidays(cls, year: int) -> list[datetime.date]:
        hols = [
            cls._observed(datetime.date(year, 7, 4)),  # Independence Day
            cls._observed(datetime.date(year, 12, 25)),  # Christmas
            cls.mondays(year, 1)[2],  # MLK Day (3rd Mon in Jan)
            findEaster(year) - datetime.timedelta(days=2),  # Good Friday
            cls.mondays(year, 2)[2],  # Washington's Birthday (3rd Mon in Feb)
            cls.mondays(year, 5)[-1],  # Memorial Day (last Mon in May)
            cls.mondays(year, 9)[0],  # Labor Day (1st Mon in Sep)
            cls.thursdays(year, 11)[3],  # Thanksgiving (4th Thu in Nov)
        ]
        if year >= 2022:
            hols.append(cls._observed(datetime.date(year, 6, 19)))  # Juneteenth
        # New Year's Day: Saturday → skipped (Dec 31 is year-end accounting close)
        #                 Sunday   → observed Monday Jan 2
        #                 weekday  → Jan 1 itself
        nyd = datetime.date(year, 1, 1)
        if nyd.weekday() == 6:
            hols.append(nyd + datetime.timedelta(days=1))
        elif nyd.weekday() != 5:
            hols.append(nyd)
        hols.sort()
        return hols


@functools.cache
def _nyseZone() -> datetime.tzinfo:
    # Loaded lazily: on Windows, zoneinfo needs the tzdata package.
    from zoneinfo import ZoneInfo

    return ZoneInfo("America/New_York")


def _nyseDate(dt: datetime.date) -> datetime.date:
    """Return the New York calendar date of dt.

    An aware datetime is converted to New York time first; a naive datetime
    is taken to be New York local time already.
    """
    if isinstance(dt, datetime.datetime):
        if dt.tzinfo is not None:
            dt = dt.astimezone(_nyseZone())
        return dt.date()
    return dt


def nextBizDay(dt: datetime.date) -> datetime.date:
    """Return the next NYSE business day, preserving a datetime's time and zone.

    For an aware datetime, business days are counted on the New York
    calendar date: 2024-03-29 00:30 UTC is 20:30 ET on Thursday the 28th, so
    the next business day is Monday, April 1 ET (2024-04-02 00:30 UTC).
    """
    while True:
        dt += datetime.timedelta(days=1)
        day = _nyseDate(dt)
        if day.weekday() < 5 and day not in NYSEcalendar.holidays(day.year):
            return dt


def _isBankHoliday(date: datetime.date) -> bool:
    """Return whether the NYSE trades on date, but no trades settle.

    The banks are closed on Columbus Day (2nd Monday in October) and Veterans
    Day (November 11, or the Monday after if it falls on a Sunday).
    """
    if date.month == 10:
        return date == NYSEcalendar.mondays(date.year, 10)[1]
    if date.month == 11:
        return date.day == 11 or (date.day == 12 and date.weekday() == 0)
    return False


def settleDate(dt: datetime.date, n: int = 1) -> datetime.date:
    """
    Return the settlement date for a trade on dt.

    n is the number of business days to add (T+n).  Defaults to 1 (T+1),
    the US equity standard since May 2024.  Pass n=2 for instruments still
    settling T+2 (e.g. most bonds, some international markets).

    Columbus Day and Veterans Day don't count: the NYSE is open, but they are
    not settlement dates because the banks are closed.
    """
    for _ in range(n):
        dt = nextBizDay(dt)
        while _isBankHoliday(_nyseDate(dt)):
            dt = nextBizDay(dt)
    return dt
