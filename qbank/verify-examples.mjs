'use strict';
/*
 * فحص أمثلة القيود: كل قيد لازم مدين = دائن، وكل معيار من الـ15 لازم مثالين على الأقل.
 * التشغيل: node qbank/verify-examples.mjs            (يفحص الموجود ويطبع التغطية)
 *          node qbank/verify-examples.mjs --require-all   (يفشل لو أي معيار ناقص)
 */
import { readdirSync, readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const REQUIRED = ['IFRS 15', 'IFRS 16', 'IFRS 9', 'IFRS 13', 'IFRS 18', 'IAS 2', 'IAS 7', 'IAS 12', 'IAS 16', 'IAS 21', 'IAS 23', 'IAS 36', 'IAS 37', 'IAS 38', 'IAS 40'];
const MIN_EXAMPLES = 2;
const dir = join(dirname(fileURLToPath(import.meta.url)), 'examples');
const requireAll = process.argv.includes('--require-all');

let errors = 0;
const found = new Map();

function err(msg) { errors++; console.log('FAIL: ' + msg); }

let files = [];
try { files = readdirSync(dir).filter((f) => f.endsWith('.json')); } catch (e) { console.log('FAIL: no examples folder'); process.exit(1); }

for (const f of files) {
  let doc;
  try { doc = JSON.parse(readFileSync(join(dir, f), 'utf8')); } catch (e) { err(f + ': JSON مش سليم — ' + e.message); continue; }
  const std = doc.standard;
  if (!std) { err(f + ': مفيش standard'); continue; }
  const list = Array.isArray(doc.examples) ? doc.examples : [];
  found.set(std, list.length);
  if (list.length < MIN_EXAMPLES) err(`${std}: ${list.length} مثال بس، المطلوب ${MIN_EXAMPLES}`);
  list.forEach((ex, i) => {
    const tag = `${std} ${ex.id || '#' + (i + 1)}`;
    ['scenario_ar', 'scenario_en', 'workings_ar', 'workings_en'].forEach((k) => { if (!ex[k] || String(ex[k]).trim().length < 20) err(`${tag}: ${k} ناقص أو قصير`); });
    if (!Array.isArray(ex.refs) || !ex.refs.length) err(`${tag}: مفيش مرجع فقرة`);
    if (ex.no_entry) {
      if (!ex.note_ar || !ex.note_en) err(`${tag}: no_entry من غير شرح`);
      return;
    }
    if (!Array.isArray(ex.entries) || !ex.entries.length) { err(`${tag}: مفيش قيود`); return; }
    ex.entries.forEach((en, j) => {
      const lines = Array.isArray(en.lines) ? en.lines : [];
      if (lines.length < 2) { err(`${tag} قيد ${j + 1}: أقل من سطرين`); return; }
      let dr = 0, cr = 0;
      lines.forEach((l) => {
        if (!l.account_ar || !l.account_en) err(`${tag} قيد ${j + 1}: سطر بدون اسم حساب`);
        if (typeof l.debit !== 'number' || typeof l.credit !== 'number') err(`${tag} قيد ${j + 1}: مدين/دائن مش أرقام`);
        if (l.debit < 0 || l.credit < 0) err(`${tag} قيد ${j + 1}: قيمة سالبة`);
        if (l.debit > 0 && l.credit > 0) err(`${tag} قيد ${j + 1}: سطر فيه مدين ودائن مع بعض`);
        dr += Number(l.debit) || 0;
        cr += Number(l.credit) || 0;
      });
      if (dr === 0 && cr === 0) err(`${tag} قيد ${j + 1}: قيد كله أصفار — مش قيد حقيقي`);
      else if (Math.abs(dr - cr) > 0.005) err(`${tag} قيد ${j + 1}: مدين ${dr} ≠ دائن ${cr}`);
    });
  });
}

console.log('\nالتغطية:');
let missing = 0;
for (const s of REQUIRED) {
  const n = found.get(s) || 0;
  if (n < MIN_EXAMPLES) missing++;
  console.log(`  ${s.padEnd(9)} ${String(n).padStart(2)} مثال ${n >= MIN_EXAMPLES ? '✓' : '— ناقص'}`);
}
console.log(`\n${REQUIRED.length} معيار، ${REQUIRED.length - missing} مغطى، ${missing} ناقص، ${files.length} ملف، ${errors} خطأ.`);

if (errors > 0) process.exit(1);
if (requireAll && missing > 0) { console.log('FAIL: --require-all ولسه فيه معايير ناقصة'); process.exit(1); }
process.exit(0);
