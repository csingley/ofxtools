"""Unit tests for ofxtools.utils"""

# stdlib imports
import datetime
import os
import random
import re
import string
import unittest
import warnings
import xml.etree.ElementTree as ET
from datetime import UTC

# local imports
import ofxtools.utils
from ofxtools.lib import NUMBERING_AGENCIES
from ofxtools.models.base import Aggregate, UnknownTagWarning
from ofxtools.Types import NagString, OFXTypeWarning
from ofxtools.utils import (
    CUSIP,
    ISIN,
    SEDOL,
    NYSEcalendar,
    SecurityIdentifierWarning,
    collapseToSingle,
    cusip2isin,
    cusip_checksum,
    findEaster,
    fixpath,
    gmt_offset,
    indent,
    isin2cusip,
    isin2sedol,
    isin_checksum,
    nextBizDay,
    pairwise,
    sedol2isin,
    sedol_checksum,
    settleDate,
    tostring_unclosed_elements,
    validate_cusip,
    validate_isin,
    validate_sedol,
)


class ExcerptTestCase(unittest.TestCase):
    def test_short_text_unchanged(self):
        self.assertEqual(ofxtools.utils._excerpt("x" * 40), "x" * 40)

    def test_long_text_cut_short(self):
        self.assertEqual(ofxtools.utils._excerpt("x" * 41), "x" * 39 + "…")
        self.assertEqual(ofxtools.utils._excerpt("abcdef", 4), "abc…")


class TostringUnclosedElementsTestCase(unittest.TestCase):
    def _make_tree(self):
        # <OFX><STMTRQ><ACCTID>12345</STMTRQ></OFX>
        root = ET.Element("OFX")
        stmtrq = ET.SubElement(root, "STMTRQ")
        acctid = ET.SubElement(stmtrq, "ACCTID")
        acctid.text = "12345"
        return root

    def test_leaf_no_closing_tag(self):
        root = self._make_tree()
        result = tostring_unclosed_elements(root).decode("utf_8")
        self.assertIn("<ACCTID>12345", result)
        self.assertNotIn("</ACCTID>", result)

    def test_container_has_closing_tag(self):
        root = self._make_tree()
        result = tostring_unclosed_elements(root).decode("utf_8")
        self.assertIn("<STMTRQ>", result)
        self.assertIn("</STMTRQ>", result)
        self.assertIn("<OFX>", result)
        self.assertIn("</OFX>", result)

    def test_value_preserved(self):
        root = self._make_tree()
        result = tostring_unclosed_elements(root).decode("utf_8")
        self.assertIn("12345", result)

    def test_structure(self):
        root = self._make_tree()
        result = tostring_unclosed_elements(root).decode("utf_8")
        self.assertEqual(result, "<OFX><STMTRQ><ACCTID>12345</STMTRQ></OFX>")

    def test_escape_text(self):
        root = ET.Element("SONRQ")
        ET.SubElement(root, "USERPASS").text = "p<w&d"
        result = tostring_unclosed_elements(root).decode("utf_8")
        self.assertEqual(result, "<SONRQ><USERPASS>p&lt;w&amp;d</SONRQ>")

    def test_whitespace_value(self):
        # XML and SGML whitespace is no value, so the end tag is written;
        # Unicode's other whitespace, such as U+00A0, is a value
        for text, expected in ((" \t\r\n", "<MEMO></MEMO>"), ("\xa0", "<MEMO>\xa0")):
            with self.subTest(text=text):
                root = ET.Element("MEMO")
                root.text = text
                result = tostring_unclosed_elements(root).decode("utf_8")
                self.assertEqual(result, expected)

    def test_prettyprint(self):
        root = self._make_tree()
        indent(root)
        result = tostring_unclosed_elements(root).decode("utf_8")
        self.assertEqual(
            result, "<OFX>\n  <STMTRQ>\n    <ACCTID>12345\n  </STMTRQ>\n</OFX>"
        )


class CollapseToSingleTestCase(unittest.TestCase):
    def test_single(self):
        self.assertEqual(collapseToSingle([42, 42, 42], "values"), 42)

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            collapseToSingle([], "values")

    def test_multiple_raises(self):
        with self.assertRaises(ValueError):
            collapseToSingle([1, 2], "values")


class GmtOffsetTestCase(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(gmt_offset(-5, 0), datetime.timedelta(hours=-5))

    def test_invalid_hours(self):
        with self.assertRaises(ValueError):
            gmt_offset(15, 0)

    def test_negative_minutes(self):
        with self.assertRaises(ValueError):
            gmt_offset(0, -1)


class PairwiseTestCase(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(list(pairwise([1, 2, 3])), [(1, 2), (2, 3)])

    def test_empty(self):
        self.assertEqual(list(pairwise([])), [])

    def test_single(self):
        self.assertEqual(list(pairwise([1])), [])


class FixpathTestCase(unittest.TestCase):
    def test_all(self):
        """
        utils.fixpath() calls os.path.{expanduser, normpath, normcase, abspath}
        """
        test_path = "~/foo/../bar"
        home = os.environ["HOME"]
        self.assertEqual(fixpath(test_path), f"{home}/bar")


class CusipTestCase(unittest.TestCase):
    def test_cusip_checksum(self):
        self.assertEqual(cusip_checksum("08467010"), "8")

    def test_cusip_checksum_wrong_length(self):
        with self.assertRaises(ValueError):
            cusip_checksum("0846701")  # 7 chars, needs 8

    def test_validate_cusip(self):
        self.assertTrue(validate_cusip("084670207"))
        self.assertFalse(validate_cusip("084670208"))
        self.assertFalse(validate_cusip("08467020"))
        self.assertFalse(validate_cusip("0846702077"))

    def test_validate_cusip_bad_character(self):
        for cusip in (
            "0846-0207",
            "08467 207",
            "N/A      ",
            "0846702é7",
            "\uff1084670207",  # Full-width zero
        ):
            with self.subTest(cusip=cusip):
                self.assertFalse(validate_cusip(cusip))

    def test_cusip_checksum_lowercase(self):
        with self.assertWarns(SecurityIdentifierWarning):
            self.assertEqual(cusip_checksum("g0176j10"), cusip_checksum("G0176J10"))
        with self.assertWarns(SecurityIdentifierWarning):
            self.assertTrue(validate_cusip("70432*aa9"))

    def test_cusip2isin_bad_character(self):
        message = "'0846-0207' is not a valid CUSIP: CUSIP base can't contain '-'"
        with self.assertRaisesRegex(ValueError, f"^{re.escape(message)}$"):
            cusip2isin("0846-0207")

    def test_private_placement_numbers(self):
        # Private placement numbers use "*", "@" or "#" in positions 6 to 8
        for cusip in (
            "70432*AA9",  # Paychex of New York, Series A senior notes
            "70432*AB7",  # Paychex of New York, Series B senior notes
        ):
            with self.subTest(cusip=cusip):
                self.assertEqual(cusip_checksum(cusip[:8]), cusip[8])
                self.assertTrue(validate_cusip(cusip))
        self.assertFalse(validate_cusip("70432*AA8"))

    def test_cusip_checksum_special_characters(self):
        # "*" is 36, "@" is 37 and "#" is 38; doubled in even positions
        for base, checksum in (
            ("000000*0", "1"),
            ("000000@0", "0"),
            ("000000#0", "9"),
            ("0000000*", "1"),
            ("0000000@", "9"),
            ("0000000#", "7"),
        ):
            with self.subTest(base=base):
                self.assertEqual(cusip_checksum(base), checksum)

    def test_cusip2isin(self):
        self.assertEqual(cusip2isin("084670108"), "US0846701086")

    def test_cusip2isin_invalid_isin(self):
        with self.assertRaises(ValueError):
            cusip2isin("084670208")

    def test_cusip2isin_invalid_nation(self):
        with self.assertRaises(ValueError):
            cusip2isin("084670108", nation="MOON")

    def test_cusip2isin_lowercase(self):
        # The ISIN is uppercase, whatever the case of the input
        with self.assertWarns(SecurityIdentifierWarning):
            self.assertEqual(cusip2isin("38259p508"), "US38259P5089")
        with self.assertWarns(SecurityIdentifierWarning):
            self.assertEqual(cusip2isin("38259P508", nation="us"), "US38259P5089")

    def test_lowercase_only_ascii(self):
        # "\ufb06".upper() is "ST", so this would be a valid base after .upper()
        self.assertFalse(validate_cusip("084670\ufb06" + cusip_checksum("084670ST")))


class IsinTestCase(unittest.TestCase):
    def test_isin_checksum(self):
        self.assertEqual(isin_checksum("US084670108"), "6")

    def test_isin_checksum_wrong_length(self):
        with self.assertRaises(ValueError):
            isin_checksum("US08467010")  # 10 chars, needs 11

    def test_isin_checksum_bad_country(self):
        with self.assertRaises(ValueError):
            isin_checksum("XX08467010X")  # XX not a valid country code

    def test_validate_isin(self):
        self.assertTrue(validate_isin("US0846701086"))
        self.assertFalse(validate_isin("US0846701087"))
        self.assertFalse(validate_isin("US084670108"))
        self.assertFalse(validate_isin("US08467010866"))

    def test_validate_isin_bad_character(self):
        for isin in (
            "US-846701086",
            "US08467 1086",
            "US70432*AA99",
            "US\uff10846701086",  # Full-width zero
        ):
            with self.subTest(isin=isin):
                self.assertFalse(validate_isin(isin))

    def test_isin_checksum_lowercase(self):
        with self.assertWarns(SecurityIdentifierWarning):
            self.assertEqual(isin_checksum("gb00b03mlx2"), isin_checksum("GB00B03MLX2"))
        with self.assertWarns(SecurityIdentifierWarning):
            self.assertTrue(validate_isin("us0846701086"))

    def test_validate_isin_country_codes(self):
        for isin in (
            "AU000000BHP4",  # BHP, Australia
            "HU0000061726",  # OTP Bank, Hungary
            "LU1778762911",  # Spotify, Luxembourg
            "MA0000012445",  # Attijariwafa Bank, Morocco
            "RU0007661625",  # Gazprom, Russia
        ):
            with self.subTest(isin=isin):
                self.assertTrue(validate_isin(isin))

    def test_validate_isin_more_country_codes(self):
        for isin in (
            "BMG9456A1009",  # Golar LNG, Bermuda
            "IM00B5VQMV65",  # Entain, Isle of Man
            "JE00B4T3BW64",  # Glencore, Jersey
            "KE1000001402",  # Safaricom, Kenya
            "KYG017191142",  # Alibaba, Cayman Islands
            "LR0008862868",  # Royal Caribbean, Liberia
            "NZFAPE0001S2",  # Fisher & Paykel Healthcare, New Zealand
            "PR3186727065",  # First BanCorp, Puerto Rico
            "QA0006929895",  # Qatar National Bank, Qatar
            "SA14TG012N13",  # Saudi Aramco, Saudi Arabia
            "VGG6564A1057",  # Nomad Foods, British Virgin Islands
            "VN000000VNM8",  # Vinamilk, Viet Nam
        ):
            with self.subTest(isin=isin):
                self.assertTrue(validate_isin(isin))

    def test_numbering_agencies_macao(self):
        self.assertIn("MO", NUMBERING_AGENCIES)

    def test_numbering_agencies_are_two_letter_codes(self):
        for code in NUMBERING_AGENCIES:
            with self.subTest(code=code):
                self.assertRegex(code, r"^[A-Z]{2}$")

    def test_validate_isin_bad_country(self):
        self.assertFalse(validate_isin("XX0846701086"))
        with self.assertWarns(SecurityIdentifierWarning):
            self.assertFalse(validate_isin("xx0846701086"))


class SedolTestCase(unittest.TestCase):
    def test_validate_sedol(self):
        self.assertTrue(validate_sedol("0263494"))  # BAE Systems
        with self.assertWarns(SecurityIdentifierWarning):
            self.assertTrue(validate_sedol("b03mlx2"))  # Shell, in lowercase
        self.assertFalse(validate_sedol("0263495"))  # Wrong check digit
        self.assertFalse(validate_sedol("A263494"))  # Vowel
        self.assertFalse(validate_sedol("026349"))  # Too short
        self.assertFalse(validate_sedol("02634944"))  # Too long
        self.assertFalse(validate_sedol("0263-94"))  # Bad character

    def test_sedol_checksum(self):
        self.assertEqual(sedol_checksum("011100"), "9")

    def test_sedol_checksum_wrong_length(self):
        with self.assertRaises(ValueError):
            sedol_checksum("01110")  # 5 chars, needs 6

    def test_sedol_checksum_vowel(self):
        for vowel in "AEIOU":
            with self.subTest(vowel=vowel):
                with self.assertRaisesRegex(
                    ValueError, f"^SEDOL base must not contain vowel '{vowel}'$"
                ):
                    sedol_checksum(vowel + "11100")

    def test_sedol_checksum_non_ascii_digit(self):
        with self.assertRaises(ValueError):
            sedol_checksum("\uff1011100")  # Full-width zero

    def test_sedol_checksum_lowercase(self):
        with self.assertWarns(SecurityIdentifierWarning):
            self.assertEqual(sedol_checksum("b03mlx"), sedol_checksum("B03MLX"))
        with self.assertRaises(ValueError), self.assertWarns(SecurityIdentifierWarning):
            sedol_checksum("a11100")  # Lowercase vowel

    def test_sedol2isin(self):
        self.assertEqual(sedol2isin("0111009"), "GB0001110096")

    def test_sedol2isin_wrong_length(self):
        with self.assertRaises(ValueError):
            sedol2isin("011100")  # 6 chars, needs 7

    def test_sedol2isin_bad_check_digit(self):
        message = "'0111008' is not a valid SEDOL: its check digit should be 9"
        with self.assertRaisesRegex(ValueError, f"^{re.escape(message)}$"):
            sedol2isin("0111008")  # correct is 0111009

    def test_sedol2isin_invalid_nation(self):
        with self.assertRaisesRegex(ValueError, "^'MOON' is not a valid country code$"):
            sedol2isin("0111009", nation="MOON")

    def test_sedol2isin_lowercase(self):
        # The ISIN is uppercase, whatever the case of the input
        with self.assertWarns(SecurityIdentifierWarning):
            self.assertEqual(sedol2isin("b03mlx2"), "GB00B03MLX29")
        with self.assertWarns(SecurityIdentifierWarning):
            self.assertEqual(sedol2isin("0111009", nation="gb"), "GB0001110096")


class SecurityIdentifierTestCase(unittest.TestCase):
    # Identifiers of real securities, so these check the algorithms against
    # published check digits, not just against this code's earlier versions
    KNOWN = (
        (CUSIP, "037833100"),  # Apple
        (CUSIP, "594918104"),  # Microsoft
        (CUSIP, "17275R102"),  # Cisco
        (CUSIP, "38259P508"),  # Google
        (CUSIP, "68389X105"),  # Oracle
        (CUSIP, "931142103"),  # Walmart
        (ISIN, "US0378331005"),  # Apple
        (ISIN, "US5949181045"),  # Microsoft
        (ISIN, "AU0000XVGZA3"),  # Treasury Corporation of Victoria
        (ISIN, "GB0002634946"),  # BAE Systems
        (ISIN, "GB00B03MLX29"),  # Royal Dutch Shell A
        (ISIN, "DE0007164600"),  # SAP
        (ISIN, "JP3633400001"),  # Toyota
        (ISIN, "CH0012032048"),  # Roche
        (ISIN, "US17275R1023"),  # Cisco
        (ISIN, "US68389X1054"),  # Oracle
        (ISIN, "CA0679011084"),  # Barrick Gold
        (ISIN, "KYG017191142"),  # Alibaba
        (SEDOL, "0263494"),  # BAE Systems
        (SEDOL, "B03MLX2"),  # Royal Dutch Shell A
        (SEDOL, "0798059"),  # BP
    )

    def test_known_identifiers(self):
        for kind, code in self.KNOWN:
            with self.subTest(code=code):
                base, check = code[: kind.baseLength], code[kind.baseLength :]
                self.assertEqual(kind.checksum(base), check)
                self.assertTrue(kind.validate(code))
                self.assertTrue(kind.validate(code, strict=True))
                if code.lower() != code:
                    with self.assertWarns(SecurityIdentifierWarning):
                        self.assertTrue(kind.validate(code.lower()))
                    self.assertFalse(kind.validate(code.lower(), strict=True))

    def test_known_conversions(self):
        self.assertEqual(cusip2isin("037833100"), "US0378331005")  # Apple
        self.assertEqual(cusip2isin("38259P508"), "US38259P5089")  # Google
        self.assertEqual(sedol2isin("0263494"), "GB0002634946")  # BAE Systems
        self.assertEqual(sedol2isin("B03MLX2"), "GB00B03MLX29")  # Shell
        self.assertEqual(cusip2isin("17275R102"), "US17275R1023")  # Cisco
        self.assertEqual(cusip2isin("68389X105"), "US68389X1054")  # Oracle

    def test_conversion_errors(self):
        for convert, code, message in (
            (
                cusip2isin,
                "03783310",
                "'03783310' is not a valid CUSIP: CUSIP must be 9 characters, got 8",
            ),
            (
                cusip2isin,
                "037833101",
                "'037833101' is not a valid CUSIP: its check digit should be 0",
            ),
            (
                cusip2isin,
                "70432*AA9",
                "'70432*AA9' is a private placement CUSIP, which has no ISIN",
            ),
            (
                sedol2isin,
                "026349",
                "'026349' is not a valid SEDOL: SEDOL must be 7 characters, got 6",
            ),
            (
                sedol2isin,
                "A263494",
                "'A263494' is not a valid SEDOL: SEDOL base must not contain vowel 'A'",
            ),
        ):
            with self.subTest(code=code):
                with self.assertRaisesRegex(ValueError, f"^{re.escape(message)}$"):
                    convert(code)

    def test_conversion_nation(self):
        self.assertEqual(
            cusip2isin("067901108", nation="CA"), "CA0679011084"
        )  # Barrick
        self.assertEqual(
            cusip2isin("G01719114", nation="KY"), "KYG017191142"
        )  # Alibaba
        for convert, code, nation, message in (
            (cusip2isin, "037833100", "MOON", "'MOON' is not a valid country code"),
            (cusip2isin, "037833100", "DE", "DE ISINs don't use CUSIPs"),
            (sedol2isin, "0263494", "US", "US ISINs don't use SEDOLs"),
        ):
            with self.subTest(nation=nation):
                with self.assertRaisesRegex(ValueError, f"^{re.escape(message)}$"):
                    convert(code, nation=nation)

    def test_known_reverse_conversions(self):
        self.assertEqual(isin2cusip("US0378331005"), "037833100")  # Apple
        with self.assertWarns(SecurityIdentifierWarning):
            self.assertEqual(isin2cusip("us38259p5089"), "38259P508")  # Google
        self.assertEqual(isin2cusip("CA0679011084"), "067901108")  # Barrick Gold
        self.assertEqual(isin2cusip("KYG017191142"), "G01719114")  # Alibaba
        self.assertEqual(isin2sedol("GB0002634946"), "0263494")  # BAE Systems
        with self.assertWarns(SecurityIdentifierWarning):
            self.assertEqual(isin2sedol("gb00b03mlx29"), "B03MLX2")  # Shell

    def test_reverse_conversion_errors(self):
        # Valid ISINs whose national numbers aren't a valid CUSIP or SEDOL
        badCusip = "US037833101" + isin_checksum("US037833101")
        noZeros = "GB12B03MLX2" + isin_checksum("GB12B03MLX2")
        for convert, isin, message in (
            (
                isin2cusip,
                "US0378331006",
                "'US0378331006' is not a valid ISIN: its check digit should be 5",
            ),
            (
                isin2cusip,
                "DE0007164600",  # SAP
                "'DE0007164600' has no CUSIP: DE ISINs don't use CUSIPs",
            ),
            (
                isin2cusip,
                badCusip,
                f"'{badCusip}' has no valid CUSIP: its check digit should be 0",
            ),
            (
                isin2sedol,
                "US0378331005",  # Apple
                "'US0378331005' has no SEDOL: US ISINs don't use SEDOLs",
            ),
            (
                isin2sedol,
                noZeros,
                f"'{noZeros}' has no SEDOL: it doesn't start with 'GB00'",
            ),
        ):
            with self.subTest(isin=isin):
                with self.assertRaisesRegex(ValueError, f"^{re.escape(message)}$"):
                    convert(isin)

    def test_countries_match_numbering_agencies(self):
        # The countries whose numbering agency issues CUSIPs (including Canada's
        # CDS) or SEDOLs (the London Stock Exchange)
        agencies = {code: agency for code, (agency, _) in NUMBERING_AGENCIES.items()}
        cusip = {code for code, agency in agencies.items() if "CUSIP" in agency}
        sedol = {
            c for c, agency in agencies.items() if agency == "London Stock Exchange"
        }
        self.assertEqual(ofxtools.utils._CUSIP_COUNTRIES, cusip | {"CA"})
        self.assertEqual(ofxtools.utils._SEDOL_COUNTRIES, sedol)

    def test_lowercase_warning(self):
        # One warning for each lowercase input, attributed to the caller
        for call, messages in (
            (
                lambda: validate_cusip("38259p508"),
                ["CUSIP '38259p508' has lowercase letters, converted to uppercase"],
            ),
            (
                lambda: CUSIP.checksum("38259p50"),
                ["CUSIP base '38259p50' has lowercase letters, converted to uppercase"],
            ),
            (
                lambda: cusip2isin("38259p508", nation="us"),
                [
                    "CUSIP '38259p508' has lowercase letters, converted to uppercase",
                    "country code 'us' has lowercase letters, converted to uppercase",
                ],
            ),
            (
                lambda: isin2sedol("gb00b03mlx29"),
                ["ISIN 'gb00b03mlx29' has lowercase letters, converted to uppercase"],
            ),
            (lambda: isin2cusip("US38259P5089"), []),
        ):
            with self.subTest(messages=messages):
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always")
                    call()
                self.assertEqual([str(w.message) for w in caught], messages)
                for w in caught:
                    self.assertIs(w.category, SecurityIdentifierWarning)
                    self.assertEqual(w.filename, __file__)

    def test_strict(self):
        self.assertEqual(cusip_checksum("38259P50", strict=True), "8")
        self.assertTrue(validate_isin("US38259P5089", strict=True))
        self.assertEqual(cusip2isin("38259P508", "US", strict=True), "US38259P5089")
        self.assertEqual(isin2sedol("GB00B03MLX29", strict=True), "B03MLX2")
        for validate, code in (
            (validate_cusip, "38259p508"),
            (validate_isin, "us38259p5089"),
            (validate_sedol, "b03mlx2"),
        ):
            with self.subTest(code=code):
                self.assertFalse(validate(code, strict=True))
        for call, message in (
            (
                lambda: cusip_checksum("38259p50", strict=True),
                "CUSIP base can't contain lowercase letters",
            ),
            (
                lambda: isin_checksum("us38259p508", strict=True),
                "ISIN base can't contain lowercase letters",
            ),
            (
                lambda: sedol_checksum("b03mlx", strict=True),
                "SEDOL base can't contain lowercase letters",
            ),
            (
                lambda: cusip2isin("38259p508", strict=True),
                "'38259p508' is not a valid CUSIP: CUSIP can't contain lowercase "
                "letters",
            ),
            (
                lambda: cusip2isin("38259P508", nation="us", strict=True),
                "country code can't contain lowercase letters",
            ),
            (
                lambda: sedol2isin("b03mlx2", strict=True),
                "'b03mlx2' is not a valid SEDOL: SEDOL can't contain lowercase letters",
            ),
            (
                lambda: sedol2isin("B03MLX2", nation="je", strict=True),
                "country code can't contain lowercase letters",
            ),
            (
                lambda: isin2cusip("us38259p5089", strict=True),
                "'us38259p5089' is not a valid ISIN: ISIN can't contain lowercase "
                "letters",
            ),
            (
                lambda: isin2sedol("gb00b03mlx29", strict=True),
                "'gb00b03mlx29' is not a valid ISIN: ISIN can't contain lowercase "
                "letters",
            ),
        ):
            with self.subTest(message=message):
                with self.assertRaisesRegex(ValueError, f"^{re.escape(message)}$"):
                    call()

    def test_validate(self):
        self.assertFalse(SEDOL.validate("0263495"))  # Wrong check digit
        self.assertFalse(SEDOL.validate("A263494"))  # Vowel
        self.assertFalse(CUSIP.validate("0378331000"))  # Too long
        self.assertFalse(ISIN.validate("US037833100"))  # Too short

    def test_error_messages(self):
        for checksum, base, message in (
            (CUSIP.checksum, "0378331", "CUSIP base must be 8 characters, got 7"),
            (CUSIP.checksum, "0378-310", "CUSIP base can't contain '-'"),
            (ISIN.checksum, "XX037833100", "ISIN country code 'XX' not recognized"),
            (SEDOL.checksum, "A63494", "SEDOL base must not contain vowel 'A'"),
        ):
            with self.subTest(base=base):
                with self.assertRaisesRegex(ValueError, f"^{re.escape(message)}$"):
                    checksum(base)


class SecurityIdentifierPropertyTestCase(unittest.TestCase):
    """Properties that must hold for any base, checked on random ones."""

    COUNTRIES = sorted(NUMBERING_AGENCIES)

    def setUp(self):
        self.random = random.Random(20261230)  # Fixed, so failures reproduce

    def randomBase(self, kind, digitsOnly=False):
        if digitsOnly:
            chars = string.digits
        elif kind is CUSIP:
            chars = string.digits + string.ascii_uppercase + "*@#"
        elif kind is SEDOL:
            chars = string.digits + "BCDFGHJKLMNPQRSTVWXYZ"  # No vowels
        else:
            chars = string.digits + string.ascii_uppercase
        if kind is ISIN:
            country = self.random.choice(self.COUNTRIES)
            return country + "".join(self.random.choices(chars, k=kind.baseLength - 2))
        return "".join(self.random.choices(chars, k=kind.baseLength))

    # These two mostly restate how validate() uses checksum().  The evidence
    # that the algorithms are right is in the known identifiers above and in
    # test_single_digit_errors_detected.
    def test_checksum_validates(self):
        for kind in (CUSIP, ISIN, SEDOL):
            for _ in range(500):
                base = self.randomBase(kind)
                with self.subTest(base=base):
                    self.assertTrue(kind.validate(base + kind.checksum(base)))

    def test_case_ignored(self):
        for kind in (CUSIP, ISIN, SEDOL):
            for _ in range(500):
                base = self.randomBase(kind)
                lower = base.lower()
                with self.subTest(base=base):
                    with warnings.catch_warnings(record=True) as caught:
                        warnings.simplefilter("always")
                        self.assertEqual(kind.checksum(lower), kind.checksum(base))
                    # A warning if, and only if, there was a letter to lowercase
                    self.assertEqual(len(caught), int(lower != base))
                    self.assertEqual(
                        kind.checksum(base, strict=True), kind.checksum(base)
                    )
                    if lower != base:
                        with self.assertRaises(ValueError):
                            kind.checksum(lower, strict=True)

    def test_single_digit_errors_detected(self):
        # All three algorithms catch any one digit changed, in a code whose
        # characters are all digits (after an ISIN's country code)
        for kind in (CUSIP, ISIN, SEDOL):
            for _ in range(30):
                code = self.randomBase(kind, digitsOnly=True)
                code += kind.checksum(code)
                first = 2 if kind is ISIN else 0  # Skip the country code
                for n in range(first, len(code)):
                    for digit in string.digits.replace(code[n], ""):
                        wrong = code[:n] + digit + code[n + 1 :]
                        with self.subTest(code=code, wrong=wrong):
                            self.assertFalse(kind.validate(wrong))

    def test_round_trips(self):
        # An ISIN is its country code, the CUSIP or SEDOL, and a check digit, so
        # converting either way and back gives what you started with
        for _ in range(500):
            cusip = self.randomBase(CUSIP).replace("*", "0").replace("@", "1")
            cusip = cusip.replace("#", "2")  # No private placements
            cusip += CUSIP.checksum(cusip)
            country = self.random.choice(sorted(ofxtools.utils._CUSIP_COUNTRIES))
            isin = cusip2isin(cusip, nation=country)
            with self.subTest(cusip=cusip, isin=isin):
                self.assertEqual(isin2cusip(isin), cusip)
                self.assertEqual(cusip2isin(isin2cusip(isin), nation=isin[:2]), isin)

            sedol = self.randomBase(SEDOL)
            sedol += SEDOL.checksum(sedol)
            country = self.random.choice(sorted(ofxtools.utils._SEDOL_COUNTRIES))
            isin = sedol2isin(sedol, nation=country)
            with self.subTest(sedol=sedol, isin=isin):
                self.assertEqual(isin2sedol(isin), sedol)
                self.assertEqual(sedol2isin(isin2sedol(isin), nation=isin[:2]), isin)

    def test_non_ascii_rejected(self):
        for kind in (CUSIP, ISIN, SEDOL):
            for _ in range(200):
                base = self.randomBase(kind)
                n = self.random.randrange(len(base))
                fullwidth = chr(ord(base[n]) + 0xFEE0)  # e.g. "0" to "\uff10"
                wrong = base[:n] + fullwidth + base[n + 1 :]
                with self.subTest(wrong=wrong):
                    with self.assertRaises(ValueError):
                        kind.checksum(wrong)
                    self.assertFalse(kind.validate(wrong + kind.checksum(base)))


class FindEasterTestCase(unittest.TestCase):
    # Known Easter dates sourced from https://www.timeanddate.com/holidays/us/easter
    def test_2020(self):
        self.assertEqual(findEaster(2020), datetime.date(2020, 4, 12))

    def test_2021(self):
        self.assertEqual(findEaster(2021), datetime.date(2021, 4, 4))

    def test_2022(self):
        self.assertEqual(findEaster(2022), datetime.date(2022, 4, 17))

    def test_2023(self):
        self.assertEqual(findEaster(2023), datetime.date(2023, 4, 9))

    def test_2024(self):
        self.assertEqual(findEaster(2024), datetime.date(2024, 3, 31))

    def test_2025(self):
        self.assertEqual(findEaster(2025), datetime.date(2025, 4, 20))

    def test_early_april(self):
        # Easter can fall as early as March 22
        self.assertEqual(findEaster(1954), datetime.date(1954, 4, 18))

    def test_late_april(self):
        self.assertEqual(findEaster(2019), datetime.date(2019, 4, 21))


class NYSEcalendarTestCase(unittest.TestCase):
    def test_mondays(self):
        # January 2024 starts on Monday; mondays are 1, 8, 15, 22, 29
        mondays = NYSEcalendar.mondays(2024, 1)
        self.assertEqual(mondays[0], datetime.date(2024, 1, 1))
        self.assertEqual(mondays[2], datetime.date(2024, 1, 15))  # MLK Day 2024
        self.assertEqual(len(mondays), 5)

    def test_thursdays(self):
        # November 2018 starts on Thursday; thursdays are 1, 8, 15, 22, 29
        thursdays = NYSEcalendar.thursdays(2018, 11)
        self.assertEqual(len(thursdays), 5)
        self.assertEqual(thursdays[3], datetime.date(2018, 11, 22))  # Thanksgiving
        self.assertEqual(thursdays[4], datetime.date(2018, 11, 29))  # NOT Thanksgiving

    def test_observed_weekday(self):
        # Regular weekday: date unchanged
        thursday = datetime.date(2024, 7, 4)
        self.assertEqual(NYSEcalendar._observed(thursday), thursday)

    def test_observed_saturday(self):
        # Saturday → preceding Friday
        sat = datetime.date(2020, 7, 4)
        self.assertEqual(NYSEcalendar._observed(sat), datetime.date(2020, 7, 3))

    def test_observed_sunday(self):
        # Sunday → following Monday
        sun = datetime.date(2021, 7, 4)
        self.assertEqual(NYSEcalendar._observed(sun), datetime.date(2021, 7, 5))

    def test_nyd_weekday(self):
        # NYD on a weekday: Jan 1 is in holidays
        # 2024: Jan 1 is Monday
        hols = NYSEcalendar.holidays(2024)
        self.assertIn(datetime.date(2024, 1, 1), hols)

    def test_nyd_saturday_skipped(self):
        # NYD on Saturday: skipped entirely (Dec 31 is year-end close)
        # 2022: Jan 1 is Saturday
        hols = NYSEcalendar.holidays(2022)
        self.assertNotIn(datetime.date(2022, 1, 1), hols)
        self.assertNotIn(datetime.date(2021, 12, 31), hols)

    def test_nyd_sunday_observed_monday(self):
        # NYD on Sunday: observed Monday Jan 2
        # 2023: Jan 1 is Sunday
        hols = NYSEcalendar.holidays(2023)
        self.assertNotIn(datetime.date(2023, 1, 1), hols)
        self.assertIn(datetime.date(2023, 1, 2), hols)

    def test_thanksgiving_4th_thursday(self):
        # 2018: November has 5 Thursdays; Thanksgiving is the 4th (Nov 22), not last (Nov 29)
        hols = NYSEcalendar.holidays(2018)
        self.assertIn(datetime.date(2018, 11, 22), hols)
        self.assertNotIn(datetime.date(2018, 11, 29), hols)

    def test_thanksgiving_4th_thursday_normal(self):
        # 2024: November has 4 Thursdays; 4th == last, Nov 28
        hols = NYSEcalendar.holidays(2024)
        self.assertIn(datetime.date(2024, 11, 28), hols)

    def test_independence_day_saturday_observed_friday(self):
        # 2020: July 4 is Saturday → observed July 3
        hols = NYSEcalendar.holidays(2020)
        self.assertIn(datetime.date(2020, 7, 3), hols)
        self.assertNotIn(datetime.date(2020, 7, 4), hols)

    def test_independence_day_sunday_observed_monday(self):
        # 2021: July 4 is Sunday → observed July 5
        hols = NYSEcalendar.holidays(2021)
        self.assertIn(datetime.date(2021, 7, 5), hols)
        self.assertNotIn(datetime.date(2021, 7, 4), hols)

    def test_christmas_saturday_observed_friday(self):
        # 2021: Dec 25 is Saturday → observed Dec 24
        hols = NYSEcalendar.holidays(2021)
        self.assertIn(datetime.date(2021, 12, 24), hols)
        self.assertNotIn(datetime.date(2021, 12, 25), hols)

    def test_christmas_sunday_observed_monday(self):
        # 2022: Dec 25 is Sunday → observed Dec 26
        hols = NYSEcalendar.holidays(2022)
        self.assertIn(datetime.date(2022, 12, 26), hols)
        self.assertNotIn(datetime.date(2022, 12, 25), hols)

    def test_good_friday(self):
        # 2024: Easter is March 31, Good Friday is March 29
        hols = NYSEcalendar.holidays(2024)
        self.assertIn(datetime.date(2024, 3, 29), hols)

    def test_juneteenth(self):
        # 2022: June 19 is Sunday -> observed June 20; not a holiday before 2022
        self.assertIn(datetime.date(2022, 6, 20), NYSEcalendar.holidays(2022))
        self.assertNotIn(datetime.date(2021, 6, 18), NYSEcalendar.holidays(2021))

    def test_holidays_sorted(self):
        hols = NYSEcalendar.holidays(2024)
        self.assertEqual(hols, sorted(hols))

    def test_holidays_count(self):
        # Should be 10 holidays in a typical year (NYD + 9 others)
        # 2024 has all 10 (NYD is Monday)
        self.assertEqual(len(NYSEcalendar.holidays(2024)), 10)
        # 2022 has 9 (NYD Saturday is skipped)
        self.assertEqual(len(NYSEcalendar.holidays(2022)), 9)


class NextBizDayTestCase(unittest.TestCase):
    def test_datetime_skips_holiday_and_keeps_time(self):
        trade = datetime.datetime(2024, 3, 28, 15, 30, tzinfo=UTC)
        self.assertEqual(
            nextBizDay(trade), datetime.datetime(2024, 4, 1, 15, 30, tzinfo=UTC)
        )

    def test_aware_datetime_uses_new_york_date(self):
        # 00:30 UTC Mar 29 is 20:30 ET Thu Mar 28; Good Friday is skipped and
        # the result is Mon Apr 1 20:30 ET, i.e. 00:30 UTC Apr 2.
        trade = datetime.datetime(2024, 3, 29, 0, 30, tzinfo=UTC)
        self.assertEqual(
            nextBizDay(trade), datetime.datetime(2024, 4, 2, 0, 30, tzinfo=UTC)
        )

    def test_aware_datetime_other_zone(self):
        # 09:00 UTC+8 Mar 29 is 21:00 ET Thu Mar 28.
        tz = datetime.timezone(datetime.timedelta(hours=8))
        trade = datetime.datetime(2024, 3, 29, 9, 0, tzinfo=tz)
        self.assertEqual(
            nextBizDay(trade), datetime.datetime(2024, 4, 2, 9, 0, tzinfo=tz)
        )

    def test_aware_datetime_across_dst_change(self):
        # 04:30 UTC Mar 9 2024 is 23:30 EST Fri Mar 8; clocks spring forward
        # Sun Mar 10, so 04:30 UTC Mar 11 is 00:30 EDT Mon Mar 11.
        trade = datetime.datetime(2024, 3, 9, 4, 30, tzinfo=UTC)
        self.assertEqual(
            nextBizDay(trade), datetime.datetime(2024, 3, 11, 4, 30, tzinfo=UTC)
        )

    def test_naive_datetime_is_new_york_local(self):
        # A naive datetime is taken as New York local time, not UTC.
        trade = datetime.datetime(2024, 3, 28, 21, 0)
        self.assertEqual(nextBizDay(trade), datetime.datetime(2024, 4, 1, 21, 0))

    def test_monday_to_tuesday(self):
        mon = datetime.date(2024, 6, 3)  # Monday, no holiday
        self.assertEqual(nextBizDay(mon), datetime.date(2024, 6, 4))

    def test_friday_skips_weekend(self):
        fri = datetime.date(2024, 6, 7)
        self.assertEqual(nextBizDay(fri), datetime.date(2024, 6, 10))

    def test_skips_holiday(self):
        # Dec 24 2021 is observed Christmas; nextBizDay(Dec 23) → Dec 27
        self.assertEqual(
            nextBizDay(datetime.date(2021, 12, 23)), datetime.date(2021, 12, 27)
        )

    def test_skips_holiday_and_weekend(self):
        # Good Friday 2024 is March 29 (Friday); nextBizDay(Mar 28 Thu) → Apr 1 Mon
        self.assertEqual(
            nextBizDay(datetime.date(2024, 3, 28)), datetime.date(2024, 4, 1)
        )


class SettleDateTestCase(unittest.TestCase):
    def test_datetime_skips_holiday_on_second_day(self):
        trade = datetime.datetime(2024, 3, 27, 12, 30)
        self.assertEqual(settleDate(trade, n=2), datetime.datetime(2024, 4, 1, 12, 30))

    def test_t1_default(self):
        # T+1 default: Monday → Tuesday
        mon = datetime.date(2024, 6, 3)
        self.assertEqual(settleDate(mon), datetime.date(2024, 6, 4))

    def test_t1_over_weekend(self):
        # T+1: Friday → Monday
        fri = datetime.date(2024, 6, 7)
        self.assertEqual(settleDate(fri), datetime.date(2024, 6, 10))

    def test_t2(self):
        # T+2: Monday → Wednesday
        mon = datetime.date(2024, 6, 3)
        self.assertEqual(settleDate(mon, n=2), datetime.date(2024, 6, 5))

    def test_t2_over_weekend(self):
        # T+2: Thursday → Monday
        thu = datetime.date(2024, 6, 6)
        self.assertEqual(settleDate(thu, n=2), datetime.date(2024, 6, 10))

    def test_t2_over_holiday(self):
        # T+2 from Wed Mar 27 2024, skipping Good Friday Mar 29: Wed→Thu→Mon
        self.assertEqual(
            settleDate(datetime.date(2024, 3, 27), n=2), datetime.date(2024, 4, 1)
        )

    def test_columbus_day_is_not_a_settlement_date(self):
        # The T+3 schedule for Columbus Day (Oct 8) 2001, from NASD Notice to
        # Members 01-62: https://www.finra.org/rules-guidance/notices/01-62
        schedule = {2: 5, 3: 9, 4: 10, 5: 11, 8: 11, 9: 12}
        for trade, settle in schedule.items():
            with self.subTest(trade=trade):
                self.assertEqual(
                    settleDate(datetime.date(2001, 10, trade), n=3),
                    datetime.date(2001, 10, settle),
                )

    def test_veterans_day_is_not_a_settlement_date(self):
        # Wednesday Nov 11 2026: trades of Tuesday and Wednesday settle Thursday
        thu = datetime.date(2026, 11, 12)
        self.assertEqual(settleDate(datetime.date(2026, 11, 10)), thu)
        self.assertEqual(settleDate(datetime.date(2026, 11, 11)), thu)

    def test_veterans_day_on_a_weekend(self):
        # Nov 11 2018 is a Sunday, so the banks are closed on Monday
        self.assertEqual(
            settleDate(datetime.date(2018, 11, 9)), datetime.date(2018, 11, 13)
        )
        # Nov 11 2023 is a Saturday, so they are open on Friday
        self.assertEqual(
            settleDate(datetime.date(2023, 11, 9)), datetime.date(2023, 11, 10)
        )

    def test_bank_holiday_uses_new_york_date(self):
        # 2026-11-11 01:30 UTC is 20:30 ET on Tuesday the 10th
        trade = datetime.datetime(2026, 11, 11, 1, 30, tzinfo=UTC)
        self.assertEqual(
            settleDate(trade), datetime.datetime(2026, 11, 13, 1, 30, tzinfo=UTC)
        )

    def test_nyse_is_open_on_bank_holidays(self):
        self.assertEqual(
            nextBizDay(datetime.date(2026, 11, 10)), datetime.date(2026, 11, 11)
        )


class UtcTestCase(unittest.TestCase):
    @property
    def datetime(self):
        return datetime.datetime.now()

    def testUTC(self):
        self.assertIs(ofxtools.utils.UTC, UTC)
        self.assertEqual(ofxtools.utils.UTC.tzname(self.datetime), "UTC")
        self.assertEqual(
            ofxtools.utils.UTC.utcoffset(self.datetime), datetime.timedelta(0)
        )


class WarnCallerTestCase(unittest.TestCase):
    """Warnings are attributed to the caller's code, not to ofxtools'"""

    def testFromEtree(self):
        # Raised several calls deep, parsing a nested aggregate
        root = ET.fromstring(
            "<STMTENDRQ><BANKACCTFROM><BANKID>1</BANKID><ACCTID>2</ACCTID>"
            "<ACCTTYPE>CHECKING</ACCTTYPE><FAKE>x</FAKE></BANKACCTFROM>"
            "</STMTENDRQ>"
        )
        with self.assertWarns(UnknownTagWarning) as cm:
            Aggregate.from_etree(root)
        self.assertEqual(cm.filename, __file__)

    def testElementLength(self):
        with self.assertWarns(OFXTypeWarning) as cm:
            NagString(2).convert("too long")
        self.assertEqual(cm.filename, __file__)

    def testCalledFromOutside(self):
        with self.assertWarns(UserWarning) as cm:
            ofxtools.utils.warn_caller("message", UserWarning)
        self.assertEqual(cm.filename, __file__)


if __name__ == "__main__":
    unittest.main()
