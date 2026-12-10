"""الأطقم — a matching set: filigree collar with five graduated teardrop medallions + the earrings.

Run:  blender -b --python 3d/models/sets.py -- --out 3d/out/sets.glb
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
from mathutils import Vector  # noqa: E402

import common as C  # noqa: E402
import eastern as E  # noqa: E402

W, H = 19.0, 19.0          # collar half-width and height (mm)


def curve(t):
    """Collar loop; t = 0 is the bottom centre."""
    lift = (1 - math.cos(t)) / 2
    return Vector((W * math.sin(t), 0, H * lift ** 0.9))


# (angle on the collar, medallion a, b, stone)
DROPS = [(0.0, 5.8, 9.4, 3.4), (-0.42, 4.4, 7.2, 2.6), (0.42, 4.4, 7.2, 2.6),
         (-0.8, 3.4, 5.6, 2.0), (0.8, 3.4, 5.6, 2.0)]


def main():
    out = C.args().get('out', os.path.join(os.path.dirname(__file__), '..', 'out', 'sets.glb'))
    C.reset()
    gold = []
    for k, (t, a, b, st) in enumerate(DROPS):
        top = curve(t) - Vector((0, 0, 1.0 + 0.25 * a))
        g, _ = E.medallion(f'm{k}', top, a=a, b=b, stone=st, wire=0.2 + 0.012 * a, frame=0.28 + 0.03 * a)
        g.append(E.bail(f'm{k}_bail', top + Vector((0, 0, 0.6 + 0.12 * a)), radius=0.7 + 0.12 * a, wire=0.3))
        gold += g
    for tag, x, rz in (('L', -22.5, 16), ('R', 22.5, -16)):
        g, s = E.earring(tag)
        for ob in g + [s]:
            C.place(ob, rot_deg=(0, 0, rz))
            C.place(ob, loc=(x, -2.0, -4.0))
        gold += g
    ob = C.join(gold, 'sets_Gold')
    C.fuse(ob, voxel=float(C.args().get('voxel', 0.04)), target_tris=int(C.args().get('tris', 115000)))
    E.cable_chain('collar', [curve(2 * math.pi * i / 240) for i in range(240)], link_len=1.5, link_w=1.0, wire=0.2)
    C.stats()
    C.export_glb(os.path.abspath(out))
    print('WROTE', os.path.abspath(out), os.path.getsize(os.path.abspath(out)))


main()
