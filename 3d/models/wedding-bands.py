"""الدبل — a matching pair of wedding bands.

His: 5 mm domed comfort-fit band with two fine engraved lines.
Hers: 3.2 mm band with a channel of 13 round diamonds across the top.
Run:  blender -b --python 3d/models/wedding-bands.py -- --out 3d/out/wedding-bands.glb
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
from mathutils import Vector  # noqa: E402

import common as C  # noqa: E402


def his():
    rin, t, w = 9.5, 1.55, 5.0

    def grooves(th, y, outer):
        g = sum(math.exp(-((y - yc) / 0.11) ** 2) for yc in (-1.35, 1.35))
        return -0.12 * g * outer

    return C.band_mesh('his', rin + t / 2, t / 2, w / 2, around=320, prof=96,
                       exponent=0.35, dome=0.2, disp=grooves)


def hers():
    rin, t, w = 8.2, 1.45, 3.2
    r_mid = rin + t / 2
    span = math.radians(58)          # channel runs +-58 deg across the top

    def channel(th, y, outer):
        a = abs(math.atan2(math.sin(th), math.cos(th)))
        along = 1 - min(1.0, max(0.0, (a - span) / math.radians(5)))   # soft ends
        across = math.exp(-(y / 0.78) ** 8)                             # flat-bottomed channel
        return -0.42 * along * across * outer

    band = C.band_mesh('hers', r_mid, t / 2, w / 2, around=320, prof=96,
                       exponent=0.4, dome=0.18, disp=channel)
    stones = []
    d = 1.15
    top = r_mid + t / 2 + 0.18 - 0.48            # channel floor
    n = 13
    step = 2 * span / (n - 0.6)
    for i in range(n):
        th = -span + step * 0.3 + i * step
        rad = top + 0.2
        pos = (rad * math.sin(th), 0, rad * math.cos(th))
        stones.append(C.stone_at(f'melee_{i}', d, pos, (math.sin(th), 0, math.cos(th))))
    return [band] + stones


def main():
    out = C.args().get('out', os.path.join(os.path.dirname(__file__), '..', 'out', 'wedding-bands.glb'))
    C.reset()
    his()
    parts = hers()
    # interlocked: hers is threaded through his, turned 90 deg and tipped toward the viewer
    for ob in parts:
        C.place(ob, rot_deg=(0, -50, 0))                       # spin the diamond channel toward the camera
        C.place(ob, loc=(10.3, 0, 0), rot_deg=(0, 0, 90))      # hers' centre sits on his band
    C.merge_by_material('wedding_bands')
    C.stats()
    C.export_glb(os.path.abspath(out))
    print('WROTE', os.path.abspath(out), os.path.getsize(os.path.abspath(out)))


main()
