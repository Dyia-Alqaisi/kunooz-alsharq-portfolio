"""Shared Eastern filigree parts: teardrop medallion, cable chain. Used by necklaces, earrings, sets.

All parts lie in the Blender XZ plane, facing -Y (the camera side after glTF export).
"""
import math

import bmesh
from mathutils import Matrix, Vector

import common as C


def teardrop(t, a, b):
    """Point on a teardrop outline: pointed at the top (t=0), round at the bottom (t=pi)."""
    return Vector((a * math.sin(t) * math.sin(t / 2), 0.0, b * math.cos(t)))


def spiral(center, start, turns, r0, r1, n=14, sx=1.0):
    pts = []
    for i in range(n):
        t = i / (n - 1)
        a = start + t * turns * 2 * math.pi
        r = r0 + (r1 - r0) * t
        pts.append(Vector((center[0] + sx * r * math.cos(a), 0.0, center[1] + r * math.sin(a))))
    return pts


def medallion(name, origin, a=7.5, b=12.0, stone=4.4, wire=0.26, frame=0.45, granules=True):
    """Teardrop medallion: beaded frame, mirrored arabesque scrolls, bezel-set centre stone and a
    small drop. Returns (gold_parts, diamond). `origin` is the top tip (where the bail attaches)."""
    o = Vector(origin)
    cz = -b                                  # medallion centre is b below the tip
    parts = []
    outline = [o + Vector((0, 0, cz)) + teardrop(2 * math.pi * i / 120, a, b) for i in range(120)]
    parts.append(C.tube(f'{name}_frame', outline, frame, cyclic=True, resolution=4))
    inner = [o + Vector((0, 0, cz)) + teardrop(2 * math.pi * i / 120, a * 0.8, b * 0.84) for i in range(120)]
    parts.append(C.tube(f'{name}_frame_in', inner, wire, cyclic=True))
    if granules:                             # bead row between the two frames
        for i in range(1, 30):
            t = 2 * math.pi * i / 30
            p = o + Vector((0, 0, cz)) + teardrop(t, a * 0.9, b * 0.92)
            parts.append(C.sphere(f'{name}_g{i}', p, frame * 0.62, segments=16))
    sc = o + Vector((0, 0, cz - b * 0.12))   # stone centre, a little below the middle
    R = stone / 2
    bezel = [sc + Vector((math.cos(u) * (R + 0.2), -0.35, math.sin(u) * (R + 0.2))) for u in
             (2 * math.pi * i / 64 for i in range(64))]
    parts.append(C.tube(f'{name}_bezel', bezel, max(0.2, 0.062 * stone), cyclic=True))
    seat = [sc + Vector((math.cos(u) * (R - 0.2), 0.45, math.sin(u) * (R - 0.2))) for u in
            (2 * math.pi * i / 48 for i in range(48))]
    parts.append(C.tube(f'{name}_seat', seat, 0.3, cyclic=True))
    # palmette under the tip: a small inner teardrop with a granule
    pb = b * 0.26
    palm = [o + Vector((0, 0, -b * 0.16 - pb)) + teardrop(2 * math.pi * i / 60, a * 0.26, pb) for i in range(60)]
    parts.append(C.tube(f'{name}_palm', palm, wire, cyclic=True))
    parts.append(C.sphere(f'{name}_palm_g', o + Vector((0, 0, -b * 0.16 - pb * 1.15)), wire * 2.2, segments=16))
    for m in (-1, 1):                        # mirrored arabesque: palmette -> along the frame -> curl inward
        top = [o + Vector((m * a * 0.1, 0, -b * 0.42)), o + Vector((m * a * 0.34, 0, -b * 0.58)),
               o + Vector((m * a * 0.5, 0, -b * 0.8))]
        eye = spiral((sc.x + m * (R + 0.75), sc.z + R * 0.35), 0.0 if m > 0 else math.pi,
                     -0.9 * m, 0.75, 0.18)
        parts.append(C.smooth_tube(f'{name}_scroll_up{m}', top + eye, wire, per_segment=5))
        # lower C-scroll: from the bezel side, sweep down and curl back toward the centre
        low = [sc + Vector((m * (R + 0.3), 0, -R * 0.35)), sc + Vector((m * (R + 0.9), 0, -R * 1.05))]
        eye2 = spiral((sc.x + m * R * 0.55, sc.z - R * 1.35), 0.0 if m > 0 else math.pi,
                      -0.85 * m, R * 0.62, 0.15)
        parts.append(C.smooth_tube(f'{name}_scroll_lo{m}', low + eye2, wire, per_segment=5))
    # drop: three granules hanging under the round end
    base = o + Vector((0, 0, cz - b - frame))
    for k, (dx, dz, r) in enumerate(((0, -0.9, 0.75), (0, -2.4, 0.95), (0, -4.0, 0.7))):
        parts.append(C.sphere(f'{name}_drop{k}', base + Vector((dx, 0, dz)), r, segments=32))
    diamond = C.stone_at(f'{name}_stone', stone, sc + Vector((0, -0.25, 0)), (0, -1, 0), mat='Diamond')
    return parts, diamond


def cable_chain(name, path, link_len=1.7, link_w=1.15, wire=0.22, closed=True):
    """Cable chain along a polyline: oval links alternating 90 deg, built as one mesh."""
    # resample the path by arc length
    pts = [Vector(p) for p in path]
    if closed:
        pts.append(pts[0])
    seg = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]
    total = sum(seg)
    pitch = link_len - wire * 1.6
    n = int(total / pitch)
    if closed and n % 2:
        n -= 1

    def at(s):
        for i, L in enumerate(seg):
            if s <= L or i == len(seg) - 1:
                t = s / L if L else 0
                return pts[i].lerp(pts[i + 1], min(1.0, t)), (pts[i + 1] - pts[i]).normalized()
            s -= L

    bm = bmesh.new()
    nu, nv = 14, 6
    a, b = link_len / 2 - wire, link_w / 2 - wire
    for k in range(n):
        p, tang = at(k * total / n)
        side = tang.cross(Vector((0, 1, 0)))
        if side.length < 1e-6:
            side = tang.cross(Vector((1, 0, 0)))
        side.normalize()
        up = side.cross(tang).normalized()
        if k % 2:
            side, up = up, -side
        rows = []
        for i in range(nu):
            u = 2 * math.pi * i / nu
            c = p + tang * (a * math.cos(u)) + side * (b * math.sin(u))
            radial = (tang * (math.cos(u) / a) + side * (math.sin(u) / b)).normalized()
            row = []
            for j in range(nv):
                v = 2 * math.pi * j / nv
                row.append(bm.verts.new(c + radial * (wire * math.cos(v)) + up * (wire * math.sin(v))))
            rows.append(row)
        for i in range(nu):
            for j in range(nv):
                i2, j2 = (i + 1) % nu, (j + 1) % nv
                bm.faces.new((rows[i][j], rows[i2][j], rows[i2][j2], rows[i][j2]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return C.mesh_object(name, bm, 'Gold')


def bail(name, center, radius=1.5, wire=0.42):
    """Loop through which the chain passes (ring in the YZ plane)."""
    pts = [Vector(center) + Vector((0, math.cos(u) * radius, math.sin(u) * radius))
           for u in (2 * math.pi * i / 40 for i in range(40))]
    return C.tube(name, pts, wire, cyclic=True)


def earring(tag, bail_z=1.2):
    """Teardrop drop on a French hook, hanging from its tip at the origin. Returns (gold_parts, diamond)."""
    gold, stone = medallion(f'{tag}_drop', (0, 0, 0), a=4.6, b=7.6, stone=2.8, wire=0.2, frame=0.34)
    gold.append(bail(f'{tag}_bail', Vector((0, 0, bail_z)), radius=1.0, wire=0.3))
    z = bail_z + 1.0
    hook = [Vector(p) for p in ((0, 0, z - 0.3), (0, 0, z + 1.9), (0, 0.5, z + 4.5), (0, 2.0, z + 6.2),
                                (0, 3.8, z + 5.7), (0, 5.0, z + 3.3), (0, 5.4, z + 0.4), (0, 5.5, z - 1.8))]
    gold.append(C.smooth_tube(f'{tag}_hook', hook, 1.0, radii=[0.29] * 6 + [0.24, 0.15], per_segment=8))
    gold.append(C.sphere(f'{tag}_bead', Vector((0, 0, z + 1.7)), 0.62, segments=32))
    return gold, stone
