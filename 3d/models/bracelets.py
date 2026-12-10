"""الأساور — three stacked bangles with Eastern engraving.

The engraving is a tiling relief map drawn by the web viewer (src/jewel-patterns.js), keyed by
material name, so the patterns cost no download. Geometry here is the clean band shape + UVs.
Run:  blender -b --python 3d/models/bracelets.py -- --out 3d/out/bracelets.glb
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import common as C  # noqa: E402

RIN = 30.0   # 60 mm inner diameter: a typical adult bangle

# (pattern material, width mm, thickness mm, tiles around, offset y, tilt x/z deg)
BANGLES = [
    ('Gold_ogee', 7.0, 2.1, 16, 0.0, (0, 0, 0)),
    ('Gold_rosette', 5.6, 2.0, 22, 7.9, (3, 0, 0)),
    ('Gold_rope', 6.0, 2.1, 30, 15.2, (-2, 4, 0)),
]


def main():
    out = C.args().get('out', os.path.join(os.path.dirname(__file__), '..', 'out', 'bracelets.glb'))
    C.reset()
    for mat, w, t, tiles, dy, (rx, ry, rz) in BANGLES:
        ob = C.band_mesh(mat, RIN + t / 2, t / 2, w / 2, around=360, prof=48,
                         exponent=0.32, dome=0.38, mat=mat, uv_repeat=tiles)
        C.place(ob, rot_deg=(90, 0, 0))                 # lie flat: axis vertical, engraved faces outward
        C.place(ob, rot_deg=(rx, ry, rz))               # a slightly casual stack
        C.place(ob, loc=(dy * 0.12, -dy * 0.08, dy))
    C.stats()
    C.export_glb(os.path.abspath(out), texcoords=True)
    print('WROTE', os.path.abspath(out), os.path.getsize(os.path.abspath(out)))


main()
