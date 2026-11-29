// Checks the audit report: every section is there, and every `path:line` citation points at a real line.
// Citations are relative to C:\Dev\Bento, e.g. `Bento/bundle/theme/ridge.js:120` or `Bento Helper/addon/jisho.py:12`.
import { readFileSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, '..', '..', '..');  // C:\Dev\Bento
const file = process.argv[2] || join(here, '2026-11-29.md');
const text = readFileSync(file, 'utf8');

const sections = ['## Visual', '## UX', '## Code trim', '## Security', '## Impeccable'];
const missing = sections.filter(s => !text.includes(s));
const bad = [];
let count = 0;
for (const m of text.matchAll(/`([^`\n]+?\.(?:py|js|css|json|html|md)):(\d+)(?:-\d+)?`/g)) {
  count++;
  const p = join(root, m[1]);
  if (!existsSync(p)) { bad.push(`${m[1]} (no such file)`); continue; }
  const lines = readFileSync(p, 'utf8').split('\n').length;
  if (+m[2] < 1 || +m[2] > lines) bad.push(`${m[1]}:${m[2]} (file has ${lines} lines)`);
}
if (missing.length) console.log('MISSING SECTIONS: ' + missing.join(', '));
if (bad.length) console.log('BAD CITATIONS:\n  ' + bad.join('\n  '));
if (count < 10) console.log(`TOO FEW CITATIONS: ${count}`);
if (missing.length || bad.length || count < 10) process.exit(1);
console.log(`AUDIT REPORT OK (${count} citations)`);
