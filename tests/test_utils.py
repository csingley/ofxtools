"""Unit tests for ofxtools.utils"""

# stdlib imports
import datetime
import os
import unittest
import xml.etree.ElementTree as ET
from datetime import UTC

# local imports
import ofxtools.utils
from ofxtools.lib import NUMBERING_AGENCIES
from ofxtools.models.base import Aggregate, UnknownTagWarning
from ofxtools.Types import NagString, OFXTypeWarning
from ofxtools.utils import (
    NYSEcalendar,
    collapseToSingle,
    cusip2isin,
    cusip_checksum,
    findEaster,
    fixpath,
    gmt_offset,
    indent,
    isin_checksum,
    nextBizDay,
    pairwise,
    sedol2isin,
    sedol_checksum,
    settleDate,
    tostring_unclosed_elements,
    validate_cusip,
    validate_isin,
)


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
        self.assertEqual(cusip_checksum("g0176j10"), cusip_checksum("G0176J10"))
        self.assertTrue(validate_cusip("70432*aa9"))

    def test_cusip2isin_bad_character(self):
        with self.assertRaisesRegex(ValueError, "'0846-0207' is not a valid CUSIP"):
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
        self.assertEqual(isin_checksum("gb00b03mlx2"), isin_checksum("GB00B03MLX2"))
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


class SedolTestCase(unittest.TestCase):
    def test_sedol_checksum(self):
        self.assertEqual(sedol_checksum("011100"), "9")

    def test_sedol_checksum_wrong_length(self):
        with self.assertRaises(ValueError):
            sedol_checksum("01110")  # 5 chars, needs 6

    def test_sedol_checksum_vowel(self):
        with self.assertRaises(ValueError):
            sedol_checksum("A11100")  # contains vowel A

    def test_sedol_checksum_non_ascii_digit(self):
        with self.assertRaises(ValueError):
            sedol_checksum("\uff1011100")  # Full-width zero

    def test_sedol_checksum_lowercase(self):
        self.assertEqual(sedol_checksum("b03mlx"), sedol_checksum("B03MLX"))
        with self.assertRaises(ValueError):
            sedol_checksum("a11100")  # Lowercase vowel

    def test_lowercase_only_ascii(self):
        # "\ufb06".upper() is "ST", so this would be a valid base after .upper()
        self.assertFalse(validate_cusip("084670\ufb06" + cusip_checksum("084670ST")))

    def test_sedol2isin(self):
        self.assertEqual(sedol2isin("0111009"), "GB0001110096")

    def test_sedol2isin_wrong_length(self):
        with self.assertRaises(ValueError):
            sedol2isin("011100")  # 6 chars, needs 7

    def test_sedol2isin_bad_check_digit(self):
        with self.assertRaises(ValueError):
            sedol2isin("0111008")  # correct is 0111009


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
