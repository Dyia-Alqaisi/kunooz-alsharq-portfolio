"""القلائد — a fine cable chain with an Eastern filigree teardrop medallion and a centre diamond.

Run:  blender -b --python 3d/models/necklaces.py -- --out 3d/out/necklaces.glb
The necklace hangs upright facing the camera (Blender XZ plane, front = -Y).
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
from mathutils import Vector  # noqa: E402

import common as C  # noqa: E402
import eastern as E  # noqa: E402

BAIL = Vector((0, 0, 1.9))


def chain_path():
    """Closed loop that hangs to a soft V at the bail (pendant weight)."""
    pts = []
    for i in range(240):
        t = 2 * math.pi * i / 240
        x = 14.0 * math.sin(t)
        lift = (1 - math.cos(t)) / 2                 # 0 at the bail, 1 at the top
        z = BAIL.z + 27.0 * lift ** 0.78             # V-ish near the pendant, round on top
        pts.append(Vector((x, 0, z)))
    return pts


def main():
    out = C.args().get('out', os.path.join(os.path.dirname(__file__), '..', 'out', 'necklaces.glb'))
    C.reset()
    gold, stone = E.medallion('pendant', (0, 0, 0), a=9.6, b=15.4, stone=5.4, wire=0.3, frame=0.55)
    gold.append(E.bail('bail', BAIL, radius=1.6, wire=0.45))
    pendant = C.join(gold, 'necklace_Gold')
    C.fuse(pendant, voxel=float(C.args().get('voxel', 0.035)), target_tris=int(C.args().get('tris', 90000)))
    E.cable_chain('chain', chain_path())
    C.stats()
    C.export_glb(os.path.abspath(out))
    print('WROTE', os.path.abspath(out), os.path.getsize(os.path.abspath(out)))


main()
