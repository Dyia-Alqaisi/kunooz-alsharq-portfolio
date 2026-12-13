"""Matching Cuban-link jewellery, reconstructed from five photographs.
Blender 5.x: blender -b --factory-startup -P 3d/models/sets.py -- --out 3d/out/sets.glb
Dimensions and the hidden sides are illustrative. Each piece has its own local frame.
"""
import sys
from pathlib import Path
from math import sin, cos, radians, pi
import numpy as np
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import common as C

C.reset()
gold = C.material('GoldCurb')
black = C.material('Enamel')
bs = black.node_tree.nodes.get('Principled BSDF')
for key, value in [('Base Color', (.006,.004,.003,1)), ('Roughness',.27),
                   ('Transmission Weight',0), ('IOR',1.46)]:
    bs.inputs[key].default_value = value

def unit(v):
    return v / np.maximum(1e-9, np.linalg.norm(v, axis=-1, keepdims=True))

def frame(pos, angle=0, tilt=0):
    return Matrix.Translation(Vector(pos)) @ Matrix.Rotation(radians(angle),4,'Z') @ Matrix.Rotation(radians(tilt),4,'X')

def mesh(name, v, f, mat=gold):
    data = bpy.data.meshes.new(name)
    data.from_pydata(np.asarray(v).reshape(-1,3).tolist(), [], f)
    data.update()
    data.polygons.foreach_set('use_smooth', np.ones(len(data.polygons), dtype=bool))
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    group.append(obj)
    return obj

def sweep(path, width, depth, back, sides=10, closed=True, power=1.0, cut=None):
    """Sweep a softly squared gold section, using the local face for orientation."""
    path = np.asarray(path)
    tangent = np.roll(path,-1,0) - np.roll(path,1,0)
    if not closed:
        tangent[0], tangent[-1] = path[1]-path[0], path[-1]-path[-2]
    tangent = unit(tangent)
    lateral = unit(np.cross(back, tangent))
    normal = np.cross(tangent,lateral)
    t = np.arange(sides) * (2*pi/sides)
    profile = lambda x: np.sign(x)*np.abs(x)**power
    verts = path[:,None] + lateral[:,None]*width*profile(np.cos(t))[None,:,None] + normal[:,None]*depth*profile(np.sin(t))[None,:,None]
    if cut is not None:
        # Flatten the outermost front and back surfaces of the curb links.
        center, half = cut
        offset = (verts-center) @ back
        verts -= (offset - np.clip(offset,-half,half))[:,:,None]*back
    faces = []
    for i in range(len(path) if closed else len(path)-1):
        a, b = i*sides, (i+1)%len(path)*sides
        for j in range(sides):
            k = (j+1)%sides
            faces.append((a+j,a+k,b+k,b+j))
    if not closed:
        faces.extend([tuple(reversed(range(sides))),tuple(range((len(path)-1)*sides,len(path)*sides))])
    return mesh('Goldwork',verts,faces)

def box(pos, size, bevel, material=gold):
    bpy.ops.mesh.primitive_cube_add(size=1,location=pos)
    obj = bpy.context.object
    obj.scale = size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    obj.data.materials.append(material)
    edge = obj.modifiers.new('Rolled edges','BEVEL')
    edge.width = bevel
    edge.segments = 5
    edge.harden_normals = True
    bpy.ops.object.modifier_apply(modifier=edge.name)
    group.append(obj)
    return obj

def badge(z, front, w, x=0):
    """Black cartouche and two opposed open loops of the repeated emblem."""
    box((x,front,z),(w,.06*w,.53*w),.029*w,black)
    for sign in (-1,1):
        arc = np.linspace(pi/2,-pi/2,11)
        line = [(-.34,.105),(-.28,.146),(-.17,.158)]
        line += [(.235+.086*cos(a),.072+.086*sin(a)) for a in arc]
        line += [(.055,-.014),(.055,.065)]
        path = [(x+sign*w*a,front-.042*w,z+sign*w*b) for a,b in line]
        sweep(path,w*.026,w*.021,[0,1,0],8,False,.68)

def clasp(width, height, z, front, signet=False):
    thick = height*.68
    box((0,front+thick/2,z),(width,thick,height),height*(.24 if signet else .19))
    if not signet:
        for s in (-1,1):
            box((s*width*.436,front+thick/2,z),(.13*width,thick+.065,height+.09),.075*height)
        for s in (-1,1):
            tongue = box((s*width*.12,front+thick*.75,z+s*height*.45),(.43*width,.29*thick,.30*height),.09*height)
            tongue.rotation_euler.y = radians(13)
    badge(z,front,width*(.40 if signet else .28))

def link(center, along, up, pitch, samples=32):
    """Cross over at one shoulder and under at the other, exposing diagonal facets."""
    t = np.arange(samples)*2*pi/samples
    x = .808*np.cos(t) + .136*np.sin(t)
    z = .539*np.sin(t)
    y = .278*np.sin(2*t)
    normal = np.cross(up, along)
    path = center + pitch*(x[:,None]*along + z[:,None]*up + y[:,None]*normal)
    sweep(path,pitch*.195,pitch*.185,normal,12,True,.48, (center,pitch*.329))

def chain(rx, rz, count, gap, tilt, lift=0):
    # Arc-length spacing prevents links bunching around the ends of each oval.
    t = np.linspace(-pi,pi,2401)
    p = np.column_stack((rx*np.sin(t),np.zeros_like(t),-rz*np.cos(t)))
    dist = np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    pitch = (dist[-1]-gap)/count
    for i in range(count):
        a = np.interp(((i+.5)*pitch+dist[-1]/2+gap/2)%dist[-1],dist,t)
        along = unit(np.array([rx*cos(a),0,rz*sin(a)]))
        up = np.array([-along[2],0,along[0]])
        point = np.array([rx*sin(a),0,-rz*cos(a)])
        rot = np.array(Matrix.Rotation(radians(tilt),3,'X'))
        point = rot @ point + [0,0,lift]
        link(point,rot @ along,rot @ up,pitch)
    return pitch

def finish(name, transform):
    bpy.context.view_layer.update()
    # Retain the inlays separately for editing in the master scene.
    for material in [gold,black]:
        obs = [o for o in group if o.data.materials[0] == material]
        group[:] = [o for o in group if o not in obs]
        for obj in obs:
            obj.data.transform(obj.matrix_world)
            obj.matrix_world = Matrix.Identity(4)
        bpy.context.view_layer.update()
        obj = C.join(obs,name+' / '+material.name) if len(obs)>1 else obs[0]
        obj.name = name+' / '+material.name
        obj.matrix_world = display @ transform
    group.clear()

group = []
display = Matrix.Identity(4)
cloth = bpy.data.materials.new('TealVelvet')
cloth.use_nodes = True
bs = cloth.node_tree.nodes.get('Principled BSDF')
bs.inputs['Base Color'].default_value = (.021,.067,.064,1)
bs.inputs['Roughness'].default_value = .82
bs.inputs['Sheen Weight'].default_value = .24

def upholstered(name, rows, transform, shadows=(), n=112):
    """Round cross sections with height, horizontal radii and fore-aft offset."""
    points = []
    faces = []
    for j,(z,w,d,y) in enumerate(rows):
        for i in range(n):
            t = 2*pi*i/n
            points.append((w*sin(t),y-d*cos(t),z))
            if j:
                a,b = j*n+i,j*n+(i+1)%n
                faces.append((a-n,b-n,b,a))
    faces.extend([tuple(reversed(range(n))),tuple(range(len(points)-n,len(points)))])
    ob = mesh(name,points,faces,cloth)
    group.remove(ob)
    ob.matrix_world = transform
    xyz = np.array(points)
    shade = np.zeros(len(points))
    for center,r in shadows:
        ds = np.sum((xyz-center-[.17*r,0,-.31*r])**2, axis=1)
        shade += np.exp(-ds/(1.22*r*r))*1.6
    uv = ob.data.uv_layers.new(name='Contact')
    values = np.column_stack((np.exp(-shade),np.zeros(len(shade))))
    uv.data.foreach_set('uv',values[[l.vertex_index for l in ob.data.loops]].astype('float32').ravel())
    return ob

# The collar follows the changing curvature of the shoulders and the neck.
sections = [(0,13,8,10),(.4,14,8.6,10),(1,14.2,8.8,10),
            (6,15.6,9.4,10),(14,19.4,10.3,10.3),(22,24.5,10.2,11),
            (28,27.6,9.7,11.8),(30,27.8,9.6,12),(31.3,26.9,9.5,12.3),
            (32.5,22,9.5,12.7),(34,15.7,9.4,13),(36,12.2,9.2,13.4),
            (39,10.6,9,13.9),(45,10.15,8.9,14.4),(47,10,8.8,14.5),
            (47.5,9.6,8.5,14.5),(47.7,9.85,8.65,14.5),(48.1,9.7,8.5,14.5),
            (48.5,8.9,7.8,14.5),(48.8,6.6,5.8,14.5),(49,.3,.3,14.5)]
rows = []
for a,b in zip(sections,sections[1:]):
    rows.extend(np.linspace(a,b,max(2,round((b[0]-a[0])/.48)),endpoint=False))
rows.append(sections[-1])
def surface(t,z):
    w,d,y = (np.interp(z,*v) for v in pairs)
    return np.array([w*sin(t),y-d*cos(t),z])
pairs = [(np.array(sections)[:,0],np.array(sections)[:,j]) for j in (1,2,3)]
curve = [(0,16.4),(.31,17.1),(.56,19.5),(.665,23),(.693,27),
         (.739,30),(.987,32.3),(1.31,34.2),(1.54,35.5),(1.94,36.1),
         (2.5,36.5),(pi,36.6)]
guide = np.array(C.catmull_rom([(t,z,0) for t,z in curve],24))
def collar(t,z):
    normal = unit(np.cross(surface(t+.001,z)-surface(t-.001,z),
                           surface(t,z+.45)-surface(t,z-.45)))
    return surface(t,z)+normal*1.03,normal
samples = np.vstack((-guide[:0:-1,0],guide[:0:-1,1])).T
samples = np.vstack((samples,guide[:,:2]))
path, normals = map(np.array,zip(*(collar(t,z) for t,z in samples)))
# Smooth the shoulder transitions over roughly one link on each side.
for data in (path,normals):
    for k in range(3):
        pad_data = np.pad(data,((7,7),(0,0)),mode='wrap')
        data[:] = np.mean([pad_data[i:i+len(data)] for i in range(15)],axis=0)
length = np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
pitch = (length[-1]-5.1)/57
def sample(data,s):
    return np.array([np.interp(s,length,c) for c in data.T])
shadows = []
for i in range(57):
    s = ((i+.5)*pitch+length[-1]/2+2.55)%length[-1]
    along = unit(sample(path,s+.72)-sample(path,s-.72))
    up = unit(np.cross(sample(normals,s),along))
    center = sample(path,s)
    link(center,along,up,pitch)
    shadows.append((center,1.74))
clasp(6.5,3.05,16.4,-2.03)
finish('Necklace',display)
upholstered('Collar bust',rows,display,shadows+[(np.array([0,-1,16.4]),2.2)],160)

def pad(name,center,w,d,h):
    upholstered(name,[(0,w-.5,d-.5,0),(.18,w-.1,d-.1,0),(.5,w,d,0),
                      (h-.6,w,d,0),(h-.23,w-.15,d-.15,0),(h,w-.63,d-.63,0),
                      (h+.05,w*.68,d*.68,0),(h+.08,.1,.1,0)], frame(center))

pitch = chain(9.7,9.0,27,4.5,-61)
clasp(5.75,3.1,-9*cos(radians(61)),-9*sin(radians(61))-1.34)
bracelet = frame((15,-8.8,6.48),-6)
finish('Bracelet',bracelet)
pad('Bracelet base',(15,-8.8,0),9.5,8.25,2.6)
upholstered('Bracelet cushion',[(-2.1,6,5.5,0),(-1.8,8.2,7.4,0),(-.8,8.74,8,0),
             (.6,8.74,8,0),(1.4,8.35,7.7,0),(1.76,7.5,6.8,0),(2,5,4.5,0),(2.1,.2,.2,0)],
             bracelet @ frame((0,0,0),0,29))

# Signet shoulders taper into the back of the shank.
a = np.linspace(.92,2*pi-.92,86)
path = np.column_stack([4.65*np.sin(a),-4.65*np.cos(a),np.zeros_like(a)])
sweep(path,1.27,.62,np.column_stack([np.sin(a),-np.cos(a),np.zeros_like(a)]),16,False,.45)
# Small dark recessed marks on the inner shank.
for q in np.linspace(1.4,2*pi-1.4,19):
    for h in [-.56,0,.56]:
        pos = np.array([4.034*sin(q),-4.034*cos(q),h])
        normal = np.array([sin(q),-cos(q),0])
        sweep([pos-.016*normal,pos+.025*normal],.136,.136,[0,0,1],9,False).data.materials[0] = black
for side in [-1,1]:
    for angle in [.72,1.12]:
        q = side*angle
        link(np.array([4.68*sin(q),-4.68*cos(q),0]),np.array([cos(q),sin(q),0]),np.array([0,0,1]),1.98)
clasp(6.25,3.38,0,-5.19,True)
finish('Ring',frame((-3.6,-13,6.2),4,14))
pad('Ring plinth',(-3.6,-13,0),6.3,6,3.72)
pad('Earring foot',(-18,-8,0),7.9,4.8,1.55)
upholstered('Earring panel',[(1,6.8,1,0),(2,7.2,1.55,0),(15,7.2,1.55,0),
             (16,6.85,1.42,0),(16.7,5.9,1.19,0),(17,3,.7,0),(17.1,.2,.12,0)],
             frame((-18,-8,0)))

for number,x in enumerate([-21.15,-14.85],1):
    box((0,0,3.55),(4.1,1.92,5.6),.54)
    badge(3.55,-.96,2.02)
    for u in [-1.2,-.4,.4,1.2]:
        for v in [-.25,.25]:
            sweep([(u,v,6.33),(u,v,6.36)],.235,.13,[0,1,0],10,False).data.materials[0] = black
    sweep([(0,.65,5.2),(0,2.8,5.2)],.15,.15,[0,0,1],10,False)
    for i in range(3):
        link(np.array([0,0,-.52-i*2.62]),np.array([0,0,-1]),np.array([1,0,0]),2.62,44)
    finish('Drop %d'%number,frame((x,-10.55,9.85),0,2))

bpy.context.view_layer.update()
args = C.args()
if 'blend' in args:
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(args['blend']).resolve()))
C.stats()
C.export_glb(str(Path(args.get('out','3d/out/sets.glb')).resolve()),texcoords=True)
