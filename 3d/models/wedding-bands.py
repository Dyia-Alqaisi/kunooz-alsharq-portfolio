import bpy,sys,bmesh
from pathlib import Path
from math import *
from mathutils import Matrix
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'lib'))
import common as C
def mesh(name,pts,faces,mat,shade=None):
    data=bpy.data.meshes.new(name)
    data.from_pydata(pts,[],faces)
    bm=bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(data)
    bm.free()
    data.update()
    if shade:
        uv=data.uv_layers.new(name='Contact')
        for l in data.loops:uv.data[l.index].uv=(shade[l.vertex_index],0)
    for p in data.polygons:p.use_smooth=True
    data.materials.append(bpy.data.materials.get(mat) or C.material(mat))
    ob=bpy.data.objects.new(name,data)
    bpy.context.scene.collection.objects.link(ob)
    return ob

def surface(name,rows,mat,wrap=True,shade=None):
    n=len(rows[0])
    m=len(rows)
    faces=[]
    for i in range(m if wrap else m-1):
        a,b=i*n,((i+1)%m)*n
        for j in range(n):
            k=(j+1)%n
            faces.append((a+j,a+k,b+k,b+j))
    if not wrap:faces.extend([tuple(range(n)),tuple(range((m-1)*n,m*n))])
    return mesh(name,sum(rows,[]),faces,mat,shade)

def roundrect(x,y,r):
    for j in range(4):
        for i in range(5):
            a=(j+i/4)*pi/2
            yield ((x-r)*(1 if j in [0,3] else -1)+r*cos(a),(y-r)*(1 if j<2 else -1)+r*sin(a))

def lathe(name,profile,mat):
    return surface(name,[[(r*cos(a),r*sin(a),z*(1.075 if name=='Classic dome' else 1)) for r,z in profile] for a in [tau*i/160 for i in range(160)]],mat)

def classic():
    profile=C.catmull_rom([(8.57,0),(8.59,-1.74),(8.62,-2.18),(8.75,-2.39),(8.98,-2.43),(9.23,-2.35),(9.57,-1.75),(9.84,-.85),(9.9,0),(9.84,.85),(9.57,1.75),(9.23,2.35),(8.98,2.43),(8.75,2.39),(8.62,2.18),(8.59,1.74)],5,True)
    return lathe('Classic dome',profile,'GoldPearl')

def woven():
    parts=[]
    for z in [-3.23,3.23]:
        parts.append(lathe('Inner rail',[(8.68+r,z+w) for r,w in roundrect(.17,.19,.078)],'GoldCurb'))
    for j in range(28):
        a=tau*j/28
        rows=[]
        for z in [-3.32,-3.29,-3.2,3.2,3.29,3.32]:
            rows.append([((8.76+r)*cos(a)-w*sin(a),(8.76+r)*sin(a)+w*cos(a),z) for r,w in roundrect(.23,.115,.065)])
        parts.append(surface('Pierced gallery',rows,'GoldCurb',False))
    for j in range(5):
        rows=[]
        for i in range(14*36):
            t=i/36
            a=tau*(t+.5*(j%2))/14
            crown=8.96+1.04*(1-(2*(t%1)-1)**2)
            rows.append([((crown+r)*cos(a),(crown+r)*sin(a),(j-2)*1.365+w) for r,w in roundrect(.205,.678,.075)])
        parts.append(surface('Scalloped ribbon',rows,'GoldCurb'))
    return C.join(parts,'Five row openwork')

def pad(width,centers):
    cloth=bpy.data.materials.new('TealVelvet')
    cloth.use_nodes=True
    shader=cloth.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(.021,.067,.064,1)
    shader.inputs['Roughness'].default_value=.82
    shader.inputs['Sheen Weight'].default_value=.25
    rows=[];shade=[]
    profile=[(2,0),(.8,.04),(.38,.22),(.1,.52),(0,.92),(0,1.38),(.17,1.59),(.36,1.73),(.18,1.84),(0,2.08),(0,3.72),(.08,4.1),(.3,4.46),(.69,4.75),(1.1,4.94)]
    profile += [(1.2+u*(width-1.25),5+.43*sin(u*pi/2)) for u in [i/55 for i in range(56)]]
    for d,z in profile:
        row=[]
        for i in range(144):
            a=tau*i/144
            x=(width-d)*copysign(abs(cos(a))**.56,cos(a))
            y=(1-d/width)*10.8*copysign(abs(sin(a))**.56,sin(a))
            v=0
            for cx,angle,w in centers:
                u=(x-cx)*cos(angle)+y*sin(angle)
                s=y*cos(angle)-(x-cx)*sin(angle)
                v=max(v,exp(-(u/7.6)**6-(s/w)**8))
            v*=max(0,min(1,(z-3.8)/1.2))
            row.append((x,y,z-1.04*v))
            shade.append((.38 if z==1.73 else 1)*(1-.91*v))
        rows.append(row)
    surface('Velvet ring cushion',rows,'TealVelvet',False,shade)

def main():
    C.reset()
    centers=[]
    for k,fn in enumerate([woven,classic]):
        x=-10.55 if k==0 else 10.55
        a=radians(44 if k==0 else -44)
        ob=fn()
        ob.matrix_world=Matrix.Translation((x,0,13.89)) @ Matrix.Rotation(a,4,'Z') @ Matrix.Rotation(radians(92),4,'X')
        centers.append((x,a,4.55 if not k else 3.85))
    pad(24.9,centers)
    bpy.context.view_layer.update()
    args=C.args()
    if 'blend' in args:
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(args['blend']).resolve()))
    C.export_glb(str(Path(args.get('out','3d/out/wedding-bands.glb')).resolve()),texcoords=True)

if __name__=='__main__':
    main()
