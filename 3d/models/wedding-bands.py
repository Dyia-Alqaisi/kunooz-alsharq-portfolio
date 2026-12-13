"""Three wedding bands reconstructed from one oblique photograph.
Estimated 18 mm bore. For visualisation only. Run in Blender with --out <path>.
The optional --blend <path> retains individually editable bands and settings.
"""
import sys
from pathlib import Path
from math import pi, sin, cos
import numpy as np
import bpy
from mathutils import Matrix, Vector
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import common as C
tau = 2 * pi

def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-10)

def wrap(a, h, r):
    a, h, r = np.broadcast_arrays(a, h, r)
    return np.stack([r * np.sin(a), h, r * np.cos(a)], -1)

def add(v, n, f, m=0):
    v = v.reshape(-1, 3)
    n = n.reshape(-1, 3)
    f = np.array(f).reshape(-1, 3)
    a, b, c = v[f].transpose(1, 0, 2)
    if (np.cross(b - a, c - a) * n[f[:, 0]]).sum() < 0:
        f = f[:, ::-1]
    parts[m].append((v, n, f))

def grid(v, n, m=0, loop=True):
    """Join rings of vertices around a closed profile."""
    l, w = v.shape[:2]
    i = np.arange(l * w).reshape(l, w)
    j = np.roll(i, -1, 0)
    if not loop:
        i = i[:-1]
        j = j[:-1]
    k = np.roll(i, -1, 1)
    q = np.roll(j, -1, 1)
    add(v, n, np.stack([i, j, k, j, q, k], -1), m)

def band(ri, ro, y, z, b=0.008, m=0, steps=144):
    p = []
    for x, h, d in [(ro - b, z - b, 0), (ri + b, z - b, 1), (ri + b, y + b, 2), (ro - b, y + b, 3)]:
        for t in np.linspace(d * pi / 2, (d + 1) * pi / 2, 4):
            p.append((x + b * cos(t), h + b * sin(t), cos(t), sin(t)))
    r, h, n, u = np.array(p).T
    a = np.arange(steps)[:, None] * tau / steps
    grid(wrap(a, h, r), wrap(a, u, n), m)

def wire(v, b, m=0, w=7, loop=False):
    t = np.roll(v, -1, 0) - np.roll(v, 1, 0)
    if not loop:
        t[0] = v[1] - v[0]
        t[-1] = v[-1] - v[-2]
    t = unit(t)
    e = unit(np.cross(t, v * [1, 0, 1]))
    e[np.linalg.norm(e, axis=1) < 0.5] = [0, 1, 0]
    g = np.cross(t, e)
    a = np.arange(w)[None, :, None] * tau / w
    n = e[:, None] * np.cos(a) + g[:, None] * np.sin(a)
    grid(v[:, None] + n * b, n, m, loop)

def bead(a, y, r, b, w=7):
    u = np.arange(w)[None, :] * tau / w
    t = np.linspace(0.001, pi - 0.001, 5)[:, None]
    n = wrap(u, np.cos(t), np.sin(t))
    grid(wrap(a, y, r) + b * n, n, 0, False)

def ribs(count, lo, hi, r, depth, skip=False):
    """Round over each flute, leaving smooth panels for the circular marks."""
    A = []
    D = []
    for i in range(count):
        if skip and i % 9 in (0, 1, 8):
            continue
        for s, h in [(-0.5, 0), (-0.39, 0.64), (-0.26, 0.92), (0, 1), (0.26, 0.92), (0.39, 0.64), (0.5, 0)]:
            if A and abs((i + s) * tau / count - A[-1]) < 1e-07:
                continue
            A.append((i + s) * tau / count)
            D.append(h)
    if not skip:
        A.pop()
        D.pop()
    a = np.array(A)[:, None]
    d = np.array(D)[:, None] * depth
    v = wrap(a, [lo, lo, lo + 0.004, lo + 0.009, hi - 0.009, hi - 0.004, hi, hi], r + d * [0, 0.55, 0.96, 1, 1, 0.96, 0.55, 0] + np.array([-0.012, 0, 0, 0, 0, 0, 0, -0.012]))
    n = unit(np.cross(np.roll(v, -1, 0) - np.roll(v, 1, 0), np.gradient(v, axis=1)))
    n[:, 0] = [0, -1, 0]
    n[:, -1] = [0, 1, 0]
    grid(v, n)

def lattice(star=False):
    band(1.033, 1.11, -0.16, 0.16, 0.006, 1)
    if star:
        for i in range(16):
            for k in [-1, 1]:
                t = np.linspace(0, 1, 10)
                wire(wrap((i + t) * tau / 16, k * (t - 0.5) * 0.32, 1.019), 0.019)
            for x in [i, i + 0.5]:
                wire(wrap(x * tau / 16, np.array([-0.16, 0.16]), 1.018), 0.018)
            wire(wrap((i + np.linspace(0, 1, 7)) * tau / 16, 0, 1.018), 0.018)
    else:
        for i in range(30):
            for j in range(-1, 2):
                a = (i + 0.5 * (j % 2)) * tau / 30
                for k in range(6):
                    t = np.linspace(k * pi / 3, (k + 1) * pi / 3, 2)
                    h = j * 0.159 + 0.106 * np.cos(t)
                    if min(h) > 0.151 or max(h) < -0.151 or k == 4 or (j != 0 and k != 1):
                        continue
                    wire(wrap(a + 0.1224 * np.sin(t), np.clip(h, -0.151, 0.151), 1.017), 0.017)

def build(k):
    """Build in bore-radius units. Scale each radius to 9 mm on import."""
    if k == 0:
        band(1.06, 1.121, -0.19, 0.19)
        lattice(True)
        for s in [-1, 1]:
            band(1, 1.123, s * 0.166 - 0.025, s * 0.166 + 0.025)
        ribs(90, -0.19, 0.057, 1.122, 0.014, True)
        for i in range(10):
            a = i * tau / 10
            t = np.arange(36) * tau / 36
            wire(wrap(a + 0.068 * np.cos(t), -0.066 + 0.077 * np.sin(t), 1.123), 0.005, 3, loop=True)
            wire(wrap(a + np.linspace(-0.067, 0.067, 7), -0.066, 1.123), 0.006, 3)
        for i in range(60):
            a = i * tau / 60
            for y in [0.079, 0.163]:
                bead(a + pi / 60, y, 1.139, 0.016)
        for y in [0.059, 0.183]:
            band(1.12, 1.145, y - 0.007, y + 0.007, 0.005)
        for i in range(112):
            wire(wrap(i * tau / 112, 0.191, np.array([1.01, 1.125])), 0.0025, 1)
    elif k == 1:
        band(1.051, 1.115, -0.183, 0.183)
        lattice()
        for s in [-1, 1]:
            band(1, 1.115, s * 0.163 - 0.023, s * 0.163 + 0.023, 0.01)
        ribs(138, -0.18, -0.029, 1.114, 0.019)
        ribs(138, 0.029, 0.18, 1.114, 0.019)
        band(1.109, 1.143, -0.029, 0.029, 0.014)
    else:
        band(1, 1.082, -0.223, 0.223, 0.026)
        band(1.078, 1.087, -0.178, 0.178, 0.004, 1)
        for s in [-1, 1]:
            band(1.03, 1.115, s * 0.196 - 0.03, s * 0.196 + 0.03, 0.019)
            for i in range(136):
                bead(i * tau / 136, s * 0.19, 1.108, 0.022)
            t = np.arange(324) * tau / 324
            wire(wrap(t, s * 0.14 * np.sin(9 * t), 1.112 + s * 0.02 * np.cos(9 * t)), 0.019, loop=True, w=10)
            for i in range(18):
                t = np.linspace(-1, 1, 11)
                wire(wrap((i + t * 0.45) * tau / 18, s * (0.086 + 0.063 * t * t), 1.105), 0.011)
        for i in range(18):
            a = (i + 0.5) * tau / 18
            t = np.arange(20)[None, :] * tau / 20
            u = np.linspace(0.001, pi - 0.001, 10)[:, None]
            v = wrap(a + 0.107 * np.cos(t) * np.sin(u), 0.099 * np.sin(t) * np.sin(u), 1.08 + 0.035 * np.cos(u))
            n = unit(np.cross(np.gradient(v, axis=0), np.roll(v, -1, 1) - np.roll(v, 1, 1)))
            grid(v, n, 0, False)

def mesh(name, group, material):
    vs, ns, fs = zip(*group)
    faces = np.concatenate([f + base for f, base in zip(fs, np.cumsum([0] + list(map(len, vs))))])
    vertices = np.concatenate(vs)
    normals = np.concatenate(ns)

    def to_z(v):
        return v[:, [0, 2, 1]] * [1, -1, 1]
    data = bpy.data.meshes.new(name)
    data.from_pydata(to_z(vertices * 9).tolist(), [], faces.tolist())
    data.update()
    data.polygons.foreach_set('use_smooth', np.ones(len(data.polygons), dtype=bool))
    data.normals_split_custom_set_from_vertices(to_z(normals).tolist())
    data.materials.append(C.material(material))
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    return obj

def make_piece(k, name, center, bearing, slope):
    global parts
    parts = [[] for _ in range(4)]
    build(k)
    result = []
    for group, mat in zip(parts, ('GoldBands', 'Recess', 'Melee', 'Inlay')):
        if group:
            result.append(mesh(name + ' / ' + mat, group, mat))
    if k == 0:
        stone = C.round_brilliant('Brilliant', 0.99, mat='Melee')
        stones = []
        for i in range(60):
            a = i * tau / 60
            radial = Vector((sin(a), -cos(a), 0))
            copy = stone.copy()
            copy.data = stone.data.copy()
            bpy.context.scene.collection.objects.link(copy)
            copy.data.transform(Matrix.Translation(radial * 10.255 + Vector((0, 0, 1.089))) @ Vector((0, 0, 1)).rotation_difference(radial).to_matrix().to_4x4())
            stones.append(copy)
        bpy.data.objects.remove(stone, do_unlink=True)
        result.append(C.join(stones, 'Halo / 60 brilliants'))
    world = Matrix.Rotation(pi / 6, 4, 'Z') @ Matrix.Translation(Vector(center)) @ Matrix.Rotation(bearing * pi / 180, 4, 'Z') @ Matrix.Rotation(slope * pi / 180, 4, 'X')
    for obj in result:
        obj.matrix_world = world
    bpy.context.view_layer.update()

def velvet_pad(name, x, y, height, radius, bearing, flat=False):
    """Rounded velvet plinth with a recessed seat and contact shade in the U channel."""
    rows = [(radius-1.1, 0), (radius-.65, .08), (radius-.38, .27),
            (radius-.34, .43), (radius-.47, .54), (radius-.23, .65),
            (radius-.06, .88), (radius, 1.2), (radius, height-.87),
            (radius-.06, height-.55), (radius-.25, height-.26),
            (radius-.53, height-.09)]
    rows.extend((r, height) for r in np.linspace(radius-.9, .04, 40))
    points, faces, shade = [], [], []
    sides = 96
    for j,(r,z) in enumerate(rows):
        for i in range(sides):
            a = tau*i/sides
            u,v = r*sin(a),-r*cos(a)
            if flat:
                contact = np.exp(-((r-9.58)/1.35)**2)
                inset = .13*contact
            else:
                # The lower edge of each upright band rests in a padded slot.
                contact = np.exp(-(u/5.9)**4-((v+1.7)/2.65)**4)
                inset = .88*np.exp(-(u/4.85)**6-((v+1.7)/1.87)**6)
            top = max(0,1-(height-z)/.92)
            points.append((u,v,z-inset*top))
            shade.append((1-.86*contact*top)*(.65 if j==4 else 1))
            if j:
                p,q = j*sides+i,j*sides+(i+1)%sides
                faces.append((p-sides,q-sides,q,p))
    faces.extend([tuple(reversed(range(sides))),tuple(range(len(points)-sides,len(points)))])
    data = bpy.data.meshes.new(name)
    data.from_pydata(points,[],faces)
    data.update()
    data.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
    uv = data.uv_layers.new(name='Contact')
    values = np.column_stack((shade,np.zeros(len(shade))))
    uv.data.foreach_set('uv',values[[loop.vertex_index for loop in data.loops]].astype('float32').ravel())
    data.materials.append(bpy.data.materials['TealVelvet'])
    obj = bpy.data.objects.new(name,data)
    bpy.context.scene.collection.objects.link(obj)
    obj.matrix_world = (Matrix.Rotation(pi/6,4,'Z') @ Matrix.Translation((x,y,0))
                        @ Matrix.Rotation(bearing*pi/180,4,'Z'))

def main():
    C.reset()
    cloth = bpy.data.materials.new('TealVelvet')
    cloth.use_nodes = True
    bs = cloth.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = (.021,.067,.064,1)
    bs.inputs['Roughness'].default_value = .82
    bs.inputs['Sheen Weight'].default_value = .24
    for k,name,x,bearing in [(0,'Halo',-10.3,54),(1,'Reed',10.3,-54)]:
        velvet_pad(name+' stand',x,5,7.6,9.85,bearing)
        make_piece(k,name,(x,5,16.68),bearing,80)
    velvet_pad('Braid stand',0,-14.4,3.5,11.65,0,True)
    make_piece(2,'Braid',(0,-14.4,5.4),0,0)
    for label, color, rough in [('Recess', (0.47, 0.216, 0.058, 1), 0.35), ('Inlay', (0.22, 0.083, 0.017, 1), 0.3)]:
        shader = bpy.data.materials[label].node_tree.nodes.get('Principled BSDF')
        shader.inputs['Base Color'].default_value = color
        shader.inputs['Metallic'].default_value = 1
        shader.inputs['Transmission Weight'].default_value = 0
        shader.inputs['Roughness'].default_value = rough
    C.stats()
    args = C.args()
    if 'blend' in args:
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(args['blend']).resolve()))
    C.export_glb(str(Path(args.get('out', '3d/out/wedding-bands.glb')).resolve()), texcoords=True)
if __name__ == '__main__':
    main()
