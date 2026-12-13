'use strict';
/*
 * فحص بنك الأسئلة: ١٠ أسئلة على الأقل لكل معيار من الـ15، كل سؤال ٤ اختيارات،
 * إجابة صح واحدة، شرح، مرجع فقرة، ومفيش سؤال مكرر.
 * التشغيل: node qbank/verify-questions.mjs [--require-all]
 */
import { readdirSync, readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const REQUIRED = ['IFRS 15', 'IFRS 16', 'IFRS 9', 'IFRS 13', 'IFRS 18', 'IAS 2', 'IAS 7', 'IAS 12', 'IAS 16', 'IAS 21', 'IAS 23', 'IAS 36', 'IAS 37', 'IAS 38', 'IAS 40'];
const MIN = 10;
const dir = join(dirname(fileURLToPath(import.meta.url)), 'questions');
const requireAll = process.argv.includes('--require-all');

let errors = 0;
const err = (m) => { errors++; console.log('FAIL: ' + m); };
const counts = new Map();
const stems = new Map();

let files = [];
try { files = readdirSync(dir).filter((f) => f.endsWith('.json')); } catch { console.log('FAIL: no questions folder'); process.exit(1); }

for (const f of files) {
  let doc;
  try { doc = JSON.parse(readFileSync(join(dir, f), 'utf8')); } catch (e) { err(f + ': JSON مش سليم — ' + e.message); continue; }
  const std = doc.standard;
  if (!std) { err(f + ': مفيش standard'); continue; }
  const qs = Array.isArray(doc.questions) ? doc.questions : [];
  counts.set(std, (counts.get(std) || 0) + qs.length);
  if (qs.length < MIN) err(`${std}: ${qs.length} سؤال، المطلوب ${MIN} على الأقل`);
  const dist = [0, 0, 0, 0];
  qs.forEach((q, i) => {
    const tag = `${std} ${q.id || '#' + (i + 1)}`;
    if (!q.stem_ar || q.stem_ar.trim().length < 15) err(`${tag}: نص السؤال ناقص`);
    if (!Array.isArray(q.options_ar) || q.options_ar.length !== 4) err(`${tag}: لازم ٤ اختيارات`);
    if (!Number.isInteger(q.correct) || q.correct < 0 || q.correct > 3) err(`${tag}: مؤشر الإجابة الصح غلط`);
    else dist[q.correct]++;
    if (!q.explain_ar || q.explain_ar.trim().length < 20) err(`${tag}: مفيش شرح كافي`);
    if (!q.ref) err(`${tag}: مفيش مرجع فقرة`);
    const opts = (q.options_ar || []).map((x) => String(x).trim());
    if (new Set(opts).size !== opts.length) err(`${tag}: اختيارات مكررة`);
    const key = String(q.stem_ar).replace(/\s+/g, ' ').trim();
    if (stems.has(key)) err(`${tag}: سؤال مكرر (نفس ${stems.get(key)})`); else stems.set(key, tag);
  });
  // فحص تناقض الإجابة مع الشرح: لو الشرح مبيذكرش نص الإجابة الصح ولا أي جزء منه،
  // يبقى ممكن الشرح بيتكلم عن اختيار تاني — بنطلعه تحذير للمراجعة اليدوية.
  const norm = (t) => String(t)
    .replace(/[\u064B-\u0652\u0670\u06D6-\u06ED]/g, '')
    .replace(/[\u0660-\u0669]/g, (d) => String(d.charCodeAt(0) - 0x0660))
    .replace(/[\u06F0-\u06F9]/g, (d) => String(d.charCodeAt(0) - 0x06F0))
    .replace(/[\u060C\u061B.,:;!?()\[\]{}«»"'\-–—]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
  const mismatch = [];
  qs.forEach((q, i) => {
    const tag = `${std} ${q.id || '#' + (i + 1)}`;
    const ans = norm((q.options_ar || [])[q.correct] || '');
    const exp = norm(q.explain_ar || '');
    if (!ans || !exp) return;
    const tokens = ans.split(' ').filter((t) => t.length > 1);
    const hit = exp.includes(ans) || tokens.some((t) => exp.includes(t));
    if (!hit) mismatch.push(tag);
  });
  if (mismatch.length) console.log(`  تحذير: ${mismatch.length} سؤال الشرح فيه مش بيذكر نص الإجابة (مراجعة يدوية): ${mismatch.join(', ')}`);
  const total = dist.reduce((a, b) => a + b, 0);
  if (total && Math.max(...dist) / total > 0.5) console.log(`  تنبيه: ${std} — ${Math.round(Math.max(...dist) / total * 100)}٪ من الإجابات في موضع واحد`);
}

console.log('\nالتغطية:');
let missing = 0;
for (const s of REQUIRED) {
  const n = counts.get(s) || 0;
  if (n < MIN) missing++;
  console.log(`  ${s.padEnd(9)} ${String(n).padStart(3)} سؤال ${n >= MIN ? '✓' : '— ناقص'}`);
}
const all = [...counts.values()].reduce((a, b) => a + b, 0);
console.log(`\n${REQUIRED.length} معيار، ${REQUIRED.length - missing} مغطى، ${missing} ناقص، ${all} سؤال، ${errors} خطأ.`);

if (errors) process.exit(1);
if (requireAll && missing) { console.log('FAIL: --require-all ولسه فيه معايير ناقصة'); process.exit(1); }
process.exit(0);
