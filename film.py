#!/usr/bin/env python3
"""Gör en film av en inspelad dragning.

  film.py ny MAPP              skapar en filmmapp med film.json
  film.py kolla MAPP           visar längd, upplösning och en bild ur varje fil i ramaterial/
  film.py synk MAPP            hittar var ljudspåret börjar i varje kamera
  film.py text MAPP            skriver ut talet som text (tar ungefär en tredjedel av ljudets längd)
  film.py bildsteg MAPP        gör en bild av varje animationssteg i presentationen
  film.py bildbyten MAPP       hittar när varje steg visas på skärmen i rummet
  film.py forslag MAPP         stillbilder: titelkort, bildinklipp och kamerornas färg
  film.py prov MAPP            kort film: intro, början, slutet och outro
  film.py rendera MAPP         hela filmen, med startbild och tumnagel
  film.py undertexter MAPP     undertexter och transkribering, efter rättning
  film.py kapitel MAPP         kapitel till YouTube-beskrivningen
  film.py bild MAPP vid|nara TID UT.jpg    en bild ur kameran, vid ljudspårets sekund TID
  film.py granska MAPP         bilder ur den färdiga filmen, längd och ljudnivå
"""
import json, os, subprocess, sys
from pathlib import Path
ROT = Path(__file__).resolve().parent; sys.path.insert(0, str(ROT))
os.environ['PATH'] = '/opt/homebrew/bin:/usr/local/bin:' + os.environ.get('PATH', '')      # på en ny Mac hittas programmen inte annars

def ny(mapp):
    m = Path(mapp); f = m / 'film.json'
    if f.exists(): raise SystemExit('%s finns redan.' % f)
    (m / 'ramaterial').mkdir(parents=True, exist_ok=True)
    for a, b in (('film.json', 'film.json'), ('AGENTS-film.md', 'AGENTS.md')): (m / b).write_text((ROT / 'mallar' / a).read_text())
    print('Lägg råfilerna i', m / 'ramaterial')

def kolla(mapp):
    import cv2; from mv.media import Reader, is_hdr
    m = Path(mapp); ut = m / 'arbete/kolla'; ut.mkdir(parents=True, exist_ok=True)
    for f in sorted((m / 'ramaterial').iterdir()):
        if f.name.startswith('.'): continue
        i = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration:stream=codec_type,width,height,avg_frame_rate', '-of', 'json', str(f)], capture_output=True, text=True).stdout
        d = json.loads(i or '{}'); s = {x.get('codec_type'): x for x in d.get('streams', [])}; langd = float(d.get('format', {}).get('duration', 0) or 0); v = s.get('video')
        film = bool(v) and langd > 1; print('%s: %s' % (f.name, ', '.join(x for x in ('%d:%02d min' % divmod(int(langd), 60) if langd > 1 else '', '%dx%d' % (v['width'], v['height']) if v else '', 'HDR' if film and is_hdr(f) else '', 'ljud' if 'audio' in s else '') if x)))
        if film: r = Reader(f, langd / 2, .5); cv2.imwrite(str(ut / (f.stem + '.jpg')), r.read()); r.close()
    print('Bilderna ligger i', ut)

def main(a):
    if len(a) < 2 or a[0] in ('-h', '--help'): print(__doc__); return
    k, mapp, rest = a[0], a[1], a[2:]
    if k == 'ny': return ny(mapp)
    if k == 'kolla': return kolla(mapp)
    from mv.projekt import Projekt
    p = Projekt(mapp)
    if k == 'synk': from mv.synk import synka; synka(p)
    elif k == 'text': from mv.text import skriv_ut; skriv_ut(p)
    elif k == 'undertexter': from mv.text import undertexter; undertexter(p)
    elif k == 'kapitel':
        from mv.text import kapitel; print('0:00 Intro')
        for t, r in kapitel(p): print('%d:%02d %s' % (*divmod(int(p.filmtid(t)), 60), r))
    elif k == 'bildsteg': from mv.bildsteg import bildsteg; bildsteg(p)
    elif k == 'bildbyten': from mv.bildbyten import bildbyten; bildbyten(p)
    elif k == 'bild':
        import cv2; from mv.farg import kamerabild; cv2.imwrite(rest[2], kamerabild(p, rest[0], float(rest[1])), [cv2.IMWRITE_JPEG_QUALITY, 90])
    elif k in ('forslag', 'prov', 'rendera', 'granska'):
        from mv import rendera as r; {'forslag': r.forslag, 'prov': r.prov, 'rendera': r.hela, 'granska': r.granska}[k](p)
    else: print(__doc__)
if __name__ == '__main__': main(sys.argv[1:])
