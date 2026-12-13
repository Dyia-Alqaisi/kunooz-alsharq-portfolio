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
display = frame((0,0,0),30,-19)
pitch = chain(22.2,12.8,57,5.1,0)
clasp(6.5,3.05,-12.8,-1.02)
finish('Necklace',frame((0,0,9.2)))

pitch = chain(9.7,9.0,27,4.5,-61)
clasp(5.75,3.1,-9*cos(radians(61)),-9*sin(radians(61))-.93)
finish('Bracelet',frame((13.1,2,-15.5),-7))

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
finish('Ring',frame((-5.0,0,-17.3),5,22))

for number,x in enumerate([-21.1,-15.6],1):
    box((0,0,3.55),(4.1,1.92,5.6),.54)
    badge(3.55,-.96,2.02)
    for u in [-1.2,-.4,.4,1.2]:
        for v in [-.25,.25]:
            sweep([(u,v,6.33),(u,v,6.36)],.235,.13,[0,1,0],10,False).data.materials[0] = black
    sweep([(0,.65,5.2),(0,2.8,5.2)],.15,.15,[0,0,1],10,False)
    for i in range(3):
        link(np.array([0,0,-.52-i*2.62]),np.array([0,0,-1]),np.array([1,0,0]),2.62,44)
    finish('Drop %d'%number,frame((x,0,-14.9),0,9))

bpy.context.view_layer.update()
args = C.args()
if 'blend' in args:
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(args['blend']).resolve()))
C.stats()
C.export_glb(str(Path(args.get('out','3d/out/sets.glb')).resolve()))
