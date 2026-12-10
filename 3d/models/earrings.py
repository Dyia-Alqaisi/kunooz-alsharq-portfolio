"""الأقراط — a pair of Eastern filigree teardrop drops on French hooks, each with a centre diamond.

Run:  blender -b --python 3d/models/earrings.py -- --out 3d/out/earrings.glb
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))

import common as C  # noqa: E402
import eastern as E  # noqa: E402

def main():
    out = C.args().get('out', os.path.join(os.path.dirname(__file__), '..', 'out', 'earrings.glb'))
    C.reset()
    gold = []
    for tag, x, rz in (('L', -6.0, 14), ('R', 6.0, -18)):
        g, s = E.earring(tag)
        for ob in g + [s]:
            C.place(ob, rot_deg=(0, 0, rz))       # turn each drop a little so the pair reads in depth
            C.place(ob, loc=(x, 0, 0))
        gold += g
    ob = C.join(gold, 'earrings_Gold')
    C.fuse(ob, voxel=float(C.args().get('voxel', 0.025)), target_tris=int(C.args().get('tris', 110000)))
    C.stats()
    C.export_glb(os.path.abspath(out))
    print('WROTE', os.path.abspath(out), os.path.getsize(os.path.abspath(out)))


main()
