// اختبار load() المنفّذة فعلاً جوه index.html: تحويل التقدّم المحفوظ بالجدول الصح.
// بيتشغّل من tests/test_build.py عبر node، وبيرجع كود 1 لو أي حالة فشلت.
const fs = require('fs');
const path = require('path');
const root = path.join(__dirname, '..');
const src = fs.readFileSync(path.join(root, 'index.html'), 'utf8');

const a = src.indexOf('function load(){');
const b = src.indexOf('function save(){');
if (a < 0 || b < 0 || b < a) { console.error('could not find load()'); process.exit(1); }
const loadSrc = src.slice(a, b);

const di = src.lastIndexOf('const D = ');
const ds = src.indexOf('{', di + 'const D = '.length);
let depth = 0, inStr = false, esc = false, de = -1;
for (let k = ds; k < src.length; k++) {
  const ch = src[k];
  if (inStr) { if (esc) esc = false; else if (ch === '\\') esc = true; else if (ch === '"') inStr = false; continue; }
  if (ch === '"') inStr = true;
  else if (ch === '{') depth++;
  else if (ch === '}') { depth--; if (depth === 0) { de = k + 1; break; } }
}
const D = JSON.parse(src.slice(ds, de));

const EXPECTED_MIN_BANK = 275; // أرضية: البنك ما ينزلش تحت عدد عصر ٢٧٥
const DAY = 86400000, INTERVALS = [0, 1, 3, 7, 14], KEY = 'ifrs_study_v1', CUT = Date.UTC(2026, 11, 17, 12, 2, 0);
const run = new Function('KEY', 'CUT', 'D', 'INTERVALS', 'DAY', 'localStorage', loadSrc + '; return load();');

function withSave(save) {
  const store = { getItem: () => (save ? JSON.stringify(save) : null), setItem: () => {} };
  return run(KEY, CUT, D, INTERVALS, DAY, store);
}

const before = CUT - 6 * 3600 * 1000;   // إجابة قبل دمج #10 بست ساعات
const after = CUT + 6 * 3600 * 1000;    // إجابة بعده
const fail = [];
const ok = (cond, msg) => { if (!cond) fail.push(msg); };

// ١) محفوظ من عصر الـ281: مواضع 5 و200، آخر إجابة قبل الدمج
const oldSave = { v: 1, q: { 5: { b: 1, due: before + 1 * DAY, s: 1, w: 0 }, 200: { b: 2, due: before + 3 * DAY, s: 2, w: 0 } }, weak: {}, read: {} };
const r1 = withSave(oldSave);
ok(Object.keys(r1.q).length === 2, 'old save: kept ' + Object.keys(r1.q).length + ' of 2');
ok(Object.keys(r1.q).includes(D.mig281[5]), 'old save: position 5 did not land on its 281 id');
ok(Object.keys(r1.q).includes(D.mig281[200]), 'old save: position 200 did not land on its 281 id');
ok(!Object.keys(r1.q).includes(D.mig[200]) || D.mig[200] === D.mig281[200], 'old save: used the 269 table');
ok(r1.mig === 1 && r1.n === D.n, 'old save: migration flag or bank size not set');

// ١ب) موضع بعد 117: التقدّم لازم يروح لنفس السؤال، مش لسؤال تاني في الموضع ده
{
  const pos = 200;
  const wantId = D.mig281[pos];
  const wrongId = D.mig[pos];
  const byId = {};
  D.q.forEach((row) => { byId[row[10]] = row; });
  const gotRow = byId[wantId];
  ok(!!gotRow, 'position ' + pos + ': the 281 id is not a question in the bank');
  // الموضع 200 في ترتيب الـ269 بيشاور على سؤال مختلف، فلو الجدول الغلط اتاخد كان التقدّم راح لغيره
  ok(wrongId !== wantId, 'position ' + pos + ': the two orders agree, so this check proves nothing');
  ok(byId[wrongId][1] !== gotRow[1], 'position ' + pos + ': both ids carry the same prompt text');
}

// ٢) محفوظ من عصر الـ269: نفس المواضع، آخر إجابة بعد الدمج
const newSave = { v: 1, q: { 5: { b: 1, due: after + 1 * DAY, s: 1, w: 0 }, 200: { b: 2, due: after + 3 * DAY, s: 2, w: 0 } }, weak: {}, read: {} };
const r2 = withSave(newSave);
ok(Object.keys(r2.q).includes(D.mig[200]), 'new save: position 200 did not land on its 269 id');
ok(Object.keys(r2.q).includes(D.mig[5]), 'new save: position 5 did not land on its 269 id');

// ٣) محفوظ فاضي: ما بيكسرش حاجة، وبيعلّم mig
const r3 = withSave({ v: 1, q: {}, weak: {}, read: {} });
ok(r3.mig === 1 && Object.keys(r3.q).length === 0, 'empty save: not migrated cleanly');

// ٤) السؤال اللي اتشال من البنك بيتشال من المحفوظ مش بيوقّع
const gone = D.mig281.findIndex((x) => x === null);
if (gone >= 0) {
  const r4 = withSave({ v: 1, q: { [String(gone)]: { b: 1, due: before + DAY, s: 1, w: 0 } }, weak: {}, read: {} });
  ok(Object.keys(r4.q).length === 0, 'removed question: left a key behind');
}

// ٥) ترقية من 269 لـ275: كل إجابة محفوظة في عصر الـ269 لازم تفضل على نفس السؤال.
// بنحفظ كل المواضع الـ269، وبعد الترقية بنقارن مجموعة المعرّفات بمجموعة جدول الـ269.
{
  const save = { v: 1, q: {}, weak: {}, read: {} };
  for (let i = 0; i < D.mig.length; i++) {
    save.q[i] = { b: 0, due: after + i * DAY, s: 1, w: 0 };
  }
  const r5 = withSave(save);
  const wantIds = new Set(D.mig.filter((x) => x != null));
  const gotIds = Object.keys(r5.q);
  // حجم البنك يُقرأ من البنك نفسه، مش رقم مثبّت. ٢٧٥ أرضية تاريخية (عصر بنك ٢٧٥) بس.
  ok(D.n === D.q.length, 'bank size: D.n=' + D.n + ' but questions=' + D.q.length);
  ok(D.n >= EXPECTED_MIN_BANK, 'bank size ' + D.n + ' is below the floor ' + EXPECTED_MIN_BANK);
  ok(wantIds.size === 269, '269→275: the 269 table carries ' + wantIds.size + ' ids, expected 269');
  ok(gotIds.length === wantIds.size, '269→275: kept ' + gotIds.length + ' of ' + wantIds.size + ' answers');
  const stray = gotIds.filter((id) => !wantIds.has(id));
  ok(stray.length === 0, '269→275: ' + stray.length + ' answers landed on an id the 269 bank never had');
  // والمعرّفات نفسها لازم تكون موجودة في البنك الجديد، وإلا الإجابة بقت على سؤال مش موجود
  const bankIds = new Set(D.q.map((row) => row[10]));
  const missing = [...wantIds].filter((id) => !bankIds.has(id));
  ok(missing.length === 0, '269→275: ' + missing.length + ' of the 269 ids are not in the 275 bank');
  // والستة الجداد مش لازم يكون لهم إجابة محفوظة من العصر القديم
  const newIds = [...bankIds].filter((id) => !wantIds.has(id));
  ok(newIds.length >= 6, 'expected at least 6 ids added after the 269 era, found ' + newIds.length);
  ok(newIds.every((id) => !(id in r5.q)), '269→275: a new question came back with a saved answer');
}

if (fail.length) { console.error('FAIL\n' + fail.join('\n')); process.exit(1); }
console.log('load(): 6 checks pass (281 save, 281 position after 117, 269 save, empty save, removed question, 269 to 275 upgrade)');
