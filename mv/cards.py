"""Graphic components: title card, series intro, outro. Each is a Clip (see edit.py)."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageOps, ImageEnhance
from . import brand as B
from .brand import W, H, FPS, L
from .edit import Clip, Audio
from .media import Reader, blend, ease, spring

def _bgr(im):
    return np.asarray(im.convert('RGB'))[:, :, ::-1].copy()

# ---------------------------------------------------------------- title card
class TitleCard:
    """Title card: text column on the left, a photo filling the right part of the screen (bleeds off the
    top, right and bottom; slanted, not-quite-straight left edge) with a smooth slow push-in.
    title: list of lines, name, sub, photo: path, badge: series name (animated) or RGBA image (static).
    focus_x/focus_y: point in the photo (0–1) kept in view when cropping."""
    PH_BOX = (840, 0, W, H)
    PH_SHAPE = [(3.5, 0), (100, 0), (100, 100), (0, 100), (1.8, 58)]     # percent of PH_BOX

    def __init__(self, title, name, sub, photo, badge=None, focus_x=0.5, focus_y=0.5, zoom=0.04,
                 colour=True, title_colour=B.BLACK, box=None, shape=None, title_top=156):
        if box: self.PH_BOX = box
        if shape: self.PH_SHAPE = shape
        self.zoom = zoom
        x0, y0, x1, y1 = self.PH_BOX
        pw, ph = x1 - x0, y1 - y0
        img = ImageOps.exif_transpose(Image.open(photo)).convert('RGB')
        if not colour: img = ImageOps.grayscale(img).convert('RGB')
        img = ImageEnhance.Contrast(img).enhance(1.05)
        sw, sh = img.size
        if sw / sh > pw / ph:
            cw = int(sh * pw / ph); cx = min(max(int(sw * focus_x) - cw // 2, 0), sw - cw)
            img = img.crop((cx, 0, cx + cw, sh))
        else:
            ch = int(sw * ph / pw); cy = min(max(int(sh * focus_y) - ch // 2, 0), sh - ch)
            img = img.crop((0, cy, sw, cy + ch))
        # source a little larger than the box; each frame is a sub-pixel affine warp → no jitter
        self.src_scale = 1 + zoom
        self.photo = np.asarray(img.resize((round(pw * self.src_scale), round(ph * self.src_scale)),
                                           Image.LANCZOS))[:, :, ::-1].astype(np.float32)
        self.pw, self.ph = pw, ph
        self.mask = np.asarray(B.shape_mask((pw, ph), self.PH_SHAPE), np.float32)[..., None] / 255

        base = Image.new('RGB', (W, H), B.ROSA50)   # rosa50, so white parts of badges stay visible
        d = ImageDraw.Draw(base)
        B.signature(d, depth=700, right=380, left_drop=600)
        lg = B.logo(190); base.paste(lg, (L - 8, 44), lg)
        fT, fN, fS = B.font('cond', 700, 92), B.font('cond', 500, 48), B.font('roboto', 400, 30)
        bl = B.text_top(d, (L, title_top), title[0], fT, title_colour)
        for line in title[1:]:
            bl += 104; d.text((L, bl), line, font=fT, fill=title_colour, anchor='ls')
        bl += 96; d.text((L, bl), name, font=fN, fill=B.BLACK, anchor='ls')
        bl += 52; d.text((L, bl), sub, font=fS, fill=B.TEXTGRA, anchor='ls')
        self.badge_anim = None
        badge_pos_bottom = 1000
        if isinstance(badge, str):
            self.badge_anim = BadgeAnim(badge, 300, (L, badge_pos_bottom))
        elif badge is not None:
            base.paste(badge, (L, badge_pos_bottom - badge.height), badge)
        self.base = np.asarray(base)[:, :, ::-1].astype(np.float32)

    def frame(self, t, dur):
        import cv2
        x0, y0, x1, y1 = self.PH_BOX
        z = (1 + self.zoom * ease(t / max(dur, 0.1))) / self.src_scale     # ≤ 1: slight downscale
        sh_, sw_ = self.photo.shape[:2]
        M = np.float32([[z, 0, self.pw / 2 - z * sw_ / 2], [0, z, self.ph / 2 - z * sh_ / 2]])
        ph = cv2.warpAffine(self.photo, M, (self.pw, self.ph), flags=cv2.INTER_LINEAR)
        fr = self.base.copy()
        fr[y0:y1, x0:x1] = ph * self.mask + fr[y0:y1, x0:x1] * (1 - self.mask)
        fr = fr.astype(np.uint8)
        if self.badge_anim:
            im = Image.fromarray(fr[:, :, ::-1]); self.badge_anim.draw(im, t); fr = _bgr(im)
        return fr

class MotionCard:
    """Animated title card, drawn straight on top of the series animation (no dissolve):
    a rosagrå plate sweeps in, the signature area folds down, the photo slides in behind a darker
    rosagrå plate, the text rises line by line and the badge is built up. The photo pushes in all the time.
    dive=(x, y, width): optional rectangle in source pixels (centre, width). From dive_at the photo grows
    over the whole screen while the camera moves into that rectangle, which then leads into the next clip."""
    EDGE = [(3.5, 0), (1.8, 58), (0, 100)]            # the photo's left edge, percent of the box from x=840

    def __init__(self, title, name, sub, photo, badge=None, focus_x=0.55, push=0.10, toward=None,
                 dive=None, dive_at=4.0, dive_len=2.3, title_top=156):
        self.push, self.dive, self.dive_at, self.dive_len = push, dive, dive_at, dive_len
        img = ImageOps.exif_transpose(Image.open(photo)).convert('RGB')
        img = ImageEnhance.Contrast(img).enhance(1.05)
        self.sw, self.sh = img.size
        # full size plus a half-size level, mixed by scale: no aliasing when small, sharp when close
        self.levels = [(1.0, np.asarray(img)[:, :, ::-1].copy()),
                       (0.5, np.asarray(img.resize((self.sw // 2, self.sh // 2), Image.LANCZOS))[:, :, ::-1].copy())]
        self.s0 = H / self.sh
        self.fx = focus_x * self.sw
        # the point the camera moves towards, and where it is on screen from the start
        self.target = (dive[0], dive[1]) if dive else (toward or (self.fx, self.sh / 2))
        self.p0 = (1380 + self.s0 * (self.target[0] - self.fx), self.s0 * self.target[1])

        self.rows = []                                 # (baseline, image, start time)
        probe = ImageDraw.Draw(Image.new('RGB', (8, 8)))
        def fit(lines, fam, weight, size, room=715):             # long titles and names get smaller, never under the photo
            while size > 24 and max(probe.textlength(x, font=B.font(fam, weight, size)) for x in lines) > room: size -= 2
            return B.font(fam, weight, size)
        fT, fN, fS = fit(title, 'cond', 700, 92), fit([name], 'cond', 500, 48), fit([sub], 'roboto', 400, 30)
        bl = title_top - probe.textbbox((0, 0), title[0], font=fT, anchor='ls')[1]
        spec = []
        for i, line in enumerate(title): spec.append((bl + 104 * i, line, fT, B.BLACK, 0.45 + 0.12 * i))
        bl += 104 * (len(title) - 1) + 96; spec.append((bl, name, fN, B.BLACK, 0.80))
        bl += 52; spec.append((bl, sub, fS, B.TEXTGRA, 0.92))
        for y, text, f, col, t0 in spec:
            asc = f.size
            im = Image.new('RGBA', (int(probe.textlength(text, font=f)) + 12, int(asc * 1.35)), col + '00' if len(col) == 7 else col)
            ImageDraw.Draw(im).text((0, asc), text, font=f, fill=col, anchor='ls')
            self.rows.append((round(y - asc), im, t0))
        self.logo = B.logo(190)
        self.badge = BadgeAnim(badge, 300, (L, 1000), start=0.75) if badge else None

    @staticmethod
    def _fill(fr, pts, src):
        """Antialiased polygon with sub-pixel corners; src is a colour or a full frame."""
        import cv2
        m = np.zeros((H, W), np.uint8)
        cv2.fillPoly(m, [np.round(np.float64(pts) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        if isinstance(src, str): src = np.float32([int(src[i:i + 2], 16) for i in (5, 3, 1)])
        a = m[..., None].astype(np.float32) / 255
        return fr * (1 - a) + src * a

    def _photo(self, scale, pos):
        import cv2
        def warp(level):
            k, a = self.levels[level]
            z = scale / k
            M = np.float32([[z, 0, pos[0] - z * k * self.target[0]], [0, z, pos[1] - z * k * self.target[1]]])
            return cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_LINEAR if z < 1 else cv2.INTER_CUBIC,
                                  borderMode=cv2.BORDER_REPLICATE)
        mix = min(max((scale - 0.6) / 0.4, 0), 1)
        if mix <= 0: return warp(1)
        if mix >= 1: return warp(0)
        return cv2.addWeighted(warp(0), mix, warp(1), 1 - mix, 0)

    def frame_over(self, t, dur, under):
        out = lambda x: 1 - (1 - min(max(x, 0.0), 1.0)) ** 4          # fast in, soft landing
        fr = under.astype(np.float32)
        d = ease((t - self.dive_at) / self.dive_len) if self.dive else 0.0
        # 1) the light plate sweeps in from the left, 2) the signature area folds down from the top
        x = -260 + (W + 520) * out(t / 0.6)
        fr = self._fill(fr, [(-400, -10), (x, -10), (x - 90, 620), (x - 240, H + 10), (-400, H + 10)], B.ROSA50)
        k = out((t - 0.12) / 0.7)
        if k > 0:
            up = -760 * (1 - k)
            clip = [(-10, -800), (W + 10, -800), (W + 10, 380 + up), (L, 700 + up), (-10, 590 + up)]
            fr = self._fill(fr, clip, B.ROSA100)
        # text and logo
        im = Image.fromarray(fr.astype(np.uint8)[:, :, ::-1])
        if t > 0.3: self._row(im, self.logo, L - 8, 44, out((t - 0.3) / 0.5))
        for y, row, t0 in self.rows: self._row(im, row, L, y, out((t - t0) / 0.6))
        if self.badge: self.badge.draw(im, t)
        fr = np.asarray(im)[:, :, ::-1].astype(np.float32)
        # 3) darker plate, then the photo right behind it; in the dive both leave to the left
        push = 1 + self.push * (1 - (1 - min(t / dur, 1)) ** 1.6)
        scale, pos = self.s0 * push, self.p0
        if self.dive:
            s1 = W / self.dive[2]
            scale = scale * (s1 / scale) ** d
            pos = (self.p0[0] + (W / 2 - self.p0[0]) * d, self.p0[1] + (H / 2 - self.p0[1]) * d)
        def edge(start, lag, slack):
            x0 = 840 + 1200 * (1 - out((t - start) / 0.8)) - 1000 * min(d * 1.7, 1) - slack
            return [(x0 + lag * (1 - py / 100) + 1080 * px / 100, H * py / 100) for px, py in self.EDGE]
        fr = self._fill(fr, edge(0.22, -14, 16) + [(W + 1300, H), (W + 1300, 0)], B.ROSA200)
        if t > 0.30:
            fr = self._fill(fr, edge(0.32, 0, 0) + [(W + 1300, H), (W + 1300, 0)], self._photo(scale, pos))
        return fr.astype(np.uint8)

    @staticmethod
    def _row(im, row, x, y, k):
        """Rises into place from behind an invisible lower edge."""
        if k <= 0: return
        off = round(row.height * (1 - k))
        part = row.crop((0, 0, row.width, row.height - off))
        if part.height > 0: im.paste(part, (x, y + off), part)

    def frame(self, t, dur):
        return self.frame_over(t, dur, np.zeros((H, W, 3), np.uint8))

    def still(self):
        """The finished card just before the dive: for cover images, thumbnails and proposals (BGR)."""
        return self.frame(self.dive_at - 0.1 if self.dive else 4.0, 6.57)

class BadgeAnim:
    """Series badge (series/<name>/badge.svg) built up in parts: the green plate pops up, the letters pop
    one by one, the cup drops onto the plate and bounces. Parts are found from the SVG's colours/positions."""
    def __init__(self, series, width, bottom_left, start=0.35):
        import re
        svg = (B.SERIES / series / 'badge.svg').read_text()
        head = svg[:svg.index('>') + 1]
        paths = re.findall(r'<path[^>]*/>', svg)
        vb_h = float(re.search(r'viewBox="[\d.]+ [\d.]+ [\d.]+ ([\d.]+)"', svg).group(1))
        plate_i = next(i for i, p in enumerate(paths) if 'fill="#00A65D"' in p)
        def y_first(p):
            return float(re.search(r'd="M\s*[\d.]+[ ,]([\d.]+)', p).group(1))
        plate_top = y_first(paths[plate_i])
        self.layers = []         # (kind, image)
        cup = ''.join(p for i, p in enumerate(paths) if i != plate_i and y_first(p) < plate_top - 2)
        self.layers.append(('plate', B.svg_png(head + paths[plate_i] + '</svg>', width, f'badge-{series}-plate')))
        letters = [p for i, p in enumerate(paths) if i != plate_i and y_first(p) >= plate_top - 2]
        letters.sort(key=lambda p: float(re.search(r'd="M\s*([\d.]+)', p).group(1)))
        for k, p in enumerate(letters):
            self.layers.append(('letter', B.svg_png(head + p + '</svg>', width, f'badge-{series}-l{k}')))
        self.layers.append(('cup', B.svg_png(head + cup + '</svg>', width, f'badge-{series}-cup')))
        self.x, self.bottom = bottom_left
        self.h = self.layers[0][1].height
        self.start = start
        self.boxes = [im.getbbox() for _, im in self.layers]

    def _paste(self, canvas, im, box, s, dy=0.0, pivot='center', angle=0.0):
        if s <= 0.01: return
        bx0, by0, bx1, by1 = box
        part = im.crop(box)
        if angle: part = part.rotate(angle, resample=Image.BICUBIC, expand=True)
        w, h = max(1, round(part.width * s)), max(1, round(part.height * s))
        part = part.resize((w, h), Image.BICUBIC)
        cx = self.x + (bx0 + bx1) / 2
        cy = self.bottom - self.h + (by1 if pivot == 'bottom' else (by0 + by1) / 2) + dy
        canvas.paste(part, (round(cx - w / 2), round(cy - (h if pivot == 'bottom' else h / 2))), part)

    def draw(self, canvas, t):
        t -= self.start
        li = 0
        for (kind, im), box in zip(self.layers, self.boxes):
            if box is None: continue
            if kind == 'plate':
                self._paste(canvas, im, box, spring(t / 0.55), pivot='bottom')
            elif kind == 'letter':
                self._paste(canvas, im, box, spring((t - 0.25 - 0.045 * li) / 0.4)); li += 1
            else:
                x = (t - 0.85) / 0.9
                if x > 0:
                    dy = -170 * (1 - spring(x, 1.3))
                    tilt = 8 * math.exp(-5 * x) * math.sin(14 * x)
                    self._paste(canvas, im, box, 1.0, dy=dy, pivot='bottom', angle=tilt)

# ---------------------------------------------------------------- series intro
def series_intro(series, card, music='intro15', lead=0.69, card_at=8.43, length=15.0):
    """Series animation (series/<name>/intro.mov, own sound ignored) → title card on the bar.
    Default timing follows magello-intro-15s: groove at 1.89 s, bar 4 at 8.43 s, decay to 15 s."""
    mov = B.SERIES / series / 'intro.mov'

    def frames():
        r = Reader(mov, hdr=False); last = np.zeros((H, W, 3), np.uint8)
        for n in range(round(length * FPS)):
            t = n / FPS
            if t < lead: fr = np.zeros((H, W, 3), np.uint8)
            elif t < card_at:
                last = r.read(); fr = blend(np.zeros_like(last), last, (t - lead) / 0.5)
            else:
                if hasattr(card, 'frame_over'): fr = card.frame_over(t - card_at, length - card_at, last)
                else: fr = blend(last, card.frame(t - card_at, length - card_at), (t - card_at) / 0.3)
            yield fr
        r.close()
    return Clip(length, frames, [Audio(B.MUSIC[music], kind='music', dur=length)])

def title_only(card, length=6.0):
    return Clip(length, lambda: (card.frame(n / FPS, length) for n in range(round(length * FPS))))

# ---------------------------------------------------------------- outro
class Outro:
    """Playful logo animation on the sound logo's A–G–E notes, then a call to action.
    lines: list of lines; each line is a list of (text, style) with style 'text' | 'link'."""
    def __init__(self, lines, length=10.0, music_at=0.4):
        self.length, self.music_at = length, music_at
        self.lw = 900
        self.parts = B.logo_parts(self.lw)
        bg = B.background(); self.bg = bg
        # text block, centred
        f = B.font('cond', 500, 66); fb = B.font('cond', 700, 66)
        txt = Image.new('RGBA', (W, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(txt)
        y = 70
        for line in lines:
            widths = [d.textlength(s, font=fb if st == 'link' else f) for s, st in line]
            x = (W - sum(widths)) / 2
            for (s, st), w in zip(line, widths):
                d.text((x, y), s, font=fb if st == 'link' else f,
                       fill=B.MAGENTA if st == 'link' else B.BLACK, anchor='ls')
                x += w
            y += 92
        self.txt = txt

    @staticmethod
    def _place(canvas, img, cx, cy, scale=1.0, angle=0.0, alpha=1.0):
        if scale <= 0.01 or alpha <= 0: return
        if angle: img = img.rotate(angle, resample=Image.BICUBIC, expand=True)
        if scale != 1: img = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))), Image.BILINEAR)
        if alpha < 1:
            a = img.getchannel('A').point(lambda v: int(v * alpha)); img = img.copy(); img.putalpha(a)
        canvas.paste(img, (int(cx - img.width / 2), int(cy - img.height / 2)), img)

    def frame(self, t):
        im = self.bg.copy()
        n1, n2, n3 = (self.music_at + x for x in B.LOGO_NOTES)
        # 1) logo rises to the top area after the chord
        up = ease((t - (n3 + 1.2)) / 0.9)
        cy = 470 - 170 * up; sc = 1 - 0.22 * up
        # pill: pops on note 1 with an overshoot and a small tilt that settles
        s1 = spring((t - n1) / 0.7)
        tilt = -6 * math.exp(-4 * max(t - n1, 0)) * math.cos(9 * max(t - n1, 0)) if t > n1 else 0
        self._place(im, self.parts['base'], W / 2, cy, sc * s1, tilt)
        # dash in the A: pops on note 2
        self._place(im, self.parts['dash'], W / 2, cy, sc * spring((t - n2) / 0.5), tilt)
        # the pointer in the O: flies in spinning from bottom right and lands on the chord
        k = ease((t - (n3 - 0.45)) / 0.45)
        if k > 0:
            land = spring((t - n3) / 0.6) if t > n3 else 1.0
            mx = W / 2 + (1 - k) * 700; my = cy + (1 - k) * 420
            rot = (1 - k) * 260 + (land - 1) * 25
            self._place(im, self.parts['mark'], mx, my, sc * (0.6 + 0.4 * k), rot)
        # call to action slides up and fades in
        a = ease((t - (n3 + 1.6)) / 0.8)
        if a > 0:
            tx = self.txt.copy(); tx.putalpha(tx.getchannel('A').point(lambda v: int(v * a)))
            im.paste(tx, (0, int(560 + 30 * (1 - a))), tx)
        return _bgr(im)

    def clip(self):
        n = round(self.length * FPS)
        return Clip(self.length, lambda: (self.frame(i / FPS) for i in range(n)),
                    [Audio(B.MUSIC['logo'], kind='music', at=self.music_at)])
