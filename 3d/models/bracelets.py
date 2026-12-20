from pathlib import Path
import bpy, sys
from math import *
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'lib'))
import common as C
C.reset()
cloth=bpy.data.materials.new('TealVelvet')
cloth.use_nodes=True
shader=cloth.node_tree.nodes.get('Principled BSDF')
shader.inputs['Base Color'].default_value=(.021,.067,.064,1)
shader.inputs['Roughness'].default_value=.82
shader.inputs['Sheen Weight'].default_value=.24

def turn(name,profiles,axis='z',offset=0,mat='TealVelvet'):
    pts=[]; faces=[]; light=[]
    n=128
    for j,(z,r,shade) in enumerate(profiles):
        for i in range(n):
            t=tau*i/n
            x,y=cos(t)*r,sin(t)*r
            if axis=='x':
                pts.append((z,x,43+y))
                gap=min(abs(z+14)-3.5,abs(z)-2.8,abs(z-14)-3)
                shade1=1-.81*exp(-(max(0,gap)/2.4)**2)*(.33+.67*(1+sin(t))/2)
            else:
                pts.append((x+offset,y,z))
                shade1=1
            light.append((shade*shade1,0))
            if j:
                a=j*n+i;b=j*n+(i+1)%n
                faces.append((a-n,b-n,b,a))
    faces.extend([tuple(reversed(range(n))),tuple(range(len(pts)-n,len(pts)))])
    data=bpy.data.meshes.new(name)
    data.from_pydata(pts,[],faces)
    data.update()
    for p in data.polygons:p.use_smooth=True
    uv=data.uv_layers.new(name='Contact')
    for loop in data.loops:uv.data[loop.index].uv=light[loop.vertex_index]
    data.materials.append(cloth if mat=='TealVelvet' else C.material(mat))
    obj=bpy.data.objects.new(name,data)
    bpy.context.scene.collection.objects.link(obj)
    return obj

end=[(32,26,1),(33.2,25.85,1),(34,25.45,1),(34.65,24.6,1),(34.9,23.75,.94),
     (34.7,23.3,.55),(34.9,22.9,.72),(35.2,22.5,1),(35.6,21.4,1),(36,17.5,1),(36.3,10,1),(36.45,.2,1)]
turn('Velvet bolster',[(-x,r,s) for x,r,s in reversed(end)]+[(i*.5,26,1) for i in range(-63,64)]+end,'x')
for sign in [-1,1]:
    turn('Cradle foot',[(0,9,.65),(.3,9.7,.85),(1,10,1),(1.7,9.7,1),(2.3,8,1),(3,7,1),(4,6.7,.75),
                        (5,6.5,.9),(13,6.5,1),(16,7,.8),(19,8.5,.5),(21,9,.4)],offset=sign*25.4)
    turn('Brass piping',[(3.35,6.77,1),(3.42,6.94,1),(3.65,7,1),(4.02,6.94,1),(4.1,6.7,1)],offset=sign*25.4,mat='GoldCurb')
for mat,w,t,tiles,x in [('Gold_ogee',7,2.1,16,-14),('Gold_rosette',5.6,2,22,0),('Gold_rope',6,2.1,30,14)]:
    ob=C.band_mesh(mat,30+t/2,t/2,w/2,around=360,prof=48,exponent=.32,dome=.38,mat=mat,uv_repeat=tiles)
    C.place(ob,loc=(x,0,39),rot_deg=(0,0,90))
bpy.context.view_layer.update()
args = C.args()
if 'blend' in args:
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(args['blend']).resolve()))
C.export_glb(str(Path(args.get('out', '3d/out/bracelets.glb')).resolve()), texcoords=True)
