#!/usr/bin/env python3
"""فحص بنك الأسئلة: كل إجابة مخزّنة يجب أن تكون داخل نطاق الخيارات وأن يدعمها الشرح.

يعمل على ملف JSON للبنك أو على ملف التطبيق HTML مباشرة (يقرأ البيانات المدمجة).

    python3 verify.py q_all_live.json
    python3 verify.py index.html

الأسئلة التي تحمل رقم فقرة (عنصر ثامن في السؤال) مُراجَعة يدوياً، فيُكتفى لها بفحص النطاق.
يخرج بكود 0 عند النجاح، و1 عند أي مخالفة.
"""
import json
import re
import sys
import unicodedata

PREFIX = ('وال', 'بال', 'كال', 'فال', 'ال', 'و', 'ب', 'ل', 'ف')


def norm(s):
    s = unicodedata.normalize('NFKC', str(s))
    s = s.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789'))
    s = re.sub(r'[^\w\s\u0600-\u06FF]', ' ', s)
    return re.sub(r'\s+', ' ', s).strip().lower()


def stem(w):
    for p in PREFIX:
        if w.startswith(p) and len(w) - len(p) >= 3:
            w = w[len(p):]
            break
    for suf in ('ات', 'ون', 'ين', 'ها', 'هم', 'ة', 'ه', 'ي'):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            w = w[: -len(suf)]
            break
    return w


def toks(s):
    return set(stem(t) for t in norm(s).split() if len(t) > 1)


def nums(s):
    s = str(s).translate(str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')).replace(',', '')
    return set(round(float(x), 4) for x in re.findall(r'\d+(?:\.\d+)?', s))


def score(opts, exp):
    et, en = toks(exp), nums(exp)
    out = []
    for o in opts:
        ot = toks(o)
        cover = len(ot & et) / max(1, len(ot))
        bonus = 1.0 if (nums(o) and nums(o) & en) else 0.0
        out.append(cover + bonus)
    return out


def extract_object(html):
    """نص اول كائن JSON بعد `const X =` مهما كان ترتيب مفاتيحه (مش شرط يبدا بـ"std")."""
    m = re.search(r'(?:const|var|let)\s+\w+\s*=\s*\{', html)
    if not m:
        return None
    start = m.end() - 1
    depth = 0
    i = start
    quote = None
    n = len(html)
    while i < n:
        ch = html[i]
        if quote:
            if ch == '\\':
                i += 2
                continue
            if ch == quote:
                quote = None
        elif ch in ('"', "'"):
            quote = ch
        elif ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0:
                return html[start:i + 1]
        i += 1
    return None


def load(path):
    if path.endswith('.json'):
        return json.load(open(path, encoding='utf-8'))
    html = open(path, encoding='utf-8').read()
    obj = extract_object(html)
    if obj is None:
        raise SystemExit('no question data found in the HTML')
    return json.loads(obj)['q']


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else 'q_all_live.json'
    q = load(path)
    bad_range, bad_answer = [], []
    for i, x in enumerate(q, 1):
        ans, opts, exp = x[4], x[3], str(x[5])
        if not isinstance(ans, int) or not (0 <= ans < len(opts)):
            bad_range.append((i, x[0], str(x[1])[:50], ans, len(opts)))
            continue
        # إذا كان للسؤال خيارات إنجليزية، يجب أن تطابق العربية في العدد (رقم إجابة واحد للغتين)
        en = None
        if len(x) >= 10 and isinstance(x[7], str):
            en = x[8]
        elif len(x) >= 8 and isinstance(x[7], dict) and x[7].get('en_options'):
            en = x[7]['en_options']
        if en is not None and len(en) != len(opts):
            bad_answer.append((i, x[0], str(x[1])[:50], 'EN/AR option count', len(en), len(opts), ''))
        if isinstance(x[7] if len(x) > 7 else None, str):  # مُراجَع يدوياً وله رقم فقرة نصي
            continue
        sc = score(opts, exp)
        best = max(sc)
        if sc[ans] < best - 1e-9 and (best - sc[ans]) >= 0.2:
            bad_answer.append((i, x[0], str(x[1])[:50], ans, round(sc[ans], 2),
                               sc.index(best), round(best, 2)))
    print('checked %d questions' % len(q))
    print('out-of-range answers: %d' % len(bad_range))
    print('answers not supported by the explanation: %d' % len(bad_answer))
    for r in bad_range[:10]:
        print('  RANGE', r)
    for r in bad_answer[:10]:
        print('  ANSWER', r)
    sys.exit(1 if (bad_range or bad_answer) else 0)


if __name__ == '__main__':
    main()
