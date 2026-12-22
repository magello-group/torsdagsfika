"""När presentationens bilder visas och vilken kamera som visas däremellan. Tider i ljudspårets sekunder."""
import numpy as np
from .brand import FPS
NY_BILD, NYTT_STEG = 16.0, 11.0    # så länge visas en ny bild / ett nytt steg
PAMINN_EFTER, PAMINN = 60.0, 12.0  # pratar talaren längre än så om samma bild visas den en gång till
MIN_REST, MERGE_GAP = 6.0, 6.0
TONA, BYT = 0.6, 0.4               # bilden glider in och tonas ut, byte mellan två steg
NARA, VID = [28, 22, 34, 25, 31], [9, 12, 8, 11]      # mest närbild, vidvinkel då och då

class Klipplista:
    def __init__(self, p):
        self.p, self.total = p, p.slut + 2; fil = p.arbete / 'bildbyten.json'
        tl = p.las('bildbyten.json') if p.get('presentation') and fil.exists() else []
        self.tl = tl = [e for i, e in enumerate(tl) if e['end'] - e['start'] >= 1.2 or i == 0]      # hoppa över lägen som blinkar förbi
        self.starts = [e['start'] for e in tl]; meningar = []
        if (p.arbete / 'tal.json').exists():
            import json
            s = json.loads((p.arbete / 'tal.json').read_text(errors='replace'))['transcription']
            meningar = [b['offsets']['from'] / 1000 for a, b in zip(s, s[1:]) if a['text'].strip()[-1:] in ('.', '?', '!')]
        rutor, self.paminnelser = [], []
        for e in tl:
            s, slut = max(e['start'], p.start), min(e['end'], self.total); dur = slut - s
            if dur <= 0: continue
            hall = NY_BILD if e['step'] == 0 else NYTT_STEG
            if dur - hall < MIN_REST: hall = dur
            rutor.append([s, s + hall])
            if dur >= PAMINN_EFTER:                    # ungefär 60 % in, där en ny mening börjar
                mal, lo, hi = s + .6 * dur, s + hall + 15, slut - PAMINN - MIN_REST
                k = [t for t in meningar if lo <= t <= hi]; t = min(k, key=lambda t: abs(t - mal)) if k else min(max(mal, lo), hi)
                rutor.append([t, t + PAMINN]); self.paminnelser.append((e['slide'], round(t, 1)))
        self.wins = []
        for s, t in sorted(rutor):
            if self.wins and s - self.wins[-1][1] < MERGE_GAP: self.wins[-1][1] = max(self.wins[-1][1], t)
            else: self.wins.append([s, t])
        self._cuts, t, i = [], p.start, 0
        while t < self.total:
            self._cuts.append((t, 'nara')); t += NARA[i % 5]; self._cuts.append((t, 'vid')); t += VID[i % 4]; i += 1
        self._ct = [c[0] for c in self._cuts]; self._prog = self._program()

    def lage(self, t): return max(int(np.searchsorted(self.starts, t, side='right')) - 1, 0)
    def alfa(self, t):
        for s, e in self.wins:
            if s <= t < e: return min(1.0, (t - s) / TONA if s > self.p.start else 1.0, (e - t) / TONA) if e - s > 2 * TONA else 1.0
        return 0.0
    def pa_vag_in(self, t):
        """När inklippet börjar, om en bild är på väg in just nu, annars None. In glider bilden, ut tonas den."""
        return next((s for s, e in self.wins if self.p.start < s <= t < s + TONA and e - s > 2 * TONA), None)
    def _grund(self, t):
        if any(e - 1 <= t < e + 6 for _, e in self.wins): return 'nara'      # efter en bild: alltid närbild i minst 6 s
        return self._cuts[max(int(np.searchsorted(self._ct, t, side='right')) - 1, 0)][1]
    def _program(self):
        """Kamera per ruta. Bitar kortare än 5 s mellan två byten tas bort, så att bilden inte hoppar."""
        n = int(self.total * FPS) + 60; tackt = [self.alfa(i / FPS) >= 1 for i in range(n)]; g = [self._grund(i / FPS) for i in range(n)]; i = 0
        while i < n:
            if tackt[i]: i += 1; continue
            j = i
            while j < n and not tackt[j]: j += 1
            k, bitar = i, []
            while k < j:
                m = k
                while m < j and g[m] == g[k]: m += 1
                bitar.append([k, m]); k = m
            for x, (k, m) in enumerate(bitar):
                if len(bitar) > 1 and m - k < 5 * FPS: g[k:m] = [g[bitar[x + 1][0]] if x == 0 else g[k - 1]] * (m - k)
            i = j
        return g
    def kamera(self, t): return self._prog[min(int(round(t * FPS)), len(self._prog) - 1)]
    def __str__(self):
        v = sum(e - s for s, e in self.wins); d = max(self.p.slut - self.p.start, 1)
        return '%d inklipp, %.0f s = %.0f %% av föredraget. %d bilder visas en gång till.' % (len(self.wins), v, 100 * v / d, len(self.paminnelser))
