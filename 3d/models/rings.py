"""KHRI-0071, a three-finish bypass ring. Approximate geometry from a single view.
Blender 5.x -b --factory-startup -P 3d/models/rings.py -- --out 3d/out/rings.glb
Optional --blend <file> preserves separately editable components.
"""
import sys
from pathlib import Path
from math import pi, radians, cos, sin, sqrt, copysign
import bpy
import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import common as C

C.reset()
# Design in a front elevation, with depth along -Y.
U = Vector((.81,.409,.42)).normalized()
V = Vector((-.103,-.604,.791))
V = (V - U * U.dot(V)).normalized()
axis = V.cross(U).normalized()

def mesh(name, pts, faces, metal):
    data = bpy.data.meshes.new(name)
    data.from_pydata(pts, [], faces)
    data.update()
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    ob = C.mesh_object(name,bm,metal)
    bpy.data.meshes.remove(data)
    return ob

def bridge(faces, start, n):
    for i in range(n):
        a,b = start+i,start+(i+1)%n
        faces.append((a,b,b+n,a+n))

def shank():
    """Loft a flared, nearly flat ribbon into a softer comfort-fit band."""
    pts,faces = [],[]
    left,right = shoulder_edges()
    steps,n = 360,56
    for i in range(steps):
        a = 2*pi*i/steps
        t = (a+pi)%(2*pi)-pi
        radial = V*cos(a)+U*sin(a)
        shoulder = cos((t+.69)*1.66)**2 if -1.63<t<.25 else 0
        crest = cos((t-.17)*1.85)**2 if -.67<t<1.0 else 0
        side = sin(a)**2
        w = 2.02 + .36*side + .47*shoulder - .26*crest
        # Interpolate into the original section before reaching the palm.
        u = max(0,min(1,(t+1.37)/1.47))
        blend = min(1,u/.36,(1-u)/.23)
        blend = blend*blend*(3-2*blend)
        if blend:
            index = u*(len(left)-1)
            k = int(index)
            l = left[k].lerp(left[k+1],index-k)
            r = right[k].lerp(right[k+1],index-k)
        thick = 1.52 + .36*side + .23*shoulder - .46*crest
        for j in range(n):
            b = j*2*pi/n
            x = copysign(abs(cos(b))**.38,cos(b))
            y = copysign(abs(sin(b))**.39,sin(b))
            dome = (.105+.065*side)*(1-y*y)*max(x,0)
            point = radial*(8.45+thick*(1+x)/2+dome)+axis*(w*y-.25*shoulder)
            if blend:
                target = l.lerp(r,(1-y)/2)
                target += radial*(.31*(1-y*y)+.12)
                target = target.lerp(radial*max(9.93,target.dot(radial))+axis*target.dot(axis),.52)
                factor = blend*((.5+.5*x)**1.8)
                point = point.lerp(target,factor)
            pts.append(point)
        bridge(faces,i*n,n)
    return mesh('Tapered comfort band',pts,[tuple(v%len(pts) for v in f) for f in faces],'GoldMirror')

def shoulder_edges():
    # Elevation profiles for the two edges of the polished petal.
    # The third coordinate is the estimated depth from the centre of the bore.
    controls = [
        ((399,492,92),(460,534,140)),
        ((400,461,101),(466,510,155)),
        ((407,430,112),(477,490,177)),
        ((418,390,116),(510,466,183)),
        ((441,361,119),(543,431,184)),
        ((478,340,119),(575,398,179)),
        ((521,330,119),(604,373,166)),
        ((563,328,110),(606,342,142)),
        ((592,328,115),(600,333,127))]
    def edge(k):
        return C.catmull_rom([Vector(((x-588)/20,-d/20,(475-y)/20))
                              for x,y,d in (v[k] for v in controls)],10)
    return edge(0),edge(1)

# Cubic profiles taken from the outer edge of each leaf in the reference.
def outline(segments):
    out=[]
    for a,b,c,d in segments:
        a,b,c,d = map(Vector,(a,b,c,d))
        for i in range(20):
            t=i/20
            pt=a*(1-t)**3 + b*(3*t*(1-t)**2) + c*(3*t*t*(1-t)) + d*t**3
            out.append(Vector(((pt.x-588)/19.55,(475-pt.y)/19.35)))
    return out

satin = outline([
    ((481,248),(516,221),(608,205),(654,224)),
    ((654,224),(681,234),(700,266),(706,286)),
    ((706,286),(711,300),(635,314),(601,315)),
    ((601,315),(555,317),(468,261),(481,248))])
pave = outline([
    ((631,448),(621,428),(590,379),(606,349)),
    ((606,349),(622,317),(696,293),(724,307)),
    ((724,307),(745,319),(774,357),(768,373)),
    ((768,373),(762,395),(690,411),(631,448))])

def surface(p, white):
    x,z=p
    depth = 6.76 + .10*x - (z-8.3)*(.81 if white else 1.12)
    return Vector((x,-depth,z))

def leaf(name, contour, white):
    middle = sum(contour,Vector((0,0)))/len(contour)
    normal = Vector((-.1,-1,.81 if white else 1.12)).normalized()
    thickness = 1.37 if white else 1.87
    rings = [(.04,-thickness),(.9,-thickness),(.975,-thickness+.055),
             (.997,-thickness+.14),(1,-thickness+.25),(1,-.15),(.988,-.04),(.964,0)]
    for j in range(1,16):
        r=.964*(1-j/16)
        rings.append((r,(.015 if white else .18)*(1-(r/.964)**2)))
    pts,faces=[],[]
    n=len(contour)
    for i,(r,h) in enumerate(rings):
        if i:
            bridge(faces,(i-1)*n,n)
        pts.extend(surface(middle+(p-middle)*r,white)+h*normal for p in contour)
    faces.extend([tuple(range(n)),tuple(range(len(pts)-n,len(pts)))])
    ob=mesh(name,pts,faces,'GoldMirror')
    if not white:
        ob.data.materials.append(C.material('GoldSatin'))
        for f in ob.data.polygons:
            if min(f.vertices)>=7*n:
                f.material_index=1
        return
    ob.data.materials.append(C.material('Platinum'))
    for face in ob.data.polygons:
        if min(face.vertices)>=7*n:
            face.material_index=1
    # Two tapered shoulders join the setting to the band under the stone bed.
    for index,(a,r) in enumerate([(.33,.4),(.64,.67)]):
        start=(V*cos(a)+U*sin(a))*9.44
        end=surface(middle+(Vector((6.45,5.45))-middle)*r,True)-normal*.80
        C.tube('Gallery bridge %d'%index,[start,start.lerp(end,.54),end],.76,'GoldMirror',5,radii=[1.5,1.05,1.14])
    C.tube('White metal bezel',[surface(p,True)+normal*.062 for p in contour],.115,'Platinum',3,True)
    # Lay out a staggered array in physical surface coordinates, leaving a clear edge.
    ex=Vector((1,-.1,0)).normalized()
    ez=normal.cross(ex)
    origin=surface(middle,True)
    def project(p):
        v=surface(p,True)-origin
        return Vector((v.dot(ex),v.dot(ez)))
    boundary=[project(p) for p in contour]
    def inside(p):
        crossings = 0
        for a,b in zip(boundary,boundary[1:]+boundary[:1]):
            edge=b-a
            u = max(0,min(1,(p-a).dot(edge)/edge.length_squared))
            if (p-a-u*edge).length < .454:
                return False
            if (a.y>p.y)!=(b.y>p.y) and p.x < a.x+(p.y-a.y)*edge.x/edge.y:
                crossings += 1
        return crossings%2 == 1
    stones,beads=[],[]
    spacing=.735
    for j in range(-9,10):
        for i in range(-9,10):
            dx=(i+.5*(j%2))*spacing
            dy=j*.8660254*spacing
            p=Vector((dx*.924-dy*.3827,dx*.3827+dy*.924))
            if not inside(p):
                continue
            pos=origin+ex*p.x+ez*p.y
            # Alternating azimuth and small changes of tilt break up repeated highlights.
            stone_normal = (normal+.065*sin(i*76+j*11)*ex+.071*cos(i*31-j*65)*ez).normalized()
            center = pos+normal*.073
            stone = C.stone_at('Pave',.672,center,stone_normal,'MeleeLeaf')
            rotation = Matrix.Rotation((i*1.31+j*1.73),4,stone_normal)
            stone.data.transform(Matrix.Translation(center) @ rotation @ Matrix.Translation(-center))
            stones.append(stone)
            for s in [-1,1]:
                offset=ex*(.341-s*.082)+ez*(.141+s*.197)
                beads.append(C.sphere('Grain',pos+offset+normal*.062,.093,'Platinum',8))
    print('PAVE COUNT',len(stones))
    C.join(stones,'Round brilliant accents')
    C.join(beads,'Shared bead settings')

shank()
leaf('Brushed gold leaf',satin,False)
leaf('Pave leaf',pave,True)
for name,color,roughness in [('Platinum',(.33,.29,.25,1),.36),('GoldSatin',(1,.59,.18,1),.55),('GoldMirror',(1,.61,.17,1),.115)]:
    shader=bpy.data.materials[name].node_tree.nodes.get('Principled BSDF')
    for key,value in [('Base Color',color),('Roughness',roughness),('Metallic',1),('Transmission Weight',0)]:
        shader.inputs[key].default_value=value
orient=Matrix.Rotation(radians(30),4,'Z') @ Matrix.Rotation(radians(-19.9),4,'X')
for ob in bpy.context.scene.objects:
    ob.matrix_world=orient @ ob.matrix_world
bpy.context.view_layer.update()
args=C.args()
if 'blend' in args:
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(args['blend']).resolve()))
C.stats()
C.export_glb(str(Path(args.get('out','3d/out/rings.glb')).resolve()))
