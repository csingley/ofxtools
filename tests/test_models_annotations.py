"""
Unit tests for declaring model elements by annotation, and ``typed_init()``
"""

from __future__ import annotations

# stdlib imports
import datetime
import decimal
import unittest
from typing import Annotated, ClassVar, Literal

# local imports
from ofxtools.models.bank.stmt import BALLIST, CCACCTFROM, LEDGERBAL, PAYEE, STMTTRN
from ofxtools.models.base import Aggregate, AggregateList, typed_init
from ofxtools.models.common import BAL
from ofxtools.models.tax1099 import TAX1099RQ
from ofxtools.Types import (
    Bool,
    DateTime,
    Decimal,
    Integer,
    Length,
    ListAggregate,
    NagString,
    OneOf,
    Scale,
    String,
    SubAggregate,
    Time,
    Unsupported,
)

# Annotations are evaluated in the module namespace, so the aliases and
# classes they name must be defined at module level.
Choice = Literal["A", "B"]
SharedChoice = Annotated[str, OneOf("X", "Y")]


class Declared(Aggregate):
    """Every kind of element that annotations declare"""

    string: str
    shortstring: Annotated[str | None, Length(8)] = None
    nagstring: Annotated[str, Length(8, strict=False)]
    choice: Choice
    optionalchoice: Choice | None = None
    shared: SharedChoice
    optionalshared: SharedChoice | None = None
    flag: bool
    number: Annotated[int | None, Length(3)] = None
    amount: Annotated[decimal.Decimal, Scale(2)]
    when: datetime.datetime
    at: datetime.time | None = None
    payee: PAYEE | None = None
    skipped: ClassVar = Unsupported()

    optionalMutexes = [["payee", "string"]]


class DeclaredTestCase(unittest.TestCase):
    def assertElement(self, name, cls, required, **attrs):
        element = Declared.spec[name]
        self.assertIs(type(element), cls, name)
        self.assertEqual(element.required, required, name)
        self.assertEqual(element.name, name)
        for attr, value in attrs.items():
            self.assertEqual(getattr(element, attr), value, (name, attr))

    def testElements(self):
        self.assertElement("string", String, True, length=None)
        self.assertElement("shortstring", String, False, length=8)
        self.assertElement("nagstring", NagString, True, length=8)
        self.assertElement("choice", OneOf, True, valid=("A", "B"))
        self.assertElement("optionalchoice", OneOf, False, valid=("A", "B"))
        self.assertElement("shared", OneOf, True, valid=("X", "Y"))
        self.assertElement("optionalshared", OneOf, False, valid=("X", "Y"))
        self.assertElement("flag", Bool, True)
        self.assertElement("number", Integer, False, length=3)
        self.assertElement("amount", Decimal, True)
        self.assertElement("when", DateTime, True)
        self.assertElement("at", Time, False)
        self.assertElement("payee", SubAggregate, False, aggregate_type=PAYEE)
        self.assertElement("skipped", Unsupported, False)

    def testOrder(self):
        # The order of the annotations, including those set to descriptors
        self.assertEqual(
            list(Declared.spec),
            [
                "string",
                "shortstring",
                "nagstring",
                "choice",
                "optionalchoice",
                "shared",
                "optionalshared",
                "flag",
                "number",
                "amount",
                "when",
                "at",
                "payee",
                "skipped",
            ],
        )

    def testNotElements(self):
        # Mutexes are class attributes, not elements
        self.assertNotIn("optionalMutexes", Declared.spec)
        self.assertEqual(Declared.optionalMutexes, [["payee", "string"]])

    def testSharedAliasNotShared(self):
        # Each use of an alias holding an Element gets its own copy
        self.assertIsNot(Declared.spec["shared"], Declared.spec["optionalshared"])

    def testConvert(self):
        # Values convert just as for elements declared by descriptor
        instance = Declared(
            string="s",
            nagstring="n",
            choice="A",
            shared="X",
            flag="Y",
            number="12",
            amount="1.005",
            when="20200101",
        )
        self.assertIs(instance.flag, True)
        self.assertEqual(instance.number, 12)
        self.assertEqual(instance.amount, decimal.Decimal("1.00"))
        self.assertEqual(
            instance.when, datetime.datetime(2020, 1, 1, tzinfo=datetime.UTC)
        )
        self.assertIsNone(instance.shortstring)

    def testValidate(self):
        required = {
            "string": "s",
            "nagstring": "n",
            "choice": "A",
            "shared": "X",
            "flag": True,
            "amount": decimal.Decimal("1"),
            "when": datetime.datetime(2020, 1, 1, tzinfo=datetime.UTC),
        }
        Declared(**required)
        with self.assertRaises(ValueError):
            Declared(**{**required, "string": None})
        with self.assertRaises(ValueError):
            Declared(**{**required, "choice": "C"})
        with self.assertRaises(ValueError):
            Declared(**{**required, "shortstring": "too long by far"})
        with self.assertWarns(UserWarning):
            Declared(**{**required, "nagstring": "too long by far"})


class DeclarationErrorsTestCase(unittest.TestCase):
    def assertDeclarationError(self, fragment):
        return self.assertRaisesRegex(TypeError, fragment)

    def testOptionalWithoutDefault(self):
        with self.assertDeclarationError("optional element must be set to None"):

            class Bad(Aggregate):
                memo: str | None

    def testRequiredWithDefault(self):
        with self.assertDeclarationError("required element can't have a default"):

            class Bad(Aggregate):
                memo: str = None  # type: ignore[assignment]

    def testWrongMetadata(self):
        with self.assertDeclarationError("doesn't apply"):

            class Bad(Aggregate):
                memo: Annotated[str, Scale(2)]

    def testUnknownType(self):
        with self.assertDeclarationError("can't declare an element of type"):

            class Bad(Aggregate):
                memo: list[str]

    def testMixedDeclarations(self):
        # The order of elements set by assignment alone, relative to
        # annotations, isn't known
        with self.assertDeclarationError(r"\['acctkey'\] must be annotated"):

            class Bad(Aggregate):
                acctid: str
                acctkey = String(22)

    def testNameClash(self):
        # An element can't hide an attribute of Aggregate, which is a list
        with self.assertDeclarationError(r"\['count'\] clash with attributes of list"):

            class Bad(Aggregate):
                count: int

    def testDescriptorsOnly(self):
        # Without bare annotations, elements set by assignment keep their order
        class Good(Aggregate):
            acctid = String(22, required=True)
            acctkey = String(22)

        self.assertEqual(list(Good.spec), ["acctid", "acctkey"])


class TypedInitTestCase(unittest.TestCase):
    def testDecorated(self):
        # Classes in ofxtools.models that qualify
        for cls in (STMTTRN, PAYEE, CCACCTFROM):
            with self.subTest(cls=cls):
                self.assertTrue(cls._typed_init)

    def testListItems(self):
        # A model holding list items must derive from AggregateList, whose
        # constructor takes them as items=
        with self.assertRaisesRegex(TypeError, "must derive from AggregateList"):

            @typed_init
            class Bad(Aggregate[PAYEE]):
                payee: ClassVar = ListAggregate(PAYEE)

        @typed_init
        class Good(AggregateList[PAYEE]):
            payee: ClassVar = ListAggregate(PAYEE)

        self.assertTrue(Good._typed_init)

    def testUndecoratedBase(self):
        class Base(Aggregate):
            acctid: str

        with self.assertRaisesRegex(TypeError, "inherits elements"):

            @typed_init
            class Bad(Base):
                acctkey: str | None = None

    def testDecoratedBase(self):
        @typed_init
        class Base(Aggregate):
            acctid: str

        @typed_init
        class Good(Base):
            acctkey: str | None = None

        self.assertEqual(list(Good.spec), ["acctid", "acctkey"])


class ItemsTestCase(unittest.TestCase):
    """List items passed as items="""

    now = datetime.datetime(2020, 1, 1, tzinfo=datetime.UTC)

    @classmethod
    def setUpClass(cls):
        cls.ledgerbal = LEDGERBAL(balamt=decimal.Decimal("1"), dtasof=cls.now)
        cls.bal = BAL(
            name="Balance",
            desc="Ledger balance",
            baltype="DOLLAR",
            value=decimal.Decimal("1"),
        )

    def testItems(self):
        # Same as passing them positionally
        by_keyword = BALLIST(items=[self.bal, self.bal])
        positional = BALLIST(self.bal, self.bal)
        self.assertEqual(list(by_keyword), [self.bal, self.bal])
        self.assertEqual(by_keyword.to_etree().tag, "BALLIST")
        self.assertEqual(len(positional), 2)
        self.assertEqual(len(BALLIST(items=())), 0)

    def testItemsChecked(self):
        # Validated just as positional list items are
        with self.assertRaises(TypeError):
            BALLIST(items=[self.ledgerbal])

    def testElementListItems(self):
        # Converted by the ListElement, e.g. TAX1099RQ's TAXYEARs
        rq = TAX1099RQ(items=["2019", 2020])
        self.assertEqual(list(rq), [2019, 2020])

    def testBoth(self):
        with self.assertRaisesRegex(TypeError, "not both"):
            BALLIST(self.bal, items=[self.bal])

    def testNotSequence(self):
        for items in (self.bal, "2020", None, 1):
            with self.subTest(items=items):
                with self.assertRaisesRegex(TypeError, "must be a sequence"):
                    TAX1099RQ(items=items)

    def testNoListItems(self):
        # A model that holds no list items has no items= argument
        with self.assertRaisesRegex(ValueError, "does not define"):
            LEDGERBAL(balamt=decimal.Decimal("1"), dtasof=self.now, items=[])


def _models():
    """Every Aggregate subclass in ofxtools.models"""

    def subclasses(cls):
        for sub in cls.__subclasses__():
            yield sub
            yield from subclasses(sub)

    import ofxtools.models  # noqa: F401

    return {
        c for c in subclasses(Aggregate) if c.__module__.startswith("ofxtools.models")
    }


def _holds_list_items(cls):
    return bool(cls.listaggregates or cls.listelements)


class ModelsTestCase(unittest.TestCase):
    """The rules for ofxtools.models"""

    def testSubclassesOfDecorated(self):
        # Type checkers would give a subclass of a decorated class the
        # constructor of its base, without its own elements
        for cls in _models():
            decorated_bases = [
                b for b in cls.__mro__[1:] if b.__dict__.get("_typed_init")
            ]
            if decorated_bases:
                with self.subTest(cls=cls.__name__):
                    self.assertTrue(cls.__dict__.get("_typed_init"))

    def testDecorated(self):
        # Every model is decorated, and holds list items only if it derives
        # from AggregateList
        for cls in _models():
            with self.subTest(cls=cls.__name__):
                self.assertTrue(cls.__dict__.get("_typed_init"))
                if _holds_list_items(cls):
                    self.assertTrue(issubclass(cls, AggregateList))


if __name__ == "__main__":
    unittest.main()
