"""
Type converters / validators for OFX data content text, used as attributes
of OFX model classes.

Model classes (``ofxtools.models``) declare their elements by annotation,
which ``ofxtools.models.base.Aggregate`` turns into these descriptors; the
``Length`` and ``Scale`` classes here are metadata for those annotations,
e.g. ``Annotated[str, Length(32)]``.  The OFX header classes
(``ofxtools.header``) use the descriptors directly.

Most of the ``ofxtools.Types`` classes correspond to OFX "elements" as defined
in OFX section 1.3.8, i.e. leaf nodes in the SGML/XML hierarcy that bear textual
data content.  These Types implement the data types described in OFX section 3.2.8.

Since the OFX schema is highly nested, some of these class attributes
(e.g. ``SubAggregate``) express parent/child relationships between ``Aggregates``.
"""

from __future__ import annotations

__all__ = [
    "OFXTypeWarning",
    "OFXTypeError",
    "OFXAggregateError",
    "OFXSpecError",
    "Element",
    "Bool",
    "String",
    "NagString",
    "OneOf",
    "Integer",
    "Decimal",
    "DateTime",
    "Time",
    "ListElement",
    "SubAggregate",
    "ListAggregate",
    "Unsupported",
    "Length",
    "Scale",
]


# stdlib imports
import datetime
import decimal
import re
from collections.abc import Mapping
from typing import (
    Generic,
    Literal,
    SupportsIndex,
    SupportsInt,
    TypeVar,
    final,
    overload,
)
from xml.sax import saxutils

# local imports
from ofxtools.utils import TZS, UTC, gmt_offset, override, warn_caller

# Python type of the value an ``Element`` yields when read from a model instance,
# e.g. ``decimal.Decimal`` for ``Decimal(required=True)`` or
# ``decimal.Decimal | None`` for ``Decimal()``.
_T = TypeVar("_T", covariant=True)
# Type of the values allowed by ``OneOf``
_V = TypeVar("_V")
# ``Aggregate`` subclass referenced by ``SubAggregate``
_A = TypeVar("_A")
# ``Element`` subclass; returned when the descriptor is accessed on the class
_E = TypeVar("_E", bound="Element[object]")


class OFXTypeWarning(UserWarning):
    """Base class for warnings in this module"""


class OFXTypeError(ValueError):
    """Base class for errors in this module"""


class OFXAggregateError(ValueError):
    """Base class for errors in ``ofxtools.models.base``"""


class OFXSpecError(OFXTypeError, OFXAggregateError):
    """
    Violation of the OFX specification, by an ``Element`` or an ``Aggregate``.

    Also importable from ``ofxtools.models.base``; it's the same class.
    """


class Element(Generic[_T]):
    """Python representation of OFX 'element', i.e. *ML leaf node containing text data.

    Pass validation parameters (e.g. maximum string length, decimal scale,
    required vs. optional, etc.) as arguments to __init__() when defining
    an Aggregate subclass.

    ``Element`` instances are bound to model classes (sundry ``Aggregate``
    subclasses found in the ``ofxtools.models`` subpackage, as well as
    ``OFXHeaderV1``/``OFXHeaderV2`` classes found in the header module).
    Since these validators are class attributes, they are shared by all instances
    of a model class.  Therefore ``Elements`` are implemented as data descriptors;
    they intercept calls to ``__get__`` and ``__set__``, which get passed as an
    arg the ``Aggregate`` instance whose attribute you're trying to read/write.

    We don't want to store the attribute value inside the ``Element`` instance, keyed by
    the ``Aggregate`` instance, because that will cause the long-persisting ``Element``
    to keep strong references to an ``Aggregate`` instance that may have no other
    remaining references, thus screwing up our garbage collection & eating up memory.

    Instead, we stick the attribute value where it belongs (i.e on the ``Aggregate``
    instance), keyed by the ``Element`` instance (or even better, some proxy therefor).
    We'll need a reference to the ``Element`` instance as long as any instance of the
    ``Aggregate`` class remains alive, but the ``Aggregate`` instances can be garbage
    collected when no longer needed.

    A good introductory discussion to this use of descriptors is here:
    https://realpython.com/python-descriptors/#how-to-use-python-descriptors-properly

    Prior to setting the data value, each ``Element`` performs validation
    (using the arguments passed to ``__init__()``) and type conversion
    (using the logic implemented in ``convert()``).

    For static type checkers, ``Element`` is generic in the Python type of the
    value read from a model instance.  Subclasses overload ``__init__()`` so that
    ``required=True`` yields that type, and an optional element yields that type
    or ``None``; e.g. on a model instance, ``Decimal(required=True)`` reads as
    ``decimal.Decimal`` and ``Decimal()`` reads as ``decimal.Decimal | None``.
    Assignment accepts any value, since ``convert()`` handles raw strings.
    """

    def __init__(self, *, required: bool = False) -> None:
        self.required: bool = required

    @override
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} required={self.required}>"

    #  Descriptor protocol
    def __set_name__(self, owner: type, name: str) -> None:
        self.name: str = name  # pyright: ignore[reportUninitializedInstanceVariable]

    @overload
    def __get__(self: _E, obj: None, objtype: type | None = None) -> _E: ...

    @overload
    def __get__(self, obj: object, objtype: type | None = None) -> _T: ...

    def __get__(self, obj: object | None, objtype: type | None = None) -> object:
        if obj is None:
            return self
        try:
            return obj.__dict__[self.name]
        except KeyError:
            raise AttributeError(self.name) from None

    def __set__(self, obj: object, value: object) -> None:
        if value is None:
            self.enforce_required(value)
            obj.__dict__[self.name] = None
        else:
            obj.__dict__[self.name] = self.convert(value)

    def convert(self, value: object) -> object:
        raise NotImplementedError(f"{type(self).__name__} can't convert {value!r}")

    def unconvert(self, value: object) -> str | None:
        if value is None:
            self.enforce_required(value)
            return None
        return self._unconvert(value)

    def _unconvert(self, value: object) -> str:
        raise NotImplementedError(f"{type(self).__name__} can't unconvert {value!r}")

    def enforce_required(self, value: object) -> None:
        if value is None and self.required:
            raise OFXSpecError(f"{self.__class__.__name__}: Value is required")


@final
class Bool(Element[_T]):
    mapping = {"Y": True, "N": False}
    reverse_mapping = {True: "Y", False: "N"}

    @overload
    def __init__(self: Bool[bool], *, required: Literal[True]) -> None: ...

    @overload
    def __init__(self: Bool[bool | None], *, required: bool = ...) -> None: ...

    def __init__(self, *, required: bool = False) -> None:
        super().__init__(required=required)

    @override
    def convert(self, value: object) -> bool | None:
        match value:
            case bool():
                return value
            case str():
                try:
                    return self.mapping[value]
                except KeyError:
                    raise OFXSpecError(
                        f"{value} is not one of the allowed values {list(self.mapping)}"
                    ) from None
            case _:
                raise OFXSpecError(
                    f"{value} is not one of the allowed values {list(self.mapping)}"
                )

    @override
    def _unconvert(self, value: object) -> str:
        match value:
            case bool():
                return self.reverse_mapping[value]
            case _:
                raise OFXSpecError(
                    f"{value} is not one of the allowed values {list(self.mapping)}"
                )


class String(Element[_T]):
    strict: bool = True

    @overload
    def __init__(
        self: String[str], length: int | None = None, *, required: Literal[True]
    ) -> None: ...

    @overload
    def __init__(
        self: String[str | None], length: int | None = None, *, required: bool = ...
    ) -> None: ...

    def __init__(self, length: int | None = None, *, required: bool = False) -> None:
        super().__init__(required=required)
        self.length: int | None = length

    @override
    def __repr__(self) -> str:
        return (
            f"<{self.__class__.__name__} length={self.length} required={self.required}>"
        )

    def enforce_length(self, value: str) -> str:
        if self.length is not None and len(value) > self.length:
            msg = f"{type(self).__name__}: {value!r} exceeds max length={self.length}"
            if self.strict:
                raise OFXSpecError(msg)
            else:
                warn_caller(msg, OFXTypeWarning)
        return value

    @override
    def convert(self, value: object) -> str | None:
        match value:
            case str():
                if value == "":
                    self.enforce_required(None)
                    return None
                # Unescape '&amp;' '&lt;' '&gt;' '&nbsp;' per OFX section 2.3
                # Also go ahead and unescape other XML control characters,
                # because FIs tend to mix &amp; match...
                value = saxutils.unescape(
                    value, {"&nbsp;": " ", "&apos;": "'", "&quot;": '"'}
                )
                return self.enforce_length(value)
            case _:
                raise TypeError(f"{value!r} is not a str")

    @override
    def _unconvert(self, value: object) -> str:
        match value:
            case str():
                return self.enforce_length(value)
            case _:
                raise TypeError(
                    f"{value!r} is not an instance of {self.__class__.__name__}"
                )


@final
class NagString(String[_T]):
    """String that raises a warning when length is exceeded.

    Used to handle OFX data that violates the spec with respect to
    string length on non-critical fields.
    """

    strict = False

    # Restate String's overloads; type checkers can't infer NagString's type
    # parameter through the inherited ones.
    @overload
    def __init__(
        self: NagString[str], length: int | None = None, *, required: Literal[True]
    ) -> None: ...

    @overload
    def __init__(
        self: NagString[str | None],
        length: int | None = None,
        *,
        required: bool = ...,
    ) -> None: ...

    def __init__(self, length: int | None = None, *, required: bool = False) -> None:
        # Same as String.__init__(), whose overloads are typed for String[...]
        super(String, self).__init__(required=required)
        self.length = length


class OneOf(Element[_T]):
    """Enum data type.

    Usage example from ``OPTINFO``:
    >>> opttype = OneOf("CALL", "PUT", required=True)

    The value type is inferred from the valid values, e.g. ``str`` above.
    """

    @overload
    def __init__(self: OneOf[_V], *valid: _V, required: Literal[True]) -> None: ...

    @overload
    def __init__(self: OneOf[_V | None], *valid: _V, required: bool = ...) -> None: ...

    def __init__(self, *valid: object, required: bool = False) -> None:
        super().__init__(required=required)
        self.valid: tuple[object, ...] = valid

    @override
    def __repr__(self) -> str:
        return (
            f"<{self.__class__.__name__} valid={self.valid} required={self.required}>"
        )

    def _check(self, value: object) -> object:
        self.enforce_required(value)
        if value is not None and value not in self.valid:
            raise OFXSpecError(f"'{value}' is not OneOf {self.valid}")
        return value

    @override
    def convert(self, value: object) -> object:
        match value:
            case str():
                return self._check(value or None)
            case _:
                return self._check(value)

    @override
    def _unconvert(self, value: object) -> str:
        return str(self._check(value))


class Integer(Element[_T]):
    @overload
    def __init__(
        self: Integer[int], length: int | None = None, *, required: Literal[True]
    ) -> None: ...

    @overload
    def __init__(
        self: Integer[int | None], length: int | None = None, *, required: bool = ...
    ) -> None: ...

    def __init__(self, length: int | None = None, *, required: bool = False) -> None:
        super().__init__(required=required)
        self.length: int | None = length

    @override
    def __repr__(self) -> str:
        return (
            f"<{self.__class__.__name__} length={self.length} required={self.required}>"
        )

    def enforce_length(self, value: int) -> int:
        if self.length is not None and value >= 10**self.length:
            raise OFXSpecError(
                f"'{value}' has too many digits; max digits={self.length}"
            )
        return value

    @override
    def convert(self, value: object) -> int | None:
        match value:
            case int():
                return self.enforce_length(value)
            case str():
                if len(value) == 0:
                    self.enforce_required(None)
                    return None
                return self.enforce_length(int(value))
            case SupportsInt() | SupportsIndex():
                return self.enforce_length(int(value))
            case _:
                raise TypeError(f"{type(self).__name__} can't convert {value!r}")

    @override
    def _unconvert(self, value: object) -> str:
        match value:
            case int():
                return str(self.enforce_length(value))
            case _:
                raise TypeError(
                    f"{value!r} is not an instance of {self.__class__.__name__}"
                )


#  N.B. "scale" here means "decimal places"
#  i.e. Decimal(2).convert("12345.67890") is Decimal("12345.68")
class Decimal(Element[_T]):
    __type__: type[decimal.Decimal] = decimal.Decimal

    @overload
    def __init__(
        self: Decimal[decimal.Decimal],
        scale: int | None = None,
        *,
        required: Literal[True],
    ) -> None: ...

    @overload
    def __init__(
        self: Decimal[decimal.Decimal | None],
        scale: int | None = None,
        *,
        required: bool = ...,
    ) -> None: ...

    def __init__(self, scale: int | None = None, *, required: bool = False) -> None:
        super().__init__(required=required)
        #  Store scale as a decimal.Decimal quantizer rather than an int
        #  so it can be fed directly into decimal.Decimal.quantize()
        if scale is not None:
            self.scale: decimal.Decimal | None = decimal.Decimal(
                f"0.{'0' * (scale - 1)}1"
            )
            if scale == 0:
                self.scale = decimal.Decimal("1")
        else:
            self.scale = None

    @override
    def __repr__(self) -> str:
        return (
            f"<{self.__class__.__name__} scale={self.scale} required={self.required}>"
        )

    @override
    def convert(self, value: object) -> decimal.Decimal | None:
        match value:
            case decimal.Decimal():
                dec = value
            case str():
                # Handle Euro-style decimal separators (comma)
                try:
                    dec = decimal.Decimal(value)
                except decimal.InvalidOperation:
                    dec = decimal.Decimal(value.replace(",", "."))
            case int() | float() | tuple():
                dec = self.__type__(value)
            case _:
                raise TypeError(f"{type(self).__name__} can't convert {value!r}")

        if self.scale is not None:
            dec = dec.quantize(self.scale)

        return dec

    @override
    def _unconvert(self, value: object) -> str:
        match value:
            case decimal.Decimal():
                if self.scale is not None and not value.same_quantum(self.scale):
                    raise ValueError(f"'{value}' doesn't match scale={self.scale}")
                # OFX section 3.2.9.1 requires decimal notation; str() can use an
                # exponent, e.g. "0E-7" for Decimal("0.0000000")
                return f"{value:f}"
            case _:
                raise TypeError(
                    f"{value!r} is not an instance of {self.__class__.__name__}"
                )


# Valid datetime formats per the OFX spec (in OFX_Common.xsd):
#  YYYYMMDD
#  YYYYMMDDHHMMSS
#  YYYYMMDDHHMMSS.XXX
#  YYYYMMDDHHMMSS.XXX[offset[:tz name]]
#
# WORKAROUND: JPM sends DTPOSTED as YYYYMMDDHHMMSS[offset] (no milliseconds).
# We allow seconds to be optional within the time group, and milliseconds
# to be optional within the seconds group.
DT_REGEX = re.compile(
    r"""
    ^
    (?P<year>[0-9]{4})
    (?P<month>(0[1-9])|(1[0-2]))
    (?P<day>(0[1-9])|([1-2][0-9])|(3[0-1]))
    (
        (
            (?P<hour>([0-1][0-9])|(2[0-3]))
            (?P<minute>[0-5][0-9])
            (
                (?P<second>([0-5][0-9])|(60))
                (
                    (\.(?P<millisecond>[0-9]{3}))?
                    (
                        \[(?P<gmt_offset_hours>[0-9-+]+)
                        (
                            (.(?P<gmt_offset_minutes>\d\d))?
                            (:(?P<tz_name>.*))?
                        )?
                        \]
                    )?
                )?
            )?
        )?
    )?
    $
    """,
    re.VERBOSE,
)


def format_datetime(format: str, value: datetime.datetime) -> str:
    """
    Format a `datetime` or `time` according to the OFX specification.

    The value must include timezone information which will be preserved in the OFX
    string.

    The value is rounded to the nearest millisecond since OFX doesn't support
    microsecond resolution.
    """
    utcoffset = value.utcoffset()
    if utcoffset is None:
        raise ValueError(f"{value} is not timezone-aware")

    # Round to nearest millisecond by adding 500 us and truncating.
    # N.B. the value being increased by half a millisecond is
    # carried forward to this function's return value, to ensure that
    # the rounded time has the seconds dial bumped if necessary.
    value_bumped = value + datetime.timedelta(microseconds=500)
    ms = value_bumped.microsecond // 1000

    # OFX takes the UTC offset formatted as +h[.mm].
    offset_mins = utcoffset // datetime.timedelta(minutes=1)
    hours, mins = divmod(abs(offset_mins), 60)
    sign = "-" if offset_mins < 0 else "+"
    tz = f"{sign}{hours:d}"
    if mins != 0:
        tz += f".{mins:02d}"

    # Note that tzname() is permitted to return None.
    tzname = value.tzname()
    if tzname is not None:
        tz += ":" + tzname

    return f"{value_bumped.strftime(format)}.{ms:03d}[{tz}]"


class DateTime(Element[_T]):
    """OFX Section 3.2.8.2"""

    # __type__ must be compatible with Time subclass override
    __type__: type[datetime.datetime] | type[datetime.time] = datetime.datetime
    regex: re.Pattern[str] = DT_REGEX

    @overload
    def __init__(
        self: DateTime[datetime.datetime], *, required: Literal[True]
    ) -> None: ...

    @overload
    def __init__(
        self: DateTime[datetime.datetime | None], *, required: bool = ...
    ) -> None: ...

    def __init__(self, *, required: bool = False) -> None:
        super().__init__(required=required)

    @override
    def convert(self, value: object) -> datetime.datetime | None:
        match value:
            case datetime.datetime():
                if value.utcoffset() is None:
                    raise ValueError(f"{value} is not timezone-aware")
                return value
            case str():
                return self._from_fields(*self._parse_str(value))
            case _:
                raise TypeError(
                    f"{value!r} is type '{type(value).__name__}'; "
                    + f"can't convert to {self.__type__}"
                )

    def _parse_str(self, value: str) -> tuple[dict[str, int], datetime.timedelta]:
        """Parse an OFX date/time string into its fields and GMT offset."""
        match = self.regex.match(value)
        if match is None:
            raise OFXSpecError(
                f"'{value}' does not conform to OFX formats for {self.__type__}"
            )

        matchdict = match.groupdict()

        gmt_offset = self._parse_gmt_offset(
            matchdict.pop("gmt_offset_hours"),
            matchdict.pop("gmt_offset_minutes"),
            matchdict.pop("tz_name"),
        )

        intmatches = {k: int(v or 0) for k, v in matchdict.items()}

        # OFX time formats give milliseconds, but datetime.datetime wants microseconds
        intmatches["microsecond"] = 1000 * intmatches.pop("millisecond")
        return intmatches, gmt_offset

    def _parse_gmt_offset(
        self, hours: str | None, minutes: str | None, tz_name: str | None
    ) -> datetime.timedelta:
        try:
            gmt_offset_hours = int(hours or 0)
        except ValueError:
            # Interactive Brokers sends invalid date/time data formatted like
            #  YYYYMMDDHHMMSS.XXX[-:TZ]
            # If we can't parse hours, try to infer from TZ name
            if tz_name not in TZS:
                raise ValueError(
                    f"Can't parse timezone '{tz_name}' into a valid GMT offset"
                ) from None
            gmt_offset_hours = TZS[tz_name]

        offset = gmt_offset(gmt_offset_hours, int(minutes or 0))
        # int("-0") is 0, so an offset such as "-0.30" loses its sign above
        if gmt_offset_hours == 0 and hours is not None and hours.startswith("-"):
            offset = -offset
        return offset

    def _from_fields(
        self, fields: Mapping[str, int], gmt_offset: datetime.timedelta
    ) -> datetime.datetime:
        """Build the GMT value from the parsed fields and their GMT offset."""
        value = datetime.datetime(
            fields["year"],
            fields["month"],
            fields["day"],
            fields["hour"],
            fields["minute"],
            fields["second"],
            fields["microsecond"],
        )
        return (value - gmt_offset).replace(tzinfo=UTC)

    @override
    def _unconvert(self, value: object) -> str:
        match value:
            case datetime.datetime():
                if value.utcoffset() is None:
                    raise ValueError(
                        f"'{value}' must be a timezone-aware {self.__type__} instance"
                    )
                return format_datetime("%Y%m%d%H%M%S", value)
            case _:
                raise TypeError(
                    f"{value!r} is not an instance of {self.__class__.__name__}"
                )


# Valid time formats given by OFX spec (in OFX_Common.xsd):
#  HHMMSS
#  HHMMSS.XXX
#  HHMMSS.XXX[offset[:tz name]]
#
# N.B. the language from section 3.2.8.3 gives the format as:
# HHMMSS.XXX[gmt offset[:tz name]]
# This is inconsistent with the regex from the schema.  We follow the
# schema rather than the human language version.
TIME_REGEX = re.compile(
    r"""
    ^
    (?P<hour>([0-1][0-9])|(2[0-3]))
    (?P<minute>[0-5][0-9])
    (?P<second>([0-5][0-9])|(60))
    (
        (\.(?P<millisecond>[0-9]{3}))?
        (
            \[(?P<gmt_offset_hours>[0-9-+]+)
            (
                (.(?P<gmt_offset_minutes>\d\d))?
                (:(?P<tz_name>.*))?
            )?
            \]
        )?
    )?
    $
    """,
    re.VERBOSE,
)


@final
class Time(DateTime[_T]):
    """OFX Section 3.2.8.3"""

    __type__ = datetime.time
    regex = TIME_REGEX

    @overload
    def __init__(self: Time[datetime.time], *, required: Literal[True]) -> None: ...

    @overload
    def __init__(self: Time[datetime.time | None], *, required: bool = ...) -> None: ...

    def __init__(self, *, required: bool = False) -> None:
        # Bypass DateTime's overloads, which are typed for datetime.datetime
        super(DateTime, self).__init__(required=required)

    # Time yields datetime.time, so its convert() and _from_fields() break
    # the DateTime signatures they override
    @override
    def convert(self, value: object) -> datetime.time | None:  # type: ignore[override]  # pyright: ignore[reportIncompatibleMethodOverride]
        match value:
            case datetime.time():
                if value.utcoffset() is None:
                    raise ValueError(f"{value} is not timezone-aware")
                return value
            case str():
                return self._from_fields(*self._parse_str(value))
            case _:
                raise TypeError(
                    f"{value!r} is type '{type(value).__name__}'; "
                    + f"can't convert to {self.__type__}"
                )

    @override
    def _from_fields(  # type: ignore[override]  # pyright: ignore[reportIncompatibleMethodOverride]
        self, fields: Mapping[str, int], gmt_offset: datetime.timedelta
    ) -> datetime.time:
        # Can't directly subtract datetime.timedelta from datetime.time
        dt = datetime.datetime(
            1999,
            6,
            8,
            fields["hour"],
            fields["minute"],
            fields["second"],
            microsecond=fields["microsecond"],
        )
        return (dt - gmt_offset).time().replace(tzinfo=UTC)

    @override
    def _unconvert(self, value: object) -> str:
        match value:
            case datetime.time():
                if value.utcoffset() is None:
                    raise ValueError(
                        f"'{value}' must be a timezone-aware {self.__type__} instance"
                    )
                dt = datetime.datetime(
                    1999,
                    6,
                    8,
                    value.hour,
                    value.minute,
                    value.second,
                    microsecond=value.microsecond,
                    tzinfo=value.tzinfo,
                )
                return format_datetime("%H%M%S", dt)
            case _:
                raise TypeError(
                    f"{value!r} is not an instance of {self.__class__.__name__}"
                )


@final
class Length:
    """
    Maximum length of an element declared by annotation, e.g.
    ``fitid: Annotated[str, Length(255)]``: characters for ``str``, digits for
    ``int``.  With ``strict=False``, a ``str`` that's too long only warns (as
    ``NagString`` does), for data that FIs often send longer than the spec allows.
    """

    def __init__(self, length: int, *, strict: bool = True) -> None:
        self.length: int = length
        self.strict: bool = strict

    @override
    def __repr__(self) -> str:
        return f"Length({self.length}, strict={self.strict})"


@final
class Scale:
    """
    Decimal places to round to, for a ``decimal.Decimal`` element declared by
    annotation, e.g. ``Annotated[decimal.Decimal, Scale(2)]``
    """

    def __init__(self, scale: int) -> None:
        self.scale: int = scale

    @override
    def __repr__(self) -> str:
        return f"Scale({self.scale})"


class ListElement(Element[object]):
    """
    ``Element`` that can be repeated on the parent ``Aggregate``.

    Pass the underlying ``Element`` as the first arg to ``__init__()``.
    Constraints may be passed to the underying ``Element`` type, e.g.

        ``ListElement(String(32))``

    Values are held as items of the parent ``Aggregate`` (a ``list``),
    not as an instance attribute, so this descriptor isn't typed by value.
    """

    def __init__(self, converter: Element[object], *, required: bool = False) -> None:
        super().__init__(required=required)
        self.converter: Element[object] = converter

    @override
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} converter={self.converter!r} required={self.required}>"

    @override
    def convert(self, value: object) -> object:
        if value is None:
            self.enforce_required(value)
            return None
        return self.converter.convert(value)

    @override
    def _unconvert(self, value: object) -> str:
        return self.converter._unconvert(value)


class SubAggregate(Element[_T]):
    """
    Parent/child relationship between ``Aggregates`` - used for child ``Aggregates``
    that can appear at most once within the parent ``Aggregate``.

    ``SubAggregate`` instances appear only in the model class definitions
    (Aggregate subclasses).  Actual model instances replace these ``SubAggregate``
    instances with the ``Aggregate`` instances to which they refer.

    Pass the underlying ``Aggregate`` as the first arg to ``__init__()``,
    followed by any class attribute constraints, e.g.

        ``SubAggregate(BANKACCTFROM, required=True)``
    """

    @overload
    def __init__(
        self: SubAggregate[_A], aggregate_type: type[_A], *, required: Literal[True]
    ) -> None: ...

    @overload
    def __init__(
        self: SubAggregate[_A | None],
        aggregate_type: type[_A],
        *,
        required: bool = ...,
    ) -> None: ...

    def __init__(self, aggregate_type: type, *, required: bool = False) -> None:
        super().__init__(required=required)
        self.aggregate_type: type = aggregate_type

    @override
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} type={self.aggregate_type.__name__} required={self.required}>"

    @override
    def convert(self, value: object) -> object:
        if isinstance(value, self.aggregate_type):
            return value
        raise TypeError(f"'{value}' is not an instance of {self.aggregate_type}")


class ListAggregate(SubAggregate[object]):
    """
    ``SubAggregate`` that can be repeated on the parent ``Aggregate``.

    Values are held as items of the parent ``Aggregate`` (a ``list``),
    not as an instance attribute, so this descriptor isn't typed by value.
    """

    def __init__(self, aggregate_type: type, *, required: bool = False) -> None:
        super().__init__(aggregate_type, required=required)


class Unsupported(Element[None]):
    """
    Null Aggregate/Element - not implemented (yet)
    """

    # Reads as None on the class as well as on instances
    @override
    def __get__(self, obj: object | None, objtype: type | None = None) -> None:  # type: ignore[override]  # pyright: ignore[reportIncompatibleMethodOverride]
        return None

    @override
    def __set__(self, obj: object, value: object) -> None:
        pass

    @override
    def convert(self, value: object) -> None:
        return None

    @override
    def __repr__(self) -> str:
        return "<Unsupported>"
