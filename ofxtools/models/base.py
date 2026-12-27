"""
Bases for OFX model classes to inherit.

``ofxtools.models`` classes correspond to OFX "Aggregates", as defined in
OFX section 1.3.9 - SGML/XML hierarchy nodes that organize data "Elements" ,
but do not themselves contain data.  In XML terminology, OFX "Aggregates" are
XML elements whose only content is other elements; they don't themselves
have text content.

Aggregates may contain other aggregates and/or data-bearing "Elements", i.e.
leaf nodes.  Model classes declare them by annotation, e.g.

    @typed_init
    class LEDGERBAL(Aggregate):
        balamt: decimal.Decimal
        dtasof: datetime.datetime

which ``Aggregate`` turns into the validators defined in ``ofxtools.Types``
(here ``Decimal(required=True)`` and ``DateTime(required=True)``).  See
``Aggregate._declare_annotated()`` for the rules.

Names of all Aggregate classes must be ALL CAPS, following the convention of
the OFX spec, to be found in the package namespace by
``Aggregate.from_etree()`` which is called by the ``ofxtools.Parser``.
"""

from __future__ import annotations

__all__ = ["Aggregate", "ElementList", "typed_init"]


# stdlib imports
import copy
import datetime
import decimal
import inspect
import logging
import sys
import types
import typing
import xml.etree.ElementTree as ET
from collections.abc import Callable, Mapping, Sequence
from copy import deepcopy
from typing import (
    TYPE_CHECKING,
    Annotated,
    Any,
    ClassVar,
    Generic,
    Literal,
    cast,
    dataclass_transform,
)

if TYPE_CHECKING:
    from typing_extensions import TypeVar
else:
    from typing import TypeVar

# local imports
from ofxtools.Types import (
    Bool,
    DateTime,
    Element,
    Integer,
    Length,
    ListAggregate,
    ListElement,
    NagString,
    OneOf,
    Scale,
    String,
    SubAggregate,
    Time,
    Unsupported,
)
from ofxtools.Types import (
    Decimal as DecimalElement,
)

# Re-exported, since they're raised here too
from ofxtools.Types import OFXAggregateError as OFXAggregateError
from ofxtools.Types import OFXSpecError as OFXSpecError
from ofxtools.utils import override, warn_caller

logger = logging.getLogger(__name__)

# Model classes by tag, for Aggregate.from_etree().  Aggregate.__init_subclass__
# adds each class defined under ofxtools.models whose name is an OFX tag (all
# upper case), leaving out abstract bases such as TrnRq.
_models_by_tag: dict[str, type[Aggregate]] = {}

# Type of the items an Aggregate holds as a list (i.e. its ListAggregate or
# ListElement contents).  Defaults to Any for type checkers, so Aggregates that
# hold no list items needn't be parametrized.  The default is only declared
# for type checkers, since typing.TypeVar doesn't accept it before Python 3.13.
if TYPE_CHECKING:
    _I = TypeVar("_I", default=Any)
else:
    _I = TypeVar("_I")


class OFXAggregateWarning(UserWarning):
    """Base class for warnings in this module."""


class UnknownTagWarning(OFXAggregateWarning):
    """Type conversion fails because Aggregate tag is unrecognized.

    OFXv1 Section 2.3.1:

        Open Financial Exchange is not completely SGML-compliant because the
        specification allows unrecognized tags to be present. Clients and servers must
        skip over the unrecognized tags. That is, if a client or server does not
        recognize <XYZ>, it must ignore the tag and its enclosed data.
    """


class PrivateTagWarning(OFXAggregateWarning):
    """An OFX private extension tag (containing a period) was encountered and skipped.

    OFX Section 2.7.1 Private Tag Extension:

        All tag names that do not contain a period (.) are reserved for use in
        future versions of the Open Financial Exchange specification. A period in
        a tag name indicates a private tag extension.
    """


class Aggregate(list[_I], Generic[_I]):
    """
    Base class for OFX aggregates — SGML/XML parent nodes that contain other
    elements but no direct text data.

    Each concrete subclass corresponds to one OFX aggregate tag (named in ALL
    CAPS per the spec).  Subclasses declare their elements by annotation, in
    the order of the spec: leaf data nodes by the Python type of their values,
    and singular child aggregates by their model class.  When a subclass is
    created, these become descriptors from ``ofxtools.Types`` (``String``,
    ``SubAggregate``, etc.), which convert and validate values as they're set.
    Decorate a subclass with ``typed_init`` for type checkers to check its
    constructor's arguments.

    ``Aggregate`` subclasses ``list`` to hold variable-count child aggregates,
    declared as ``ClassVar`` annotations set to ``ListAggregate`` (or, for an
    ``ElementList``, ``ListElement``) descriptors; singular children are stored
    as instance attributes instead.

    For type checkers, ``Aggregate`` is generic in the type of its list items.
    Subclasses that hold list items parametrize the base class with the union
    of the list items' types, e.g. ``class BANKTRANLIST(TranList[STMTTRN])``,
    which type checkers check the positional arguments against.  Other models
    are decorated with ``typed_init`` to check their keyword arguments too.

    Use ``Aggregate.from_etree()`` to construct instances from parsed XML, or
    instantiate directly by passing element values as keyword arguments and
    list items as positional arguments.

    Class-level mutual-exclusion constraints from the OFX spec are expressed
    via ``requiredMutexes`` and ``optionalMutexes``.
    """

    # Computed by __init_subclass__ and bootstrapped for base classes at module end
    _superdict: ClassVar[Mapping[str, object]]
    spec: ClassVar[Mapping[str, Element[object]]]
    spec_no_listaggregates: ClassVar[Mapping[str, Element[object]]]
    elements: ClassVar[Mapping[str, Element[object]]]
    subaggregates: ClassVar[Mapping[str, SubAggregate[object]]]
    unsupported: ClassVar[Mapping[str, Unsupported]]
    # ListElements instead, for ElementList
    listaggregates: ClassVar[Mapping[str, ListAggregate | ListElement]]
    listelements: ClassVar[Mapping[str, ListElement]]

    # Set by the typed_init() decorator
    _typed_init: ClassVar[bool] = False

    # The OFX tag this class reads and writes: by default its class name.
    # Declare it in the class body for a class whose tag another class
    # already has, e.g. where the spec gives one tag different structures in
    # different parents.  Such a class isn't found by tag alone: only as the
    # declared type of a parent's attribute.
    ofxtag: ClassVar[str]

    # Validation constraints used by ``validate_args()``.

    # Aggregate MAY have at most child from  `optionalMutexes``
    optionalMutexes: Sequence[Sequence[str]] = []

    # Aggregate MUST contain exactly one child from ``requiredMutexes``
    requiredMutexes: Sequence[Sequence[str]] = []

    def __init__(self, *args: _I, **kwargs: object) -> None:
        """
        Positional args interepreted as list items (of variable #).
        kwargs interpreted as singular sub-elements.
        """
        super().__init__()
        self.validate_args(*args, **kwargs)

        for attr in self.spec_no_listaggregates:
            value = kwargs.pop(attr, None)
            try:
                # If attr is an element (i.e. its class is defined in
                # ``ofxtools.Types``, not defined below as ``Subaggregate``,
                # ``List``, etc.) then its value is type-converted here.
                setattr(self, attr, value)
            except ValueError as exc:
                cls = self.__class__.__name__
                raise type(exc)(f"Can't set {cls}.{attr} to {value}: {exc}") from exc

        self._apply_args(*args)
        self._apply_residual_kwargs(**kwargs)

    @classmethod
    def validate_args(cls, *args: object, **kwargs: object) -> None:
        """
        Extra class-level validation constraints from the OFX spec not captured
        by class attribute validators.
        """

        # List items count as present elements too, by the name of their
        # ListAggregate, e.g. an ADDLSTTAXWHAGG list item as "addlsttaxwhagg"
        present: dict[str, object] = dict(kwargs)
        for arg in args:
            if isinstance(arg, Aggregate):
                present.setdefault(arg.__class__.__name__.lower(), arg)

        def enforce_count(
            cls: type,
            kwargs: Mapping[str, object],
            errMsg: str,
            mutexes: Sequence[Sequence[str]],
            predicate: Callable[[int], bool],
        ) -> None:
            for mutex in mutexes:
                count = sum(kwargs.get(m, None) is not None for m in mutex)
                if not predicate(count):
                    kwargs_ = ", ".join([f"{m}={kwargs.get(m, None)}" for m in mutex])
                    errFields = {
                        "cls": cls.__name__,
                        "kwargs": kwargs_,
                        "mutex": mutex,
                        "count": count,
                    }
                    raise OFXSpecError(errMsg.format(**errFields))

        enforce_count(
            cls,
            present,
            errMsg="{cls}({kwargs}): must contain at most 1 of [{mutex}] (not {count})",
            mutexes=cls.optionalMutexes,
            predicate=lambda x: x <= 1,
        )

        enforce_count(
            cls,
            present,
            errMsg="{cls}({kwargs}): must contain exactly 1 of [{mutex}] (not {count})",
            mutexes=cls.requiredMutexes,
            predicate=lambda x: x == 1,
        )

    def _apply_args(self, *args: object) -> None:
        # Interpret positional args as contained list items/elements (of variable #)
        clsnm = self.__class__.__name__

        for member in args:
            if isinstance(member, Aggregate):
                # ListAggregate - validate type against spec
                arg = member.__class__.__name__.lower()
                if arg not in self.listaggregates:
                    msg = f"{clsnm} can't contain {arg} as list item: {member}"
                    raise TypeError(msg)
            else:
                # Non-Aggregate positional args are only valid for ElementList
                # subclasses, which override _apply_args entirely. Reaching
                # here means a class has ListElement attributes but doesn't
                # inherit from ElementList — a model definition error.
                raise TypeError(
                    f"{clsnm}: non-Aggregate list member {member!r}; "
                    + "classes with ListElement attributes must subclass ElementList"
                )
            # Type checked against listaggregates above
            self.append(cast("_I", member))

    def _apply_residual_kwargs(self, **kwargs: object) -> None:
        # Check that all kwargs have been consumed
        if kwargs:
            args = [
                k for k in kwargs if k in self.listaggregates or k in self.listelements
            ]
            if args:
                msg = f"{args}: pass list members as args, not kwargs"
                raise SyntaxError(msg)
            else:
                cls = self.__class__.__name__
                kw = str(list(kwargs))
                spc = str(list(self.spec))
                msg = f"Aggregate {cls} does not define {kw} (spec={spc})"
                raise OFXSpecError(msg)

    @classmethod
    def from_etree(cls, elem: ET.Element) -> Aggregate:
        """
        Instantiate from ``xml.etree.ElementTree.Element``.

        Look up `Aggregate`` subclass corresponding to ``ET.Element.tag``
        and pass to the subclass ``_convert()``, which actually perfoms the
        instantiation.
        """
        if not isinstance(elem, ET.Element):  # pyright: ignore[reportUnnecessaryIsInstance]
            # Reachable only from untyped callers, e.g. from_etree(None)
            msg = f"Bad type {type(elem)} - should be xml.etree.ElementTree.Element"  # pyright: ignore[reportUnreachable]
            raise TypeError(msg)
        try:
            SubClass = _models_by_tag[elem.tag]
        except KeyError:
            raise OFXSpecError(f"ofxtools.models doesn't define {elem.tag}") from None

        logger.info(f"Converting <{elem.tag}> to {SubClass.__name__}")
        instance: Aggregate = SubClass._convert(elem)
        return instance

    @classmethod
    def _convert(cls, elem: ET.Element) -> Aggregate:
        """Instantiate from ``xml.etree.ElementTree.Element``.

        N.B. this method must be called on the appropriate subclass,
        not the ``Aggregate`` base class.
        """
        if len(elem) == 0:
            return cls()

        # Hook to modify incoming ``ET.Element`` before conversion
        elem = cls.groom(elem)

        clsnm = cls.__name__
        spec = list(cls.spec)
        listaggregates = cls.listaggregates
        listelements = cls.listelements

        #  OFX messages have a sequence order defined by the spec.  This order maps
        #  to the order of class attributes defined by ``Aggregate`` subclasses.
        #
        #  Class attributes defined as list members (i.e. ListAggregate / ListElement,
        #  identified as "one or more" or "zero or more" in the OFX spec) may
        #  occur in any order, so we don't validate the relative order of list
        #  members.  Otherwise, we require that the index of an attribute within
        #  the ``Aggregate.spec`` sequence must increase monotonically.
        # List items, checked by validate_args() rather than type checkers
        args: list[Any] = []
        kwargs: dict[str, object] = {}
        prev_index = -1
        prev_is_listmember = False

        for child in elem:
            attrname = child.tag.lower()

            try:
                index = spec.index(attrname)
            except ValueError:
                warn_caller(
                    f"While parsing {clsnm}, encountered unknown tag {child.tag}; skipping.",
                    UnknownTagWarning,
                )
                continue

            is_listmember = attrname in listaggregates or attrname in listelements
            if index <= prev_index and not (is_listmember and prev_is_listmember):
                raise OFXSpecError(
                    f"Elements out of order: According to the class spec for {clsnm}, "
                    + f"{attrname.upper()} should occur before "
                    + f"{spec[prev_index].upper()}, not after it."
                )

            # Parse attribute value
            if attrname in cls.unsupported:
                value: str | Aggregate | None = None
            elif attrname not in cls.subaggregates:
                # Element - extract as string; type conversion happens in
                # ``ofxtools.Element.__set__()`` during __init__.
                # Use the class spec (not elem.text) to discriminate text
                # elements from aggregates so empty elements (<MEMO></MEMO>
                # or <MEMO/>) are handled correctly.
                value = child.text
            else:
                # Aggregate - recurse, with the class this one declares
                declared = cls.subaggregates[attrname].aggregate_type
                if issubclass(declared, Aggregate) and declared.ofxtag == child.tag:
                    value = declared._convert(child)
                else:
                    value = Aggregate.from_etree(child)

            if is_listmember:
                args.append(value)
            else:
                if attrname in kwargs:
                    raise OFXSpecError(f"Duplicate element <{child.tag}> in {clsnm}")
                kwargs[attrname] = value

            prev_index = index
            prev_is_listmember = is_listmember

        return cls(*args, **kwargs)

    @staticmethod
    def groom(elem: ET.Element) -> ET.Element:
        """
        Modify incoming ``ET.Element`` to play nice with our Python schema.

        Default action is to remove extended tags, e.g. INTU.XXX

        Extend in subclass.

        N.B. make sure to perform modifications on a copy.deepcopy(), in order
        to keep the input free of side effects!
        """
        elem = deepcopy(elem)

        for child in set(elem):
            if "." in child.tag:
                warn_caller(
                    f"Encountered private extension tag <{child.tag}>; skipping.",
                    PrivateTagWarning,
                )
                elem.remove(child)

        return elem

    def to_etree(self) -> ET.Element:
        """
        Convert self and children to `ElementTree.Element` hierarchy
        """
        cls = self.__class__
        root = ET.Element(cls.ofxtag)
        groups = cls._list_groups()

        for attr, type_ in self.spec.items():
            if isinstance(type_, (ListAggregate, ListElement)):
                # List attrs declared next to each other form a group, whose
                # items are written, in list order, where the group starts
                group = groups.get(attr)
                if group is not None:
                    for member in self:
                        if len(groups) == 1 or (
                            member.__class__.__name__.lower() in group
                        ):
                            self._listAppend(root, member)
            else:
                value = getattr(self, attr)
                if value is None:
                    continue
                elif isinstance(value, Aggregate):
                    child = value.to_etree()
                    root.append(child)
                else:
                    text = cls.elements[attr].unconvert(value)
                    ET.SubElement(root, attr.upper()).text = text

        # Hook to modify `ET.ElementTree` after conversion
        return cls.ungroom(root)

    @classmethod
    def _list_groups(cls) -> dict[str, frozenset[str]]:
        """
        Group the list attrs that are declared next to each other, keyed by
        the first attr of each group
        """
        groups: dict[str, frozenset[str]] = {}
        first: str | None = None
        names: list[str] = []
        for attr, type_ in cls.spec.items():
            if isinstance(type_, (ListAggregate, ListElement)):
                if first is None:
                    first = attr
                names.append(attr)
            elif first is not None:
                groups[first] = frozenset(names)
                first, names = None, []
        if first is not None:
            groups[first] = frozenset(names)
        return groups

    def _listAppend(self, root: ET.Element, member: _I) -> None:
        # _apply_args() only admits Aggregates as list items here
        root.append(cast(Aggregate, member).to_etree())

    @staticmethod
    def ungroom(elem: ET.Element) -> ET.Element:
        """
        Reverse groom() when converting back to ElementTree.

        Override in subclass.

        N.B. make sure to perform modifications on a copy.deepcopy(), in order
        to keep the input free of side effects.
        """
        return elem

    @classmethod
    def _init_class_attrs(cls) -> None:
        """
        Compute and cache per-class OFX field mappings.

        Called once at class definition time (via ``__init_subclass__``) rather
        than recomputing on every attribute access.  Ordering is significant for
        OFX messages and is preserved by merging the classes' PEP 520
        insertion-order dicts along Python's MRO, from the base classes down:
        keys keep base-to-derived order, and the most derived class's value wins.
        """
        superdict: dict[str, object] = {}
        for base in reversed(cls.mro()):
            superdict.update(vars(base))
        cls._superdict = superdict
        for base in cls.__mro__:
            clashes = [
                k
                for k, v in vars(base).items()
                if not isinstance(v, Element) and isinstance(superdict.get(k), Element)
            ]
            if clashes:
                # It would hide the attribute, e.g. list.count, and take its
                # place in the order of elements
                raise TypeError(
                    f"{cls.__name__}: elements {clashes} clash with attributes "
                    + f"of {base.__name__}"
                )
        cls.spec = {k: v for k, v in superdict.items() if isinstance(v, Element)}
        cls.spec_no_listaggregates = {
            k: v
            for k, v in superdict.items()
            if isinstance(v, Element)
            and not isinstance(v, (ListAggregate, ListElement))
        }
        cls.elements = {
            k: v
            for k, v in superdict.items()
            if isinstance(v, Element) and not isinstance(v, (SubAggregate, Unsupported))
        }
        cls.subaggregates = {
            k: v for k, v in superdict.items() if isinstance(v, SubAggregate)
        }
        cls.unsupported = {
            k: v for k, v in superdict.items() if isinstance(v, Unsupported)
        }
        cls.listaggregates = {
            k: v for k, v in superdict.items() if isinstance(v, ListAggregate)
        }
        cls.listelements = {
            k: v for k, v in superdict.items() if isinstance(v, ListElement)
        }

    @classmethod
    def _declare_annotated(cls) -> None:
        """
        Turn the class's own annotations into ``Element`` descriptors, e.g.

            fitid: Annotated[str, Length(255)]  ->  fitid = String(255, required=True)
            dtuser: datetime.datetime | None = None  ->  dtuser = DateTime()

        An annotation unset, or set to None, declares an element: required
        unless the type includes None, in which case it must be set to None
        (its default, for type checkers).  An annotation may instead be set to
        an ``Element`` descriptor, for what annotations can't express, e.g.
        ``stmttrn: ClassVar = ListAggregate(STMTTRN)``.  Annotations set to
        anything else (e.g. ``requiredMutexes``) aren't elements.

        Elements are kept in the order of the annotations, which is the order
        of the OFX spec.
        """
        namespace = cls.__dict__
        annotations = inspect.get_annotations(cls)
        declared: dict[str, Element[object]] = {}
        for name, annotation in annotations.items():
            if name in _NOT_ELEMENTS:
                continue
            value = namespace.get(name)
            if isinstance(value, Element):
                declared[name] = value
                continue
            if value is not None:
                continue
            resolved = _resolve_annotation(cls, annotation)
            if typing.get_origin(resolved) is ClassVar:
                continue
            declared[name] = _element_for(cls, name, resolved, name in namespace)

        if not any(not isinstance(namespace.get(name), Element) for name in declared):
            # Nothing declared by annotation alone; the class sets its
            # Elements by assignment, in order.
            return

        undeclared = [
            name
            for name, value in namespace.items()
            if isinstance(value, Element) and name not in declared
        ]
        if undeclared:
            raise TypeError(
                f"{cls.__name__}: {undeclared} must be annotated too, since "
                + "other elements are declared by annotation; the order of "
                + "the annotations is the order of the elements"
            )

        # Reassign in annotation order, which _init_class_attrs() reads off
        # the class __dict__
        for name, element in declared.items():
            if name in namespace:
                delattr(cls, name)
        for name, element in declared.items():
            setattr(cls, name, element)
            element.__set_name__(cls, name)

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        cls._declare_annotated()
        cls._init_class_attrs()
        cls.ofxtag = cls.__dict__.get("ofxtag", cls.__name__)
        if (
            cls.__module__.startswith("ofxtools.models.")
            and cls.__name__.isupper()
            and cls.ofxtag == cls.__name__
        ):
            _models_by_tag[cls.__name__] = cls

    @property
    def _spec_repr(self) -> list[tuple[str, str]]:
        """
        Sequence of (name, repr()) for each non-empty attribute in the
        class ``spec`` (see property above).

        Used by __repr__().
        """
        return [
            (attr, repr(v))
            for attr in self.spec_no_listaggregates
            if (v := getattr(self, attr)) is not None
        ]

    @override
    def __hash__(self) -> int:  # type: ignore[override]  # pyright: ignore[reportIncompatibleVariableOverride]
        """
        Aggregate subclasses list, so it inherits list's __hash__ = None.
        Keep instances hashable by identity, as they have always been, so
        they can still be used in sets and as dict keys.
        """
        return object.__hash__(self)

    @override
    def __repr__(self) -> str:
        attrs = [f"{k}={v}" for k, v in self._spec_repr]
        instance_repr = f"{self.__class__.__name__}({', '.join(attrs)})"
        num_list_elements = len(self)
        if num_list_elements != 0:
            instance_repr += f", len={num_list_elements}"
        return f"<{instance_repr}>"

    # Hidden from type checkers, so that they report misspelled attributes
    # rather than typing every unknown attribute as Any.  Commonly used
    # shortcuts are defined as typed properties on the model classes instead.
    if not TYPE_CHECKING:

        def __getattr__(self, attr: str) -> Any:
            """Proxy access to attributes of SubAggregates"""
            # Read SubAggregate values straight from the instance __dict__ rather
            # than via getattr().  On an instance that hasn't been initialized
            # (e.g. one created by copy.deepcopy() or pickle before its state is
            # restored), getattr() on a missing SubAggregate would call back into
            # __getattr__() and recurse without end.
            instance_dict = self.__dict__
            for subaggregate in self.subaggregates:
                subagg = instance_dict.get(subaggregate)
                if subagg is None:
                    continue
                try:
                    return getattr(subagg, attr)
                except AttributeError:
                    continue
            cls = self.__class__.__name__
            raise AttributeError(f"'{cls}' object has no attribute '{attr}'")


# Names annotated on Aggregate subclasses that aren't OFX elements
_NOT_ELEMENTS = frozenset(
    {*Aggregate.__annotations__, "requiredMutexes", "optionalMutexes"}
)


def _resolve_annotation(cls: type, annotation: object) -> object:
    """Evaluate an annotation given as a string, i.e. under PEP 563"""
    if not isinstance(annotation, str):
        return annotation
    module = sys.modules[cls.__module__]
    return eval(annotation, vars(module), dict(vars(cls)))


def _element_for(
    cls: type, name: str, annotation: object, has_default: bool
) -> Element[object]:
    """The ``Element`` descriptor for an element declared by annotation"""
    metadata: list[object] = []
    optional = False
    while True:
        origin = typing.get_origin(annotation)
        if origin is Annotated:
            annotation, *extras = typing.get_args(annotation)
            metadata.extend(extras)
        elif origin in (types.UnionType, typing.Union):
            args = [arg for arg in typing.get_args(annotation) if arg is not type(None)]
            if len(args) == len(typing.get_args(annotation)) or len(args) != 1:
                break
            optional = True
            annotation = args[0]
        else:
            break

    where = f"{cls.__name__}.{name}"
    if optional and not has_default:
        raise TypeError(f"{where}: an optional element must be set to None")
    if has_default and not optional:
        raise TypeError(f"{where}: a required element can't have a default")
    required = not optional

    def only(*allowed: type) -> None:
        for item in metadata:
            if not isinstance(item, allowed):
                raise TypeError(f"{where}: {item!r} doesn't apply to {annotation!r}")

    # An Element in the metadata is used as is, e.g.
    # Annotated[str, OneOf(*CURRENCY_CODES)] for choices defined as a tuple
    elements = [item for item in metadata if isinstance(item, Element)]
    if elements:
        only(Element)
        if len(elements) > 1:
            raise TypeError(f"{where}: more than one Element in {metadata!r}")
        element = copy.copy(elements[0])
        element.required = required
        return element

    if typing.get_origin(annotation) is Literal:
        only()
        return OneOf(*typing.get_args(annotation), required=required)
    if annotation is str:
        only(Length)
        length = next((item for item in metadata if isinstance(item, Length)), None)
        if length is None:
            return String(required=required)
        Class = String if length.strict else NagString
        return Class(length.length, required=required)
    if annotation is bool:
        only()
        return Bool(required=required)
    if annotation is int:
        only(Length)
        digits = next(
            (item.length for item in metadata if isinstance(item, Length)), None
        )
        return Integer(digits, required=required)
    if annotation is decimal.Decimal:
        only(Scale)
        scale = next((item.scale for item in metadata if isinstance(item, Scale)), None)
        return DecimalElement(scale, required=required)
    if annotation is datetime.datetime:
        only()
        return DateTime(required=required)
    if annotation is datetime.time:
        only()
        return Time(required=required)
    if isinstance(annotation, type) and issubclass(annotation, Aggregate):
        only()
        return SubAggregate(annotation, required=required)
    raise TypeError(f"{where}: can't declare an element of type {annotation!r}")


_C = TypeVar("_C", bound=type[Aggregate])


@dataclass_transform(kw_only_default=True, eq_default=False)
def typed_init(cls: _C) -> _C:
    """
    Class decorator for a model whose elements are all declared by annotation.

    At runtime it only checks that the class qualifies.  For type checkers
    (via PEP 681), it makes the constructor take each element as a keyword
    argument of its annotated type, required unless optional; e.g.
    ``STMTTRN(trntype="CREDIT", ...)`` is checked against the annotations.

    PEP 681 can't express list items, which are passed positionally, so a
    model that holds them (or a base class of one) can't be decorated.  Its
    constructor is ``Aggregate.__init__()``, which checks only the list items'
    type.  A model can't inherit elements from a base class not decorated with
    it, since type checkers wouldn't know of them.
    """
    if cls.listaggregates or cls.listelements:
        raise TypeError(
            f"{cls.__name__} holds list items, so it can't be decorated with "
            + "typed_init()"
        )
    for base in cls.__mro__[1:]:
        if base.__dict__.get("_typed_init"):
            continue
        inherited = [k for k, v in vars(base).items() if isinstance(v, Element)]
        if inherited:
            raise TypeError(
                f"{cls.__name__} inherits elements {inherited} from {base.__name__}, "
                + "which isn't decorated with typed_init()"
            )
    cls._typed_init = True
    return cls


class ElementList(Aggregate[_I]):
    """
    Aggregate whose sequence contents are ListElements instead of ListAggregates
    """

    listaggregates: ClassVar[Mapping[str, ListAggregate | ListElement]]

    @classmethod
    @override
    def _init_class_attrs(cls) -> None:
        super()._init_class_attrs()
        # Override: listaggregates returns ListElements instead of ListAggregates
        cls.listaggregates = {
            k: v for k, v in cls._superdict.items() if isinstance(v, ListElement)
        }

    @override
    def _apply_args(self, *args: object) -> None:
        # Interpret positional args as contained list items (of variable #)
        if len(self.listaggregates) != 1:
            raise ValueError(
                f"{self.__class__.__name__} must have exactly one list aggregate"
            )
        converter = next(iter(self.listaggregates.values()))
        for member in args:
            # Converted by the one ListElement in the spec
            self.append(cast("_I", converter.convert(member)))

    @override
    def _listAppend(self, root: ET.Element, member: _I) -> None:
        if len(self.listaggregates) != 1:
            raise ValueError(
                f"{self.__class__.__name__} must have exactly one list aggregate"
            )
        attr, converter = next(iter(self.listaggregates.items()))

        text = converter.unconvert(member)
        ET.SubElement(root, attr.upper()).text = text


# Bootstrap cached attr mappings for the base classes themselves.
# __init_subclass__ handles all subclasses automatically; these two calls
# cover Aggregate and ElementList since they are not their own subclasses.
Aggregate._init_class_attrs()  # pyright: ignore[reportPrivateUsage]
ElementList._init_class_attrs()  # pyright: ignore[reportPrivateUsage]
Aggregate.ofxtag = "Aggregate"
ElementList.ofxtag = "ElementList"
