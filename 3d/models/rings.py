"""Scalloped bow ring. Proportions estimated from the eight product views.
blender -b --factory-startup -P 3d/models/rings.py -- --out 3d/out/rings.glb
"""
import sys
from pathlib import Path
from math import pi, radians, cos, sin, sqrt, copysign
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import common as C

C.reset()
gold = 'GoldCurb'
tau = 2*pi


def wire(points, radius, closed=True, res=1):
    return C.tube('Wire', points, radius, gold, resolution=res, cyclic=closed)


def circle(n):
    return [tau*i/n for i in range(n)]


def skin(name, loops, mat):
    n = len(loops[0])
    faces = [(i*n+j, i*n+(j+1)%n, (i+1)*n+(j+1)%n, (i+1)*n+j)
             for i in range(len(loops)-1) for j in range(n)]
    faces.extend([tuple(reversed(range(n))), tuple(range((len(loops)-1)*n,len(loops)*n))])
    data = bpy.data.meshes.new(name)
    data.from_pydata([v for loop in loops for v in loop], [], faces)
    data.update()
    for poly in data.polygons:
        poly.use_smooth = True
    data.materials.append(C.material(mat))
    obj = bpy.data.objects.new(name,data)
    bpy.context.scene.collection.objects.link(obj)
    return obj


wire([Vector((8.8*cos(a),0,8.8*sin(a))) for a in circle(128)],.64,True,5).name='Round shank'
# The ribbon is folded into three flutes, with a rolled outer edge.
for side in (-1,1):
    def ribbon(u,v,h=0):
        a = .87*v
        ridge = .5+.5*cos(3*pi*v)
        length = 15.25+1.7*ridge+.95*v*v
        length -= 2.65*(1-sqrt(max(0,1-max(0,(abs(v)-.76)/.24)**2)))
        r = 1.6+(length-1.6)*u
        z = 10.4+u**2*1.9+(ridge-.5)*u*3.15+h
        return Vector((side*r*cos(a), r*sin(a), z))

    loops=[]
    for i in range(45):
        u=i/44
        section=[ribbon(u,j/48,.0) for j in range(-48,49)]
        section.extend(ribbon(u,j/48,-.65-1.15*u) for j in range(48,-49,-1))
        loops.append(section[::side])
    skin('Pleated ribbon',loops,"GoldCurb")
    edges=[wire([ribbon(1,j/60,-.46) for j in range(-60,61)],.65,False,3)]
    lace=[]
    for v in [-1,-1/3,1/3,1]:
        edges.append(wire([ribbon(i/40,v,-.1) for i in range(41)],.32,False,2))
    for v in [-1,1]:
        edges.append(C.sphere('Finial',ribbon(1,v,-.46),.65,gold,16))
    for k in [-1,0,1]:
        v=k*2/3
        def trace(coords, thickness=.11, closed=True):
            lace.append(wire([ribbon(u,v+w,h) for u,w,h in coords],thickness,closed))

        # Crossed strands with granulated borders and a loop at the tip.
        for s in [-1,1]:
            trace([(u,s*.246*sin(4*pi*(u-.22)/.51),.27+s*.105*cos(4*pi*(u-.22)/.51))
                   for u in [.20+i*.54/64 for i in range(65)]],.155,False)
            trace([(.49+.29*cos(a),s*(.178+.092*sin(a)),.15) for a in circle(40)],.129)
        for petal in range(5):
            phase=tau*petal/5
            def petal_point(a):
                x=1.35+.99*cos(a)
                y=.86*sin(a)
                return (.691+(x*cos(phase)-y*sin(phase))/15,
                        (x*sin(phase)+y*cos(phase))/10,.29+.14*cos(a))
            trace([petal_point(a) for a in circle(24)],.185)
        trace([(.854+.078*cos(a),.091*sin(a),.19) for a in circle(28)],.23)
        for u in [.347,.475,.602,.69]:
            lace.append(C.sphere('Granule',ribbon(u,v,.41),.37 if u==.69 else .225,gold,10))
    C.join(edges,'Rolled piping')
    C.join(lace,'Floral filigree')

# Rounded rectangular knot with staggered rows of round cuts.
def signed(x):
    return copysign(abs(x)**.56,x)


def crown(x,y):
    return 14.9-.079*x*x-.042*y*y


def contour(scale,z):
    result=[]
    for a in circle(72):
        x,y=3.6*scale*signed(cos(a)),5.12*scale*signed(sin(a))
        result.append((x,y,crown(x,y)+z))
    return result


skin('Gold collet',[contour(.78,-4.35),contour(1.01,-3.8),contour(1.05,-.42),
                    contour(1.01,-.14),contour(.3,-.14)],gold)
skin('White setting',[contour(1,-.42)]+[contour(i/20,0) for i in range(20,0,-1)],'Platinum')
stones=[]
grains=[]
for row in range(-5,6):
    for col in range(-4,5):
        x,y=(col+.5*(row%2))*.943,row*.825
        if abs(x/3.22)**3.6+abs(y/4.72)**3.6>1:
            continue
        normal=Vector((.158*x,.084*y,1)).normalized()
        p=Vector((x,y,crown(x,y)))+normal*.105
        stone=C.stone_at('Brilliant',.925,p,normal,'MeleeLeaf')
        rotation=Matrix.Rotation(sin(row*10+col)*.39,4,normal)
        stone.data.transform(Matrix.Translation(p) @ rotation @ Matrix.Translation(-p))
        stones.append(stone)
        for s in [-1,1]:
            dx,dy=.47,.27*s
            grains.append(C.sphere('Bead',(x+dx,y+dy,crown(x+dx,y+dy)+.19),.116,'Platinum',8))
C.join(stones,'Pave brilliants')
C.join(grains,'Shared beads')
for name,color,roughness in [('Platinum',(.73,.72,.7,1),.33),(gold,(1,.63,.18,1),.145)]:
    shader=bpy.data.materials[name].node_tree.nodes.get('Principled BSDF')
    for key,value in [('Base Color',color),('Roughness',roughness),('Metallic',1),('Transmission Weight',0)]:
        shader.inputs[key].default_value=value
orient=Matrix.Rotation(radians(30),4,'Z') @ Matrix.Rotation(radians(36),4,'X')
for ob in bpy.context.scene.objects:
    ob.matrix_world=orient @ ob.matrix_world


def velvet_pad(name, y, height, radius, top_z):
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
            # Seat the tilted shank at its lowest point.
            offset = v + y - 8.8*sin(radians(36))
            contact = np.exp(-(u/5.4)**4-(offset/1.55)**4)
            inset = .62*np.exp(-(u/4.35)**6-(offset/.87)**6)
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
    obj.matrix_world = Matrix.Rotation(pi/6,4,'Z') @ Matrix.Translation((0,y,top_z-height))


cloth = bpy.data.materials.new('TealVelvet')
cloth.use_nodes = True
bs = cloth.node_tree.nodes.get('Principled BSDF')
bs.inputs['Base Color'].default_value = (.021,.067,.064,1)
bs.inputs['Roughness'].default_value = .82
bs.inputs['Sheen Weight'].default_value = .24
velvet_pad('Bow ring stand', 3, 6, 14.2, -6.55)
bpy.context.view_layer.update()
args=C.args()
if 'blend' in args:
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(args['blend']).resolve()))
C.stats()
C.export_glb(str(Path(args.get('out','3d/out/rings.glb')).resolve()), texcoords=True)
