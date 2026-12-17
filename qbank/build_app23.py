# -*- coding: utf-8 -*-
"""Builds v23 = v22 data + the auditing MCQ bank wired in as a real paper (90 questions / 180 minutes)
with per-topic scoring and an error log. Run: python3 build_app23.py"""
import json, re, sys
sys.path.insert(0, '.')
import content1, content2
from content1 import STD, PARTS

q = json.load(open('q_all_live.json'))
std = [{k: s[k] for k in ['code', 'part', 'en', 'ar', 'eff', 'eas', 'eas_st', 'eas_note', 'url', 'en_pts', 'ar_pts', 'ex_en', 'ex_ar']} for s in STD]
src = open('build.py').read()
m = re.search(r"wk = \[(.*?)\n\]\n", src, re.S)
wk = eval('[' + m.group(1) + ']')
wk = [list(x) for x in wk]
wk = wk[:18] + [['Buffer', 'Catch-up week: finish any unfinished standard, redo every question you missed (use the Today screen)']] + \
     [['Revision pass 1' if x[0] == 'Revision pass 1' else x[0], x[1]] for x in wk[18:23]] + [list(x) for x in wk[23:28]] + \
     [['Revision pass 2', 'Timed mixed set 4, EAS mapping recap, IFRS 17 and IFRS 18 recap, error log']] + [wk[28]]
assert len(wk) == 31

abank = json.load(open('socpa/audit-bank.json', encoding='utf-8'))
AB = [{'topic': x['topic'], 'ref': x['ref'], 'gist': x['ref_gist'], 'stem': x['stem'],
       'options': x['options'], 'answer_index': x['answer_index'], 'why': x['why']} for x in abank['questions']]
assert len(AB) == 90, len(AB)
topics = []
for x in AB:
    if x['topic'] not in topics:
        topics.append(x['topic'])

D = {'std': std, 'parts': {k: list(v) for k, v in PARTS.items()}, 'q': q, 'plan': wk, 'ab': AB, 'atop': topics,
     'abm': {'max_marks': 75, 'questions': 90, 'per_question': round(75 / 90, 6)}}

t = open('app_template15.html', encoding='utf-8').read()
new_streak = "function streak(){let n=0;const d=new Date();for(let i=0;i<400;i++){const k=d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');if(S.log[k]&&S.log[k].n>0)n++;else if(i>0)break;d.setDate(d.getDate()-1)}return n}\n"
i = t.index("function streak()"); j = t.index("document.documentElement.style.setProperty")
t = t[:i] + new_streak + t[j:]

# 0) expose the auditing bank as variables
old_def = "const STD=D.std, QS=D.q"
assert old_def in t
t = t.replace(old_def, old_def + ", AB=D.ab||[], ATOP=D.atop||[], ABM=D.abm||{max_marks:75,questions:90,per_question:75/90}")

# 1) route
old_route = " else if(r==='paperfa'){setNav('t-mock');startMockFA()}"
assert old_route in t
t = t.replace(old_route, old_route + "\n else if(r==='paperaudit'){setNav('t-mock');startAuditMock()}")

# 2) card on the mock home
anchor = "<div class=\"card\"><div class=\"h2\">اختبار صعب: 40 سؤالًا / 80 دقيقة</div>"
assert anchor in t
card = ("<div class=\"card\"><div class=\"h2\">ورقة المراجعة بصيغة الزمالة</div>"
        "<p class=\"mute\">90 سؤالًا في 180 دقيقة، بتوزيع موضوعات الهيئة العشرة، والنجاح في المادة 60 من 100 ومنها 5 من 25 في الورقة المقالية. "
        "هذه الورقة الأولى فقط، فدرجتها من 75 ولا تكفي وحدها للحكم بالنجاح. كل سؤال مربوط بمعيار ورقم بند، ويظهر سجل الأخطاء بعدد الموضوع ورقم البند.</p>"
        "<a class=\"btn block gold\" href=\"#/paperaudit\">ابدأ ورقة المراجعة</a></div>")
t = t.replace(anchor, card + "\n " + anchor)

# 3) the auditing paper itself
AUDIT_JS = r"""
/* ---------- ورقة المراجعة: 90 سؤالاً / 180 دقيقة ---------- */
function startAuditMock(){
 SESS={kind:'amock',queue:AB.map((_,i)=>i),i:0,res:[],end:Date.now()+180*60000,mins:180};
 auditQ();clearInterval(TIMER);
 TIMER=setInterval(()=>{if(!SESS||SESS.kind!=='amock'){clearInterval(TIMER);return}const t=Math.max(0,SESS.end-Date.now());const el=document.getElementById('tm');if(el)el.textContent=fmtT(t);if(t<=0){clearInterval(TIMER);auditEnd()}},500);
}
function auditQ(){
 const s=SESS;if(!s||s.kind!=='amock')return;if(s.i>=s.queue.length)return auditEnd();
 const it=s.queue[s.i],q=AB[it];s.perm=shuffle([0,1,2,3]);
 $('#ttl').textContent='ورقة المراجعة';$('#sub').textContent=`سؤال ${s.i+1} من ${s.queue.length}`;
 let h=`<div class="card"><div class="row"><span class="mute">الوقت المتبقي</span><b class="timer" id="tm">${s.mins}:00</b></div>
 <div class="bar" style="margin:8px 0"><i style="width:${pct(s.i/s.queue.length)}%"></i></div>
 <div class="chip">${esc(q.topic)}</div>
 <div class="q ar">${esc(q.stem)}</div><div id="opts">`;
 s.perm.forEach((p,k)=>{h+=`<button class="opt ar" data-k="${k}">${esc(q.options[p])}</button>`});h+=`</div></div>`;
 $('#app').innerHTML=h;
 $('#opts').onclick=e=>{const b=e.target.closest('.opt');if(!b)return;const k=+b.dataset.k;s.res.push({i:it,ok:s.perm[k]===q.answer_index});s.i++;auditQ()}
}
function auditEnd(){
 clearInterval(TIMER);const s=SESS;if(!s||s.kind!=='amock')return;
 const done=new Set(s.res.map(r=>r.i));
 s.queue.forEach(i=>{if(!done.has(i))s.res.push({i,ok:false})});
 const ok=s.res.filter(r=>r.ok).length,n=s.res.length;
 const per=ABM.per_question, maxM=ABM.max_marks, score=ok*per, scorePct=maxM?score/maxM*100:0;
 if(Math.abs(score-ok*per)>1e-9||Math.abs(scorePct-ok/n*100)>1e-6){console.error('mark arithmetic mismatch',{ok,n,score,scorePct})}
 const tp={};AB.forEach(q=>{tp[q.topic]=tp[q.topic]||{n:0,ok:0}});
 s.res.forEach(r=>{const q=AB[r.i];tp[q.topic].n++;if(r.ok)tp[q.topic].ok++});
 const rows=Object.keys(tp).map(k=>`<div class="li"><span class="ar">${esc(k)}</span><b style="white-space:nowrap">${tp[k].ok}/${tp[k].n} · ${pct(tp[k].ok/tp[k].n)}%</b></div>`).join('');
 const miss=s.res.filter(r=>!r.ok).map(r=>AB[r.i]);
 S.amock=(S.amock||[]);S.amock.push({d:today(),ok,n});save();s.kind='amockdone';
 $('#ttl').textContent='ورقة المراجعة';$('#sub').textContent='النتيجة';
 let h=`<div class="card"><div class="h2">نتيجة ورقة المراجعة</div>
 <div style="font-size:2rem;font-weight:800;color:var(--accent)">${ok} / ${n}</div>
 <div class="mute">${ok} × ${per.toFixed(4)} = <b>${score.toFixed(2)} من ${maxM} درجة</b> · أي ${scorePct.toFixed(1)}% من الورقة (ونفسها نسبة الإجابات الصحيحة ${pct(ok/n)}%)</div>
 <div class="mute" style="margin-top:6px">النجاح في مادة المراجعة 60 من 100 ومنها 5 من 25 في الورقة المقالية، فهذه الورقة وحدها لا تحكم بالنجاح.</div></div>
 <div class="card"><div class="h2">حسب الموضوع</div>${rows}</div>`;
 if(miss.length){h+=`<div class="card"><div class="h2">سجل الأخطاء (${miss.length})</div>`+miss.map(q=>`<div class="li"><div class="ar"><b>${esc(q.ref)}</b> <span class="chip bad">${esc(q.topic)}</span><div class="mute">${esc(q.stem)}</div><div class="mute">الصحيح: ${esc(q.options[q.answer_index])}</div><div class="mute">${esc(q.why[q.answer_index])}</div></div></div>`).join('')+`</div>`}
 h+=`<a class="btn block ghost" href="#/mock">رجوع</a>`;$('#app').innerHTML=h;
}
"""
marker = "window.addEventListener('hashchange',route);"
assert marker in t
t = t.replace(marker, AUDIT_JS + "\n" + marker)

final = t.replace("/*DATA*/null", json.dumps(D, ensure_ascii=False)).replace(
    "/*CALCCORE*/", open('calc_core.js', encoding='utf-8').read().replace("if(typeof module!=='undefined')module.exports=CORE;", ""))
open('IFRS-Study-App-v23.html', 'w', encoding='utf-8').write(final)
print('wrote IFRS-Study-App-v23.html', len(final), 'bytes | AB', len(AB), '| topics', len(topics))
