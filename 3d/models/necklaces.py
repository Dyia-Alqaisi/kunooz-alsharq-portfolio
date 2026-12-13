"""Graduated ribbed gold necklace. Estimated scale, clasp and back from a single front view.
blender -b -P 3d/models/necklaces.py -- --out 3d/out/necklaces.glb --blend Necklace.blend
"""
import sys
from pathlib import Path
from math import pi, cos, sin, sqrt, asin
from bisect import bisect_right
import bpy
from mathutils import Vector as V
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import common as C

C.reset()
gold = C.material('GoldPearl')
verts, faces, shadows = [], [], []
Z = V((0,0,1))
Y = V((0,1,0))
X = V((1,0,0))

def finish(name):
    data = bpy.data.meshes.new(name)
    data.from_pydata([tuple(p*.32) for p in verts], [], faces)
    data.update()
    data.polygons.foreach_set('use_smooth', [True]*len(faces))
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    data.materials.append(gold)
    verts.clear()
    faces.clear()
    return obj

def basis(axis):
    a = axis.normalized()
    u = a.cross(Y if abs(a.y)<.9 else X).normalized()
    return a,u,a.cross(u)

def row(p,u,v,r,n,first=False,cut=0):
    start = len(verts)
    for j in range(n):
        t = 2*pi*j/n
        verts.append(p+(u*cos(t)+v*sin(t))*r*(1+cut*(-1)**j))
        if not first:
            i,k = start+j,start+(j+1)%n
            faces.append((i-n,k-n,k,i))

def turn(center,axis,profile,n,cut=0):
    a,u,v = basis(axis)
    start = len(verts)
    for i,(h,r) in enumerate(profile):
        row(center+a*h,u,v,r,n,i==0,cut)
    faces.append(tuple(reversed(range(start,start+n))))
    faces.append(tuple(range(len(verts)-n,len(verts))))

def bead(p,a,r,h=None,pear=False):
    shadows.append((p,r))
    h = h or r
    ribs = max(4,round(h*.69)) if r>=7 else 0
    prof = []
    steps = ribs*4 if ribs else 8
    for i in range(steps+1):
        t = -.988+1.976*i/steps
        width = r*sqrt(1-t*t)
        if pear:
            width *= (.91-.51*t)
        if ribs:
            width -= min(.65,.039*r)*(.5+.5*cos(2*pi*i/4))
        prof.append((t*h,max(.45,width)))
    turn(p,a,prof,48 if r>=19 else 28 if ribs else 12,.012 if ribs else 0)

def wire(path,r,n=8):
    start = len(verts)
    for i,p in enumerate(path):
        a,u,v = basis(path[min(i+1,len(path)-1)]-path[max(i-1,0)])
        row(p,u,v,r,n,i==0)
    faces.extend([tuple(reversed(range(start,start+n))),tuple(range(len(verts)-n,len(verts)))])

def loop(p,along,across,length,width,r):
    a = along.normalized()
    b = (across-a*across.dot(a)).normalized()
    normal = a.cross(b)
    for i in range(17):
        t = 2*pi*i/16
        outward = (a*(width*cos(t))+b*(length*sin(t))).normalized()
        row(p+a*(length*cos(t))+b*(width*sin(t)),outward,normal,r,8,i==0)

def track(points):
    path = C.catmull_rom(points,24)
    arc = [0]
    for p,q in zip(path,path[1:]):
        arc.append(arc[-1]+(p-q).length)
    def at(s):
        i = max(0,min(len(path)-2,bisect_right(arc,s)-1))
        return path[i].lerp(path[i+1],(s-arc[i])/(arc[i+1]-arc[i]))
    return at,arc[-1]

def strand(points,stations,stop=None):
    at,length = track(points)
    end = stop or length
    wire([at(end*i/64) for i in range(65)],2.25)
    last = 0
    for s,r in stations+[(end,0)]:
        if r:
            bead(at(s),at(s+1)-at(s-1),r)
        gap = s-r-last
        count = max(1,round(gap/10.8))
        for j in range(count):
            d = last+gap*(j+.5)/count
            bead(at(d),at(d+1)-at(d-1),min(5.7,gap*.48/count+.5),gap*.49/count)
        last = s+r
    return at,length

# The same cross sections drive the bust surface and the draped strand.
# Each row specifies height, half width, front offset and half depth.
sections = [
    (-456,162,23,121),(-453,174,12,132),(-444,181,7,138),
    (-403,184,5,139),(-280,193,2,141),(-125,219,0,146),
    (0,260,0,151),(130,325,9,153),(265,409,28,145),
    (354,462,47,134),(382,467,53,130),(401,460,58,129),
    (414,431,62,128),(425,360,67,127),(438,285,72,127),
    (454,231,78,128),(480,195,88,132),(517,176,99,136),
    (574,169,111,139),(625,167,120,141),(638,163,125,138),
    (642,158,130,133),(645,161,128,135),(650,161,128,135),
    (656,157,133,130),(661,147,141,122),(666,117,167,96),
    (669,59,215,48),(670,4,259,4)]
heights = [s[0] for s in sections]

def shape(z):
    i = min(len(sections)-2,max(0,bisect_right(heights,z)-1))
    a,b = sections[i:i+2]
    lo,hi = sections[max(i-1,0)],sections[min(i+2,len(sections)-1)]
    dz = b[0]-a[0]
    u = (z-a[0])/dz
    def value(j):
        da = (b[j]-lo[j])/(b[0]-lo[0])
        db = (hi[j]-a[j])/(hi[0]-a[0])
        return a[j]+(b[j]-a[j])*u*u*(3-2*u)+dz*u*(1-u)*(da*(1-u)-db*u)
    return value(1),value(2),value(3)

def surface(t,z,lift=0):
    w,f,d = shape(z)
    return V(((w+lift)*sin(t),f+d-(d+lift)*cos(t),z))

def front(x,z,lift):
    return surface(asin(x/(shape(z)[0]+lift)),z,lift)

for sign in (-1,1):
    points = [front(sign*x,z,h) for x,z,h in [
        (0,0,12),(43,60,16),(93,126,18),(153,208,24),
        (196,273,27),(231,331,30),(251,380,25),(258,410,20),
        (254,428,18)]]
    points += [surface(sign*t,z,h) for t,z,h in [
        (1.10,440,17),(1.34,452,15),(1.57,465,12),
        (1.89,471,9),(2.26,475,8),(2.68,478,8),(3.075,479,8)]]
    stations = [(23,8),(54,10),(89,13),(148,16),(187,16),(255,22),
                (305,22),(382,28),(454,21),(499,21),(548,14),(578,13),(606,11)]
    at,length = strand(points,stations,625)
    finish('Graduated strand '+str(sign))
    count = round((length-625)/10)
    step = (length-625)/count
    for i in range(count):
        d = 625+step*(i+.5)
        loop(at(d),at(d+1)-at(d-1),Z if i%2 else Y,step*.69,4.6,1.45)
    finish('Cable return '+str(sign))

clasp = surface(pi,479,8)
loop(clasp,X,Z,13,9,2.7)
bead(clasp+Z*9,X,3.7,6)
bead(clasp+Z*13+X*4,Z,2,4)
finish('Spring clasp')

# A continuous articulated centre with tiny collars and a taller pear.
centres = [(0,12,10,10),(-13,17,5,5),(-50,32,26,40),
           (-91,39,6,5),(-132,42,42,42),(-175,30,6,7),(-188,20,11,12)]
path = [front(0,z,lift) for z,lift,r,h in centres]
wire(path,2.5)
for i,(z,lift,r,h) in enumerate(centres):
    axis = (path[max(i-1,0)]-path[min(i+1,len(path)-1)]).normalized()
    if r>=25:
        axis = (Z+Y*(.24 if i==2 else 0)).normalized()
    bead(path[i],axis,r,h,z==-50)
finish('Pear and globe pendant')

for sign in (-1,1):
    offset = 11 if sign<0 else 0
    pts = [front(sign*x,z,h) for x,z,h in [
        (0,-193,20),(7,-217,16),(13,-263,15),
        (17,-308,19),(25,-384-offset,25)]]
    at,length = track(pts)
    strand(pts,[(24,6),(40,7),(55,7),(80+offset,13),(123+offset,16),(length-25,24)])
    bead(at(length),Z,5)
    finish('Tassel '+str(sign))

# Store soft contact shadows in the display's UV channel for the shared viewer.
import numpy as np
cloth = bpy.data.materials.new('TealVelvet')
cloth.use_nodes = True
bs = cloth.node_tree.nodes.get('Principled BSDF')
bs.inputs['Base Color'].default_value = (.012,.065,.063,1)
bs.inputs['Roughness'].default_value = .82
bs.inputs['Sheen Weight'].default_value = .24
n = 192
for a,b in zip(heights,heights[1:]):
    for z in np.linspace(a,b,max(2,round((b-a)/7)),endpoint=False):
        start = len(verts)
        for i in range(n):
            verts.append(surface(i*2*pi/n,z))
            if start:
                j,k = start+i,start+(i+1)%n
                faces.append((j-n,k-n,k,j))
faces.extend([tuple(reversed(range(n))),tuple(range(len(verts)-n,len(verts)))])
xyz = np.array(verts)
occlusion = np.zeros(len(verts))
for p,r in shadows:
    delta = xyz - np.array(p) - np.array([.25*r,0,-.32*r])
    ds = np.sum(delta**2,axis=1)
    occlusion += np.exp(-ds/(1.6*(r+4)**2))*1.92
obj = finish('Velvet display')
me = obj.data
me.materials[0] = cloth
uv = me.uv_layers.new(name='Contact')
values = np.column_stack((np.exp(-occlusion),np.zeros(len(occlusion))))
uv.data.foreach_set('uv',values[[l.vertex_index for l in me.loops]].astype('float32').ravel())

bpy.context.view_layer.update()
args = C.args()
if 'blend' in args:
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(args['blend']).resolve()))
C.stats()
C.export_glb(str(Path(args.get('out','3d/out/necklaces.glb')).resolve()),texcoords=True)
