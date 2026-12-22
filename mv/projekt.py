"""En film = en mapp med film.json. Alla moduler läser sina inställningar här."""
import json
from pathlib import Path
from .brand import ROOT
from .media import duration

INTRO = 14.0                       # föredraget börjar så långt in i den färdiga filmen (15 s intro, 1 s övertoning)

class Projekt:
    def __init__(self, mapp):
        self.mapp = Path(mapp).expanduser().resolve()
        self.d = json.loads((self.mapp / 'film.json').read_text())
        self.arbete, self.export = self.mapp / 'arbete', self.mapp / 'export'
        self.arbete.mkdir(exist_ok=True); self.export.mkdir(exist_ok=True)
    def __getitem__(self, k): return self.d[k]
    def get(self, k, annars=None): v = self.d.get(k); return annars if v is None else v
    def fil(self, namn):
        p = (self.mapp / Path(namn).expanduser()).resolve()
        if not p.exists(): raise SystemExit('Hittar inte filen: %s' % p)
        return p
    def spara(self, **nytt):
        self.d.update(nytt); (self.mapp / 'film.json').write_text(json.dumps(self.d, indent=2, ensure_ascii=False) + '\n')

    @property
    def ljud(self): return self.fil(self['ljud'])
    @property
    def start(self): return float(self.get('start', 0))
    @property
    def slut(self): return float(self.get('slut') or duration(self.ljud))
    @property
    def titel(self): return ' '.join(self['titel'])
    @property
    def roller(self): return [r for r in ('vid', 'nara') if self['kameror'].get(r, {}).get('fil')]
    def roll(self, r): return r if r in self.roller else self.roller[0]      # finns bara en kamera används den till allt
    def kamera(self, r):
        """(fil, offset): sekund i kamerafilen där ljudspåret börjar."""
        k = self['kameror'][self.roll(r)]
        if k.get('offset') is None: raise SystemExit('Kamerorna är inte synkade än. Kör: film.py synk')
        return self.fil(k['fil']), float(k['offset'])
    def las(self, namn): return json.loads((self.arbete / namn).read_text())
    def skriv(self, namn, data): (self.arbete / namn).write_text(json.dumps(data, indent=1, ensure_ascii=False))
    def filmtid(self, t): return t - self.start + INTRO                      # ljudspårets tid -> den färdiga filmens tid
