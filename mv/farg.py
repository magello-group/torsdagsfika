"""Färg i kamerabilden: vitbalans för hela bilden, och en gul vägg som blir ljust varmvit utan att talaren ändras.

film.json, per kamera (allt är valfritt):
  "balans": [r, g, b]        1 = oförändrat. Exempel för varmt rumsljus: [0.955, 1, 1.09]
  "vagg":   [[[x, y], ...]]  ytor där väggen syns, i 1920x1080
  "vagg_hal": [[[x, y], ...]] ytor i väggen som inte ska ändras: skärmar. Blommor och ballonger hittas oftast ändå
Talaren maskas bort i varje ruta med macOS personigenkänning (person.swift)."""
import subprocess, numpy as np, cv2
from .brand import ROOT, CACHE, W, H, FPS
from .media import Reader, duration
VAGG_B, VAGG_A, LJUS = .34, .25, 5      # hur mycket av väggens gula och röda ton som blir kvar; så mycket ljusare blir den
LIN = ((np.arange(256) / 255.) ** 2.4).astype(np.float32)

class Person:
    """Mask av personer i bilden, 0–255 i 512x384. En process per kamera, matas med rutor i ordning."""
    def __init__(self):
        prog, src = CACHE / 'person', ROOT / 'mv/person.swift'
        if not prog.exists() or prog.stat().st_mtime < src.stat().st_mtime:
            subprocess.run(['swiftc', '-O', str(src), '-o', str(prog)], check=True)
        self.p = subprocess.Popen([str(prog), '960', '540', 'balanced'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    def mask(self, im):
        self.p.stdin.write(cv2.cvtColor(cv2.resize(im, (960, 540), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2BGRA).tobytes()); self.p.stdin.flush()
        m = self.p.stdout.read(512 * 384)
        if len(m) != 512 * 384: raise RuntimeError('Personmasken har stannat')
        return np.frombuffer(m, np.uint8).reshape(384, 512)
    def stang(self): self.p.stdin.close(); self.p.wait()

def _forfina(m, g, r=5, e=4e-4):         # guided filter: maskens kant följer bildens kant
    f = lambda x: cv2.blur(x, (2 * r + 1, 2 * r + 1)); mg, mm = f(g), f(m); a = (f(g * m) - mg * mm) / (f(g * g) - mg * mg + e)
    return np.clip(f(a) * g + f(mm - a * mg), 0, 1)

class Farg:
    """Färgen för en kamera. justera(bild, personmask, ruta) räknar på hela bilden eller bara på ruta = (x, y, w, h)."""
    def __init__(self, p, roll):
        self.k = p['kameror'][p.roll(roll)]; self.balans = np.float32((self.k.get('balans') or [1, 1, 1])[::-1]); self.karta = None
        if self.k.get('vagg'):
            f = p.arbete / ('vagg-%s.png' % p.roll(roll))
            if not f.exists() or f.stat().st_mtime < (p.mapp / 'film.json').stat().st_mtime: self._bygg(p, roll, f)
            self.karta = cv2.imread(str(f), 0).astype(np.float32) / 255
        self.maskas = self.karta is not None; self.orord = not self.maskas and bool((self.balans == 1).all())
    def _bygg(self, p, roll, ut):
        fil, off = p.kamera(roll); bilder = []
        for t in np.linspace(p.start + 5, p.slut - 5, 13): r = Reader(fil, off + t, .1); bilder.append(r.read()); r.close()
        rum = np.median(np.stack(bilder), 0).astype(np.uint8); m = np.zeros((H, W), np.uint8)
        for q in self.k['vagg']: cv2.fillPoly(m, [np.int32(q)], 255)
        for q in self.k.get('vagg_hal') or []: cv2.fillPoly(m, [np.int32(q)], 0)
        # saker på väggen som har en annan färg än väggen (blommor, ballonger, tavlor) behåller sin färg
        l, a, b = [x.astype(np.float32) for x in cv2.split(cv2.cvtColor(cv2.GaussianBlur(rum, (0, 0), 2).astype(np.float32) / 255, cv2.COLOR_BGR2LAB))]; y = (m > 0) & (l > 25); ra, rb = np.median((a / l)[y]), np.median((b / l)[y])
        sak = ((l > 8) & ((np.abs(a / np.maximum(l, 1) - ra) > .28) | (b / np.maximum(l, 1) > rb * 1.45 + .05) | (b / np.maximum(l, 1) < rb * .3))) | (l < 14)
        sak = cv2.morphologyEx(cv2.morphologyEx(sak.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5))), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))); m[cv2.dilate(sak, np.ones((5, 5))) > 0] = 0
        cv2.imwrite(str(ut), (_forfina(m.astype(np.float32) / 255, rum[..., 1].astype(np.float32) / 255) * 255).astype(np.uint8))
    def justera(self, im, person=None, ruta=None):
        x, y, w, h = ruta or (0, 0, W, H); del_ = im[y:y + h, x:x + w]
        if self.orord: return del_
        L = np.clip(LIN[del_] * self.balans, 0, 1) ** (1 / 2.4)
        if not self.maskas: return (L * 255 + .5).astype(np.uint8)
        m = self.karta[y:y + h, x:x + w]
        if person is not None: m = m * (1 - np.clip(cv2.resize(person, (W, H), interpolation=cv2.INTER_AREA)[y:y + h, x:x + w].astype(np.float32) / 255 * 1.15, 0, 1))
        L = cv2.cvtColor(L, cv2.COLOR_BGR2LAB); b = -L[..., 2]    # skärmarnas blåtonade vita dämpas, rena blå färger lämnas
        bla = np.clip(b / 12, 0, 1) * np.clip((38 - b) / 14, 0, 1) * np.clip((9 - np.abs(L[..., 1])) / 5, 0, 1)
        L[..., 1] = L[..., 1] * (1 - m * (1 - VAGG_A)) - bla * 1.5
        L[..., 2] *= (1 - m * (1 - VAGG_B)) * (1 - bla * .45)
        L[..., 0] += m * LJUS * np.clip((97 - L[..., 0]) / 30, 0, 1)
        return np.clip(cv2.cvtColor(L, cv2.COLOR_LAB2BGR) * 255 + .5, 0, 255).astype(np.uint8)

def kamerabild(p, roll, t):
    """En färgjusterad ruta ur kamerafilen, vid ljudspårets tid t."""
    fil, off = p.kamera(roll); r = Reader(fil, off + t, .5); im = r.read(); r.close(); f = Farg(p, roll); m = None
    if f.maskas:
        q = Person()
        for _ in range(6): m = q.mask(im)
        q.stang()
    return f.justera(im, m)

def foto(p):
    """Titelkortets foto i sRGB. Med "foto_ljus_vagg": true görs en gul vägg ljus. Originalet ändras inte."""
    import io; from PIL import Image, ImageCms, ImageOps
    ut = p.arbete / 'foto.png'
    if not p.get('foto'): cv2.imwrite(str(ut), kamerabild(p, 'nara', p.start + 20)); return ut      # inget foto: en bild ur filmen
    im = ImageOps.exif_transpose(Image.open(p.fil(p['foto']))); icc = im.info.get('icc_profile')
    im = ImageCms.profileToProfile(im.convert('RGB'), ImageCms.ImageCmsProfile(io.BytesIO(icc)), ImageCms.createProfile('sRGB'), outputMode='RGB') if icc and im.mode in ('RGB', 'RGBA') else im.convert('RGB')
    if p.get('foto_ljus_vagg'):
        L = cv2.cvtColor(np.asarray(im)[..., ::-1].astype(np.float32) / 255, cv2.COLOR_BGR2LAB); l, a, b = [L[..., i].copy() for i in range(3)]
        ton, c = np.degrees(np.arctan2(b, a)), np.hypot(a, b); r = lambda x, lo, hi: np.clip((x - lo) / (hi - lo), 0, 1)
        m = cv2.GaussianBlur(r(ton, 62, 74) * (1 - r(ton, 100, 112)) * r(c, 5, 10) * (1 - r(c, 44, 54)) * r(l, 18, 32), (0, 0), 3)      # väggens varma ton, inte hud
        L[..., 1] = a * (1 - .6 * m); L[..., 2] = b * (1 - .62 * m); L[..., 0] = np.clip(l + 3 * m * np.clip((97 - l) / 30, 0, 1), 0, 100)
        cv2.imwrite(str(ut), np.clip(cv2.cvtColor(L, cv2.COLOR_LAB2BGR) * 255 + .5, 0, 255).astype(np.uint8))
    else: im.save(ut)
    return ut
