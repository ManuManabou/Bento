// Stretch the bold focus word on NativShark vocab cards over the whole phrase as the sentence says it:
// 二の足を踏む marked as <b>二の足</b>踏んでる → <b>二の足踏んでる</b>. Uses the card's own ending rules (lookup.js).
// Lesson cards too, when their grammar point is a plain word. Only widens a mark, never moves or shrinks it. No match = no change.
//   node tools/mark_phrases.js --dry   list what would change
//   node tools/mark_phrases.js         back up the Front fields, then write
const fs = require('fs'), path = require('path');
const NL = String.fromCharCode(10);
const src = fs.readFileSync(path.join(__dirname, '..', 'helper', 'web', 'lookup.js'), 'utf8').split(NL).map(l => l.trimEnd()).join(NL);
eval(src.slice(src.indexOf('function ahDeinflect'), src.indexOf('// </deinflect>')));

const ac = async (action, params = {}) => {
  const r = await (await fetch('http://127.0.0.1:8765', { method: 'POST', body: JSON.stringify({ action, version: 6, params }) })).json();
  if (r.error) throw new Error(r.error);
  return r.result;
};

// Ways the sentence may say the phrase: particles dropped (二の足踏む) or が↔の swapped (身に覚えのない).
function variants(w) {
  let out = [''];
  [...w].forEach((ch, i) => {
    const ways = i && i < w.length - 1 && 'をがはにも'.includes(ch) ? [ch, '', ch === 'が' ? 'の' : ch] : [ch];
    out = out.flatMap(v => ways.map(x => v + x));
  });
  return new Set(out);
}

function fits(span, vs) {
  return vs.has(span) || ahDeinflect(span).some(b => vs.has(b.base));
}

// The mark must stop where a word can end: before a non-kana letter or a particle/copula,
// and not inside 下さい (並べてく|ださい), いただく, ありがとう or こうなる.
function ends(span, next) {
  if (!/^[ぁ-ゖ]/.test(next) || next.startsWith('くだ')) return true;
  if (/(く|いた)$/.test(span) && next[0] === 'だ' || /あり$/.test(span) && next[0] === 'が' || /こう$/.test(span) && next[0] === 'な' || /ませ$/.test(span) && next[0] === 'ん') return false;
  return 'よねなのかわさぞぜでにをはがもとやしじんこだみすどめあごほせまおらべ'.includes(next[0]);
}

// Longest span of the sentence that holds the old mark and reads as the word.
function widen(front, word) {
  const m = front.match(/<b>(.*?)<\/b>/);
  if (!m || /<b>.*<b>/s.test(front) || m[1] === word) return null;
  const head = front.slice(0, m.index), bold = m[1], tail = front.slice(m.index + m[0].length);
  if (/<[^>]+>/.test(bold)) return null;
  const vs = variants(word);
  let best = null;
  for (let a = 0; a <= Math.min(head.length, word.length); a++) {
    const pre = head.slice(head.length - a);
    if (/[<>]/.test(pre)) break;
    for (let z = 0; z <= Math.min(tail.length, word.length + 10); z++) {
      const post = tail.slice(0, z);
      if (/[<>\s、。！？!?「」]/.test(post)) break;
      const span = pre + bold + post;
      if ((a || z) && (vs.has(span) || ends(span, tail.slice(z).replace(/<[^>]+>/g, '')) && fits(span, vs)) && (!best || span.length > best.span.length)) best = { a, z, span };
    }
  }
  if (!best) return null;
  return head.slice(0, head.length - best.a) + '<b>' + best.span + '</b>' + tail.slice(best.z);
}

if (require.main !== module) module.exports = { widen };
else (async () => {
  const dry = process.argv.includes('--dry');
  const ids = await ac('findNotes', { query: 'tag:nativshark (tag:vocab OR tag:lesson)' });
  const notes = await ac('notesInfo', { notes: ids });
  const changes = [], left = [];
  for (const n of notes) {
    const front = n.fields.Front.value, back = n.fields.Back.value;
    const m = back.match(/<b>(.*?)<\/b>/);
    if (!m) continue;
    const word = m[1].replace(/<[^>]+>/g, '').replace(/\s*[(（].*$/, '').trim();
    if (!word || /[A-Za-z～〜／/＋+=]/.test(word)) continue;     // a lesson pattern (Vられる), not a plain word
    const out = widen(front, word);
    if (out) changes.push([n.noteId, front, out]);
    else {
      const b = (front.match(/<b>(.*?)<\/b>/) || [])[1];
      if (b && b !== word && word.startsWith(b)) left.push(`${word}  |  ${front.replace(/<[^>]+>/g, '')}  [${b}]`);
    }
  }
  for (const [, , out] of changes) console.log(out.replace(/\n/g, ' '));
  console.log(`\n${changes.length} widened; ${left.length} part-marked left:`);
  left.forEach(l => console.log('  ' + l.replace(/\n/g, ' ')));
  if (dry || !changes.length) return;
  const bak = path.join(__dirname, '..', 'anki-mockup', 'backups', `before-mark-phrases-${new Date().toISOString().replace(/\D/g, '').slice(0, 14)}.json`);
  fs.writeFileSync(bak, JSON.stringify(changes.map(([id, front]) => ({ id, front })), null, 1));
  for (const [id, , out] of changes) await ac('updateNoteFields', { note: { id, fields: { Front: out } } });
  console.log('written; backup ' + bak);
})();
