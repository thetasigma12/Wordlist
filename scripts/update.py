#!/usr/bin/env python3
"""Write the public word list: every entry scored 50 or more, as WORD;SCORE, in alphabetical order.

usage: update.py WORDS MARKS EDITS... --hold HOLD [--out boaz-wordlist.txt] [--min 50] [--force]
  WORDS, MARKS  the starting list and its scores (words.txt, marks.txt)
  EDITS         every page of the saved changes, one JSON record per line
  HOLD          entries still waiting to be looked at, which are left out

It stops without writing if something looks wrong, such as a list that has changed by more than 5% since the last one.
"""
import argparse, json, os, re, sys

def base(words, marks):
    t = open(words, encoding='ascii').read().rstrip('\n')
    hx = lambda c: int(c, 36)
    out, i, w = [], 0, ''
    for m in re.finditer(r'([0-9a-z])([A-Z]*)', t):          # letters shared with the word before, then the rest
        w = w[:hx(m[1])] + m[2]; out.append(w)
    if out[-1] == '': out.pop()                              # the file closes with a bare 0
    m = open(marks, encoding='utf-8', newline='').read()
    nl = m.index('\n'); H = json.loads(m[:nl]); B = nl + 1
    pal = {}
    for i, v in enumerate(H['pal'][H['cols'][0]]):
        q = 35 + i
        if q >= 92: q += 1
        if q >= 127: q += 0xC0 - 127
        pal[chr(q)] = v
    wd = len(H['cols']) + 8
    if len(out) != H['n'] or len(m) < B + wd * H['n']: sys.exit(f'The starting list is incomplete: {len(out)} words, {H["n"]} expected.')
    if any(a >= b for a, b in zip(out, out[1:])): sys.exit('The starting list is out of order.')
    return {w: s for k, w in enumerate(out) if isinstance(s := pal.get(m[B + wd * k]), int) and 0 <= s <= 100}

def edits(files):
    E, H, n = {}, {}, 0
    for f in files:
        for line in open(f, encoding='utf-8'):
            if not line.startswith('{'): continue
            d = json.loads(line).get('data')
            if not isinstance(d, dict): continue
            n += 1
            for w, s in (d.get('s') or {}).items():
                if re.fullmatch('[A-Z]{2,25}', w) and (s is None or isinstance(s, int) and -1 <= s <= 100):
                    E[w] = s
                    try: H[w] = json.loads((d.get('h') or {}).get(w) or '[]')[-1]      # when it was last scored: [day, score, time in ms]
                    except (ValueError, IndexError, TypeError): H[w] = ['']
    return E, H, n

def main():
    a = argparse.ArgumentParser(); a.add_argument('words'); a.add_argument('marks'); a.add_argument('edits', nargs='+')
    a.add_argument('--out', default='boaz-wordlist.txt'); a.add_argument('--min', type=int, default=50); a.add_argument('--hold', required=True); a.add_argument('--force', action='store_true')
    a = a.parse_args()
    L = base(a.words, a.marks); E, H, n = edits(a.edits)
    if n < 400 and not a.force: sys.exit(f'Only {n} records of saved changes were read. Some pages are missing.')
    for w, s in E.items():                                    # None: back to the starting score. -1: removed.
        if s is None: continue
        if s < 0: L.pop(w, None)
        else: L[w] = s
    # entries still to be looked at are left out until they are
    d = next(x for x in (json.loads(l).get('data') for l in open(a.hold, encoding='utf-8') if l.startswith('{')) if x and 'hold' in x)
    for w in d['hold']:
        h, t = H.get(w, ['']), d['since']
        done = len(h) > 2 and h[2] >= t if isinstance(t, int) else h[0] >= t
        if E.get(w) is None or not done: L.pop(w, None)
    new = {w: s for w, s in L.items() if s >= a.min}
    old = {}
    if os.path.exists(a.out): old = {w: int(s) for w, s in (l.rstrip('\n').split(';') for l in open(a.out))}
    add, gone, ch = len(new.keys() - old), len(old.keys() - new), sum(old[w] != new[w] for w in new.keys() & old)
    if old and not a.force and add + gone > len(old) * .05: sys.exit(f'{add} added and {gone} removed is more than 5% of the list, so nothing was written.')
    with open(a.out, 'w', encoding='ascii', newline='\n') as f: f.writelines(f'{w};{new[w]}\n' for w in sorted(new))
    print(f'{len(new):,} entries: {add:,} added, {gone:,} removed, {ch:,} rescored')

if __name__ == '__main__': main()
