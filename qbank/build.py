#!/usr/bin/env python3
"""بناء التطبيق من بنك أسئلة: JSON يدخل، index.html يخرج.

الشكل اللي بيقراه هو نفس شكل بنك التطبيق: قائمة، كل سؤال فيها قائمة
[كود المعيار، السؤال بالعربي، السؤال بالإنجليزي، أربعة اختيارات، رقم الإجابة، الشرح، وسم، (رقم الفقرة)، (اختيارات وشرح بالإنجليزي)].

    python3 qbank/build.py --bank q_all_live.json --shell index.html --out index.html
    python3 qbank/build.py --held held.json --bank q_all_live.json --shell index.html --out index.html
    python3 qbank/build.py --bank q_all_live.json --old-bank bank281.json --shell index.html --out index.html
    python3 qbank/build.py --extract index.html --out bank.json

قواعد صارمة:
  * يعدّ الأسئلة اللي قراها من الملف ويطبع الرقم؛ لو ما قدرش يعدّها ما بيكتبش حاجة؛
  * بيرفض يكتب أي بنك فيه سؤال محجوز، ويطبع رقمه وسببه؛
  * ما بيلمسش أي حاجة غير كتلة البيانات `const D = {...}`: الهيكل والخطوط والمسارات زي ما هي.

بيخرج بكود 0 عند النجاح، و2 عند الرفض، و1 عند خطأ في المدخلات.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from verify import norm  # noqa: E402

DATA_START = "const D = "
MIN_FIELDS = 7
OPTIONS = 3      # فهرس الاختيارات في صف السؤال
OPTION_COUNT = 4  # التطبيق بيعرض أربع اختيارات؛ إجابة برّه 0..3 بتطلع غلط أو مكسورة
ID_AT = 10       # العنصر الحادي عشر: معرّف ثابت للسؤال


def parse_shell(html):
    """(قبل، قاموس البيانات، بعد) — البيانات هي آخر `const D = {...}` في الملف."""
    i = html.rfind(DATA_START)
    if i < 0:
        raise SystemExit("no `const D = {...}` block found in the shell")
    start = html.index("{", i + len(DATA_START))
    depth = 0
    in_str = False
    esc = False
    for k in range(start, len(html)):
        ch = html[k]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                end = k + 1
                break
    else:
        raise SystemExit("the `const D` block never closes")
    data = json.loads(html[start:end])
    return html[:start], data, html[end:]


def render_shell(before, data, after):
    return before + json.dumps(data, ensure_ascii=False) + after


def extract(path):
    html = open(path, encoding="utf-8").read()
    _, data, _ = parse_shell(html)
    return data["q"]


def qid(row, taken):
    """معرّف ثابت للسؤال من (المعيار + نص السؤال): ما بيتغيّرش لو البنك اترتّب تاني."""
    base = "q" + hashlib.sha1((norm(row[0]) + "|" + norm(row[1])).encode("utf-8")).hexdigest()[:10]
    if base not in taken:
        return base
    n = 2
    while "%s-%d" % (base, n) in taken:
        n += 1
    return "%s-%d" % (base, n)


PINS_PATH = os.path.join(HERE, "id-pins.json")


def load_pins():
    """معرّفات مثبّتة: سؤال اتغيّر نصه ومعرّفه لازم يفضل زي ما هو عشان تقدّم المحفوظ."""
    if not os.path.isfile(PINS_PATH):
        return {}
    with open(PINS_PATH, encoding="utf-8") as fh:
        return json.load(fh)


def with_ids(bank):
    """كل سؤال بياخد معرّف في العنصر الحادي عشر؛ الصفوف الأقصر بتتملي null قبله."""
    taken = set()
    pins = load_pins()
    out = []
    for row in bank:
        r = list(row)
        while len(r) < ID_AT:
            r.append(None)
        if len(r) == ID_AT:
            r.append(None)
        r[ID_AT] = pins.get(norm(r[0]) + "|" + norm(r[1])) or qid(r, taken)
        taken.add(r[ID_AT])
        out.append(r)
    return out


def migration(old, new):
    """جدول للمرة الواحدة: موضع السؤال القديم -> معرّفه، عشان التقدّم المحفوظ بالرقم يتحوّل.

    لو معرّف قديم مش موجود في البنك الجديد (سؤال اتشال، أو نسخة مكرّرة انطوت)،
    بنجرّب المعرّف الأساسي من غير لاحقة التكرار قبل ما نسيب الخانة فاضية.
    """
    old_ids = [r[ID_AT] for r in with_ids(old)] if old else []
    new_ids = set(r[ID_AT] for r in new)
    table = []
    for i in old_ids:
        if i in new_ids:
            table.append(i)
            continue
        base = re.sub(r"-\d+$", "", i)
        table.append(base if base in new_ids else None)
    return table


def problems(bank):
    """كل اللي بيمنع الكتابة، برقم السؤال وسببه."""
    out = []
    if not isinstance(bank, list):
        return ["the bank is %s, not a list of questions" % type(bank).__name__]
    if not bank:
        return ["the bank is empty"]
    for n, row in enumerate(bank, 1):
        if not isinstance(row, list):
            out.append("question %d is %s, not a row" % (n, type(row).__name__))
            continue
        if len(row) < MIN_FIELDS:
            out.append("question %d has %d fields, fewer than %d" % (n, len(row), MIN_FIELDS))
            continue
        opts, ans = row[OPTIONS], row[4]
        where = "question %d (%s: %s)" % (n, row[0], str(row[1])[:60])
        if not isinstance(opts, list) or len(opts) != OPTION_COUNT:
            out.append("%s has %s options, the app renders %d"
                       % (where, len(opts) if isinstance(opts, list) else "no", OPTION_COUNT))
        elif not isinstance(ans, int) or not (0 <= ans < OPTION_COUNT):
            out.append("%s has answer index %r, outside 0..%d" % (where, ans, OPTION_COUNT - 1))
    return out


def held_conflicts(bank, held):
    """(رقم السؤال في البنك، السؤال المحجوز) لكل سؤال محجوز لسه موجود في البنك."""
    by_stem = {}
    for n, row in enumerate(bank, 1):
        if isinstance(row, list) and len(row) > 1:
            by_stem.setdefault(norm(row[1]), n)
    hits = []
    for h in held:
        n = by_stem.get(norm(h.get("ar", "")))
        if n is not None:
            hits.append((n, h))
    return hits


def delta(old, new):
    """(اللي اتشال، اللي اتضاف، اللي فضل) بمقارنة نص السؤال العربي."""
    a = [norm(r[1]) for r in old if isinstance(r, list) and len(r) > 1]
    b = [norm(r[1]) for r in new if isinstance(r, list) and len(r) > 1]
    sa, sb = set(a), set(b)
    return len(sa - sb), len(sb - sa), len(sa & sb)


def main(argv=None):
    ap = argparse.ArgumentParser(description="bank JSON in, index.html out")
    ap.add_argument("--bank", help="ملف بنك الأسئلة (JSON)")
    ap.add_argument("--held", help="ملف الأسئلة المحجوزة (JSON) — البناء بيرفض وجودها")
    ap.add_argument("--shell", default="index.html", help="التطبيق اللي هيتبني عليه (افتراضي index.html)")
    ap.add_argument("--out", required=True, help="الملف الناتج")
    ap.add_argument("--old-bank", help="بنك قديم (281) عشان يتكتب جدول ترحيل تاني لمواضعه")
    ap.add_argument("--extract", metavar="HTML", help="اسحب البنك المدمج من ملف تطبيق واكتبه JSON")
    args = ap.parse_args(argv)

    if args.extract:
        bank = extract(args.extract)
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(bank, fh, ensure_ascii=False, indent=1)
        print("read %d questions from %s" % (len(bank), args.extract))
        print("wrote %s" % args.out)
        return 0

    if not args.bank:
        ap.error("--bank or --extract is required")

    with open(args.bank, encoding="utf-8") as fh:
        bank = json.load(fh)
    if not isinstance(bank, list):
        print("could not measure a question count in %s: it holds a %s, not a list of questions"
              % (args.bank, type(bank).__name__))
        return 2
    print("read %d questions from %s" % (len(bank), args.bank))

    bad = problems(bank)
    if bad:
        print("refusing: %d problems in the bank" % len(bad))
        for b in bad[:20]:
            print("  " + b)
        return 2

    if args.held:
        held = json.load(open(args.held, encoding="utf-8"))
        hits = held_conflicts(bank, held)
        print("held questions checked: %d, still in the bank: %d" % (len(held), len(hits)))
        if hits:
            print("refusing: the bank still serves held questions")
            for n, h in hits:
                print("  question %d = held #%s (%s): %s" % (n, h.get("i"), h.get("std"), h.get("why", "")))
            return 2

    html = open(args.shell, encoding="utf-8").read()
    before, data, after = parse_shell(html)
    old = data.get("q", [])
    bank = with_ids(bank)
    data["q"] = bank
    # جدول الترحيل بيتحسب مرة واحدة من ترتيب التطبيق اللي كان بيخزّن التقدّم بالرقم،
    # وأي بناء بعده بيحافظ على نفس الجدول بدل ما يعيد حسابه من الترتيب الجديد.
    if not data.get("mig"):
        data["mig"] = migration(old, bank)
    # ترتيب أقدم (281 سؤالًا) كان بيخزّن التقدّم بمواضعه، والمواضع من 117 اتغيّرت بعده،
    # فمحفوظاته محتاجة جدول تاني. الجدولان بيتكتبوا مع بعض، وindex.html بيختار بينهم.
    if args.old_bank and not data.get("mig281"):
        old281 = json.load(open(args.old_bank, encoding="utf-8"))
        data["mig281"] = migration(old281, bank)
    data["n"] = len(bank)
    out = render_shell(before, data, after)

    removed, added, kept = delta(old, bank)
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write(out)
    print("shell questions: %d, bank questions: %d" % (len(old), len(bank)))
    ids = set(r[ID_AT] for r in bank)
    print("stable ids: %d, migration rows: %d, of them still in the bank: %d"
          % (len(bank), len(data["mig"]), sum(1 for x in data["mig"] if x in ids)))
    if data.get("mig281"):
        print("old-bank migration rows: %d, of them still in the bank: %d"
              % (len(data["mig281"]), sum(1 for x in data["mig281"] if x in ids)))
    print("kept %d, added %d, removed %d" % (kept, added, removed))
    print("wrote %s (%d bytes, identical to the shell: %s)"
          % (args.out, len(out.encode()), "yes" if out == html else "no"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
