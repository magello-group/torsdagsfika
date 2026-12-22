"""En bild per animationssteg i presentationen, med rätt typsnitt. PDF ger en bild per sida.

PowerPoints namn på Roboto pekar på variabla typsnitt som LibreOffice inte klarar. Därför görs fasta typsnitt med egna
namn, i den vikt som namnet anger, och de byts in i en kopia av filen. Inget installeras på datorn."""
import copy, glob, json, os, re, shutil, subprocess, zipfile
from .brand import ASSETS
P = 'http://schemas.openxmlformats.org/presentationml/2006/main'
RR = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'; NS = {'p': P, 'r': RR}
VIKTER = [('extrabold', 800), ('semibold', 600), ('black', 900), ('bold', 700), ('medi', 500), ('light', 300), ('thin', 100)]

def _typsnitt(namn, vikter, ut):
    """Roboto-namn ur presentationen -> (nytt namn, har egen vikt). Skriver fyra typsnittsfiler per namn."""
    from fontTools.ttLib import TTFont; from fontTools.varLib import instancer
    tabell = {}
    for i, n in enumerate(sorted(namn)):
        egen = vikter.get(n) or next((v for k, v in VIKTER if k in n.lower()), None)
        ny = 'MV Typ %d' % i; bas = 'RobotoCondensed' if 'condensed' in n.lower() else 'Roboto'; tabell[n] = (ny, egen is not None)
        for stil in ('Regular', 'Italic', 'Bold', 'Bold Italic'):
            f = TTFont(ASSETS / 'fonts' / (bas + ('-Italic' if 'Italic' in stil else '') + '.ttf'))
            w = egen or (700 if 'Bold' in stil else 400)
            f = instancer.instantiateVariableFont(f, {a.axisTag: (w if a.axisTag == 'wght' else 100) for a in f['fvar'].axes})
            nm = f['name']; nm.names = [x for x in nm.names if x.nameID in (0, 5, 13, 14)]
            for k, v in ((1, ny), (2, stil), (3, ny + stil), (4, ny + ' ' + stil), (6, ny.replace(' ', '') + '-' + stil.replace(' ', ''))):
                nm.setName(v, k, 3, 1, 0x409); nm.setName(v, k, 1, 0, 0)
            it, fet = 'Italic' in stil, 'Bold' in stil; o = f['OS/2']; o.usWeightClass = 700 if fet else 400
            o.fsSelection = (o.fsSelection & ~0x61) | (1 if it else 0) | (0x20 if fet else 0) | (0 if it or fet else 0x40)
            f['head'].macStyle = (1 if fet else 0) | (2 if it else 0)
            if 'STAT' in f: del f['STAT']
            f.save(ut / ('%s-%s.ttf' % (ny.replace(' ', ''), stil.replace(' ', ''))))
    return tabell

def _ppt(p, ppt, tmp):
    from lxml import etree
    D = tmp / 'deck'; zipfile.ZipFile(ppt).extractall(D); xml = glob.glob(str(D / 'ppt/**/*.xml'), recursive=True)
    alla = {t for f in xml for t in re.findall(r'typeface="([^"]+)"', open(f, encoding='utf8').read())}
    fdir = tmp / 'lo/user/fonts'; fdir.mkdir(parents=True)              # LibreOffice läser typsnitt ur sin profilmapp
    tab = _typsnitt({t for t in alla if t.lower().startswith('roboto') and not re.search('mono|slab|serif', t.lower())}, p.get('typsnitt_vikt', {}), fdir)
    synliga = {t for f in xml if '/slides/' in f for t in re.findall(r'<a:latin typeface="([^"]+)"', open(f, encoding='utf8').read())}
    andra = sorted(t for t in synliga if t not in tab and not t.startswith('+') and t not in ('Arial', 'Calibri', 'Times New Roman', 'Wingdings', 'Symbol'))
    if andra: print('Andra typsnitt i filen, jämför dem med skärmen i filmen:', ', '.join(andra[:12]))
    for f in xml:
        x = o = open(f, encoding='utf8').read()
        def fix(m):
            b = m[0]; t = re.search(r'<a:latin typeface="([^"]+)"', b)
            if t and tab.get(t[1], ('', False))[1]: b = re.sub(r'(^<a:\w+\b[^>]*?)\sb="1"', r'\1 b="0"', b, count=1)   # vikten sitter i typsnittet
            return b
        x = re.sub(r'<a:(rPr|defRPr|endParaRPr)\b[^>]*?(?<!/)>.*?</a:\1>', fix, x, flags=re.S)
        for k, v in tab.items(): x = x.replace('typeface="%s"' % k, 'typeface="%s"' % v[0])
        if x != o: open(f, 'w', encoding='utf8').write(x)
    q = lambda s: str(D / s)
    pres, rels, ct = etree.parse(q('ppt/presentation.xml')), etree.parse(q('ppt/_rels/presentation.xml.rels')), etree.parse(q('[Content_Types].xml'))
    CT = ct.getroot().nsmap[None]; rmap = {r.get('Id'): r.get('Target') for r in rels.getroot()}
    lst = pres.find('.//p:sldIdLst', NS); ids = lst.findall('p:sldId', NS); ordning = [rmap[s.get('{%s}id' % RR)].lstrip('/').replace('ppt/', '') for s in ids]
    for s in ids: lst.remove(s)
    for e in pres.getroot().iter('{%s}custShowLst' % P): e.getparent().remove(e)
    for r in list(rels.getroot()):
        if 'slides/' in r.get('Target') and r.get('Type').endswith('/slide'): rels.getroot().remove(r)
    for o in list(ct.getroot()):
        if (o.get('PartName') or '').startswith('/ppt/slides/'): ct.getroot().remove(o)
    nid, lista, nr = 100000, [], 0
    for t in ordning:
        x = etree.parse(q('ppt/' + t)); rf = q('ppt/slides/_rels/' + os.path.basename(t) + '.rels')
        if x.getroot().get('show') == '0': os.remove(q('ppt/' + t)); os.path.exists(rf) and os.remove(rf); continue      # dold bild
        nr += 1; seq = x.find('.//p:cTn[@nodeType="mainSeq"]', NS); klick = []
        if seq is not None and seq.find('p:childTnLst', NS) is not None:
            for par in seq.find('p:childTnLst', NS).findall('p:par', NS):
                e = [(c.get('presetClass'), c.find('.//p:spTgt', NS)) for c in par.iter('{%s}cTn' % P) if c.get('presetClass')]
                klick.append([(c, s.get('spid')) for c, s in e if s is not None])
        forsta = {}
        for k in klick:
            for c, s in k: forsta.setdefault(s, c)
        dold = {s for s, c in forsta.items() if c == 'entr'}; lagen = [set(dold)]
        for k in klick:
            for c, s in k:
                if c == 'entr': dold.discard(s)
                elif c == 'exit': dold.add(s)
            if dold != lagen[-1]: lagen.append(set(dold))
        rx = etree.fromstring(open(rf, 'rb').read())
        for r in list(rx):
            if 'notesSlide' in r.get('Type'): rx.remove(r)
        for k, d in enumerate(lagen):
            y = copy.deepcopy(x); tm = y.find('p:timing', NS)
            if tm is not None: y.getroot().remove(tm)
            for el in list(y.iter()):
                c = el.find('./*/{%s}cNvPr' % P)
                if c is not None and c.get('id') in d and el.getparent() is not None: el.getparent().remove(el)
            namn = 'steg%d_%d.xml' % (nr, k); y.write(q('ppt/slides/' + namn), xml_declaration=True, encoding='UTF-8', standalone=True)
            open(q('ppt/slides/_rels/' + namn + '.rels'), 'wb').write(etree.tostring(rx, xml_declaration=True, encoding='UTF-8', standalone=True))
            e = etree.SubElement(rels.getroot(), rels.getroot()[0].tag); e.set('Id', 'rIdS%d' % nid); e.set('Type', RR + '/slide'); e.set('Target', 'slides/' + namn)
            s = etree.SubElement(lst, '{%s}sldId' % P); s.set('id', str(nid)); s.set('{%s}id' % RR, 'rIdS%d' % nid)
            o = etree.SubElement(ct.getroot(), '{%s}Override' % CT); o.set('PartName', '/ppt/slides/' + namn)
            o.set('ContentType', 'application/vnd.openxmlformats-officedocument.presentationml.slide+xml'); lista.append([nr, k]); nid += 1
        os.remove(q('ppt/' + t)); os.remove(rf)
    for tr, f in ((pres, 'ppt/presentation.xml'), (rels, 'ppt/_rels/presentation.xml.rels'), (ct, '[Content_Types].xml')):
        tr.write(q(f), xml_declaration=True, encoding='UTF-8', standalone=True)
    shutil.make_archive(str(tmp / 'steg'), 'zip', D); os.rename(tmp / 'steg.zip', tmp / 'steg.pptx')
    subprocess.run(['soffice', '-env:UserInstallation=file://%s' % (tmp / 'lo'), '--headless', '--convert-to', 'pdf', '--outdir', str(tmp), str(tmp / 'steg.pptx')], check=True, capture_output=True)
    return tmp / 'steg.pdf', lista

def bildsteg(p):
    if not p.get('presentation'): raise SystemExit('Ingen presentation i film.json.')
    f = p.fil(p['presentation']); tmp, ut = p.arbete / 'steg', p.arbete / 'bilder'
    for m in (tmp, ut): shutil.rmtree(m, ignore_errors=True); m.mkdir()
    if f.suffix.lower() == '.pdf': pdf, lista = f, None
    elif f.suffix.lower() == '.pptx': pdf, lista = _ppt(p, f, tmp)
    else: raise SystemExit('Spara presentationen som .pptx eller .pdf.')
    subprocess.run(['pdftoppm', '-png', '-scale-to-x', '2816', '-scale-to-y', '-1', str(pdf), str(ut / 'p')], check=True)
    png = sorted(x.name for x in ut.glob('p-*.png')); lista = lista or [[i, 0] for i in range(1, len(png) + 1)]
    assert len(png) == len(lista), 'Antalet bilder stämmer inte: %d och %d' % (len(png), len(lista))
    p.skriv('steg.json', [{'slide': s, 'step': k, 'png': 'bilder/' + n} for (s, k), n in zip(lista, png)])
    shutil.rmtree(tmp); print('%d bilder, %d steg' % (lista[-1][0], len(lista)))
