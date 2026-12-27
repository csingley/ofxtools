"""Unit tests for models/common.py"""

# stdlib imports
import unittest
from decimal import Decimal
from xml.etree.ElementTree import Element, SubElement

# test imports
import base

# local imports
from ofxtools.models.i18n import (
    COUNTRY_CODES,
    CURRENCY,
    CURRENCY_CODES,
    ORIGCURRENCY,
)
from ofxtools.utils import classproperty


class CurrencyTestCase(unittest.TestCase, base.TestAggregate):
    __test__ = True

    requiredElements = ["CURRATE", "CURSYM"]
    oneOfs = {"CURSYM": CURRENCY_CODES}

    @classproperty
    @classmethod
    def etree(cls):
        etree = Element("CURRENCY")
        SubElement(etree, "CURRATE").text = "59.773"
        SubElement(etree, "CURSYM").text = "EUR"
        return etree

    @classproperty
    @classmethod
    def aggregate(cls):
        return CURRENCY(currate=Decimal("59.773"), cursym="EUR")


class OrigcurrencyTestCase(CurrencyTestCase):
    @classproperty
    @classmethod
    def etree(cls):
        etree = Element("ORIGCURRENCY")
        SubElement(etree, "CURRATE").text = "59.773"
        SubElement(etree, "CURSYM").text = "EUR"
        return etree

    @classproperty
    @classmethod
    def aggregate(cls):
        return ORIGCURRENCY(currate=Decimal("59.773"), cursym="EUR")


class CodeListTestCase(unittest.TestCase):
    def test_country_codes_are_alpha3(self):
        for code in COUNTRY_CODES:
            self.assertRegex(code, r"^[A-Z]{3}$")

    def test_country_codes(self):
        for code in (
            "BES",
            "BMU",
            "CUW",
            "DEU",
            "ECU",
            "LTU",
            "NIU",
            "NRU",
            "REU",
            "ROU",
            "SAU",
            "SSD",
            "SXM",
        ):
            self.assertIn(code, COUNTRY_CODES)

    def test_currency_codes(self):
        for code in (
            "BYN",
            "MRU",
            "SLE",
            "SSP",
            "STN",
            "UYW",
            "VED",
            "VES",
            "XAD",
            "XCG",
            "XSU",
            "XUA",
            "ZMW",
            "ZWG",
        ):
            self.assertIn(code, CURRENCY_CODES)


class OrigcurrencyMixinTestCase(unittest.TestCase):
    """Test Origcurrency mixin property fallback via ORIGCURRENCY (not CURRENCY)."""

    def _make_stmttrn(self, use_origcurrency=False):
        from ofxtools.models.bank.stmt import STMTTRN
        from ofxtools.utils import UTC

        kwargs = dict(
            trntype="CHECK",
            dtposted=__import__("datetime").datetime(2013, 6, 15, tzinfo=UTC),
            trnamt=Decimal("-433.25"),
            fitid="DEADBEEF",
        )
        if use_origcurrency:
            kwargs["origcurrency"] = ORIGCURRENCY(
                currate=Decimal("59.773"), cursym="EUR"
            )
        else:
            kwargs["currency"] = CURRENCY(currate=Decimal("59.773"), cursym="EUR")
        return STMTTRN(**kwargs)

    def test_curtype_via_origcurrency(self):
        trn = self._make_stmttrn(use_origcurrency=True)
        self.assertEqual(trn.curtype, "ORIGCURRENCY")

    def test_cursym_via_origcurrency(self):
        trn = self._make_stmttrn(use_origcurrency=True)
        self.assertEqual(trn.cursym, "EUR")

    def test_currate_via_origcurrency(self):
        trn = self._make_stmttrn(use_origcurrency=True)
        self.assertEqual(trn.currate, Decimal("59.773"))

    def test_curtype_none_when_no_currency(self):
        from ofxtools.models.bank.stmt import STMTTRN
        from ofxtools.utils import UTC

        trn = STMTTRN(
            trntype="CHECK",
            dtposted=__import__("datetime").datetime(2013, 6, 15, tzinfo=UTC),
            trnamt=Decimal("-433.25"),
            fitid="DEADBEEF",
        )
        self.assertIsNone(trn.curtype)
        self.assertIsNone(trn.cursym)
        self.assertIsNone(trn.currate)


class OrigcurrencyMutexTestCase(unittest.TestCase):
    """CURRENCY and ORIGCURRENCY: mutually exclusive only where the spec says so."""

    # (CURRENCY | ORIGCURRENCY)? in the OFX DTDs
    exclusive = {"STMTTRN", "STPCHKNUM", "CLOSING"}
    # CURRENCY?, ORIGCURRENCY? in the OFX DTDs
    both_allowed = {
        "INVBUY",
        "INVSELL",
        "INCOME",
        "INVEXPENSE",
        "MARGININTEREST",
        "REINVEST",
        "RETOFCAP",
        "SPLIT",
    }

    def test_currency_origcurrency_mutex(self):
        import ofxtools.models  # noqa: F401  (registers every Aggregate subclass)
        from ofxtools.models.base import Aggregate, OFXSpecError
        from ofxtools.models.i18n import Origcurrency

        classes = {
            cls.__name__: cls
            for cls in Origcurrency.__subclasses__()
            if issubclass(cls, Aggregate)
        }
        self.assertEqual(set(classes), self.exclusive | self.both_allowed)

        currency = CURRENCY(currate=Decimal("59.773"), cursym="EUR")
        origcurrency = ORIGCURRENCY(currate=Decimal("59.773"), cursym="EUR")
        for name, cls in sorted(classes.items()):
            with self.subTest(cls=name):
                cls.validate_args(currency=currency)
                cls.validate_args(origcurrency=origcurrency)
                if name in self.exclusive:
                    with self.assertRaises(OFXSpecError):
                        cls.validate_args(currency=currency, origcurrency=origcurrency)
                else:
                    cls.validate_args(currency=currency, origcurrency=origcurrency)


if __name__ == "__main__":
    unittest.main()
