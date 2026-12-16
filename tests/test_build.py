"""Tests: the bank builder reproduces the shell exactly, and refuses what it must refuse.

    python3 -m unittest discover -s tests -v
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "qbank"))

import build  # noqa: E402

SHELL = """<!doctype html><html><body><p>app</p>
<script>
const D = {"std": [{"code": "IAS 1"}], "q": [["IAS 1", "سؤال أول", "first", ["أ", "ب", "ج", "د"], 0, "شرح", "o"]], "parts": {}, "plan": []};
const KEY='x';
</script></body></html>"""


def row(stem, answer=0):
    return ["IAS 1", stem, "en", ["أ", "ب", "ج", "د"], answer, "شرح", "o"]


class RoundTrip(unittest.TestCase):
    def test_render_puts_the_shell_back_together(self):
        before, data, after = build.parse_shell(SHELL)
        self.assertEqual(build.render_shell(before, data, after), SHELL)

    def test_same_bank_gives_the_same_bytes(self):
        _, data, _ = build.parse_shell(SHELL)
        bank = data["q"]
        before, data2, after = build.parse_shell(SHELL)
        data2["q"] = bank
        self.assertEqual(build.render_shell(before, data2, after), SHELL)

    def test_extract_reads_the_embedded_bank(self):
        with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as fh:
            fh.write(SHELL)
            path = fh.name
        try:
            self.assertEqual(len(build.extract(path)), 1)
        finally:
            os.unlink(path)


class Refusals(unittest.TestCase):
    def test_answer_outside_the_options_is_refused(self):
        bad = build.problems([row("سؤال بايظ", answer=4)])
        self.assertEqual(len(bad), 1, bad)
        self.assertIn("outside 0..3", bad[0])
        self.assertIn("answer index 4", bad[0])
        self.assertIn("IAS 1", bad[0])          # اسم السؤال ومعياره في الرسالة
        self.assertIn("سؤال بايظ", bad[0])

    def test_five_options_are_refused(self):
        bad_row = row("سؤال بخمسة اختيارات")
        bad_row[build.OPTIONS] = ["أ", "ب", "ج", "د", "هـ"]
        bad = build.problems([bad_row])
        self.assertEqual(len(bad), 1, bad)
        self.assertIn("5 options", bad[0])

    def test_short_row_is_refused(self):
        self.assertTrue(build.problems([["IAS 1", "سؤال"]]))

    def test_empty_and_non_list_banks_are_refused(self):
        self.assertTrue(build.problems([]))
        self.assertTrue(build.problems({"q": []}))

    def test_held_question_still_in_the_bank_is_refused(self):
        held = [{"i": 9, "std": "IAS 8", "ar": "سؤال محجوز", "why": "تغطية ضعيفة"}]
        self.assertEqual(build.held_conflicts([row("سؤال تاني")], held), [])
        hits = build.held_conflicts([row("سؤال تاني"), row("سؤال محجوز")], held)
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0][0], 2)
        self.assertEqual(hits[0][1]["why"], "تغطية ضعيفة")

    def test_a_bank_whose_count_cannot_be_measured_is_not_written(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as fh:
            json.dump({"not": "a bank"}, fh)
            bank_path = fh.name
        with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as fh:
            fh.write(SHELL)
            shell_path = fh.name
        out = bank_path + ".out.html"
        try:
            code = build.main(["--bank", bank_path, "--shell", shell_path, "--out", out])
            self.assertEqual(code, 2)
            self.assertFalse(os.path.exists(out))
        finally:
            for p in (bank_path, shell_path):
                os.unlink(p)


class Ids(unittest.TestCase):
    def test_every_question_gets_a_unique_id(self):
        rows = build.with_ids([row("سؤال أول"), row("سؤال تاني"), row("سؤال أول")])
        ids = [r[build.ID_AT] for r in rows]
        self.assertEqual(len(set(ids)), 3, ids)

    def test_the_same_question_keeps_its_id_when_the_order_changes(self):
        a = build.with_ids([row("أ"), row("ب")])
        b = build.with_ids([row("ب"), row("أ")])
        self.assertEqual(a[0][build.ID_AT], b[1][build.ID_AT])
        self.assertEqual(a[1][build.ID_AT], b[0][build.ID_AT])

    def test_the_same_stem_under_two_standards_gets_two_ids(self):
        one = row("ما معيار الدخل المصري المقابل (موثق)؟")
        two = list(one)
        two[0] = "IFRS 9"
        ids = [r[build.ID_AT] for r in build.with_ids([one, two])]
        self.assertNotEqual(ids[0], ids[1])

    def test_short_rows_are_padded_up_to_the_id(self):
        r = build.with_ids([row("س")])[0]
        self.assertEqual(len(r), build.ID_AT + 1)
        self.assertIsNone(r[7])
        self.assertTrue(r[build.ID_AT])

    def test_ids_are_stable_across_two_builds(self):
        self.assertEqual(build.with_ids([row("س")]), build.with_ids([row("س")]))


class Migration(unittest.TestCase):
    def test_old_positions_map_to_the_ids_that_survive(self):
        old = [row("أ"), row("ب"), row("ج")]
        new = build.with_ids([row("أ"), row("ج")])
        table = build.migration(old, new)
        self.assertEqual(table[0], new[0][build.ID_AT])
        self.assertIsNone(table[1])          # «ب» اتشال من البنك
        self.assertEqual(table[2], new[1][build.ID_AT])

    def test_empty_old_bank_gives_an_empty_table(self):
        self.assertEqual(build.migration([], build.with_ids([row("أ")])), [])


class Delta(unittest.TestCase):
    def test_counts_removed_added_and_kept(self):
        old = [row("أ"), row("ب")]
        new = [row("ب"), row("ج")]
        self.assertEqual(build.delta(old, new), (1, 1, 1))


if __name__ == "__main__":
    unittest.main()
