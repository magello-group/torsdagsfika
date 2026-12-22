"""Hittar när varje bild och animationssteg visas på skärmen i rummet.

Skärmen rätas upp med hörnen i film.json ("skarm") och jämförs med presentationens bilder. Bilderna får bara gå framåt.
Titta alltid på kontrollarken arbete/bildbyten-1.jpg och framåt och rätta arbete/bildbyten.json för hand där det behövs. Animationssteg som
liknar varandra kan hamna fel, och går talaren tillbaka i presentationen måste det skrivas in."""
import subprocess, numpy as np, cv2
from .media import is_hdr
w, h, HZ = 288, 162, 2

def _karta(g):
    """Bildens struktur (kanter), så att skärmens ljus och färg inte spelar någon roll."""
    g = cv2.GaussianBlur(g.astype(np.float32), (3, 3), 0); k = np.abs(g - cv2.GaussianBlur(g, (0, 0), 6))
    return cv2.GaussianBlur(k, (0, 0), 2)[14:-8, 10:-10]
def _norm(x): v = x - x.mean(); return v / (v.std() + 1e-6)

def _vag(sc, start, hopp):
    """Bästa vägen framåt genom bilderna (dynamisk programmering)."""
    N, K = sc.shape; i = np.arange(K); d = i[None, :] - i[:, None]
    kost = np.where(d == 0, 0, np.where(d > 0, hopp(d), 1e9)); em = -sc * 20; D = em[0] + i * start; bak = np.zeros((N, K), np.int16)
    for t in range(1, N): m = D[:, None] + kost; bak[t] = m.argmin(0); D = m.min(0) + em[t]
    v = [K - 1 if D[K - 1] - D.min() < 5 else int(D.argmin())]
    for t in range(N - 1, 0, -1): v.append(int(bak[t][v[-1]]))
    return v[::-1]
def _bitar(v):
    s = 0
    for t in range(1, len(v) + 1):
        if t == len(v) or v[t] != v[s]: yield s, t, v[s]; s = t

def _skarmen(p, start, langd):
    """Skärmen i rummet, upprätad, två gånger per sekund."""
    f, off = p.kamera('vid')
    if not p.get('skarm'): raise SystemExit('Skriv skärmens fyra hörn i film.json ("skarm"): uppe vänster, uppe höger, nere höger, nere vänster, i 1920x1080.')
    H_ = cv2.getPerspectiveTransform(np.float32(p['skarm']) / 2, np.float32([[0, 0], [w, 0], [w, h], [0, h]]))
    hdr = is_hdr(f)
    pre = ['-hwaccel', 'videotoolbox'] + (['-hwaccel_output_format', 'videotoolbox_vld'] if hdr else [])
    vf = ('scale_vt=w=960:h=540:color_matrix=bt709:color_primaries=bt709:color_transfer=bt709,hwdownload,format=p010le,' if hdr else 'scale=960:540,') + 'fps=%d,format=gray' % HZ
    r = subprocess.Popen(['ffmpeg', '-v', 'error'] + pre + ['-ss', '%.3f' % (off + start), '-t', '%.3f' % langd, '-i', str(f), '-map', '0:v:0', '-vf', vf, '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
    G = []
    while len(b := r.stdout.read(960 * 540)) == 960 * 540: G.append(cv2.warpPerspective(np.frombuffer(b, np.uint8).reshape(540, 960), H_, (w, h)))
    return G

def _stegpoang(K, M):
    """Poäng per ruta och steg inom en bild. Väger ihop hela ytan som ändras med varje steg jämfört med nästa."""
    S = np.stack(M); m = cv2.dilate(((S.max(0) - S.min(0)) > .25 * S.std()).astype(np.uint8), np.ones((5, 5))) > 0
    if m.sum() < 50: return None
    t = np.stack([_norm(x[m]) for x in S]); X = np.stack(K); hel = np.stack([t @ _norm(x[m]) / t.shape[1] for x in X]); par = [np.zeros(len(X))]
    for a, b in zip(M, M[1:]):
        D = np.abs(a - b); m = cv2.dilate((D > .15 * D.max()).astype(np.uint8), np.ones((3, 3))) > 0; x = X[:, m]
        z = (x - x.mean(1, keepdims=True)) / (x.std(1, keepdims=True) + 1); likhet = (z @ _norm(b[m]) - z @ _norm(a[m])) / m.sum()
        c = np.median(X.std((1, 2))) / np.stack([a, b]).std(); d = (b - a)[m] * c; skillnad = (x - (a + b)[m] * c / 2) @ d / (d @ d + 1e-6) * 2
        par.append(par[-1] + (np.clip(likhet, -1, 1) + np.clip(skillnad, -1, 1)) / 8)
    return hel + np.stack(par, 1)

def _kontrollark(p, lista, G, start):
    """För varje läge: skärmen i rummet strax efter bytet, strax före nästa, och presentationens bild."""
    rutor = []
    for e in lista:
        i, j = [min(max(int((t - start) * HZ), 0), len(G) - 1) for t in (e['start'] + 1, e['end'] - 1)]
        b = np.hstack([G[i], G[j], cv2.resize(cv2.imread(str(p.arbete / e['png']), 0), (w, h), interpolation=cv2.INTER_AREA)]); x = np.full((h + 22, w * 3 + 8), 255, np.uint8); x[22:, :w * 3] = b
        cv2.putText(x, '%.1f-%.1f  bild %d steg %d' % (e['start'], e['end'], e['slide'], e['step']), (4, 16), cv2.FONT_HERSHEY_SIMPLEX, .5, 0, 1, cv2.LINE_AA); rutor.append(x)
    rutor += [np.full_like(rutor[0], 255)] * (-len(rutor) % 2)
    for n in range(0, len(rutor), 20): cv2.imwrite(str(p.arbete / ('bildbyten-%d.jpg' % (n // 20 + 1))), np.vstack([np.hstack(rutor[i:i + 2]) for i in range(n, min(n + 20, len(rutor)), 2)]))

def bildbyten(p):
    steg = p.las('steg.json'); start = max(0.0, p.start); G = _skarmen(p, start, p.slut - start); K = [_karta(g) for g in G]
    M = [_karta(cv2.resize(cv2.imread(str(p.arbete / s['png']), 0), (w, h), interpolation=cv2.INTER_AREA)) for s in steg]
    T = np.stack([_norm(m).ravel() for m in M]); sc = np.stack([T @ _norm(k).ravel() / T.shape[1] for k in K])
    ut = []; v = _vag(sc, 1.5, lambda d: 1.5 + 1.5 * (d - 1)); nr = [steg[k]['slide'] for k in v]
    for a, b, s in _bitar(nr):                          # inom varje bild: jämför bara det som skiljer stegen åt
        ks = [k for k, e in enumerate(steg) if e['slide'] == s]
        if len(ks) == 1: ut.append((a, b, ks[0], float(sc[a:b, ks[0]].mean()))); continue
        q = _stegpoang(K[a:b], [M[k] for k in ks])
        if q is None: ut.append((a, b, ks[-1], float(sc[a:b, ks[-1]].mean()))); continue
        ut += [(a + x, a + y, ks[z], float(sc[a + x:a + y, ks[z]].mean())) for x, y, z in _bitar(_vag(q, 1.0, lambda d: 1.0 * d))]
    lista = [dict(start=round(start + a / HZ, 1), end=round(start + b / HZ, 1), slide=steg[k]['slide'], step=steg[k]['step'], png=steg[k]['png'], likhet=round(q, 2)) for a, b, k, q in ut]
    if lista: lista[0]['start'], lista[-1]['end'] = 0.0, round(p.slut + 5, 1)
    p.skriv('bildbyten.json', lista); _kontrollark(p, lista, G, start)
    for e in lista: print('%7.1f–%7.1f  bild %d steg %d  likhet %.2f%s' % (e['start'], e['end'], e['slide'], e['step'], e['likhet'], '   KONTROLLERA' if e['likhet'] < .35 else ''))
    print('Titta på arbete/bildbyten-*.jpg: varje rad ska visa samma innehåll tre gånger.')
