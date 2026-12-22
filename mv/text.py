"""Tal till text på den egna datorn, undertexter och en sammanhängande text. Ljudet skickas inte till någon tjänst.

arbete/rattningar.json: {"byt": [["fel", "rätt"]], "segment": {"12": "hela raden omskriven", "13": null}}
null tar bort raden (omtagningar). Ändra aldrig vad talaren säger."""
import json, subprocess
from .brand import ROOT
MODELL = ROOT / 'models/kb-whisper-large-q5_0.bin'
RAD, MAXTECKEN, MAXTID = 42, 84, 6.5

def skriv_ut(p):
    if not MODELL.exists(): raise SystemExit('Språkmodellen saknas. Kör ./installera.sh')
    wav = p.arbete / 'tal.wav'; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(p.ljud), '-map', '0:a:0', '-ac', '1', '-ar', '16000', str(wav)], check=True)
    subprocess.run(['whisper-cli', '-m', str(MODELL), '-l', 'sv', '-f', str(wav), '-oj', '-of', str(p.arbete / 'tal'), '-np', '--prompt', ', '.join([p['talare'], p.titel] + p.get('ord', []))], check=True, stdout=subprocess.DEVNULL)
    wav.unlink(); r = p.arbete / 'rattningar.json'
    if not r.exists(): r.write_text('{\n "byt": [],\n "segment": {}\n}\n')
    with open(p.arbete / 'tal-numrerat.txt', 'w') as f:
        for i, (a, b, t) in enumerate(_segment(p)): f.write('%d\t%.1f\t%s\n' % (i, a, t))
    print('Läs igenom arbete/tal-numrerat.txt och skriv rättningar i arbete/rattningar.json')

def _segment(p):
    for s in json.loads((p.arbete / 'tal.json').read_text(errors='replace'))['transcription']: yield s['offsets']['from'] / 1000, s['offsets']['to'] / 1000, s['text'].strip()
def _rattat(p):
    r = p.las('rattningar.json')
    for i, (a, b, t) in enumerate(_segment(p)):
        t = r['segment'].get(str(i), t)
        if not t or b <= p.start + .3 or a >= p.slut: continue
        for x, y in r['byt']: t = t.replace(x, y)
        yield max(a, p.start), min(b, p.slut), t
def _rader(t):
    v = [k for k, c in enumerate(t) if c == ' ']
    if len(t) <= RAD or not v: return t
    k = min(v, key=lambda k: max(k, len(t) - k - 1) - (4 if t[k - 1] in ',.:' else 0)); return t[:k] + '\n' + t[k + 1:]
def _dela(a, b, t):
    v = [k for k, c in enumerate(t) if c == ' ']
    if len(t) <= MAXTECKEN or not v: return [(a, b, t)]
    k = min(v, key=lambda k: abs(k - len(t) / 2) - (8 if t[k - 1] in ',.:' else 0)); m = a + (b - a) * k / len(t); return _dela(a, m, t[:k]) + _dela(m, b, t[k + 1:])

def undertexter(p):
    ut = []
    for s in _rattat(p):
        for a, b, t in _dela(*s):
            if ut:
                A, B, T = ut[-1]
                if a - B < .9 and len(T) + len(t) < MAXTECKEN and b - A <= MAXTID and not (T[-1] in '.?!' and len(T) > 25): ut[-1] = (A, b, T + ' ' + t); continue
            ut.append((a, b, t))
    tid = lambda s: (lambda m: '%02d:%02d:%02d,%03d' % (m // 3600000, m // 60000 % 60, m // 1000 % 60, m % 1000))(round(p.filmtid(s) * 1000)); srt = []
    for i, (a, b, t) in enumerate(ut):
        nasta = ut[i + 1][0] if i + 1 < len(ut) else p.slut + .5; b = min(max(b, a + len(t) / 17, a + 1.2), max(nasta, a + .5), a + 9)
        srt.append('%d\n%s --> %s\n%s\n' % (i + 1, tid(a), tid(b), _rader(t)))
    (p.export / 'undertexter-sv.srt').write_text('\n'.join(srt)); _sammanhangande(p, ut); print(len(ut), 'undertexter')

def kapitel(p):
    """Var varje ny bild börjar, i filmens tid. Rubrikerna skrivs i film.json: "kapitel": {"3": "Rubrik"} (bildens nummer)."""
    forsta = {}
    if (p.arbete / 'bildbyten.json').exists():
        for e in p.las('bildbyten.json'): forsta.setdefault(e['slide'], max(e['start'], p.start))
    return [(forsta[int(n)], r) for n, r in sorted(p.get('kapitel', {}).items(), key=lambda x: int(x[0])) if int(n) in forsta]

def _sammanhangande(p, ut):
    """Hela talet som en lång text med rubriker, utan tider."""
    kap, text, stycke, slut = kapitel(p), ['# ' + p.titel, '*%s, %s*' % (p['talare'], p['datum'])], [], None
    def tom():
        if stycke: text.append(' '.join(stycke)); stycke.clear()
    for a, b, t in ut:
        ny_mening = not stycke or (stycke[-1][-1] in '.?!' and not stycke[-1].endswith('...') and not t[0].islower())
        if ny_mening and stycke and (a - slut > 1.5 or sum(map(len, stycke)) > 600): tom()
        rubrik = None
        while kap and ny_mening and kap[0][0] <= a + 1: rubrik = kap.pop(0)[1]
        if rubrik: tom(); text.append('## ' + rubrik)
        stycke.append(t); slut = b
    tom(); (p.export / 'transkribering.md').write_text('\n\n'.join(text) + '\n')
