"""Graduated ribbed gold necklace. Estimated scale, clasp and back from a single front view.
blender -b -P 3d/models/necklaces.py -- --out 3d/out/necklaces.glb --blend Necklace.blend
"""
import sys
from pathlib import Path
from math import pi, cos, sin, sqrt
from bisect import bisect_right
import bpy
from mathutils import Vector as V
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import common as C

C.reset()
gold = C.material('GoldPearl')
verts, faces = [], []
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
    h = h or r
    ribs = max(4,round(h*.77)) if r>=7 else 0
    prof = []
    steps = ribs*4 if ribs else 8
    for i in range(steps+1):
        t = -.988+1.976*i/steps
        width = r*sqrt(1-t*t)
        if pear:
            width *= (.91-.51*t)
        if ribs:
            width -= min(.48,.035*r)*(.5+.5*cos(2*pi*i/4))
        prof.append((t*h,max(.45,width)))
    turn(p,a,prof,40 if r>=19 else 24 if ribs else 12,.007 if ribs else 0)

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
        count = max(1,round(gap/9))
        for j in range(count):
            d = last+gap*(j+.5)/count
            bead(at(d),at(d+1)-at(d-1),min(6.6,gap*.55/count+1),gap*.54/count)
        last = s+r
    return at,length

for sign in (-1,1):
    points = [(sign*x,y,z) for x,y,z in [(0,0,0),(85,10,108),(173,33,225),
              (250,70,345),(295,126,449),(280,198,493),(205,258,510),(97,287,516),(15,292,518)]]
    stations = [(22,8),(55,10),(92,13),(150,16),(190,16),(262,22),(313,22),
                (390,28),(461,21),(505,21),(550,14),(583,13),(614,11)]
    at,length = strand(points,stations,630)
    finish('Graduated strand '+str(sign))
    count = round((length-630)/10)
    step = (length-630)/count
    for i in range(count):
        d = 630+step*(i+.5)
        loop(at(d),at(d+1)-at(d-1),Z if i%2 else Y,step*.72,4.65,1.55)
    finish('Cable return '+str(sign))

loop(V((0,292,518)),X,Z,14,10,3.0)
bead(V((2,292,528)),X,4,7)
bead(V((6,292,533)),Z,2.5,4)
finish('Spring clasp')
wire([V((0,0,0)),V((0,0,-195))],3)
for z,r,h in [(0,10,10),(-46,25,37),(-125,41,41),(-178,12,12)]:
    bead(V((0,0,z)),Z,r,h,z==-46)
finish('Pear and globe pendant')
for sign in (-1,1):
    offset = 10 if sign<0 else 0
    pts = [(0,0,-185),(sign*7,sign*2,-212),(sign*14,sign*3,-263),
           (sign*18,sign*5,-305),(sign*26,sign*6,-379-offset)]
    at,length = track(pts)
    strand(pts,[(25,6),(41,7),(58,7),(83+offset,13),(127+offset,16),(length-25,24)])
    bead(at(length),Z,5)
    finish('Tassel '+str(sign))

bpy.context.view_layer.update()
args = C.args()
if 'blend' in args:
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(args['blend']).resolve()))
C.stats()
C.export_glb(str(Path(args.get('out','3d/out/necklaces.glb')).resolve()))
