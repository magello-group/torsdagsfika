"""Sequence editor: clips laid out end to end with crossfades, video composited in Python,
audio mixed by one ffmpeg filter graph (speech, music, background bed ducked under speech)."""
from dataclasses import dataclass, field
from pathlib import Path
import numpy as np
from .brand import FPS, H, W
from .media import Reader, Writer, blend, ease

@dataclass
class Audio:
    path: Path
    kind: str = 'speech'          # speech | music | bed (bed is ducked under speech)
    at: float = 0.0               # start, seconds into the clip
    src: float = 0.0              # start in the source file
    dur: float = None             # length (None = to the end of the clip)
    gain_db: float = 0.0
    fade_in: float = 0.0
    fade_out: float = 0.0
    loop: bool = False

@dataclass
class Clip:
    dur: float
    frames: callable              # () -> iterator of BGR frames, round(dur*FPS) of them
    audio: list = field(default_factory=list)

def video(path, start, end, audio=True, fade_in=0.0, fade_out=0.0, hdr=None):
    """A clip from a video file between start and end (seconds), with its own sound as speech."""
    d = end - start
    def frames():
        r = Reader(path, start, d, hdr=hdr)
        for _ in range(round(d * FPS)): yield r.read()
        r.close()
    a = [Audio(path, 'speech', src=start, dur=d, fade_in=fade_in, fade_out=fade_out)] if audio else []
    return Clip(d, frames, a)

def still(img_bgr, dur):
    return Clip(dur, lambda: (img_bgr for _ in range(round(dur * FPS))))

class Sequence:
    """seq.add(clip, xf=seconds of crossfade with the previous clip). seq.bed(...) adds music under a span."""
    def __init__(self):
        self.items = []           # (start, clip)
        self.extra = []           # (start, Audio) not tied to a clip
        self.end = 0.0

    def add(self, clip, xf=0.0):
        start = max(self.end - xf, 0.0)
        self.items.append((start, clip)); self.end = start + clip.dur
        return start

    def bed(self, path, start, end, gain_db=-12, fade_in=3.0, fade_out=3.0):
        self.extra.append((start, Audio(path, 'bed', dur=end - start, gain_db=gain_db,
                                        fade_in=fade_in, fade_out=fade_out, loop=True)))

    # ---------------------------------------------------------------- audio graph
    def _audio(self):
        inputs, chains, groups = [], [], {'speech': [], 'music': [], 'bed': []}
        allaud = [(s + a.at, a, c.dur - a.at) for s, c in self.items for a in c.audio] + \
                 [(s, a, a.dur) for s, a in self.extra]
        for k, (t0, a, room) in enumerate(allaud):
            d = a.dur if a.dur is not None else room
            inputs.append((['-stream_loop', '-1'] if a.loop else []) + ['-i', str(a.path)])
            f = ['atrim=%.3f:%.3f' % (a.src, a.src + d), 'asetpts=PTS-STARTPTS',
                 'aresample=48000', 'aformat=channel_layouts=stereo']
            if a.gain_db: f.append('volume=%.1fdB' % a.gain_db)
            if a.fade_in: f.append('afade=t=in:st=0:d=%.2f' % a.fade_in)
            if a.fade_out: f.append('afade=t=out:st=%.3f:d=%.2f' % (d - a.fade_out, a.fade_out))
            ms = int(round(t0 * 1000)); f.append('adelay=%d|%d' % (ms, ms))
            chains.append('[%d:a]%s[a%d]' % (k + 1, ','.join(f), k)); groups[a.kind].append('[a%d]' % k)

        def mix(lbls, out):
            if len(lbls) == 1: chains.append('%sanull[%s]' % (lbls[0], out))
            else: chains.append('%samix=inputs=%d:duration=longest:normalize=0[%s]' % (''.join(lbls), len(lbls), out))
        final = []
        if groups['speech']:
            mix(groups['speech'], 'sp')
            if groups['bed']:
                chains.append('[sp]asplit[sp1][key]'); mix(groups['bed'], 'bd0')
                # duck the bed a further ~6 dB while someone speaks, keep it out of the speech band
                chains.append('[bd0]equalizer=f=2500:t=q:w=1.2:g=-4[bd1];'
                              '[bd1][key]sidechaincompress=threshold=0.02:ratio=3:attack=150:release=1200[bd]')
                final += ['[sp1]', '[bd]']
            else: final.append('[sp]')
        elif groups['bed']: mix(groups['bed'], 'bd'); final.append('[bd]')
        if groups['music']: mix(groups['music'], 'mu'); final.append('[mu]')
        chains.append('%samix=inputs=%d:duration=longest:normalize=0,alimiter=limit=0.89:level=false[a]'
                      % (''.join(final), len(final)) if len(final) > 1 else '%salimiter=limit=0.89:level=false[a]' % final[0])
        return inputs, ';'.join(chains)

    # ---------------------------------------------------------------- render
    def render(self, out, progress=True):
        total = self.end
        inputs, graph = self._audio()
        w = Writer(out, total, inputs, graph)
        active = {}               # index -> (iterator, last frame)
        black = np.zeros((H, W, 3), np.uint8)
        for n in range(round(total * FPS)):
            t = n / FPS
            layers = []
            for i, (s, c) in enumerate(self.items):
                if s <= t < s + c.dur:
                    if i not in active: active[i] = [c.frames(), black]
                    try: active[i][1] = next(active[i][0])
                    except StopIteration: pass
                    layers.append((i, s, c))
                elif i in active and t >= s + c.dur:
                    del active[i]
            if not layers: fr = black
            elif len(layers) == 1: fr = active[layers[0][0]][1]
            else:
                (i0, s0, c0), (i1, s1, c1) = layers[-2], layers[-1]
                k = ease((t - s1) / max((s0 + c0.dur) - s1, 1e-3))
                fr = blend(active[i0][1], active[i1][1], k)
            w.write(fr)
            if progress and n % (FPS * 60) == 0: print('%5.0f / %.0f s' % (t, total), flush=True)
        w.close()
        print('done', out)
