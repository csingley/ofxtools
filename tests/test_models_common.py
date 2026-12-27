"""Unit tests for models.common"""

# stdlib imports
import unittest
import xml.etree.ElementTree as ET
from datetime import datetime
from decimal import Decimal

# test imports
import base
import test_models_i18n as i18n
from test_models_base import TESTAGGREGATE, TESTSUBAGGREGATE

from ofxtools.models.base import _models_by_tag
from ofxtools.models.common import BAL, OFXELEMENT, OFXEXTENSION
from ofxtools.models.i18n import CURRENCY_CODES
from ofxtools.models.wrapperbases import TranList

# local imports
from ofxtools.Types import DateTime, ListAggregate
from ofxtools.utils import UTC, classproperty


class TESTTRANLIST(TranList):
    dtstart = DateTime(required=True)
    dtend = DateTime(required=True)
    testaggregate = ListAggregate(TESTAGGREGATE)


class BalTestCase(unittest.TestCase, base.TestAggregate):
    # <BAL> aggregates are mostly optional, so its elements
    # (which are mandatory per the OFX spec) aren't marked as required.
    __test__ = True

    requiredElements = ["NAME", "DESC", "BALTYPE", "VALUE"]
    optionalElements = ["DTASOF", "CURRENCY"]
    oneOfs = {"BALTYPE": ("DOLLAR", "PERCENT", "NUMBER"), "CURSYM": CURRENCY_CODES}

    @classproperty
    @classmethod
    def etree(cls):
        root = ET.Element("BAL")
        ET.SubElement(root, "NAME").text = "balance"
        ET.SubElement(root, "DESC").text = "Balance"
        ET.SubElement(root, "BALTYPE").text = "DOLLAR"
        ET.SubElement(root, "VALUE").text = "111.22"
        ET.SubElement(root, "DTASOF").text = "20010630000000.000[+0:UTC]"
        currency = i18n.CurrencyTestCase.etree
        root.append(currency)
        return root

    @classproperty
    @classmethod
    def aggregate(cls):
        return BAL(
            name="balance",
            desc="Balance",
            baltype="DOLLAR",
            value=Decimal("111.22"),
            dtasof=datetime(2001, 6, 30, tzinfo=UTC),
            currency=i18n.CurrencyTestCase.aggregate,
        )


class OfxelementTestCase(unittest.TestCase, base.TestAggregate):
    __test__ = True

    @classproperty
    @classmethod
    def etree(cls):
        root = ET.Element("OFXELEMENT")
        ET.SubElement(root, "TAGNAME").text = "ABC.SOMETHING"
        ET.SubElement(root, "NAME").text = "Some OFX extension"
        ET.SubElement(root, "TAGTYPE").text = "A-32"
        ET.SubElement(root, "TAGVALUE").text = "Foobar"
        return root

    @classproperty
    @classmethod
    def aggregate(cls):
        return OFXELEMENT(
            tagname="ABC.SOMETHING",
            name="Some OFX extension",
            tagtype="A-32",
            tagvalue="Foobar",
        )


class OfxelementTagvalueLengthTestCase(unittest.TestCase):
    def testMaxLength(self):
        # OFX section 2.7.2: TAGVALUE is A-10000
        OFXELEMENT(tagname="ABC.SOMETHING", tagvalue="x" * 10000)
        with self.assertRaises(ValueError):
            OFXELEMENT(tagname="ABC.SOMETHING", tagvalue="x" * 10001)


class OfxextensionTestCase(unittest.TestCase, base.TestAggregate):
    __test__ = True

    @classproperty
    @classmethod
    def etree(cls):
        root = ET.Element("OFXEXTENSION")
        root.append(OfxelementTestCase.etree)
        root.append(OfxelementTestCase.etree)
        return root

    @classproperty
    @classmethod
    def aggregate(cls):
        return OFXEXTENSION(OfxelementTestCase.aggregate, OfxelementTestCase.aggregate)


class TranListTestCase(unittest.TestCase, base.TestAggregate):
    @classmethod
    def setUpClass(cls):
        # Register our fake OFX aggregates so Aggregate.from_etree() finds them
        _models_by_tag["TESTSUBAGGREGATE"] = TESTSUBAGGREGATE
        _models_by_tag["TESTAGGREGATE"] = TESTAGGREGATE
        _models_by_tag["TESTTRANLIST"] = TESTTRANLIST

    @classmethod
    def tearDownClass(cls):
        del _models_by_tag["TESTSUBAGGREGATE"]
        del _models_by_tag["TESTAGGREGATE"]
        del _models_by_tag["TESTTRANLIST"]

    @classproperty
    @classmethod
    def etree(cls):
        root = ET.Element("TESTTRANLIST")
        ET.SubElement(root, "DTSTART").text = "20150101000000.000[+0:UTC]"
        ET.SubElement(root, "DTEND").text = "20150331000000.000[+0:UTC]"

        agg0 = ET.SubElement(root, "TESTAGGREGATE")
        ET.SubElement(agg0, "METADATA").text = "foo"
        ET.SubElement(agg0, "REQ00").text = "Y"
        ET.SubElement(agg0, "REQ11").text = "N"
        subagg0 = ET.SubElement(agg0, "TESTSUBAGGREGATE")
        ET.SubElement(subagg0, "DATA").text = "baz"

        agg1 = ET.SubElement(root, "TESTAGGREGATE")
        ET.SubElement(agg1, "METADATA").text = "bar"
        ET.SubElement(agg1, "REQ01").text = "N"
        ET.SubElement(agg1, "REQ10").text = "Y"
        subagg1 = ET.SubElement(agg1, "TESTSUBAGGREGATE")
        ET.SubElement(subagg1, "DATA").text = "quux"

        return root

    @classproperty
    @classmethod
    def aggregate(cls):
        subagg0 = TESTSUBAGGREGATE(data="baz")
        agg0 = TESTAGGREGATE(
            metadata="foo", req00=True, req11=False, testsubaggregate=subagg0
        )
        subagg1 = TESTSUBAGGREGATE(data="quux")
        agg1 = TESTAGGREGATE(
            metadata="bar", req01=False, req10=True, testsubaggregate=subagg1
        )
        dtstart = datetime(2015, 1, 1, tzinfo=UTC)
        dtend = datetime(2015, 3, 31, tzinfo=UTC)
        return TESTTRANLIST(agg0, agg1, dtstart=dtstart, dtend=dtend)

    def testRepr(self):
        rep = repr(self.aggregate)
        self.assertEqual(
            rep,
            f"<TESTTRANLIST dtstart='{datetime(2015, 1, 1, tzinfo=UTC)}' dtend='{datetime(2015, 3, 31, tzinfo=UTC)}' len=2>",
        )


if __name__ == "__main__":
    unittest.main()
