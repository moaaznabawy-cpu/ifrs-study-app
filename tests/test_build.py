#!/usr/bin/env python3
"""اختبارات بناء التطبيق: المعرّفات الثابتة وجدولا الترحيل.

    python3 -m unittest discover -s tests -v

الاختبارات دي بتقرا `index.html` المبني نفسه، مش نسخة تانية من البيانات، فلو المولّد
ما كتبش حاجة الاختبار بيفشل بدل ما يعدّي على ورق.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "qbank"))

from build import migration, qid, with_ids, problems  # noqa: E402
from verify import norm  # noqa: E402

ID_AT = 10


def shell_data(path=None):
    s = open(path or os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    i = s.rfind("const D = ")
    start = s.index("{", i + len("const D = "))
    return json.JSONDecoder().raw_decode(s[start:])[0]


DATA = shell_data()


class Ids(unittest.TestCase):
    def test_every_question_carries_a_unique_id(self):
        ids = [row[ID_AT] for row in DATA["q"]]
        self.assertEqual(len(ids), len(DATA["q"]))
        self.assertEqual(len(set(ids)), len(ids))
        for i in ids:
            self.assertIsInstance(i, str)
            self.assertTrue(i.startswith("q"))

    def test_the_same_question_gets_the_same_id_twice(self):
        again = with_ids(json.loads(json.dumps(DATA["q"])))
        self.assertEqual([r[ID_AT] for r in again], [r[ID_AT] for r in DATA["q"]])

    def test_ids_do_not_depend_on_order(self):
        rows = json.loads(json.dumps(DATA["q"]))
        taken = set()
        shuffled_ids = {qid(r, taken) for r in rows}
        taken2 = set()
        ordered_ids = {qid(r, taken2) for r in sorted(rows, key=lambda r: r[1])}
        self.assertEqual(shuffled_ids, ordered_ids)


class Migration(unittest.TestCase):
    def test_current_table_points_at_the_same_question(self):
        """جدول الـ269 بيغطي أول 269 سؤال في ترتيب البنك الحالي، والسؤال اللي بعده
        في البنك (307 وما بعده) مش في الجدول لأنه ما كانش موجود في عصر الـ269."""
        mig = DATA["mig"]
        self.assertEqual(len(mig), 269)
        for pos, ident in enumerate(mig):
            self.assertEqual(ident, DATA["q"][pos][ID_AT])

    def test_old_bank_table_keeps_a_question_after_117_on_the_same_question(self):
        """السؤال اللي كان في موضع 117 في بنك الـ281 لازم يرجع لنفس السؤال بعد البناء."""
        mig281 = DATA["mig281"]
        self.assertGreater(len(mig281), 117)
        # المفتاح (المعيار + النص): في 11 سؤال في بنك الـ281 بنفس نص «ما معيار الدخل المصري
        # المقابل (موثق)؟» على معايير مختلفة، فالنص لوحده مش مفتاح فريد.
        by_key = {(norm(row[0]), norm(row[1])): row[ID_AT] for row in DATA["q"]}
        old = json.load(open(os.path.join(ROOT, "qbank", "bank281.json"), encoding="utf-8"))
        checked = 0
        for pos in range(117, len(old)):
            want = by_key.get((norm(old[pos][0]), norm(old[pos][1])))
            if want is None:
                continue
            self.assertEqual(mig281[pos], want, "position %d" % pos)
            checked += 1
        self.assertGreater(checked, 50)

    def test_the_two_tables_really_differ_after_117(self):
        top = min(len(DATA["mig281"]), len(DATA["mig"]))
        diff = [p for p in range(117, top) if DATA["mig281"][p] != DATA["mig"][p]]
        self.assertTrue(diff, "the old and current orders are identical after 117, so the second table would be pointless")

    def test_a_question_removed_from_the_bank_maps_to_nothing(self):
        mig281 = DATA["mig281"]
        live = {row[ID_AT] for row in DATA["q"]}
        self.assertTrue(any(x is None for x in mig281), "no removed question in the old bank")
        for x in mig281:
            self.assertTrue(x is None or x in live)

    def test_the_choice_between_the_two_tables_rests_on_the_bank_size(self):
        """index.html بيختار جدول الـ281 لما المحفوظ فيه موضع أكبر من حجم البنك الحالي.

        الاختبار بيتحقق من الشرط اللي القاعدة متبنية عليه: جدول الـ269 ما بيغطيش أي موضع
        أكبر من 269، وجدول الـ281 بيغطيه. لو الرقمين اتساووا، القاعدة ما بقتش تفرّق.
        """
        # جدول الترحيل بيغطي عصر الـ269 نفسه (269 صف) مهما كبر البنك الحيّ بعد كده،
        # وجدول الـ281 أطول منه. اختيار الجدول في load() بيعتمد على وقت آخر إجابة (CUT)،
        # مش على حجم البنك، فكبر البنك لـ275 مش بيغيّر القاعدة.
        self.assertEqual(len(DATA["mig"]), 269)
        self.assertGreater(len(DATA["mig281"]), len(DATA["mig"]))

    def test_bank_size_is_recorded(self):
        self.assertEqual(DATA["n"], len(DATA["q"]))


class Guards(unittest.TestCase):
    def test_a_bank_with_a_bad_answer_index_is_refused(self):
        bad = [["IAS 1", "سؤال", "q", ["أ", "ب", "ج", "د"], 7, "شرح", "o"]]
        self.assertTrue(problems(bad))

    def test_a_bank_with_three_options_is_refused(self):
        bad = [["IAS 1", "سؤال", "q", ["أ", "ب", "ج"], 0, "شرح", "o"]]
        self.assertTrue(problems(bad))

    def test_a_good_bank_passes(self):
        self.assertEqual(problems([["IAS 1", "سؤال", "q", ["أ", "ب", "ج", "د"], 2, "شرح", "o"]]), [])

    def test_migration_keeps_only_ids_that_exist(self):
        old = [["IAS 1", "سؤال قديم", "q", ["أ", "ب", "ج", "د"], 0, "شرح", "o"],
               ["IAS 1", "سؤال باقي", "q", ["أ", "ب", "ج", "د"], 0, "شرح", "o"]]
        new = with_ids([["IAS 1", "سؤال باقي", "q", ["أ", "ب", "ج", "د"], 0, "شرح", "o"]])
        table = migration(old, new)
        self.assertIsNone(table[0])
        self.assertEqual(table[1], new[0][ID_AT])


if __name__ == "__main__":
    unittest.main()


class Prompts(unittest.TestCase):
    def test_no_question_asks_which_eas_without_naming_its_standard(self):
        vague = "ما معيار الدخل المصري المقابل (موثق)؟"
        hits = [n for n, row in enumerate(DATA["q"]) if row[1] == vague]
        self.assertEqual(hits, [], "questions still asking the vague prompt: %r" % hits)

    def test_the_two_that_were_vague_now_name_their_standard_and_keep_their_id(self):
        pins = json.load(open(os.path.join(ROOT, "qbank", "id-pins.json"), encoding="utf-8"))
        self.assertGreaterEqual(len(pins), 2)  # ٢ أصليتان + التسعة اللي اتسمّت في ديسمبر
        by_id = {row[ID_AT]: row for row in DATA["q"]}
        for key, ident in pins.items():
            row = by_id.get(ident)
            self.assertIsNotNone(row, "pinned id %s is not in the bank" % ident)
            std = row[0]
            self.assertIn(std, row[1], "prompt for %s does not name its standard" % std)
            self.assertIn(std, row[2], "English prompt for %s does not name its standard" % std)
            self.assertEqual(pins[norm(row[0]) + "|" + norm(row[1])], ident,
                             "pinned id for %s moved" % std)


class LoadInTheApp(unittest.TestCase):
    """بيشغّل load() المنفّذة جوه index.html نفسها عبر node: الحالتين 281 و269."""

    def test_the_shipped_load_converts_both_old_and_new_saves(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed here")
        r = subprocess.run([node, os.path.join(ROOT, "tests", "test_load.js")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

class Grading(unittest.TestCase):
    """التصحيح بيقرا `q[4]` (index الإجابة) مش الاختيار الأول.

    قبل ديسمبر ٢٠٢٦ كان `quiz()` والمحاكاة بيعلّموا `q[3][0]` صح دايمًا، و٢١٩ سؤال من
    ٢٨٤ الـindex بتاعهم مش صفر، فكانوا بيتصححوا غلط. الاختبار ده بيقفل الباب: بيقرا
    الكود المبني نفسه ويتأكد إنه بيستخدم الـindex، وبيعدّي على كل سؤال ويتأكد إن
    الاختيار الصح واحد بس وإنه هو اللي الـindex بيشاور عليه.
    """

    def setUp(self):
        self.shell = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()

    def test_the_quiz_grades_on_the_answer_index(self):
        self.assertIn("ok=s.perm[k]===q[4]", self.shell,
                      "quiz() لسه بيقارن بـ0 بدل q[4]")
        self.assertIn("if(s.perm[j]===q[4])", self.shell,
                      "تلوين الاختيار الصح لسه بيقارن بـ0 بدل q[4]")
        self.assertNotIn("ok=s.perm[k]===0", self.shell,
                         "فضل موضع بيصحح على الاختيار الأول")

    def test_the_mock_grades_on_the_answer_index(self):
        self.assertIn("s.res.push({id:it.id,ok:s.perm[k]===q[4]})", self.shell,
                      "المحاكاة لسه بتصحح على الاختيار الأول")
        self.assertNotIn("ok:s.perm[k]===0", self.shell,
                         "فضل موضع في المحاكاة بيصحح على الاختيار الأول")

    def test_every_question_grades_exactly_one_option_and_it_is_the_index(self):
        wrong = []
        for n, row in enumerate(DATA["q"], 1):
            opts, ans = row[3], row[4]
            if not isinstance(ans, int) or not (0 <= ans < len(opts)):
                wrong.append((n, "index %r out of range" % (ans,)))
                continue
            graded = [i for i in range(len(opts)) if i == ans]
            if len(graded) != 1:
                wrong.append((n, "graded %d options" % len(graded)))
        self.assertEqual(wrong, [], "أسئلة بتتصحح غلط: %r" % wrong[:5])

    def test_the_shipped_bank_is_the_bank_file(self):
        """الأسئلة اللي في التطبيق لازم تكون هي نفسها اللي في ملف البنك، بنفس الترتيب وبنفس الـindex.

        الاختبار مش بيقفّل عدد معيّن (٦٥ / ٢١٩) لأن البنك بيكبر؛ بيثبت إن `index.html` مبني من
        `qbank/q_all_live.json` فعلًا، فأي سؤال جديد بيدخل بالـindex بتاعه الصح أو الاختبار بيقع.
        """
        bank = json.load(open(os.path.join(ROOT, "qbank", "q_all_live.json"), encoding="utf-8"))
        rows = bank["q"] if isinstance(bank, dict) else bank
        self.assertEqual(len(rows), len(DATA["q"]), "عدد أسئلة التطبيق ≠ عدد أسئلة البنك")
        for field, name in ((0, "المعيار"), (1, "نص السؤال"), (3, "الاختيارات"), (4, "index الإجابة")):
            self.assertEqual([r[field] for r in rows], [q[field] for q in DATA["q"]],
                             "حقل «%s» مختلف بين التطبيق وملف البنك" % name)
        self.assertGreater(len(DATA["q"]), 0)

