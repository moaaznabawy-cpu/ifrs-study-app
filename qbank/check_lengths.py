#!/usr/bin/env python3
"""فحص أطوال الاختيارات: نسبة الأسئلة اللي الإجابة الصح فيها هي الاختيار الأطول.

الطالب بيقدر يخمّن الإجابة من طولها لو الاختيار الصح دايمًا أطول واحد، فالفحص ده
بيقيس النسبة على البنك كله وبيفشل لو عدّت الحد.

    python3 qbank/check_lengths.py qbank/q_all_live.json [--max 35]
"""
import json
import sys


def load(path):
    if not path.endswith('.json'):
        sys.path.insert(0, __file__.rsplit('/', 1)[0])
        from verify import load as load_any
        return load_any(path)
    q = json.load(open(path, encoding='utf-8'))
    return q if isinstance(q, list) else q['q']


def stats(questions):
    total = 0
    longest = []
    for i, x in enumerate(questions, 1):
        ans, opts = x[4], x[3]
        if not isinstance(ans, int) or not (0 <= ans < len(opts)):
            continue
        total += 1
        lens = [len(o) for o in opts]
        top = max(lens)
        if lens[ans] == top and lens.count(top) == 1:
            longest.append((i, x[0], str(x[1])[:45], lens[ans], top))
    pct = (100.0 * len(longest) / total) if total else 0.0
    return total, longest, pct


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    path = args[0] if args else 'qbank/q_all_live.json'
    limit = 35.0
    for a in sys.argv[1:]:
        if a.startswith('--max'):
            limit = float(a.split('=', 1)[1]) if '=' in a else 35.0
    total, longest, pct = stats(load(path))
    print('questions: %d' % total)
    print('correct answer is the longest: %d (%.1f%%)' % (len(longest), pct))
    print('target: <= %.0f%%' % limit)
    for row in longest[:10]:
        print('  #%d %s | %s | len=%d max=%d' % row)
    if pct > limit:
        print('FAIL: %d of %d questions can be guessed by length' % (len(longest), total))
        return 1
    print('pass: length does not give the answer away')
    return 0


if __name__ == '__main__':
    sys.exit(main())
