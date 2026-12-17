// Gate: no question may render an English side with an empty English explanation.
// It tests the app's OWN qEN() as shipped in the file, not an idealised copy,
// so a template that drops the explanation field fails here.
// Usage: node tests/check_en_exp.mjs path/to/app.html
// Exit 0 = pass, 1 = at least one question would render an empty English explanation.
import { readFileSync } from 'node:fs';

const file = process.argv[2];
if (!file) { console.error('usage: node check_en_exp.mjs <app.html>'); process.exit(2); }
const html = readFileSync(file, 'utf8');

function sliceBalanced(src, openAt) {
  let depth = 0, inStr = false, esc = false, quote = '';
  for (let i = openAt; i < src.length; i++) {
    const c = src[i];
    if (inStr) {
      if (esc) esc = false;
      else if (c === '\\') esc = true;
      else if (c === quote) inStr = false;
      continue;
    }
    if (c === '"' || c === "'" || c === '`') { inStr = true; quote = c; continue; }
    if (c === '{') depth++;
    else if (c === '}') { depth--; if (depth === 0) return src.slice(openAt, i + 1); }
  }
  throw new Error('unbalanced braces at ' + openAt);
}

function extractData(src) {
  const at = src.indexOf('const D =');
  if (at < 0) throw new Error('const D = not found');
  return JSON.parse(sliceBalanced(src, src.indexOf('{', at)));
}

function extractQEN(src) {
  const at = src.indexOf('function qEN(');
  if (at < 0) throw new Error('qEN() not found: cannot verify what the app renders');
  const open = src.indexOf('{', at);
  return src.slice(at, open) + sliceBalanced(src, open);
}

const D = extractData(html);
const q = D.q || [];
const src = extractQEN(html);
// eslint-disable-next-line no-eval
const qEN = eval('(' + src + ')');

const bad = [];
let withEN = 0;
q.forEach((x, i) => {
  let en = null;
  try { en = qEN(x); } catch (e) { bad.push({ pos: i + 1, std: x[0], threw: String(e.message) }); return; }
  if (!en) return;
  withEN++;
  const noOpts = !Array.isArray(en.opts) || en.opts.length !== 4 || en.opts.some(o => !String(o || '').trim());
  const noExp = !String(en.exp || '').trim();
  if (noOpts || noExp) bad.push({ pos: i + 1, std: x[0], noOpts, noExp });
});

console.log(`file: ${file}`);
console.log(`questions: ${q.length} | with an English side: ${withEN} | failing: ${bad.length}`);
if (bad.length) {
  for (const b of bad.slice(0, 20)) console.log(`  pos ${b.pos} ${b.std}: options_missing=${b.noOpts} explanation_missing=${b.noExp}${b.threw ? ' threw=' + b.threw : ''}`);
  process.exit(1);
}
console.log('pass: every English side the app renders has four options and a non-empty explanation');
