"""
Check that each list-bearing Aggregate declares its list item type for type
checkers (e.g. ``class BANKTRANLIST(TranList[STMTTRN])``), and that the
declaration matches its ListAggregate / ListElement class attributes.
"""

# stdlib imports
import types
import typing
import unittest

# local imports
import ofxtools.models  # noqa: F401 - import all model classes
from ofxtools import Types
from ofxtools.models.base import Aggregate

# Python type yielded by each converter used in a ListElement
ELEMENT_TYPES: dict[type, type] = {
    Types.OneOf: str,
    Types.String: str,
    Types.NagString: str,
    Types.Integer: int,
}


def all_subclasses(cls: type) -> set[type]:
    subclasses = set(cls.__subclasses__())
    for subclass in list(subclasses):
        subclasses |= all_subclasses(subclass)
    return subclasses


def declared_item_types(cls: type) -> set[object] | None:
    """Item types from the class's own parametrized Aggregate base, if any."""
    for base in cls.__dict__.get("__orig_bases__", ()):
        origin = typing.get_origin(base)
        if isinstance(origin, type) and issubclass(origin, Aggregate):
            (arg,) = typing.get_args(base)
            if isinstance(arg, types.UnionType):
                return set(typing.get_args(arg))
            return {arg}
    return None


def spec_item_types(cls: type) -> set[object]:
    """Item types from ListAggregate / ListElement defined on the class itself."""
    item_types: set[object] = set()
    for value in vars(cls).values():
        if isinstance(value, Types.ListAggregate):
            item_types.add(value.aggregate_type)
        elif isinstance(value, Types.ListElement):
            item_types.add(ELEMENT_TYPES[type(value.converter)])
    return item_types


class ListItemTypesTestCase(unittest.TestCase):
    def test_list_item_types_declared(self) -> None:
        models = sorted(
            (
                cls
                for cls in all_subclasses(Aggregate)
                if cls.__module__.startswith("ofxtools.models")
            ),
            key=lambda cls: cls.__name__,
        )
        checked = 0
        for cls in models:
            expected = spec_item_types(cls)
            declared = declared_item_types(cls)
            if not expected and declared is None:
                continue
            # Generic list base classes (TranList etc.) declare a TypeVar
            if declared and all(isinstance(t, typing.TypeVar) for t in declared):
                continue
            with self.subTest(cls=cls.__name__):
                self.assertEqual(declared, expected)
                checked += 1
        # Guard against the test silently checking nothing
        self.assertGreater(checked, 90)


if __name__ == "__main__":
    unittest.main()
