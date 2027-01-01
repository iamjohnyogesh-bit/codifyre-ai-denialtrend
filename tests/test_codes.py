"""Reference tables."""

from __future__ import annotations

import unittest

from denialtrend import codes


class CarcTests(unittest.TestCase):
    def test_common_codes_are_present(self):
        for code in ("1", "2", "16", "18", "24", "45", "50", "96", "197"):
            self.assertIsNotNone(codes.carc_reason(code), code)

    def test_reason_text_is_not_empty(self):
        for code, reason in codes.CARC_REASONS.items():
            self.assertTrue(reason.strip(), code)
            self.assertTrue(code.isdigit(), code)

    def test_lookup_ignores_case_and_space(self):
        self.assertEqual(codes.carc_reason(" 45 "), codes.CARC_REASONS["45"])

    def test_unknown_code_is_none(self):
        self.assertIsNone(codes.carc_reason("999"))
        self.assertIsNone(codes.carc_reason(""))

    def test_list_is_a_working_subset_not_the_whole_set(self):
        self.assertGreaterEqual(codes.KNOWN_CARC_COUNT, 40)
        self.assertLess(codes.KNOWN_CARC_COUNT, 400)


class GroupTests(unittest.TestCase):
    def test_four_group_codes(self):
        self.assertEqual(sorted(codes.GROUP_CODES), ["CO", "OA", "PI", "PR"])

    def test_labels(self):
        self.assertEqual(codes.group_label("CO"), "Contractual obligation")
        self.assertIsNone(codes.group_label("ZZ"))

    def test_known_group(self):
        self.assertTrue(codes.is_known_group("pr"))
        self.assertFalse(codes.is_known_group("xx"))
        self.assertFalse(codes.is_known_group(""))

    def test_all_group_codes_sorted(self):
        listed = codes.all_group_codes()
        self.assertEqual(listed, sorted(listed))


if __name__ == "__main__":
    unittest.main()
