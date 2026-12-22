"""RING-014 faceted clover, reconstructed from product photos.
blender -b --factory-startup -P 3d/models/rings.py -- --out 3d/out/rings.glb
"""
import sys
from pathlib import Path
from math import pi, radians, cos, sin, sqrt
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import common as C

tau = 2*pi
gold='GoldCurb'
def loop(name,pts,r,closed=True,res=1):
 return C.tube(name,[Vector(p) for p in pts],r,gold,resolution=res,cyclic=closed)
def mesh(name,verts,faces,smooth=False):
 d=bpy.data.meshes.new(name)
 d.from_pydata(verts,[],faces);d.update()
 d.materials.append(C.material(gold))
 for p in d.polygons:p.use_smooth=smooth
 o=bpy.data.objects.new(name,d);bpy.context.scene.collection.objects.link(o)
 return o
def shell(name,rows,closed=True,smooth=True):
 n=len(rows[0]);m=len(rows)
 faces=[]
 for i in range(m if closed else m-1):
  for j in range(n):
   a=i*n+j;b=i*n+(j+1)%n
   faces.append((a,b,(b+n)%(m*n),(a+n)%(m*n)))
 return mesh(name,sum(rows,[]),faces,smooth)
def angles(n):return [tau*i/n for i in range(n)]
def polar(r,t,z):return (r*cos(t),r*sin(t),z)
def bead(x,y,z,r):C.sphere('Milgrain',(x,y,z),r,gold,10)
def clover(t,d,r):
 u=(t+pi/4)%(pi/2)-pi/4
 return d*cos(u)+sqrt(max(0,r*r-d*d*sin(u)**2))
def sun():
 C.band_mesh('Polished shank',8.8,.34,.93,around=160,prof=22,exponent=.32,dome=.04,mat=gold)
 n=288
 a=angles(n)
 def row(k,z):return [polar(k*clover(t,3.85,3.14),t,z) for t in a]
 shell('Scalloped bezel',[row(.04,8.95),row(.955,8.95),row(.99,9.03),row(1,9.14),row(1,9.79),row(.97,9.9),row(.94,9.39),row(.04,9.26)])
 # Diamond-cut fan of alternating ridges and valleys
 verts=[(0,0,9.42)]
 faces=[]
 for i,t in enumerate(a):
  h=9.76+.21*(1-abs(i%8-4)/2)
  verts.append(polar(.981*clover(t,3.85,3.14),t,h))
  faces.append((0,i+1,(i+1)%n+1))
 mesh('Sunburst',verts,faces)
 loop('Rim',row(.974,9.87),.16)
 path=np.array(row(.977,9.94));path=np.vstack([path,path[0]])
 lengths=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
 for s in np.linspace(0,lengths[-1],96,endpoint=False):
  x,y,z=[np.interp(s,lengths,v) for v in path.T];bead(x,y,z,.205)

C.reset()
sun()
bpy.context.view_layer.update()
C.merge_by_material("Ring014")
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
velvet_pad('Emerald ring stand', 3, 6, 14.2, -6.55)
bpy.context.view_layer.update()
args=C.args()
if 'blend' in args:
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(args['blend']).resolve()))
C.stats()
C.export_glb(str(Path(args.get('out','3d/out/rings.glb')).resolve()), texcoords=True)
