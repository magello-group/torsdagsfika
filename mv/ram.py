"""Magello-ramen runt presentationens bild: logotyp, vit platta, talaren i en cirkel, titel, namn, datum och seriens märke."""
import numpy as np, cv2
from PIL import Image, ImageDraw
from . import brand as B
from .brand import W, H, L
SX, SY, SW, SH = L + 22, 152, 1408, 792      # presentationens bild, beskärs aldrig
CL, DIAM = 1596, 288                         # högerkolumnens vänsterkant, cirkelns diameter
CT = SY - 22                                 # cirkelns överkant = den vita plattans överkant
_m = Image.new('L', (DIAM * 4, DIAM * 4), 0); ImageDraw.Draw(_m).ellipse((0, 0, DIAM * 4 - 1, DIAM * 4 - 1), fill=255)
MASK = np.asarray(_m.resize((DIAM, DIAM), Image.LANCZOS), np.float32)[..., None] / 255

def _rader(d, text, fam, vikt, storlek, bredd, max_rader):
    """Delar upp på rader, och minskar texten först när raderna inte räcker."""
    while True:
        f = B.font(fam, vikt, storlek); rader = ['']
        for ord_ in text.split():
            ny = (rader[-1] + ' ' + ord_).strip()
            if d.textlength(ny, font=f) <= bredd or not rader[-1]: rader[-1] = ny
            else: rader.append(ord_)
        if (len(rader) <= max_rader and all(d.textlength(r, font=f) <= bredd for r in rader)) or storlek <= 14: return f, rader
        storlek -= 1

def ram(p, png):
    im = B.background(); d = ImageDraw.Draw(im); lg = B.logo(190); im.paste(lg, (L - 8, 44), lg)
    x0, y0, x1, y1 = SX - 34, SY - 34, SX + SW + 34, SY + SH + 34
    d.polygon([(x0, y0 + 22), (x0 + 40, y0), (x1 - 30, y0 + 12), (x1, y0 + 34), (x1 - 12, y1 - 26), (x1 - 44, y1), (x0 + 18, y1 - 14), (x0 + 8, y1 - 40)], fill='white')
    bild = Image.open(png).convert('RGB'); s = min(SW / bild.width, SH / bild.height); bild = bild.resize((round(bild.width * s), round(bild.height * s)), Image.LANCZOS)
    im.paste(bild, (SX + (SW - bild.width) // 2, SY + (SH - bild.height) // 2))       # 4:3-bilder får vitt på sidorna
    y, bredd = CT + DIAM + 40, W - CL - 16
    for text, fam, vikt, st, farg, n, luft in ((p.titel, 'cond', 700, 22, B.MAGENTA, 3, 14), (p['talare'], 'cond', 500, 32, B.BLACK, 2, 48), (p['datum'], 'roboto', 400, 21, B.TEXTGRA, 1, 0)):
        f, rader = _rader(d, text, fam, vikt, st, bredd, n)
        for r in rader: d.text((CL, y), r, font=f, fill=farg, anchor='lt'); y += round(f.size * (1.0 if r is rader[-1] else 1.2))
        y += luft
    m = B.badge(p.get('serie', 'torsdagsfika'), DIAM); im.paste(m, (CL, y1 - m.height), m)
    return np.asarray(im)[:, :, ::-1].copy()

_u = np.linspace(0, 1, 1001); _bx, _by = 1.2 * (1 - _u) ** 2 * _u + 1.8 * (1 - _u) * _u ** 2 + _u ** 3, 3 * (1 - _u) * _u ** 2 + _u ** 3
def glid(video, bild, x, dx):
    """Bilden glider in underifrån och videon åker upp, som i Magellos webbpresentation: cubic-bezier(.4, 0, .6, 1).
    x = hur långt (0-1), dx = så mycket x ökar per ruta. Rörelseoskärpan är medel av 12 lägen under halva rutans tid."""
    hog, s = np.vstack([video, bild]), np.zeros(video.shape, np.float32)
    for j in range(12): y = round(H * float(np.interp(min(1, x + dx * j / 24), _bx, _by))); s += hog[y:y + H]
    return (s / 12 + .5).astype(np.uint8)

def med_cirkel(ram_, talare):
    """talare: kvadratisk bild av talaren, i valfri storlek."""
    fr = ram_.copy(); s = cv2.resize(talare, (DIAM, DIAM), interpolation=cv2.INTER_AREA).astype(np.float32); r = fr[CT:CT + DIAM, CL:CL + DIAM]
    fr[CT:CT + DIAM, CL:CL + DIAM] = (s * MASK + r.astype(np.float32) * (1 - MASK) + .5).astype(np.uint8); return fr
