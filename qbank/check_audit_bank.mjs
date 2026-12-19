// Gate for the auditing MCQ bank. Usage: node check_audit_bank.mjs audit-bank.json audit-paper.json
// Checks structure, that every cited paragraph really exists in the saved handbook text, that the bank and the
// paper blueprint agree on the authored count, and that no two questions repeat.
import { readFileSync, existsSync } from 'node:fs';
import { dirname, join } from 'node:path';

const [bankFile, paperFile] = process.argv.slice(2);
if (!bankFile || !paperFile) { console.error('usage: node check_audit_bank.mjs <audit-bank.json> <audit-paper.json>'); process.exit(2); }
const bank = JSON.parse(readFileSync(bankFile, 'utf8'));
const paper = JSON.parse(readFileSync(paperFile, 'utf8'));
// نصوص المعايير مش في الريبو (محمية بحقوق IFAC). لما النص مش موجود، الفحص بيقع على
// قائمة المراجع المحفوظة (qbank/isa-refs.json): المعيار موجود ورقم الفقرة مسجّل.
const REFS_FILE = new URL('./isa-refs.json', import.meta.url);
const REFS = existsSync(REFS_FILE) ? JSON.parse(readFileSync(REFS_FILE, 'utf8')) : null;
let textChecked = 0, refChecked = 0;
const isaDir = join(dirname(bankFile), 'isa');
const errs = [];
const qs = bank.questions || [];
const TARGET = bank.target_total;

if (TARGET !== 90) errs.push(`target ${TARGET}, expected 90`);
if (qs.length !== bank.authored_total) errs.push(`authored_total ${bank.authored_total} != ${qs.length} rows`);
if (bank.remaining !== TARGET - qs.length) errs.push(`remaining ${bank.remaining} wrong`);

const norm = s => String(s).replace(/\s+/g, ' ').trim();
const refs = new Set(), stems = new Set();
const perTopic = {};
qs.forEach(q => {
  const at = q.id || q.ref;
  if (!/^((ISA|ISAE|ISQM|ISRS|ISRE) \d+( \(Revised\))?\.\d+|IESBA Code \d+\.\d+)/i.test(q.ref || '')) errs.push(`${at}: ref "${q.ref}" is not standard.paragraph`);
  if (!q.ref_gist || q.ref_gist.length < 20) errs.push(`${at}: no short gist pointing at the paragraph`);
  if (q.ref_gist && q.ref_gist.length > 130) errs.push(`${at}: gist is ${q.ref_gist.length} chars, keep it short and let the paragraph number be the reference`);
  if (!Array.isArray(q.options) || q.options.length !== 4) errs.push(`${at}: options not 4`);
  if (!Number.isInteger(q.answer_index) || q.answer_index < 0 || q.answer_index > 3) errs.push(`${at}: bad answer_index`);
  if (!Array.isArray(q.why) || q.why.length !== 4) errs.push(`${at}: needs a reason for each of the 4 options`);
  if ((q.why || []).some(w => !w || w.length < 20)) errs.push(`${at}: a reason is too thin to be useful`);
  if (!q.topic_no || q.topic_no < 1 || q.topic_no > 10) errs.push(`${at}: topic_no ${q.topic_no}`);
  if (refs.has(q.ref)) errs.push(`${at}: duplicate ref ${q.ref}`);
  refs.add(q.ref);
  const key = norm(q.stem);
  if (stems.has(key)) errs.push(`${at}: duplicate stem`);
  stems.add(key);
  perTopic[q.topic_no] = (perTopic[q.topic_no] || 0) + 1;

  // the cited paragraph must exist in the saved standard text
  const std = (q.standard || '').trim();
  const file = join(isaDir, std.replace(/ /g, '_') + '.txt');
  if (!existsSync(file)) {
    const list = REFS && REFS.standards && REFS.standards[std];
    if (!list) { errs.push(`${at}: ${std} مش في قائمة المراجع المحفوظة`); return; }
    if (!list.includes(String(q.ref_para))) { errs.push(`${at}: ${std} ${q.ref_para} مش مسجّل في قائمة المراجع`); return; }
    refChecked++;
    return;
  }
  textChecked++;
  const txt = readFileSync(file, 'utf8');
  const para = String(q.ref_para || '');
  if (std === 'IESBA Code') {
    const pat = new RegExp('^\\s*' + para.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '\\s', 'm');
    if (!pat.test(txt)) errs.push(`${at}: ${std} ${para} not found in the Code text`);
    return;
  }
  const nums = para.match(/\d+/g) || [];
  if (!nums.length) errs.push(`${at}: ref_para "${para}" has no paragraph number`);
  for (const n of nums) {
    const isA = new RegExp('A' + n).test(para);
    const pat = isA ? new RegExp('^\\s{0,12}A' + n + '\\.\\s', 'm') : new RegExp('^\\s{0,12}' + n + '\\.\\s', 'm');
    if (!pat.test(txt)) errs.push(`${at}: ${std}.${para} not found in the handbook text`);
  }
});

// blueprint agreement
const bp = paper.paper1_blueprint || {};
if (bp.authored !== qs.length) errs.push(`paper blueprint authored ${bp.authored} != bank ${qs.length}`);
if (bp.gap !== TARGET - qs.length) errs.push(`paper blueprint gap ${bp.gap} wrong`);
(bp.items || []).forEach((item, i) => {
  const mine = perTopic[i + 1] || 0;
  if (item.authored !== mine) errs.push(`topic ${i + 1}: paper says ${item.authored} authored, bank has ${mine}`);
  if (mine > item.questions) errs.push(`topic ${i + 1}: ${mine} authored exceeds the ${item.questions} in the blueprint`);
});
const totalTargets = (bp.items || []).reduce((s, x) => s + x.questions, 0);
if (totalTargets !== TARGET) errs.push(`blueprint targets total ${totalTargets} != ${TARGET}`);

// answer position balance: a bank that always answers in the same slot is a tell
const pos = [0, 0, 0, 0];
qs.forEach(q => { pos[q.answer_index] += 1; });
const share = pos.map(p => p / Math.max(1, qs.length));
if (qs.length >= 8) {
  if (pos.some(p => p === 0)) errs.push(`answer positions not all used: ${JSON.stringify(pos)}`);
  if (Math.max(...share) > 0.45) errs.push(`answer positions skewed: ${JSON.stringify(pos)}`);
  if (Math.min(...share) < 0.10) errs.push(`an answer position is under-used: ${JSON.stringify(pos)}`);
}
const declared = bank.answer_position_distribution || {};
if (JSON.stringify([declared[0], declared[1], declared[2], declared[3]]) !== JSON.stringify(pos)) {
  errs.push(`declared distribution ${JSON.stringify(declared)} != actual ${JSON.stringify(pos)}`);
}

// mark arithmetic: correct x per_question = score, and score / max = pct, for the whole paper and for worked examples
const per = bp.marks_per_question, maxM = bp.marks;
if (Math.abs(per * bp.questions - maxM) > 1e-6) errs.push(`mark arithmetic: ${bp.questions} x ${per} = ${(per * bp.questions).toFixed(4)}, expected ${maxM}`);
for (const okc of [0, 27, 45, 60, qs.length]) {
  const score = okc * per, pctOfPaper = maxM ? score / maxM * 100 : 0, pctOfItems = okc / qs.length * 100;
  if (Math.abs(pctOfPaper - pctOfItems) > 1e-6) errs.push(`mark arithmetic: ${okc} correct gives ${pctOfPaper.toFixed(2)}% of the paper but ${pctOfItems.toFixed(2)}% of the items`);
  if (score > maxM + 1e-9) errs.push(`mark arithmetic: ${okc} correct scores ${score} which exceeds ${maxM}`);
}

const stds = [...new Set(qs.map(q => q.standard))];
console.log(`marks: ${bp.questions} questions x ${bp.marks_per_question} = ${(bp.questions*bp.marks_per_question).toFixed(2)} of ${bp.marks} (27 correct = ${(27*bp.marks_per_question).toFixed(2)} = ${(27*bp.marks_per_question/bp.marks*100).toFixed(1)}%)`);
console.log(`bank: ${qs.length} of ${TARGET} authored | remaining ${bank.remaining} | ${refs.size} distinct paragraphs | standards: ${stds.join(', ')}`);
console.log('answer positions: ' + pos.map((p, i) => `${i}:${p} (${(share[i]*100).toFixed(0)}%)`).join(' | '));
console.log('per topic: ' + Object.entries(perTopic).sort((a, b) => a[0] - b[0]).map(([k, v]) => `T${k} ${v}/${(bp.items?.[k - 1]?.questions) ?? '?'}`).join(' | '));
if (errs.length) { errs.slice(0, 30).forEach(e => console.log('  FAIL ' + e)); console.log(`failing checks: ${errs.length}`); process.exit(1); }
console.log(`pass: ${qs.length} questions, four options each with a stated reason for every option, and the bank matches the paper blueprint`);
console.log(`citations: ${textChecked} مقابلة على النص المحفوظ · ${refChecked} على قائمة المراجع (النصوص المحمية مش في الريبو)`);
