"""Magello brand: colours, fonts, logo, music and shape helpers.

Values come from Magello's Design Guidelines. Logo, music and fonts are in assets/.
"""
import os, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / 'assets'
CACHE = ROOT / '.cache'; CACHE.mkdir(exist_ok=True)
SERIES = ROOT / 'series'

W, H, FPS = 1920, 1080, 30
L = 96                                   # common left edge (the logo's left edge)

# colours (docs/design-language.md)
BLACK, WHITE = '#000000', '#FFFFFF'
TEXTGRA = '#4C4A4A'
ROSA50, ROSA100, ROSA200 = '#F7F3F3', '#F4EBEB', '#E3D6D6'
MAGENTA = '#EC008C'

# music: intro -14 LUFS, 110 BPM, one bar = 2.18 s
MUSIC = {
    'intro15': ASSETS / 'audio/magello-intro-15s.m4a',       # 15 s
    'logo': ASSETS / 'audio/magello-ljudlogotyp.m4a',        # 7.6 s, sound logo (end of videos)
}
BAR = 2.18
INTRO15_GRID = {'groove': 1.89, 'bars': [1.89, 4.07, 6.25, 8.43, 10.61]}
LOGO_NOTES = (0.12, 0.27, 0.53)          # A – G – E in the sound logo

LOGO_SVG = ASSETS / 'logos/magello-magenta.svg'

# ---------- fonts ----------
_FONT_SRC = {
    'cond': ASSETS / 'fonts/RobotoCondensed.ttf',
    'roboto': ASSETS / 'fonts/Roboto.ttf',
}

def font(family, weight, size):
    """family 'cond' (Roboto Condensed: everything that signals) or 'roboto' (everything that tells)."""
    p = CACHE / f'{family}-{weight}.ttf'
    if not p.exists():
        from fontTools.ttLib import TTFont
        from fontTools.varLib.instancer import instantiateVariableFont
        axes = {'wght': weight}
        if family == 'roboto': axes['wdth'] = 100
        instantiateVariableFont(TTFont(_FONT_SRC[family]), axes).save(p)
    return ImageFont.truetype(str(p), size)

# ---------- SVG ----------
def svg_png(svg, width, name=None):
    """Render an SVG file (Path) or SVG text to an RGBA image. Cached by name/width."""
    key = name or (Path(svg).stem if isinstance(svg, Path) else str(abs(hash(svg))))
    out = CACHE / f'{key}-{width}.png'
    if not out.exists():
        src = CACHE / f'{key}.svg'
        src.write_text(Path(svg).read_text() if isinstance(svg, Path) else svg)
        env = dict(os.environ, DYLD_FALLBACK_LIBRARY_PATH='/opt/homebrew/lib:/usr/local/lib')
        subprocess.run([sys.executable, '-c',
                        'import cairosvg,sys; cairosvg.svg2png(url=sys.argv[1], write_to=sys.argv[2], output_width=int(sys.argv[3]))',
                        str(src), str(out), str(width)], check=True, env=env)
    return Image.open(out).convert('RGBA')

def logo(width=190):
    return svg_png(LOGO_SVG, width, 'magello-logo')

def logo_parts(width):
    """The logo split in layers for animation: 'base' (pill with letters), 'dash', 'mark' (the O symbol).
    All layers share the same canvas, so they line up when pasted at the same point."""
    import re
    svg = LOGO_SVG.read_text()
    paths = re.findall(r'<path[^>]*/>', svg)
    head = svg[:svg.index('>') + 1]
    rect = re.search(r'<rect[^>]*/>', svg).group(0)
    big = max(paths, key=len)
    small = [p for p in paths if p != big]
    dash = min(small, key=len); mark = max(small, key=len)
    mk = lambda body: head + body + '</svg>'
    return {'base': svg_png(mk(rect + big), width, 'logo-base'),
            'dash': svg_png(mk(dash), width, 'logo-dash'),
            'mark': svg_png(mk(mark), width, 'logo-mark')}

def badge(series, width):
    return svg_png(SERIES / series / 'badge.svg', width, f'badge-{series}')

# ---------- shapes ----------
def poly(box, pts):
    """Polygon from points in percent of a box."""
    x0, y0, x1, y1 = box
    return [(x0 + (x1 - x0) * px / 100, y0 + (y1 - y0) * py / 100) for px, py in pts]

SHAPES = {
    'plate': [(0, 3), (4, 0), (97, 2), (100, 6), (98, 94), (94, 100), (2, 97), (0, 93)],
    'image_a': [(7, 0), (94, 2), (100, 10), (98, 90), (93, 100), (5, 97), (0, 88), (2, 8)],   # 4:3
    'image_b': [(6, 0), (97, 3), (100, 15), (96, 96), (88, 100), (2, 98), (0, 84), (4, 4)],   # 3:4
}

def signature(draw, depth=560, right=300, left_drop=470):
    """The rose-grey signature area with a slanting lower edge (top of covers and landing surfaces)."""
    draw.polygon([(0, 0), (W, 0), (W, right), (L, depth), (0, left_drop)], fill=ROSA100)

def background(signature_area=True, colour=ROSA50):
    im = Image.new('RGB', (W, H), colour)
    if signature_area: signature(ImageDraw.Draw(im))
    return im

def shape_mask(size, pts, ss=2):
    w, h = size
    m = Image.new('L', (w * ss, h * ss), 0)
    ImageDraw.Draw(m).polygon(poly((0, 0, w * ss, h * ss), pts), fill=255)
    return m.resize((w, h), Image.LANCZOS)

def text_top(draw, xy, text, fnt, fill):
    """Draw text so that the visible glyphs start exactly at y (for aligning with images)."""
    x, y = xy
    top = draw.textbbox((0, 0), text, font=fnt, anchor='ls')[1]
    draw.text((x, y - top), text, font=fnt, fill=fill, anchor='ls')
    return y - top            # baseline
