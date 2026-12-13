"""Shared helpers for the Kunooz jewellery models (run inside Blender 5.x).

Conventions (all models):
- Units are millimetres (1 Blender unit = 1 mm); the web viewer rescales.
- Blender is Z-up; the glTF exporter turns Blender Z into web Y (up).
- Every mesh uses one of three materials: "Gold", "Diamond" (a large stone, ray traced
  on the web) or "Melee" (small accent stones, cheaper shading). The web viewer
  replaces them with its own tuned materials, so only the names matter.
"""
import math
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector


def args():
    """Arguments after `--` on the Blender command line, as a dict (--key value)."""
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    out = {}
    for i in range(0, len(argv) - 1, 2):
        out[argv[i].lstrip('-')] = argv[i + 1]
    return out


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    bpy.context.scene.unit_settings.scale_length = 0.001


def material(name):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    if name == 'Gold' or name.startswith('Gold'):
        bsdf.inputs['Base Color'].default_value = (1.0, 0.71, 0.29, 1)
        bsdf.inputs['Metallic'].default_value = 1.0
        bsdf.inputs['Roughness'].default_value = 0.14
    else:
        bsdf.inputs['Base Color'].default_value = (1, 1, 1, 1)
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = 0.0
        bsdf.inputs['IOR'].default_value = 2.417
        bsdf.inputs['Transmission Weight'].default_value = 1.0
    return mat


def mesh_object(name, bm, mat, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    me.materials.append(material(mat))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def catmull_rom(points, per_segment=8, cyclic=False):
    """Smooth (tangent-continuous) curve through control points."""
    pts = [Vector(p) for p in points]
    n = len(pts)
    out = []
    segs = n if cyclic else n - 1
    for i in range(segs):
        p0 = pts[(i - 1) % n] if (cyclic or i > 0) else pts[0] * 2 - pts[1]
        p1, p2 = pts[i], pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if (cyclic or i + 2 < n) else pts[-1] * 2 - pts[-2]
        for k in range(per_segment):
            t = k / per_segment
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    if not cyclic:
        out.append(pts[-1])
    return out


def lerp_list(values, count):
    """Resample a short list of numbers (e.g. radii at control points) to `count` values."""
    if len(values) == 1:
        return values * count
    out = []
    for i in range(count):
        x = i / (count - 1) * (len(values) - 1)
        k = min(int(x), len(values) - 2)
        f = x - k
        out.append(values[k] * (1 - f) + values[k + 1] * f)
    return out


def smooth_tube(name, control, radius, radii=None, per_segment=10, cyclic=False, mat='Gold', resolution=4):
    pts = catmull_rom(control, per_segment, cyclic)
    rr = lerp_list(radii, len(pts)) if radii else None
    return tube(name, pts, radius, mat=mat, resolution=resolution, cyclic=cyclic, radii=rr)


def fuse(ob, voxel=0.05, target_tris=90000, smooth_iterations=6):
    """Melt overlapping parts into one casting: voxel remesh (true unions with soft fillets),
    a light smooth, then decimate to the web budget."""
    m = ob.modifiers.new('remesh', 'REMESH')
    m.mode = 'VOXEL'
    m.voxel_size = voxel
    m.adaptivity = 0.0
    if smooth_iterations:
        s = ob.modifiers.new('smooth', 'LAPLACIANSMOOTH')
        s.iterations = smooth_iterations
        s.lambda_factor = 0.35
        s.use_volume_preserve = True
    bpy.context.view_layer.objects.active = ob
    for mod in list(ob.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    ob.data.calc_loop_triangles()
    tris = len(ob.data.loop_triangles)
    if tris > target_tris:
        d = ob.modifiers.new('decimate', 'DECIMATE')
        d.ratio = target_tris / tris
        bpy.ops.object.modifier_apply(modifier=d.name)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def tube(name, points, radius, mat='Gold', resolution=3, cyclic=False, radii=None):
    """A round wire through `points` (list of Vector), converted to a mesh."""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = radius
    cu.bevel_resolution = resolution
    cu.use_fill_caps = True
    sp = cu.splines.new('POLY')
    sp.points.add(len(points) - 1)
    for i, p in enumerate(points):
        sp.points[i].co = (p.x, p.y, p.z, 1)
        if radii:
            sp.points[i].radius = radii[i]
    sp.use_cyclic_u = cyclic
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(material(mat))
    return to_mesh(ob)


def to_mesh(ob):
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.convert(target='MESH')
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def sphere(name, center, radius, mat='Gold', segments=16):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=segments // 2, radius=radius,
                              matrix=Matrix.Translation(center))
    return mesh_object(name, bm, mat)


def band_mesh(name, r_mid, half_t, half_w, around=256, prof=64, a0=0.0, a1=2 * math.pi,
              exponent=0.5, dome=0.0, disp=None, mat='Gold', axis='Y', uv_repeat=0):
    """A ring band around the Y axis (angle 0 at +Z), closed when a0..a1 is a full turn.
    Cross-section: superellipse (exponent<1 = flatter sides) with an optional outer dome.
    `disp(th, y, outer)` returns a radial offset in mm (engraving, channels...); `outer` is 0..1
    (1 on the outside face) so patterns can be limited to the visible surface.
    uv_repeat > 0 adds UVs for a tiling relief map: u = tiles around the band, v = 0.1..0.9
    across the outer face (inner faces get v = 0.02, a plain strip of the map)."""
    bm = bmesh.new()
    full = abs((a1 - a0) - 2 * math.pi) < 1e-6
    n_th = around if full else around + 1
    rows = []
    for i in range(n_th):
        th = a0 + (a1 - a0) * i / around
        row = []
        for j in range(prof):
            p = 2 * math.pi * j / prof
            c, s_ = math.cos(p), math.sin(p)
            r = half_t * math.copysign(abs(c) ** exponent, c)
            y = half_w * math.copysign(abs(s_) ** exponent, s_)
            outer = max(0.0, c)
            r += dome * outer * (1 - (y / half_w) ** 2)
            if disp:
                r += disp(th, y, outer)
            rad = r_mid + r
            row.append(bm.verts.new((rad * math.sin(th), y, rad * math.cos(th))))
        rows.append(row)
    segs = around if full else around
    uv = bm.loops.layers.uv.new('UVMap') if uv_repeat else None

    def uv_of(i, j):
        p = 2 * math.pi * j / prof
        c, s_ = math.cos(p), math.sin(p)
        y = math.copysign(abs(s_) ** exponent, s_)
        v = 0.1 + 0.8 * (y + 1) / 2 if c > 0.05 else 0.02
        return (uv_repeat * i / around, v)

    for i in range(segs):
        a, b = rows[i], rows[(i + 1) % n_th]
        for j in range(prof):
            k = (j + 1) % prof
            f = bm.faces.new((a[j], a[k], b[k], b[j]))
            if uv:
                for loop, (ii, jj) in zip(f.loops, ((i, j), (i, k), (i + 1, k), (i + 1, j))):
                    loop[uv].uv = uv_of(ii, jj)
    if not full:
        bm.faces.new(list(reversed(rows[0])))
        bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)   # outward-facing, whatever the winding
    bm.normal_update()
    return mesh_object(name, bm, mat)


def place(ob, loc=(0, 0, 0), rot_deg=(0, 0, 0)):
    """Move/rotate an object and bake the transform into its mesh."""
    from mathutils import Euler
    m = Matrix.Translation(Vector(loc)) @ Euler([math.radians(a) for a in rot_deg], 'XYZ').to_matrix().to_4x4()
    ob.data.transform(m)
    return ob


def round_brilliant(name, diameter, center=Vector((0, 0, 0)), mat='Diamond'):
    """A real round-brilliant cut (57 facets) made by slicing a block with facet planes.

    Ideal-cut proportions: table 56%, crown angle 34.5 deg, pavilion angle 40.8 deg,
    girdle 2.5%. The girdle centre sits at `center`; the table faces +Z.
    """
    R = diameter / 2
    g = 0.025 * diameter / 2          # half girdle thickness
    rt = 0.56 * R                     # table radius
    crown = math.radians(34.5)
    pav = math.radians(40.8)
    hc = g + (R - rt) * math.tan(crown)   # table height above girdle centre

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=diameter * 3)

    def cut(point, normal):
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=point, plane_no=normal, clear_outer=True)
        edges = [e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
        if edges:
            bmesh.ops.edgeloop_fill(bm, edges=edges)

    def n(phi, tilt, up=True):
        z = math.cos(tilt) if up else -math.cos(tilt)
        return Vector((math.cos(phi) * math.sin(tilt), math.sin(phi) * math.sin(tilt), z))

    step = math.pi / 4
    cut(Vector((0, 0, hc)), Vector((0, 0, 1)))                       # table
    for k in range(8):
        phi = k * step
        cut(Vector((R * math.cos(phi), R * math.sin(phi), g)), n(phi, crown))                     # bezel
        phs = phi + step / 2
        cut(Vector((rt * math.cos(phs), rt * math.sin(phs), hc)), n(phs, math.radians(22)))       # star
        for s in (-1, 1):
            phu = phi + step / 2 + s * step / 4
            cut(Vector((R * math.cos(phu), R * math.sin(phu), g)), n(phu, math.radians(41)))      # upper girdle
            cut(Vector((R * math.cos(phu), R * math.sin(phu), -g)), n(phu, math.radians(41.8), up=False))  # lower girdle
        cut(Vector((R * math.cos(phi), R * math.sin(phi), -g)), n(phi, pav, up=False))            # pavilion main
    for k in range(64):                                                   # girdle
        phi = k * 2 * math.pi / 64
        cut(Vector((R * math.cos(phi), R * math.sin(phi), 0)), Vector((math.cos(phi), math.sin(phi), 0)))

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.translate(bm, verts=bm.verts, vec=center)
    return mesh_object(name, bm, mat, smooth=False)


def stone_at(name, diameter, pos, normal, mat='Melee'):
    """A round brilliant whose table faces `normal`, girdle centre at `pos`."""
    ob = round_brilliant(name, diameter, mat=mat)
    q = Vector((0, 0, 1)).rotation_difference(Vector(normal).normalized())
    ob.data.transform(Matrix.Translation(Vector(pos)) @ q.to_matrix().to_4x4())
    return ob


def join(objects, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    ob = bpy.context.active_object
    ob.name = name
    return ob


def merge_by_material(name):
    """Join all meshes into one object per material (fewer draw calls on the web)."""
    groups = {}
    for ob in list(bpy.context.scene.objects):
        if ob.type == 'MESH' and ob.data.materials:
            groups.setdefault(ob.data.materials[0].name, []).append(ob)
    for mat, obs in groups.items():
        join(obs, f'{name}_{mat}')


def export_glb(path, texcoords=False):
    bpy.ops.export_scene.gltf(
        filepath=path, export_format='GLB', export_apply=True, export_yup=True,
        export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
        export_draco_position_quantization=14, export_draco_normal_quantization=10,
        export_materials='EXPORT', export_texcoords=texcoords, export_normals=True,
    )


def stats():
    tris = 0
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH':
            ob.data.calc_loop_triangles()
            tris += len(ob.data.loop_triangles)
            print(f'  {ob.name}: {len(ob.data.loop_triangles)} tris')
    print(f'TOTAL TRIS {tris}')
