"""Double pear earrings on a velvet leaf display, estimated from six photographs.
blender -b --factory-startup -P 3d/models/earrings.py -- --out 3d/out/earrings.glb
"""
import sys
from pathlib import Path
from math import cos, sin, tau, pi, sqrt, exp
import bpy
from mathutils import Vector, Matrix

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import common as C

C.reset()
gold = 'GoldCurb'
velvet = 'TealVelvet'
cloth = bpy.data.materials.new(velvet)
cloth.use_nodes = True
shader = cloth.node_tree.nodes.get('Principled BSDF')
shader.inputs['Base Color'].default_value = (.021,.067,.064,1)
shader.inputs['Roughness'].default_value = .82
shader.inputs['Sheen Weight'].default_value = .24


def angles(n):
    return [tau*i/n for i in range(n)]


def loft(name, rows, mat):
    n = len(rows[0])
    pts = [p for row in rows for p in row]
    faces = [(i*n+j, i*n+(j+1)%n, (i+1)*n+(j+1)%n, (i+1)*n+j)
             for i in range(len(rows)-1) for j in range(n)]
    faces.extend([tuple(reversed(range(n))),tuple(range(len(pts)-n,len(pts)))])
    data = bpy.data.meshes.new(name)
    data.from_pydata(pts,[],faces)
    data.update()
    for face in data.polygons:
        face.use_smooth = True
    if mat == velvet:
        uv = data.uv_layers.new(name='Contact')
        for loop in data.loops:
            x,y,z = pts[loop.vertex_index]
            occlusion = .77*exp(-((abs(x)-15.5)**2+(z-48)**2)/1.5)
            uv.data[loop.index].uv = (1-occlusion,0)
    data.materials.append(C.material(mat) if mat == gold else cloth)
    obj = bpy.data.objects.new(name,data)
    bpy.context.scene.collection.objects.link(obj)
    return obj


# Soft tapered stem, rounded foot and two swept velvet leaves.
profile = [(0,10),(.2,10.6),(.48,10.8),(.65,10.56),(.9,10.9),
           (1.5,11),(2.6,11),(3,10.88),(3.6,10.35),(3.9,9.45),
           (4,7),(4.1,4.4),(4.4,3.6),(5.3,3),(8,2.72),(39,2.35),
           (42,2.55),(44,2.82),(45,2.65),(46,1.7),(46.5,.15)]
parts = [loft('Pedestal',[[(r*cos(a),r*sin(a),z) for a in angles(64)]
                          for z,r in profile],velvet)]
outline = [(0,44,2.7),(3,46,3.35),(7,48.4,3.92),(12,49.1,4.48),
           (17,48.94,4.32),(21,48.9,3.03),(25,49.45,1.06),(26.6,49.85,.08)]
for side in [-1,1]:
    rows = []
    for x,z,h in C.catmull_rom(outline,7):
        rows.append([(side*x+side*.89*cos(a)*(1-min(1,x/7)),
                      side*min(1.58+1.12*exp(-(x/4)**2),h*.98)*cos(a),z+h*sin(a)) for a in angles(36)])
    parts.append(loft('Leaf',rows,velvet))
C.join(parts,'Velvet leaf display')


def wire(pts, thickness, res=1, cyclic=True):
    return C.tube('Gold wire',[Vector(p) for p in pts],thickness,gold,res,cyclic)


def link(z, edge=False, r=.86):
    return wire([(0 if edge else r*cos(a),-3.85+(r*cos(a) if edge else 0),
                  z+r*sin(a)) for a in angles(28)],.205,2)


# Map a unit disk onto a hollow pear with a convex face and flatter reverse.
def shell(u,v,depth):
    taper = (1-.47*v)
    return (4.93*u*taper, -3.85+depth*taper*sqrt(max(0,1-u*u-v*v)),17.45+7*v)


def lace():
    strands = [wire([shell(cos(a),sin(a),0) for a in angles(100)],.19,2)]
    for depth in [-2.18,1.14]:
        # Interlocked, lobed scrolls in concentric courses.
        for count,r,radial,width,phase in [(1,0,.31,.31,0),(7,.43,.24,.23,.2),(14,.794,.204,.197,0)]:
            for i in range(count):
                angle = tau*i/count+phase+(.24 if depth>0 else 0)
                path = []
                for a in angles(36):
                    q = .91+.13*cos(5*a+2*i)+.053*sin(3*a-i)
                    x,y = r+radial*q*cos(a),width*q*sin(a)
                    path.append(shell(x*cos(angle)-y*sin(angle),x*sin(angle)+y*cos(angle),depth))
                strands.append(wire(path,.119 if depth<0 else .096))
                # Inward curling gold tendril within each cell.
                if depth < 0:
                    curl = []
                    for j in range(28):
                        t = j/27
                        a = 2.7*pi*t + i
                        q = .97-.83*t
                        x,y = r+radial*q*cos(a),width*q*sin(a)
                        curl.append(shell(x*cos(angle)-y*sin(angle),x*sin(angle)+y*cos(angle),depth))
                    strands.append(wire(curl,.093,1,False))
        for n in range(7):
            path = []
            for j in range(39):
                t = j/38
                a = tau*n/7+(.38 if depth>0 else 0)+.29*sin(t*3*pi)+.08
                path.append(shell(t*cos(a),t*sin(a),depth))
            strands.append(wire(path,.103,1,False))
    return C.join(strands,'Openwork pear')


hook = C.smooth_tube('French hook',[(0,6,39),(0,5,39.3),(0,2,46.7),
                      (0,.3,48),(0,-2.3,47.7),(0,-4.3,45.2),(0,-4.4,43),
                      (0,-3.85,40.5),(0,-3.85,38.7)],.205,mat=gold,resolution=2)
findings = [hook,link(38),link(36.65,True),link(26.7,True),link(25.24),
            C.sphere('Bead',(0,-3.85,39.45),.84,gold,16),
            wire([(0,-3.85,39.4),(0,-.7,39.4)],.185,2,False)]
for z in (39,39.88):
    findings.append(wire([(.72*cos(a),-3.85+.72*sin(a),z) for a in angles(24)],.135))
hardware = C.join(findings,'Hook and links')
rows = []
for i in range(37):
    a = pi*(i+.12)/36.24
    r = 2.59*sin(a)*(1+.52*cos(a))
    rows.append([(r*cos(b),-3.85+.69*r*sin(b),31.63-4.48*cos(a)) for b in angles(40)])
bead = loft('Polished pear',rows,gold)
pendant = lace()
for part in (hardware,bead,pendant):
    other = part.copy()
    other.data = part.data
    bpy.context.scene.collection.objects.link(other)
    for side,obj in [(-1,part),(1,other)]:
        tilt = 0 if part==hardware else -side*.21
        obj.matrix_world = (Matrix.Translation((15.5*side,-3.85,0))
                            @ Matrix.Rotation(tilt,4,'Z') @ Matrix.Translation((0,3.85,0))
                            @ obj.matrix_world)

bpy.context.view_layer.update()
args = C.args()
if 'blend' in args:
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(args['blend']).resolve()))
C.stats()
C.export_glb(str(Path(args.get('out','3d/out/earrings.glb')).resolve()),texcoords=True)
