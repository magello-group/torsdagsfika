"""Hittar var ljudspåret börjar i varje kamerafil, genom att jämföra ljudet (korskorrelation)."""
import subprocess, numpy as np
from .media import duration
SR = 4000

def _ljud(f, start=0.0, langd=None, sr=SR):
    cmd = ['ffmpeg', '-v', 'error', '-ss', '%.3f' % max(start, 0)] + (['-t', '%.3f' % langd] if langd else []) + \
          ['-i', str(f), '-map', '0:a:0', '-af', 'highpass=f=200', '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32)

def _skift(a, b, sr):
    """Sekund i b där a börjar, och hur tydlig toppen är (över 8 är säkert)."""
    n = 1 << int(np.ceil(np.log2(len(a) + len(b)))); A, B = np.fft.rfft(a, n), np.fft.rfft(b, n)
    X = B * np.conj(A); c = np.fft.irfft(X / (np.abs(X) + 1e-3 * np.abs(X).mean() + 1e-12), n)
    k = int(c.argmax()); topp = c[k] / (c.std() + 1e-12)
    return (k - n if k > n // 2 else k) / sr, float(topp)

def synka(p):
    ref = _ljud(p.ljud); langd = len(ref) / SR; kam = p['kameror']
    for r in p.roller:
        f = p.fil(kam[r]['fil']); off, topp = _skift(ref, _ljud(f), SR)
        kontroll = []                                  # noggrann mätning i början, mitten och slutet
        for t in (langd * .05, langd * .5, langd * .9):
            if off + t - 2 < 0 or off + t + 32 > duration(f): continue
            d, tp = _skift(_ljud(p.ljud, t, 30, 16000), _ljud(f, off + t - 2, 34, 16000), 16000)
            if tp > 8 and abs(d - 2) < 1: kontroll.append((t, off + d - 2))
        if kontroll: off = float(np.median([o for _, o in kontroll]))
        glid = kontroll[-1][1] - kontroll[0][1] if len(kontroll) > 1 else 0
        kam[r]['offset'] = round(off, 3)
        print('%s: ljudspåret börjar %.3f s in i filmen. Säkerhet %.0f (minst 8). Glider %.0f ms från början till slut.' % (r, off, topp, glid * 1000))
        if topp < 8 and not kontroll: print('  OSÄKERT: jämför bild och ljud själv innan du går vidare.')
        if abs(glid) > .06: print('  Ljudet glider mer än två bildrutor. Kontrollera läpparna i slutet av filmen.')
    p.spara(kameror=kam)
