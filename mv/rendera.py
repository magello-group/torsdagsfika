"""Föredraget med bildinklipp (arbetsfilen), och hela filmen: intro + föredrag + outro."""
import time, numpy as np, cv2
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from . import cards, edit, farg, ram
from .brand import FPS, W, H
from .klipplista import Klipplista, BYT, TONA
from .media import Reader, Writer, add_cover, duration

LJUD = 'highpass=f=70,afftdn=nf=-30,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000'
OUTRO = [[['Vill du veta mer om hur Magello kan hjälpa', 'text']], [['ditt företag eller organisation?', 'text']],
         [['Gå in på ', 'text'], ['magello.se', 'link'], [' och kontakta oss', 'text']]]

def cirkelruta(p):
    """Kvadraten runt talaren i närbilden: x, y, bredd, höjd i 1920x1080."""
    return tuple(p.get('cirkel') or (600, 60, 720, 720))

class Bild:
    """Räknar ut filmens rutor i ordning. Läser kamerorna, färgjusterar och lägger på presentationen."""
    def __init__(self, p, t0, langd):
        self.p, self.K, self.t0, self.n = p, Klipplista(p), t0, round(langd * FPS)
        self.roller = sorted({p.roll('vid'), p.roll('nara')}); self.R = {r: Reader(p.kamera(r)[0], p.kamera(r)[1] + t0, langd) for r in self.roller}
        self.F = {r: farg.Farg(p, r) for r in self.roller}; self.P = {r: farg.Person() for r in self.roller if self.F[r].maskas}; self.ramar = {}
        a = [self.K.alfa(t0 + i / FPS) for i in range(self.n + 12)]; nara = p.roll('nara')
        self.alfa = a; self.syns = [({p.roll(self.K.kamera(t0 + i / FPS))} if x < 1 else set()) | ({nara} if x > 0 else set()) for i, x in enumerate(a)]
    def ram(self, i):
        if i not in self.ramar:
            if len(self.ramar) > 6: self.ramar.pop(next(iter(self.ramar)))
            self.ramar[i] = ram.ram(self.p, self.p.arbete / self.K.tl[i]['png'])
        return self.ramar[i]
    def _ruta(self, t, a, kam, im, mask, lager):
        ut = self.F[kam].justera(im[kam], mask.get(kam)) if a < 1 else None
        if a <= 0: return np.ascontiguousarray(ut)
        n = self.p.roll('nara'); fr = ram.med_cirkel(lager, self.F[n].justera(im[n], mask.get(n), cirkelruta(self.p)))
        if a >= 1: return fr
        if self.K.pa_vag_in(t) is not None: return ram.glid(ut, fr, a, 1 / FPS / TONA)
        return cv2.addWeighted(ut, 1 - a, fr, a, 0)
    def rutor(self):
        cv2.setNumThreads(1); K, ko, start = self.K, deque(), time.time()
        with ThreadPoolExecutor(6) as pool:
            for i in range(self.n):
                t, a = self.t0 + i / FPS, self.alfa[i]; im = {r: self.R[r].read() for r in self.roller}
                kommer = set().union(*self.syns[i:i + 12])                       # värm upp masken strax före varje klipp
                mask = {r: q.mask(im[r]) for r, q in self.P.items() if r in kommer}; lager = None
                if a > 0:
                    k = K.lage(t); lager = self.ram(k); s = t - K.tl[k]['start']
                    ws = K.pa_vag_in(t); ny = ws is not None and K.tl[k]['start'] < ws + 1 / FPS      # en ny bild glider in utan rester av den förra
                    if k > 0 and s < BYT and not ny: lager = cv2.addWeighted(self.ram(k - 1), 1 - s / BYT, lager, s / BYT, 0)
                ko.append(pool.submit(self._ruta, t, a, self.p.roll(K.kamera(t)), im, mask, lager))
                if len(ko) > 10: yield ko.popleft().result()
                if i % 1800 == 1799: v = i / (time.time() - start); print('%3.0f %%  %.0f rutor/s, %.0f min kvar' % (100 * i / self.n, v, (self.n - i) / v / 60), flush=True)
            while ko: yield ko.popleft().result()
        for r in self.R.values(): r.close()
        for q in self.P.values(): q.stang()

def foredrag(p, ut, t0, langd):
    w = Writer(ut, langd, [['-ss', '%.3f' % t0, '-t', '%.3f' % langd, '-i', str(p.ljud)]], '[1:a:0]%s[a]' % LJUD, bitrate='22M'); n = 0
    for fr in Bild(p, t0, langd).rutor(): w.write(fr); n += 1
    if w.close() != 0: raise SystemExit('ffmpeg kunde inte skriva %s' % ut)
    if abs(duration(ut) - langd) > .2: raise SystemExit('Fel längd på %s: %.1f s i stället för %.1f s' % (ut, duration(ut), langd))

def titelkort(p):
    d = p.get('dyk')
    return cards.MotionCard(p['titel'], p['talare'], '%s · %s' % (p.get('serienamn', 'Torsdagsfika'), p['datum']), str(farg.foto(p)),
                            p.get('serie', 'torsdagsfika'), focus_x=p.get('foto_fokus', .55), dive=tuple(d) if d else None)

def satt_ihop(p, delar, ut):
    """delar: [(fil, start, slut)] ur föredraget."""
    s = edit.Sequence(); kort = titelkort(p); s.add(cards.series_intro(p.get('serie', 'torsdagsfika'), kort))
    for i, (f, a, b) in enumerate(delar):
        s.add(edit.video(f, a, b, fade_in=.3 if i == 0 else .05, fade_out=1.0 if i == len(delar) - 1 else .05), xf=1.0 if i == 0 else .2)
    s.add(cards.Outro([[tuple(x) for x in r] for r in p.get('outro', OUTRO)]).clip(), xf=.6); s.render(str(ut))
    bild = p.export / 'startbild.png'; still = kort.still(); cv2.imwrite(str(bild), still); add_cover(ut, bild)
    cv2.imwrite(str(p.export / 'youtube-miniatyr.jpg'), cv2.resize(still, (1280, 720), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 92])
    if abs(duration(ut) - s.end) > .3: raise SystemExit('Fel längd på filmen: %.1f s i stället för %.1f s' % (duration(ut), s.end))

def prov(p, sek=8):
    a, b = p.arbete / 'prov-borjan.mp4', p.arbete / 'prov-slut.mp4'; slut = min(20, p.slut - p.start)
    foredrag(p, a, p.start, sek); foredrag(p, b, p.slut - slut, slut); ut = p.export / 'prov.mp4'; satt_ihop(p, [(a, 0, sek), (b, 0, slut)], ut); print('Provet:', ut)

def filmnamn(p): return p.export / ('%s – %s.mp4' % (p.get('serienamn', 'Torsdagsfika'), p.titel.replace('/', '-').replace(':', ' –').rstrip('?')))
def hela(p):
    a = p.arbete / 'foredrag.mp4'; foredrag(p, a, p.start, p.slut - p.start); tmp = p.export / '_ny-film.mp4'
    satt_ihop(p, [(a, 0, p.slut - p.start)], tmp); tmp.replace(filmnamn(p)); print('Filmen:', filmnamn(p))

def forslag(p):
    """Stillbilder att visa innan något renderas: titelkortet och ett bildinklipp."""
    ut = p.export / 'forslag'; ut.mkdir(exist_ok=True); cv2.imwrite(str(ut / 'titelkort.jpg'), titelkort(p).still()); K = Klipplista(p); print(K)
    if K.wins:
        s, e = K.wins[min(1, len(K.wins) - 1)]; t = (s + e) / 2; x, y, w, h = cirkelruta(p)
        cv2.imwrite(str(ut / 'bildinklipp.jpg'), ram.med_cirkel(ram.ram(p, p.arbete / K.tl[K.lage(t)]['png']), farg.kamerabild(p, 'nara', t)[y:y + h, x:x + w]))
    for r in p.roller: cv2.imwrite(str(ut / ('kamera-%s.jpg' % r)), farg.kamerabild(p, r, (p.start + p.slut) / 2))
    print('Förslagen ligger i', ut)

def granska(p):
    import subprocess; f = filmnamn(p); d = duration(f); ark = []
    for t in [3, 7, 11, 13.8] + list(np.linspace(16, d - 12, 16)) + [d - 9, d - 6, d - 4, d - 1.5]: r = Reader(f, t, .2, hdr=False); ark.append(cv2.resize(r.read(), (480, 270), interpolation=cv2.INTER_AREA)); r.close()
    cv2.imwrite(str(p.arbete / 'granskning.jpg'), np.vstack([np.hstack(ark[i:i + 6]) for i in range(0, 24, 6)]))
    u = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-ss', '15', '-t', '%.1f' % (d - 26), '-i', str(f), '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    print('Längd %d:%02d' % divmod(int(d), 60)); print('\n'.join(l.strip() for l in u[u.rfind('Summary'):].splitlines() if l.strip().startswith(('I:', 'LRA:', 'Peak:')))); print('Titta på', p.arbete / 'granskning.jpg')
