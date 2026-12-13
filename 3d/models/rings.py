"""الخواتم — solitaire engagement ring with an Eastern filigree split shank.

Run:  blender -b --python 3d/models/rings.py -- --out 3d/out/rings.glb
Ring axis = Blender Y, head (diamond) at +Z. Units: mm.
Angles `deg` are measured around the ring from the top (head) = 0.
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import bmesh  # noqa: E402
from mathutils import Vector  # noqa: E402

import common as C  # noqa: E402

RIN = 8.5            # inner radius (about US size 6)
T, W = 1.7, 2.2      # palm band thickness and width
RM = RIN + T / 2     # band centre line
D = 6.4              # diamond (about 1 ct)
R = D / 2
G = 0.08             # half girdle
ZG = 12.2            # girdle centre height
CROWN = math.radians(34.5)
WIRE = 0.25          # filigree wire radius (0.5 mm wire)

# Split-shank rail: (deg, lateral y, radial lift, wire radius)
RAIL = [(118, 0.34, 0.0, 0.66), (102, 0.4, 0.0, 0.64), (90, 0.85, 0.0, 0.62), (76, 1.62, 0.05, 0.6),
        (60, 2.22, 0.18, 0.55), (45, 2.35, 0.45, 0.51), (33, 2.05, 0.85, 0.48)]


def at(deg, y, lift=0.0):
    th = math.radians(deg)
    r = RM + lift
    return Vector((r * math.sin(th), y, r * math.cos(th)))


def rail_at(deg):
    """Interpolated rail (y, lift, radius) at an angle inside the split section."""
    for (d0, y0, l0, r0), (d1, y1, l1, r1) in zip(RAIL, RAIL[1:]):
        if d1 <= deg <= d0:
            f = (d0 - deg) / (d0 - d1)
            f = f * f * (3 - 2 * f)
            return y0 + (y1 - y0) * f, l0 + (l1 - l0) * f, r0 + (r1 - r0) * f
    return RAIL[-1][1:] if deg < RAIL[-1][0] else RAIL[0][1:]


def band():
    bm = bmesh.new()
    n_around, n_prof = 180, 32
    a0, a1 = math.radians(98), math.radians(262)
    rings = []
    for i in range(n_around + 1):
        th = a0 + (a1 - a0) * i / n_around
        deg = math.degrees(th)
        # taper the ends so they disappear inside the two rails (no step where the shank splits)
        k = 1 - min(1.0, max(0.0, (min(deg - 98, 262 - deg)) / 30.0))
        k = k * k * (3 - 2 * k)
        t, w = T + (1.1 - T) * k, W + (1.5 - W) * k
        ring = []
        for j in range(n_prof):
            p = 2 * math.pi * j / n_prof
            c, s = math.cos(p), math.sin(p)
            r = t / 2 * math.copysign(abs(c) ** 0.5, c)
            y = w / 2 * math.copysign(abs(s) ** 0.5, s)
            ring.append(bm.verts.new(((RM + r) * math.sin(th), y, (RM + r) * math.cos(th))))
        rings.append(ring)
    for i in range(n_around):
        for j in range(n_prof):
            k = (j + 1) % n_prof
            bm.faces.new((rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return C.mesh_object('band', bm, 'Gold')


def claw_dir(k):
    a = math.radians(30 + 60 * k)
    return math.cos(a), math.sin(a)


def rails(side):
    objs = []
    for lat in (-1, 1):
        ctrl, radii = [], []
        for deg, y, lift, rad in RAIL:
            p = at(deg, lat * y, lift)
            ctrl.append(Vector((side * p.x, p.y, p.z)))
            radii.append(rad)
        # rise into the base of the nearest claw
        ctrl += [Vector((side * 3.0, lat * 1.25, 10.05)), Vector((side * 1.15, lat * 0.66, 10.25))]
        radii += [0.5, 0.48]
        objs.append(C.smooth_tube(f'rail_{side}_{lat}', ctrl, 1.0, radii=radii, per_segment=12, resolution=5))
    return objs


def filigree(side):
    """Mirrored arabesque that fills the opening between the rails.
    Points are (s, f): s = 0..1 along the opening (narrow end -> head), f = -1..1 across it,
    where |f| = 1 touches the inside of a rail (so every motif is physically attached)."""
    D0, D1 = 96.0, 36.0

    def P(s, f, lift_extra=0.0):
        deg = D0 + (D1 - D0) * s
        y, lift, rad = rail_at(deg)
        half = y - rad + WIRE * 0.6          # reach just into the rail so it fuses
        p = at(deg, f * half, lift + lift_extra)
        return Vector((side * p.x, p.y, p.z))

    def eye(cs, cf, start_angle, turns=1.15, r0=0.42, r1=0.12, n=7):
        """Spiral eye in (s, f) space, scaled so it stays round in mm."""
        pts = []
        for i in range(n):
            t = i / (n - 1)
            a = start_angle + t * turns * 2 * math.pi
            r = r0 + (r1 - r0) * t
            pts.append((cs + r * 0.075 * math.cos(a), cf + r * math.sin(a)))
        return pts

    objs = []
    for m in (-1, 1):   # mirror across the centre line
        # lower C-scroll: from the spine, out to the rail, back in and curled into an eye
        c1 = [(0.04, 0.0), (0.14, 0.42 * m), (0.27, 0.98 * m), (0.40, 0.80 * m)]
        c1 += [(s, f * m) for s, f in eye(0.40, 0.46, 0.0, turns=1.0, r0=0.3, r1=0.1)]
        objs.append(C.smooth_tube(f'fil_c1_{side}_{m}', [P(s, f) for s, f in c1], WIRE, per_segment=6))
        # upper scroll: attached to the rail, curling toward the palmette
        c2 = [(0.50, 1.0 * m), (0.62, 0.92 * m), (0.72, 0.62 * m)]
        c2 += [(s, f * m) for s, f in eye(0.68, 0.62, 0.6, turns=0.9, r0=0.2, r1=0.08)]
        objs.append(C.smooth_tube(f'fil_c2_{side}_{m}', [P(s, f) for s, f in c2], WIRE, per_segment=6))
    # palmette leaf on the centre line (closed loop), with a central vein
    leaf = [(0.50, 0.0), (0.60, 0.3), (0.78, 0.36), (0.92, 0.16), (0.97, 0.0),
            (0.92, -0.16), (0.78, -0.36), (0.60, -0.3)]
    objs.append(C.smooth_tube(f'fil_leaf_{side}', [P(s, f) for s, f in leaf], WIRE, per_segment=6, cyclic=True))
    # granules at the junctions
    for s, f in ((0.04, 0.0), (0.50, 0.0)):
        objs.append(C.sphere(f'gran_{side}_{s}_{f}', P(s, f, 0.1), 0.2, segments=12))
    return objs


def head():
    objs = []
    # one scalloped gallery: level with the claws, dipping between them
    gal = []
    for i in range(120):
        a = 2 * math.pi * i / 120
        z = 11.35 - 0.32 * (0.5 - 0.5 * math.cos(6 * (a - math.radians(30))))
        gal.append(Vector((2.68 * math.cos(a), 2.68 * math.sin(a), z)))
    objs.append(C.tube('gallery', gal, 0.26, cyclic=True, resolution=4))
    # six tapered claws with a seat at the girdle and a pointed tip over the crown
    crown_z = lambda r: ZG + G + (R - r) * math.tan(CROWN)  # noqa: E731
    prof = [(1.15, 10.2), (1.85, 10.72), (2.62, 11.35), (3.3, ZG - 0.45), (R + 0.34, ZG),
            (R + 0.26, ZG + 0.26), (R + 0.0, ZG + 0.42), (R - 0.26, crown_z(R - 0.26) + 0.05)]
    radii = [0.48, 0.47, 0.45, 0.43, 0.4, 0.34, 0.26, 0.17]
    for k in range(6):
        dx, dy = claw_dir(k)
        ctrl = [Vector((r * dx, r * dy, z)) for r, z in prof]
        objs.append(C.smooth_tube(f'claw_{k}', ctrl, 1.0, radii=radii, per_segment=10, resolution=5))
    # small base cup that ties the claws and both shanks together under the stone
    base = [Vector((1.2 * math.cos(a), 1.2 * math.sin(a), 10.22)) for a in
            (2 * math.pi * i / 48 for i in range(48))]
    objs.append(C.tube('base_ring', base, 0.32, cyclic=True))
    return objs


def main():
    out = C.args().get('out', os.path.join(os.path.dirname(__file__), '..', 'out', 'rings.glb'))
    C.reset()
    parts = [band()]
    for side in (-1, 1):
        parts += rails(side)
        parts += filigree(side)
    parts += head()
    gold = C.join(parts, 'rings_Gold')
    C.fuse(gold, voxel=float(C.args().get('voxel', 0.045)), target_tris=int(C.args().get('tris', 110000)))
    C.round_brilliant('rings_Diamond', D, Vector((0, 0, ZG)))
    C.stats()
    C.export_glb(os.path.abspath(out))
    print('WROTE', os.path.abspath(out), os.path.getsize(os.path.abspath(out)))


main()
