"""Unit tests for tools/audit_tax_schema.py"""

# stdlib imports
import decimal
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Annotated

# local imports
from ofxtools.models.base import Aggregate
from ofxtools.Types import Length

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))
import audit_tax_schema as audit  # noqa: E402

HEADER = """<?xml version="1.0" encoding="utf-8"?>
<xsd:schema xmlns:ofx="http://ofx.net/types/2003/04" xmlns:xsd="http://www.w3.org/2001/XMLSchema"
  targetNamespace="http://ofx.net/types/2003/04">
  <xsd:simpleType name="AmountType">
    <xsd:restriction base="xsd:string"><xsd:maxLength value="32"/></xsd:restriction>
  </xsd:simpleType>
  <xsd:simpleType name="BooleanType">
    <xsd:restriction base="xsd:string">
      <xsd:enumeration value="Y"/><xsd:enumeration value="N"/>
    </xsd:restriction>
  </xsd:simpleType>
  <xsd:simpleType name="StateCodeType">
    <xsd:restriction base="xsd:string"><xsd:maxLength value="{length}"/></xsd:restriction>
  </xsd:simpleType>
"""

ORIGSTATE_XSD = """
  <xsd:complexType name="OriginatingStateAggregate">
    <xsd:sequence>
      {elements}
    </xsd:sequence>
  </xsd:complexType>
"""

CODE = '<xsd:element name="ORIGSTATECODE" type="ofx:StateCodeType"/>'
AMOUNT = '<xsd:element name="ORIGSTATEALLOCAMT" type="ofx:AmountType" minOccurs="0"/>'


def schema(elements, length=2, extra=""):
    """A Schema of a single complex type, OriginatingStateAggregate"""
    folder = tempfile.mkdtemp()
    xsd = (
        HEADER.format(length=length)
        + ORIGSTATE_XSD.format(elements="\n      ".join(elements))
        + extra
        + "</xsd:schema>\n"
    )
    (Path(folder) / "test.xsd").write_text(xsd)
    return audit.Schema(Path(folder))


class ORIGSTATE(Aggregate):
    """Like ofxtools.models.tax1099.ORIGSTATE, outside ofxtools.models"""

    origstatecode: Annotated[str, Length(2)]
    origstateallocamt: decimal.Decimal | None = None


def findings(schema_, cls=ORIGSTATE, type_name="OriginatingStateAggregate"):
    return [f for _, _, f in audit.audit_class(schema_, cls, type_name) if f]


class AuditClassTestCase(unittest.TestCase):
    def testMatch(self):
        self.assertEqual(findings(schema([CODE, AMOUNT])), [])

    def testMissing(self):
        new = '<xsd:element name="NEWAMT" type="ofx:AmountType"/>'
        self.assertEqual(findings(schema([CODE, AMOUNT, new])), ["missing: NEWAMT*"])

    def testNotInSchema(self):
        self.assertEqual(findings(schema([CODE])), ["not in schema: ORIGSTATEALLOCAMT"])

    def testOrder(self):
        self.assertEqual(
            findings(schema([AMOUNT, CODE])), ["order differs from the schema's"]
        )

    def testType(self):
        boolean = AMOUNT.replace("AmountType", "BooleanType")
        self.assertEqual(
            findings(schema([CODE, boolean])),
            ["ORIGSTATEALLOCAMT: bool in the schema, decimal in the model"],
        )

    def testRepeats(self):
        many = AMOUNT.replace("/>", ' maxOccurs="unbounded"/>')
        self.assertEqual(
            findings(schema([CODE, many])),
            ["ORIGSTATEALLOCAMT: repeats in the schema, not in the model"],
        )

    def testStricterRequired(self):
        optional = CODE.replace("/>", ' minOccurs="0"/>')
        self.assertEqual(
            findings(schema([optional, AMOUNT])),
            ["ORIGSTATECODE: required in the model, optional in the schema"],
        )

    def testLenientRequired(self):
        # Optional in the model, required in the schema: deliberately lenient
        required = AMOUNT.replace(' minOccurs="0"', "")
        self.assertEqual(findings(schema([CODE, required])), [])

    def testStricterLength(self):
        self.assertEqual(
            findings(schema([CODE, AMOUNT], length=5)),
            ["ORIGSTATECODE: maximum length 2 in the model, 5 in the schema"],
        )

    def testChoice(self):
        choice = f"<xsd:choice>{CODE}{AMOUNT}</xsd:choice>"
        self.assertEqual(
            findings(schema([choice])),
            [
                # Neither alternative of a choice can be required
                "ORIGSTATECODE: required in the model, optional in the schema",
                "no mutex for the schema choice between ORIGSTATECODE and ORIGSTATEALLOCAMT",
            ],
        )

        class MUTEX(Aggregate):
            origstatecode: Annotated[str | None, Length(2)] = None
            origstateallocamt: decimal.Decimal | None = None

            optionalMutexes = [["origstatecode", "origstateallocamt"]]

        self.assertEqual(findings(schema([choice]), cls=MUTEX), [])

    def testSubaggregate(self):
        # Sub-aggregates come back to be audited in turn
        parent = """
  <xsd:complexType name="Parent">
    <xsd:sequence>
      <xsd:element name="ORIGSTATE" type="ofx:OriginatingStateAggregate"/>
    </xsd:sequence>
  </xsd:complexType>
"""

        class PARENT(Aggregate):
            origstate: ORIGSTATE

        schema_ = schema([CODE, AMOUNT], extra=parent)
        self.assertEqual(
            list(audit.audit_class(schema_, PARENT, "Parent")),
            [(ORIGSTATE, "OriginatingStateAggregate", "")],
        )


class SkeletonTestCase(unittest.TestCase):
    def testSkeleton(self):
        source = audit.skeleton(
            schema([CODE, AMOUNT]), "OriginatingStateAggregate", "ORIGSTATE"
        )
        self.assertIn("@typed_init\nclass ORIGSTATE(Aggregate):", source)
        self.assertIn("    origstatecode: Annotated[str, Length(2)]\n", source)
        self.assertIn("    origstateallocamt: decimal.Decimal | None = None\n", source)


class MainTestCase(unittest.TestCase):
    def testNoSchemas(self):
        with self.assertRaises(SystemExit):
            audit.main([tempfile.mkdtemp()])
