#!/usr/bin/env python3
"""Mولّد خريطة منهج DipIFR: يقرأ بنك الأسئلة من index.html في جذر الريبو،
ويكتب syllabus-map.json و syllabus-map.html، ويطبع الـPDF على A4 إن وُجد Chrome.

التشغيل:  python3 syllabus/mk_map.py
مفيش أي مسار مطلق: كل الملفات نسبية لمكان السكربت.
"""
import json, collections, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
INDEX = REPO / 'index.html'


def load_bank(path=INDEX):
    """بنك الأسئلة: كائن D داخل index.html (JSON صالح). نستخرج q منه."""
    src = path.read_text(encoding='utf-8')
    marker = 'const D = '
    if marker not in src:
        sys.exit(f'مفيش "{marker}" في {path}')
    i = src.index(marker) + len(marker)
    depth = 0
    in_str = False
    esc = False
    start = None
    end = None
    for k in range(i, len(src)):
        c = src[k]
        if in_str:
            if esc:
                esc = False
            elif c == '\\':
                esc = True
            elif c == '"':
                in_str = False
        else:
            if c == '"':
                in_str = True
            elif c == '{':
                if start is None:
                    start = k
                depth += 1
            elif c == '}':
                depth -= 1
                if depth == 0:
                    end = k + 1
                    break
    if start is None or end is None:
        sys.exit(f'مقدرتش أحدد كائن D في {path}')
    return json.loads(src[start:end])['q']


q = load_bank()
cnt = collections.Counter(x[0] for x in q)
total = len(q)

# standard -> (area, topic label, status)
# status: named | wider | unnamed | excluded
M = {
 'Conceptual Framework': ('A', '1(c) الإطار المفاهيمي', 'named'),
 'IFRS 15': ('B', '1 الإيراد', 'named'),
 'IAS 16': ('B', '2 الأصول الثابتة', 'named'),
 'IAS 23': ('B', '2(b) رسملة تكاليف الاقتراض', 'named'),
 'IAS 36': ('B', '3 اضمحلال القيمة', 'named'),
 'IFRS 16': ('B', '4 عقود الإيجار', 'named'),
 'IAS 38': ('B', '5 الأصول غير الملموسة والشهرة', 'named'),
 'IAS 2': ('B', '6 المخزون', 'named'),
 'IFRS 9': ('B', '7 الأدوات المالية', 'named'),
 'IFRS 7': ('B', '7 الأدوات المالية (إفصاح)', 'named'),
 'IAS 32': ('B', '7 الأدوات المالية (عرض)', 'named'),
 'IAS 37': ('B', '8 المخصصات والأصول والالتزامات المحتملة', 'named'),
 'IAS 19': ('B', '9 مزايا العاملين', 'named'),
 'IAS 12': ('B', '10 الضريبة في القوائم المالية', 'named'),
 'IAS 21': ('B', '11 آثار تغير أسعار الصرف', 'named'),
 'IAS 41': ('B', '12 الزراعة', 'named'),
 'IFRS 2': ('B', '13 المدفوعات المبنية على الأسهم', 'named'),
 'IFRS 6': ('B', '14 التنقيب والتقييم', 'named'),
 'IFRS 13': ('B', '15 القياس بالقيمة العادلة', 'named'),
 'IAS 1': ('C', '1 عرض القوائم المالية', 'named'),
 'IFRS 18': ('C', '1 العرض (يحل محل IAS 1 من 2027)', 'named'),
 'IAS 33': ('C', '2 ربحية السهم', 'named'),
 'IAS 10': ('C', '3 الأحداث بعد فترة التقرير', 'named'),
 'IAS 8': ('C', '4 السياسات والتقديرات والأخطاء', 'named'),
 'IAS 24': ('C', '5 إفصاحات الأطراف ذوي العلاقة', 'named'),
 'IFRS 8': ('C', '6 القطاعات التشغيلية', 'named'),
 'IFRS 19': ('C', '8 تابعة بلا مساءلة عامة', 'named'),
 'IFRS 10': ('D', '1 القوائم المجمعة', 'named'),
 'IFRS 3': ('D', '2-3 تعديلات ما بين الشركات والقيمة العادلة', 'named'),
 'IAS 28': ('D', '4 الشقيقة والترتيبات المشتركة', 'named'),
 'IFRS 11': ('D', '4 الشقيقة والترتيبات المشتركة', 'named'),
 'IFRS 12': ('D', '1 إفصاحات الحصص في منشآت أخرى', 'wider'),
 'IFRS 5': ('C', '1 ضمن العرض (غير مسمّى)', 'unnamed'),
 'IAS 7': ('-', 'مستبعد صريحاً: إعداد قائمة التدفقات النقدية', 'excluded'),
 'IAS 29': ('-', 'مستبعد صريحاً: الاقتصاديات شديدة التضخم', 'excluded'),
 'IAS 34': ('-', 'مستبعد صريحاً: القوائم الدورية', 'excluded'),
 'IFRS 17': ('-', 'مستبعد صريحاً: محاسبة منشآت التأمين', 'excluded'),
 'IAS 20': ('-', 'غير مسمّى في بنود المنهج', 'unnamed'),
 'IAS 26': ('-', 'غير مسمّى في بنود المنهج', 'unnamed'),
 'IAS 27': ('-', 'غير مسمّى في بنود المنهج', 'unnamed'),
 'IAS 40': ('-', 'غير مسمّى في بنود المنهج', 'unnamed'),
 'IFRS 1': ('-', 'غير مسمّى في بنود المنهج', 'unnamed'),
 'IFRS 14': ('-', 'غير مسمّى في بنود المنهج', 'unnamed'),
}
missing = [k for k in cnt if k not in M]
assert not missing, missing
assert set(M) == set(cnt), (set(M) - set(cnt), set(cnt) - set(M))

grp = collections.Counter()
for std, n in cnt.items():
    grp[M[std][2]] += n
print('questions by status:', dict(grp), 'total', total)
excl = sum(n for s, n in cnt.items() if M[s][2] == 'excluded')
unnamed = sum(n for s, n in cnt.items() if M[s][2] == 'unnamed')
print('excluded questions', excl, '| unnamed', unnamed, '| share outside named topics', round((excl + unnamed) / total * 100, 1), '%')
print('standards: named', sum(1 for s in cnt if M[s][2] == 'named'), 'wider', sum(1 for s in cnt if M[s][2] == 'wider'),
      'unnamed', sum(1 for s in cnt if M[s][2] == 'unnamed'), 'excluded', sum(1 for s in cnt if M[s][2] == 'excluded'))

f = lambda n: f'{n:,}'
CSS = """
@font-face{font-family:'IBM Plex Sans Arabic';src:url('fonts/IBMPlexSansArabic-400-arabic.woff2') format('woff2');font-weight:400;unicode-range:U+0600-06FF, U+0750-077F, U+0870-0891, U+0897-08E1, U+08E3-08FF, U+200C-200E, U+2010-2011, U+204F, U+2E41, U+FB50-FDFF, U+FE70-FE74, U+FE76-FEFC, U+102E0-102FB, U+10E60-10E7E, U+10EC2-10EC7, U+10EC9-10EEE, U+10EF0-10EFF, U+1EE00-1EE03, U+1EE05-1EE1F, U+1EE21-1EE22, U+1EE24, U+1EE27, U+1EE29-1EE32, U+1EE34-1EE37, U+1EE39, U+1EE3B, U+1EE42, U+1EE47, U+1EE49, U+1EE4B, U+1EE4D-1EE4F, U+1EE51-1EE52, U+1EE54, U+1EE57, U+1EE59, U+1EE5B, U+1EE5D, U+1EE5F, U+1EE61-1EE62, U+1EE64, U+1EE67-1EE6A, U+1EE6C-1EE72, U+1EE74-1EE77, U+1EE79-1EE7C, U+1EE7E, U+1EE80-1EE89, U+1EE8B-1EE9B, U+1EEA1-1EEA3, U+1EEA5-1EEA9, U+1EEAB-1EEBB, U+1EEF0-1EEF1}
@font-face{font-family:'IBM Plex Sans Arabic';src:url('fonts/IBMPlexSansArabic-400-latin.woff2') format('woff2');font-weight:400;unicode-range:U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD}
@font-face{font-family:'IBM Plex Sans Arabic';src:url('fonts/IBMPlexSansArabic-500-arabic.woff2') format('woff2');font-weight:500;unicode-range:U+0600-06FF, U+0750-077F, U+0870-0891, U+0897-08E1, U+08E3-08FF, U+200C-200E, U+2010-2011, U+204F, U+2E41, U+FB50-FDFF, U+FE70-FE74, U+FE76-FEFC, U+102E0-102FB, U+10E60-10E7E, U+10EC2-10EC7, U+10EC9-10EEE, U+10EF0-10EFF, U+1EE00-1EE03, U+1EE05-1EE1F, U+1EE21-1EE22, U+1EE24, U+1EE27, U+1EE29-1EE32, U+1EE34-1EE37, U+1EE39, U+1EE3B, U+1EE42, U+1EE47, U+1EE49, U+1EE4B, U+1EE4D-1EE4F, U+1EE51-1EE52, U+1EE54, U+1EE57, U+1EE59, U+1EE5B, U+1EE5D, U+1EE5F, U+1EE61-1EE62, U+1EE64, U+1EE67-1EE6A, U+1EE6C-1EE72, U+1EE74-1EE77, U+1EE79-1EE7C, U+1EE7E, U+1EE80-1EE89, U+1EE8B-1EE9B, U+1EEA1-1EEA3, U+1EEA5-1EEA9, U+1EEAB-1EEBB, U+1EEF0-1EEF1}
@font-face{font-family:'IBM Plex Sans Arabic';src:url('fonts/IBMPlexSansArabic-500-latin.woff2') format('woff2');font-weight:500;unicode-range:U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD}
@font-face{font-family:'IBM Plex Sans Arabic';src:url('fonts/IBMPlexSansArabic-600-arabic.woff2') format('woff2');font-weight:600;unicode-range:U+0600-06FF, U+0750-077F, U+0870-0891, U+0897-08E1, U+08E3-08FF, U+200C-200E, U+2010-2011, U+204F, U+2E41, U+FB50-FDFF, U+FE70-FE74, U+FE76-FEFC, U+102E0-102FB, U+10E60-10E7E, U+10EC2-10EC7, U+10EC9-10EEE, U+10EF0-10EFF, U+1EE00-1EE03, U+1EE05-1EE1F, U+1EE21-1EE22, U+1EE24, U+1EE27, U+1EE29-1EE32, U+1EE34-1EE37, U+1EE39, U+1EE3B, U+1EE42, U+1EE47, U+1EE49, U+1EE4B, U+1EE4D-1EE4F, U+1EE51-1EE52, U+1EE54, U+1EE57, U+1EE59, U+1EE5B, U+1EE5D, U+1EE5F, U+1EE61-1EE62, U+1EE64, U+1EE67-1EE6A, U+1EE6C-1EE72, U+1EE74-1EE77, U+1EE79-1EE7C, U+1EE7E, U+1EE80-1EE89, U+1EE8B-1EE9B, U+1EEA1-1EEA3, U+1EEA5-1EEA9, U+1EEAB-1EEBB, U+1EEF0-1EEF1}
@font-face{font-family:'IBM Plex Sans Arabic';src:url('fonts/IBMPlexSansArabic-600-latin.woff2') format('woff2');font-weight:600;unicode-range:U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD}
@font-face{font-family:'Inter';src:url('fonts/Inter-400-latin.woff2') format('woff2');font-weight:400;unicode-range:U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD}
@font-face{font-family:'Inter';src:url('fonts/Inter-600-latin.woff2') format('woff2');font-weight:600;unicode-range:U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD}
@page{size:A4;margin:0}
html,body{margin:0;padding:0}
:root{--bg:#F5F7F9;--card:#fff;--ink:#0D2537;--ink2:#33506A;--muted:#566B7E;--navy1:#0E2A3D;--navy2:#163B52;
--accent:#0C7A6C;--accentDeep:#0A6459;--accentSoft:#E7F4F1;--gold:#8A5A12;--goldSoft:#FBF1DE;--line:#E4EAEF;--bad:#A5322E}
*{box-sizing:border-box;margin:0;padding:0}
body{background:#fff;font-family:'IBM Plex Sans Arabic',sans-serif;color:var(--ink);-webkit-font-smoothing:antialiased}
.sheet{width:794px;min-height:1123px;padding:24px 28px 20px;background:var(--bg);page-break-after:always;display:flex;flex-direction:column}
.sheet:last-child{page-break-after:auto}
.hd{background:linear-gradient(135deg,var(--navy1),var(--navy2));border-radius:14px;padding:14px 18px;color:#fff;display:flex;justify-content:space-between;align-items:center}
.hd h1{font-size:21px;font-weight:600}
.hd .en{font-family:'Inter';font-size:10.5px;color:#A9C6D8;direction:ltr}
.hd .chip{background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.22);color:#EAF2F7;font-size:11px;padding:3px 10px;border-radius:999px}
section{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:11px 14px;margin-top:10px}
h2{font-size:13px;font-weight:600;color:var(--ink2);margin-bottom:7px;display:flex;align-items:center;gap:7px}
h2:before{content:"";width:4px;height:13px;border-radius:2px;background:var(--gold)}
p,li{font-size:12.5px;line-height:1.65;color:var(--ink2)}
ul{list-style:none}
li{position:relative;padding-right:14px;margin-bottom:2px}
li:before{content:"";position:absolute;right:3px;top:9px;width:5px;height:5px;border-radius:50%;background:var(--accent);opacity:.6}
table{width:100%;border-collapse:collapse;font-size:11.5px}
th{font-size:11px;color:var(--muted);font-weight:500;text-align:right;padding:4px 3px;border-bottom:1px solid var(--line)}
td{padding:3px 3px;border-bottom:1px solid var(--line);color:var(--ink2)}
td.c{text-align:center;font-family:'Inter';font-size:11px}
td.s{font-family:'Inter';font-size:10.5px;white-space:nowrap}
.tag{font-size:10px;padding:1px 6px;border-radius:5px;white-space:nowrap}
.t-named{background:var(--accentSoft);color:var(--accentDeep)}
.t-wider{background:#EEF3F7;color:var(--ink2)}
.t-unnamed{background:var(--goldSoft);color:var(--gold)}
.t-excluded{background:#FBEAE8;color:var(--bad)}
.num{font-family:'Inter';font-variant-numeric:tabular-nums;direction:ltr;unicode-bidi:isolate}
.ft{margin-top:auto;padding-top:8px;font-size:10px;color:var(--muted);display:flex;justify-content:space-between}
.ft .l{font-family:'Inter';direction:ltr}
.kpi{display:flex;gap:8px;margin-top:6px}
.kpi div{flex:1;background:var(--bg);border-radius:9px;padding:8px;text-align:center}
.kpi b{display:block;font-family:'Inter';font-size:17px;color:var(--accentDeep)}
.kpi span{font-size:10.5px;color:var(--muted)}
"""

def sheet(inner, page, total_pages, head=True):
    h = (f'<div class="hd"><div><h1>خريطة منهج DipIFR ومطابقة ما لدينا</h1>'
         f'<div class="en">ACCA DipIFR syllabus, December 2026 to June 2027</div></div>'
         f'<span class="chip">ورقة {page} من {total_pages}</span></div>') if head else ''
    return (f'<div class="sheet">{h}{inner}<div class="ft">'
            f'<span>المصدر: دليل المنهج الرسمي لـACCA (ديسمبر 2026 – يونيو 2027) · الأعداد من بنك الأسئلة الحيّ ({f(total)} سؤالاً)</span>'
            f'<span class="l">IFRS Study · 2026</span></div></div>')

# ---------- sheet 1 ----------
areas = [
 ('A', 'المصادر الدولية للسلطة', ['1 IASB والإطار التنظيمي (بما فيه الإطار المفاهيمي ودور ISSB)', '2 المبادئ الأخلاقية والمهنية الأساسية']),
 ('B', 'عناصر القوائم المالية', ['1 الإيراد · 2 الأصول الثابتة · 3 الاضمحلال · 4 الإيجار', '5 غير الملموسة والشهرة · 6 المخزون · 7 الأدوات المالية', '8 المخصصات · 9 مزايا العاملين · 10 الضريبة · 11 الصرف', '12 الزراعة · 13 المدفوعات بالأسهم · 14 التنقيب · 15 القيمة العادلة']),
 ('C', 'العرض والإفصاحات الإضافية', ['1 العرض · 2 ربحية السهم · 3 الأحداث اللاحقة', '4 السياسات والتقديرات · 5 الأطراف ذوو العلاقة · 6 القطاعات', '7 المنشآت الصغيرة والمتوسطة · 8 التابعة بلا مساءلة عامة', '9 إفصاحات الاستدامة']),
 ('D', 'تقارير المنشآت المجمعة والشقيقة', ['1 القوائم المجمعة · 2 تعديلات ما بين الشركات', '3 تعديلات القيمة العادلة · 4 الشقيقة والترتيبات المشتركة', '5 التخلص الكامل من أسهم تابعة']),
]
arows = ''.join(f'<tr><td class="s"><b>{a}</b></td><td><b>{name}</b><br><span style="font-size:11.5px">{ "<br>".join(topics) }</span></td></tr>' for a, name, topics in areas)

s1 = f'''<section><h2>شكل الامتحان كما يقوله دليل المنهج</h2>
<ul><li>المدة <b>3 ساعات و15 دقيقة</b>، وأربعة أسئلة إجبارية، كل سؤال <b>25 درجة</b>، ونسبة النجاح <b>50%</b> من الدرجة الكلية</li>
<li><b>السؤال 1:</b> إعداد قائمة مالية مجمعة، وغالباً مع معالجات في قوائم الأم قبل التجميع.</li>
<li><b>السؤال 2:</b> سيناريو معالجة وإفصاح، وفيه جزء أخلاقي ومهني بسقف <b>5 درجات</b>.</li>
<li><b>السؤال 3:</b> عادةً معيار واحد: شرح المبادئ وتطبيقها.</li>
<li><b>السؤال 4:</b> استفسارات متعددة من زميل عمل، ونادراً ما تحتاج رقماً.</li></ul></section>
<section><h2>المناطق الأربع — وهي A إلى D لا A إلى E</h2>
<table><tr><th style="width:26px">—</th><th>المنطقة وبنودها الرسمية</th></tr>{arows}</table>
<p style="margin-top:7px;font-size:11.5px;color:var(--bad)"><b>ملاحظة على أمر الشغل:</b> الأمر يقول «خريطة منهج A-E». دليل المنهج الرسمي (ديسمبر 2026 – يونيو 2027) فيه <b>أربع</b> مناطق: A وB وC وD. مفيش منطقة E في هذا الإصدار، فالخريطة اتبنت على الأربع.</p></section>
<section><h2>المواضيع المستبعدة صريحاً في الدليل</h2>
<p>المجموعات المعقدة والشركات التابعة الفرعية · <b>الاستحواذ على مراحل</b> · <b>التخلص الجزئي من التابعة</b> · قوائم البنوك · <b>إعداد قائمة التدفقات النقدية</b> · <b>القوائم الدورية</b> · <b>محاسبة منشآت التأمين</b> · مسودات ومناقشات · منظور القطاع العام · نظم المزايا متعددة أصحاب العمل · <b>الاقتصاديات شديدة التضخم</b>.</p></section>'''

order = sorted(cnt.items(), key=lambda x: (M[x[0]][0] if M[x[0]][0] != '-' else 'Z', M[x[0]][1]))
LBL = {'named': ('مسمّى', 't-named'), 'wider': ('ضمن بند أوسع', 't-wider'),
       'unnamed': ('غير مسمّى', 't-unnamed'), 'excluded': ('مستبعد', 't-excluded')}

def table_for(items):
    rows = ''
    for std, n in items:
        area, topic, st = M[std]
        lbl, cls = LBL[st]
        rows += (f'<tr><td class="s">{std}</td><td class="c">{area}</td><td>{topic}</td>'
                 f'<td class="c">{n}</td><td><span class="tag {cls}">{lbl}</span></td></tr>')
    return ('<table><tr><th style="width:88px">المعيار</th><th style="width:24px">منطقة</th><th>البند</th>'
            '<th style="width:34px">أسئلة</th><th style="width:74px">الحالة</th></tr>' + rows + '</table>')

# الجداول الرئيسة: المسمّى وما هو ضمن بند أوسع فقط.
# غير المسمّى والمستبعد يروحوا جدول واحد في آخر الخريطة، عشان مجموعه يطابق الإجمالي.
ab = [(std, n) for std, n in order if M[std][0] in ('A', 'B', 'C') and M[std][2] in ('named', 'wider')]
cd = [(std, n) for std, n in order if M[std][0] in ('D',) and M[std][2] in ('named', 'wider')]
rest = [(std, n) for std, n in order if M[std][2] in ('unnamed', 'excluded')]
rest.sort(key=lambda x: (0 if M[x[0]][2] == 'unnamed' else 1, -x[1], x[0]))
rest_unnamed = [s for s, _ in rest if M[s][2] == 'unnamed']
rest_unnamed_sum = sum(n for s, n in rest if M[s][2] == 'unnamed')
s2 = '<section><h2>المناطق A وB وC: المعيار وموقعه وعدد أسئلته</h2>' + table_for(ab) + '</section>'
rest_note = ('<p style="margin-top:7px;font-size:11px;color:var(--muted)">'
             'مجموع الجدول <b>' + f(sum(n for _, n in rest)) + ' سؤالاً</b> = ' + f(grp['unnamed']) +
             ' في معايير غير مسمّاة + ' + f(grp['excluded']) + ' في مواضيع مستبعدة صريحاً. '
             '<b>IFRS 5</b> غير مسمّى بالاسم في بنود المنهج لكنه يتطابق مع بند «العرض» في المنطقة C، '
             'فمكانه هنا ومكانه مسجّل C في عمود المنطقة.</p>')

s2b = ('<section><h2>المنطقة D</h2>' + table_for(cd) + '</section>'
       '<section><h2>معايير ليست في بنود المنهج</h2>' + table_for(rest) + rest_note + '</section>'
       '<section><h2>الحصيلة بالأرقام</h2><div class="kpi">'
       '<div><b>' + f(grp['named']) + '</b><span>سؤالاً في بنود مسمّاة</span></div>'
       '<div><b>' + f(grp['wider']) + '</b><span>ضمن بند أوسع</span></div>'
       '<div><b>' + f(grp['unnamed']) + '</b><span>غير مسمّى في المنهج</span></div>'
       '<div><b>' + f(grp['excluded']) + '</b><span>مستبعد صريحاً</span></div></div>'
       '<p style="margin-top:7px">أي <b>' + str(round((grp['unnamed'] + grp['excluded']) / total * 100)) +
       '%</b> من أسئلة البنك خارج البنود المسمّاة في المنهج: ' + f(grp['unnamed'] + grp['excluded']) +
       ' سؤالاً من ' + f(total) + '.</p>'
       '<div class="mark"><b>الرقم الذي يُعمل به:</b> ' + f(grp['unnamed'] + grp['excluded']) + ' سؤالاً من ' +
       f(total) + ' خارج بنود المنهج (' + f(grp['excluded']) + ' منها في مواضيع مستبعدة صريحاً، و' +
       f(grp['unnamed']) + ' في معايير غير مسمّاة). <b>التوصية: تُوسم في التطبيق بـ«خارج بنود المنهج» ولا تُحذف</b>، ' +
       'لأنها تبقى مرجعاً للفهم ولا تُختبر في الامتحان.</div></section>')

# ---------- sheet 3 ----------
gaps = [
 ('A2', 'المبادئ الأخلاقية والمهنية', 'لا سؤال واحد في البنك، وهي 5 درجات مضمونة السقف في السؤال 2'),
 ('C7', 'المنشآت الصغيرة والمتوسطة', 'لا سؤال، ولا بطاقة'),
 ('C9', 'إفصاحات الاستدامة (ISSB)', 'لا سؤال، ولا بطاقة'),
 ('D5', 'التخلص الكامل من أسهم تابعة', 'لا سؤال مخصص، والتغطية الحالية داخل أسئلة السيطرة'),
 ('D3', 'تعديلات القيمة العادلة يوم الاستحواذ', 'موجودة داخل أسئلة IFRS 3 لكن بلا تمرين مستقل'),
]
rest_unnamed_text = ' · '.join(f'{s} ({n})' for s, n in rest if M[s][2] == 'unnamed')
grows = ''.join(f'<tr><td class="s">{a}</td><td>{t}</td><td>{d}</td></tr>' for a, t, d in gaps)
s3 = f'''<section><h2>الفجوات: بنود مسمّاة في المنهج ولا يوجد لها ما يكفي</h2>
<table><tr><th style="width:34px">البند</th><th style="width:170px">الموضوع</th><th>الفجوة</th></tr>{grows}</table>
<p style="margin-top:7px">أول ثلاث فجوات هي الأهم: الأخلاق (A2) والمنشآت الصغيرة (C7) والاستدامة (C9) بنود مسمّاة بلا أي تغطية، وكل واحدة منها قابلة للظهور في السؤال 2 أو السؤال 4.</p></section>
<section><h2>ما يجب أن يخرج من البنك الحالي أو يُعلَّم</h2>
<ul><li><b>مستبعد صريحاً:</b> IAS 7 (8 أسئلة) · IAS 29 (4) · IAS 34 (2) · IFRS 17 (3) — {grp['excluded']} سؤالاً.</li>
<li><b>غير مسمّى:</b> {rest_unnamed_text} — {grp['unnamed']} سؤالاً. قد تكون مفيدة كخلفية، لكنها ليست من بنود المنهج.</li>
<li>الأسئلة تفضل في البنك (مفيش حذف)، لكن تُعلَّم في التطبيق بوسم «خارج بنود المنهج» حتى لا يصرف وقت معاذ.</li></ul></section>
<section><h2>توصية الترتيب للأسابيع القادمة</h2>
<ul><li>الوحدة القادمة: الأخلاق والمهنية (A2) لأنها 5 درجات مضمونة وبلا تغطية.</li>
<li>ثم أسئلة بنمط الامتحان على D1-D5 (السؤال 1 هو التجميع دائماً) — 25 درجة.</li>
<li>ثم C7 وC9 كقراءة قصيرة وأسئلة قليلة.</li></ul></section>'''

sheets = [s1, s2, s2b, s3]
html = ['<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>' + CSS + '</style></head><body>']
for i, s in enumerate(sheets):
    html.append(sheet(s, i + 1, len(sheets)))
html.append('</body></html>')
html_path = HERE / 'syllabus-map.html'
html_path.write_text('\n'.join(html), encoding='utf-8')
print('wrote', html_path.relative_to(REPO))

json.dump({
 'source': 'ACCA DipIFR syllabus and study guide, December 2026 to June 2027',
 'exam': {'duration': '3h15m', 'questions': 4, 'marks_each': 25, 'pass_mark': 0.50,
          'q1': 'consolidated financial statement', 'q2': 'scenario + ethics, ethics capped at 5 marks',
          'q3': 'usually one standard', 'q4': 'queries from a colleague'},
 'areas': [{'id': a, 'name': name, 'topics': topics} for a, name, topics in areas],
 'excluded_topics': ['complex group structures', 'step acquisitions', 'partial disposal of subsidiaries',
                     'bank financial statements', 'cash flow statements', 'interim financial statements',
                     'insurance entities', 'exposure drafts', 'public sector', 'multi-employer schemes',
                     'hyperinflation'],
 'standards': [{'standard': s, 'questions': n, 'area': M[s][0], 'topic': M[s][1], 'status': M[s][2]} for s, n in order],
 'totals': {'questions': total, **{k: grp[k] for k in ['named', 'wider', 'unnamed', 'excluded']}},
 'gaps': [{'topic': a, 'name': t, 'gap': d} for a, t, d in gaps],
}, open(HERE / 'syllabus-map.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('wrote', (HERE / 'syllabus-map.json').relative_to(REPO))

# ---------- نسخة نصية للنسخ والبحث ----------
# الـPDF للقراءة، والملف ده هو اللي بيتنسخ منه ومنه بيتم البحث.
md = []
md.append('# خريطة منهج DipIFR ومطابقة ما لدينا\n')
md.append('المصدر: ACCA DipIFR syllabus, December 2026 to June 2027\n')
md.append('## شكل الامتحان\n')
md.append('- المدة 3 ساعات و15 دقيقة، أربعة أسئلة إجبارية، كل سؤال 25 درجة، ونسبة النجاح 50% من الدرجة الكلية.')
md.append('- السؤال 1: إعداد قائمة مالية مجمعة، وغالباً مع معالجات في قوائم الأم قبل التجميع.')
md.append('- السؤال 2: سيناريو معالجة وإفصاح، وفيه جزء أخلاقي ومهني بسقف 5 درجات.')
md.append('- السؤال 3: عادةً معيار واحد: شرح المبادئ وتطبيقها.')
md.append('- السؤال 4: استفسارات متعددة من زميل عمل، ونادراً ما تحتاج رقماً.\n')
md.append('## المناطق الأربع (A إلى D)\n')
for a, name, topics in areas:
    md.append(f'### المنطقة {a}: {name}')
    for t in topics:
        md.append(f'- {t}')
    md.append('')
md.append('## المعايير ومواقعها وعدد أسئلتها\n')
md.append('| المعيار | المنطقة | البند | أسئلة | الحالة |')
md.append('| --- | --- | --- | --- | --- |')
for std, n in order:
    area, topic, st = M[std]
    md.append(f'| {std} | {area} | {topic} | {n} | {LBL[st][0]} |')
md.append('')
md.append('## الحصيلة\n')
md.append(f'- إجمالي البنك: {total} سؤالاً على {len(cnt)} معياراً.')
md.append(f'- {grp["named"]} سؤالاً في بنود مسمّاة، {grp["wider"]} ضمن بند أوسع، {grp["unnamed"]} في معايير غير مسمّاة، {grp["excluded"]} في مواضيع مستبعدة صريحاً.')
md.append(f'- يعني {grp["unnamed"] + grp["excluded"]} سؤالاً ({round((grp["unnamed"] + grp["excluded"]) / total * 100)}%) خارج بنود المنهج المسقّط.\n')
md.append('## الفجوات\n')
for a, t, d in gaps:
    md.append(f'- **{a} — {t}:** {d}')
md.append('')
md.append('## توصية الترتيب\n')
md.append('- الوحدة القادمة: الأخلاق والمهنية (A2) لأنها 5 درجات مضمونة وبلا تغطية.')
md.append('- ثم أسئلة بنمط الامتحان على D1-D5 (السؤال 1 هو التجميع دائماً) — 25 درجة.')
md.append('- ثم C7 وC9 كقراءة قصيرة وأسئلة قليلة.')
(HERE / 'syllabus-map.md').write_text('\n'.join(md) + '\n', encoding='utf-8')
print('wrote', (HERE / 'syllabus-map.md').relative_to(REPO))

# ---------- طباعة الـPDF ----------
# المتصفح بيطبع الـHTML على A4 (الـCSS فيه @page). مفيش مكتبات خارجية.
pdf_path = HERE / 'IFRS-DipIFR-Syllabus-Map.pdf'
chrome = next((shutil.which(n) for n in ('google-chrome', 'chromium', 'chromium-browser', 'chrome')
               if shutil.which(n)), None)
if not chrome:
    print('مفيش Chrome على الجهاز، فالـPDF ما اتطبعش. اطبع الـHTML يدويًا على A4:')
    print(f'  google-chrome --headless --no-pdf-header-footer --print-to-pdf="{pdf_path}" "{html_path.as_uri()}"')
else:
    subprocess.run([chrome, '--headless', '--disable-gpu', '--no-sandbox', '--no-pdf-header-footer',
                    f'--print-to-pdf={pdf_path}', html_path.as_uri()],
                   check=True, capture_output=True)
    print('wrote', pdf_path.relative_to(REPO), f'({pdf_path.stat().st_size:,} bytes)')
