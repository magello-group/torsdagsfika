"""ffmpeg helpers: probing, frame readers (incl. iPhone HDR → SDR) and the encoder."""
import json, subprocess
import numpy as np
from .brand import W, H, FPS

FS = W * H * 3

def duration(path):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                                          '-of', 'csv=p=0', str(path)]))

def is_hdr(path):
    out = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                                   'stream=color_transfer', '-of', 'json', str(path)])
    tr = json.loads(out)['streams'][0].get('color_transfer', '')
    return tr in ('arib-std-b67', 'smpte2084')

class Reader:
    """Reads BGR frames at 1920x1080, 30 fps. HDR (HLG/PQ) is tone mapped to bt709 by VideoToolbox."""
    def __init__(self, path, start=0.0, dur=None, hdr=None, stream='0:v:0'):
        hdr = is_hdr(path) if hdr is None else hdr
        if hdr:
            pre = ['-hwaccel', 'videotoolbox', '-hwaccel_output_format', 'videotoolbox_vld']
            vf = ('scale_vt=w=%d:h=%d:color_matrix=bt709:color_primaries=bt709:color_transfer=bt709,'
                  'hwdownload,format=p010le,fps=%d,format=bgr24' % (W, H, FPS))
        else:
            pre = []
            vf = 'fps=%d,scale=%d:%d' % (FPS, W, H)
        cmd = ['ffmpeg', '-v', 'error'] + pre + ['-ss', '%.3f' % start, '-i', str(path)]
        if dur: cmd += ['-t', '%.3f' % (dur + 1)]
        cmd += ['-map', stream, '-vf', vf, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-']
        self.p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=FS * 2)
        self.last = np.zeros((H, W, 3), np.uint8)

    def read(self):
        b = self.p.stdout.read(FS)
        if len(b) == FS:
            self.last = np.frombuffer(b, np.uint8).reshape(H, W, 3)
        return self.last

    def close(self):
        self.p.kill()

class Writer:
    """H.264 1080p30 writer. audio_args: extra ffmpeg inputs + '-filter_complex', ending in a [a] label."""
    def __init__(self, out, total, audio_inputs=(), audio_filter=None, bitrate='12M'):
        cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (W, H),
               '-r', str(FPS), '-i', '-']
        for a in audio_inputs: cmd += a
        if audio_filter:
            cmd += ['-filter_complex', audio_filter, '-map', '0:v', '-map', '[a]']
        cmd += ['-c:v', 'h264_videotoolbox', '-b:v', bitrate, '-pix_fmt', 'yuv420p',
                '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
                '-c:a', 'aac', '-b:a', '192k', '-t', '%.3f' % total, '-movflags', '+faststart', str(out)]
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    def write(self, frame):
        self.p.stdin.write(np.ascontiguousarray(frame).tobytes())

    def close(self):
        self.p.stdin.close(); return self.p.wait()

def blend(a, b, k):
    """Crossfade: k=0 → a, k=1 → b."""
    if k <= 0: return a
    if k >= 1: return b
    return (a.astype(np.float32) * (1 - k) + b.astype(np.float32) * k).astype(np.uint8)

def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)

def spring(x, overshoot=1.1):
    """0→1 with a small overshoot (for playful pops)."""
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    import math
    return 1 - math.exp(-6 * x) * math.cos(overshoot * 2 * math.pi * x * 0.9)

def add_cover(film, image):
    """Embed a cover image in an mp4 without re-encoding (the film starts on black, so players need one)."""
    import os
    tmp = str(film) + '.cover.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(film), '-i', str(image), '-map', '0:v:0', '-map', '0:a',
                    '-map', '1', '-c', 'copy', '-c:v:1', 'png', '-disposition:v:1', 'attached_pic',
                    '-movflags', '+faststart', tmp], check=True)
    os.replace(tmp, film)
