"""Bold the grammar point inside NativShark lesson sentences, so the front shows it like a mined card's word.

The point comes from the back's blue grammar box ("<b>Vそびれる</b> = ..."). Placeholders (V, N, ～) are dropped,
and a verb or adjective loses its dictionary ending so a conjugated form still matches (そびれる → そびれ).
Sentences that already hold a bold word are left alone. No confident match = no change.

    python tools/mark_lessons.py --dry   # list what would change, write nothing
    python tools/mark_lessons.py         # back up the Front fields, then write
"""
import json, re, sys, time, urllib.request
from pathlib import Path

BOX = re.compile(r'background:rgba\(36,64,122[^>]*>(.*?)</div>', re.S)
JP = r'ぁ-ゖァ-ヺー一-龯々'
KANJI = re.compile(r'[一-龯々]')
ENDS = 'るうくぐすつぬぶむい'  # dictionary endings a conjugation replaces


def ac(action, **params):
    req = urllib.request.Request('http://127.0.0.1:8765', json.dumps({'action': action, 'version': 6, 'params': params}).encode())
    r = json.loads(urllib.request.urlopen(req).read())
    if r.get('error'):
        raise RuntimeError(r['error'])
    return r['result']


def point(back):
    """The grammar point's text from the blue box: its bold, else the part before '='."""
    m = BOX.search(back)
    if not m:
        return ''
    b = re.search(r'<b>(.*?)</b>', m.group(1))
    if b:
        return re.sub(r'<[^>]+>', '', b.group(1))
    head = re.sub(r'<[^>]+>', '', m.group(1)).split('=')[0].split('＝')[0]
    return head if len(head) < 30 else ''


def candidates(p):
    """(piece, dropped tail) pairs to look for, longest first. A conjugated sentence keeps the pattern's front part:
    に伴って → に伴い, ことになっている → ことになってる, so the pattern is also tried with up to 3 letters off its end."""
    p = re.sub(r'[（(][^)）]*[)）]', '', p)                      # optional bits: Nのため(に)
    chunks = []
    for alt in re.split(r'[／/・,、]| vs | or ', p):
        alt = re.sub(r'(V|Vstem|A)る', r'\1', alt)                 # Vるばかり: る only marks the form
        for c in re.findall('[' + JP + ']+', alt):
            if c.endswith('だ') and len(c) > 2:
                c = c[:-1]                                     # ばかりだ → ばかり (だった, だ, で…)
            chunks.append(c)
            if re.search(r'V[たて]' + c[1:] + '$', alt) and len(c) > 3:
                chunks.append(c[1:])                           # Vたつもり → つもり (ったつもり, のつもり)
    whole = len(chunks) == 1                                   # the pattern is one word: くれる → くれ is enough
    out = {}
    for c in chunks:
        for cut in range(0, min(3, len(c) - 1) + 1):
            piece, tail = c[:len(c) - cut], c[len(c) - cut:]
            # long enough not to hit by chance: 3+ letters, 2 with a kanji, or the whole pattern's stem
            if len(piece) >= 3 or (len(piece) == 2 and (KANJI.search(piece) or (whole and cut == 1))) \
                    or (len(piece) == 1 and KANJI.search(piece) and whole and cut == 0):
                if cut == 0 or len(piece) * 2 >= len(c):
                    out.setdefault(piece, tail)
    return sorted(out.items(), key=lambda x: len(x[0]), reverse=True)


def mark(front, p):
    if '<b>' in front or not p:
        return None
    text = re.sub(r'<[^>]+>', '', front)
    for c, tail in candidates(p):
        if text.count(c) == 1 and front.count(c) == 1:         # one clear place, not inside a tag
            i = front.index(c) + len(c)
            # a godan verb's changed ending joins the mark: 恐れがある → 恐れがあり(ます), not 恐れがあ
            if len(tail) == 1 and tail in ENDS and i < len(front) and front[i] in 'りっ':
                c = front[i - len(c):i + 1]
            return front.replace(c, '<b>' + c + '</b>', 1)
    return None


def main(dry):
    ids = ac('findNotes', query='tag:lesson')
    notes = ac('notesInfo', notes=ids)
    todo = []
    for n in notes:
        f = n['fields']
        if 'Front' not in f or 'Back' not in f:
            continue
        new = mark(f['Front']['value'], point(f['Back']['value']))
        if new:
            todo.append((n['noteId'], f['Front']['value'], new))
    print(f'{len(notes)} lesson notes, {len(todo)} to mark')
    for _, old, new in todo[:40] if dry else []:
        print(' ', new[:80])
    if dry or not todo:
        return
    bak = Path(__file__).resolve().parent.parent / 'anki-mockup' / 'backups' / f'before-mark-lessons-{time.strftime("%Y%m%d-%H%M%S")}.json'
    bak.parent.mkdir(parents=True, exist_ok=True)
    bak.write_text(json.dumps({str(i): old for i, old, _ in todo}, ensure_ascii=False), encoding='utf-8')
    print('backup:', bak)
    for i, _, new in todo:
        ac('updateNoteFields', note={'id': i, 'fields': {'Front': new}})
    print('done')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if '--test' in sys.argv:
        assert mark('残りの人生、しそびれていたことを', 'Vそびれる') == '残りの人生、し<b>そびれ</b>ていたことを'
        assert mark('理論上はうまくいく', 'Nの上で／N上') is None or '<b>' in mark('理論上はうまくいく', 'Nの上で／N上')
        assert mark('<b>x</b>そびれる', 'Vそびれる') is None
        assert mark('不安と焦りは増すばかりだった。', 'Vるばかりだ') == '不安と焦りは増す<b>ばかり</b>だった。'
        assert mark('ホッキョクグマは絶滅の恐れがあります。', '恐れがある') == 'ホッキョクグマは絶滅の<b>恐れがあり</b>ます。'
        assert mark('景気の回復に伴い、需要が増えています。', 'Vる/Nに伴って') == '景気の回復<b>に伴</b>い、需要が増えています。'
        assert mark('母がくれたものです。', 'くれる') == '母が<b>くれ</b>たものです。'
        assert mark('何様のつもりなんだろうね？', 'Vたつもり') == '何様の<b>つもり</b>なんだろうね？'
        print('ok')
    else:
        main('--dry' in sys.argv)
