"""Decor for the Chapter 1 laboratory. Build with bpy 4.5 or Blender in background.
Pass -- PROJECT_ROOT to locate Chapter 1's shared fabrication and material definitions.
Model dimensions are centimetres. The front of the assets faces +Y in UE.
"""
from pathlib import Path
import importlib.util as ilu
import json
import math
from math import tau, sin, cos, pi
from random import Random
import sys
import bpy
from mathutils import Vector as V

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else next(p for p in HERE.parents if (p/'TimeShuttle.uproject').exists())
spec=ilu.spec_from_file_location('fabrication',ROOT/'SourceAssets/Chapter1/TemporalCalibration/NorthExit/build_north_exit.py')
fab=ilu.module_from_spec(spec)
spec.loader.exec_module(fab)
fab.ROOT=HERE
Asset,rect,ellipse=fab.Asset,fab.rect,fab.ellipse
C,A,B,K,D,S,T='TC_Ceramic','TC_Alloy','TC_Brushed','TC_Seal','TC_Graphite','TC_Slate','TC_Amber'
L,G,W='LiftLeafDark','LiftLeafGreen','LiftLeafVein'
plant_colors={
    L:dict(color_linear=(.021,.096,.048),roughness=.43,metallic=0),
    G:dict(color_linear=(.041,.182,.073),roughness=.38,metallic=0),
    W:dict(color_linear=(.158,.302,.089),roughness=.49,metallic=0)
}
colors={**fab.PALETTE,**plant_colors}
UP=V((0,0,1))
rng=Random(372)
def rounded(x0,x1,y0,y1,r,n=4):
    pts=[]
    for k,(x,y) in enumerate(((x1-r,y1-r),(x0+r,y1-r),(x0+r,y0+r),(x1-r,y0+r))):
        for i in range(n+1):
            angle=(k+i/n)*pi/2
            pts.append((x+r*cos(angle),y+r*sin(angle)))
    return pts

def frame(w,h,r,x=0,y=0,n=4):
    return rounded(x-w/2,x+w/2,y-h/2,y+h/2,r,n)

def smooth(obj):
    for f in obj.data.polygons:f.use_smooth=True
    return obj

def section(m,name,levels,material,gloss=False):
    shape=m.loft(name,[[(x,y,z) for x,y in loop] for loop,z in levels],material)
    if gloss:smooth(shape)
    return shape

def hoop(m,name,levels,material,gloss=False):
    # Closed annular cross-section, allowing a genuinely open mouth.
    n=len(levels[0][0])
    pts=[(x,y,z) for loop,z in levels for x,y in loop]
    fs=[]
    for i in range(len(levels)):
        for j in range(n):
            k=(i+1)%len(levels)
            fs.append((i*n+j,i*n+(j+1)%n,k*n+(j+1)%n,k*n+j))
    o=m.geometry(name,pts,fs,material)
    if gloss:smooth(o)
    return o

def tube(m,name,path,radii,material,n=7):
    path=list(map(V,path));sections=[]
    seed=V((1,0,0))
    for i,(p,r) in enumerate(zip(path,radii)):
        t=(path[min(i+1,len(path)-1)]-path[max(i-1,0)]).normalized()
        if abs(seed.dot(t))>.96:seed=V((0,1,0))
        seed=(seed-t*seed.dot(t)).normalized()
        b=t.cross(seed)
        sections.append([p+r*(cos(tau*k/n)*seed+sin(tau*k/n)*b) for k in range(n)])
    return smooth(m.loft(name,sections,material))

def rock(m,x,y,z,size):
    angle=rng.uniform(0,tau)
    sy=size*rng.uniform(.6,.95)
    sz=size*rng.uniform(.45,.72)
    loops=[]
    for h,k in ((-.74,.52),(-.05,1),(.67,.8),(.95,.46)):
        loop=[]
        for i in range(6):
            t=(i+rng.uniform(-.12,.12))*tau/6
            a,b=size*k*cos(t),sy*k*sin(t)
            loop.append((x+a*cos(angle)-b*sin(angle),y+a*sin(angle)+b*cos(angle),z+sz*(h+rng.uniform(-.09,.09))))
        loops.append(loop)
    smooth(m.loft('River stone',loops,rng.choices([C,K,B,S],weights=[4,3,3,3])[0]))

def planter_shell(m):
    def square(w,r=3):return frame(w,w,r)
    section(m,'Recessed foot',[(square(42),0),(square(43),.4),(square(43.4),3.7)],K)
    section(m,'Brushed reveal',[(square(43.7),1.8),(square(44.6),2.22),(square(44.6),3.41)],A)
    section(m,'Plinth',[(square(45),3.2),(square(46.8),4.1),(square(47.1),7.1)],D)
    section(m,'Base line',[(square(47.18),6.5),(square(47.38),6.73),(square(47.45),7.56)],B)
    section(m,'Slip-cast body',[(square(47.12),7.5),(square(47.89),7.94),
            (square(51.44,3.8),43.36),(square(51.28,3.8),43.6)],C)
    section(m,'Top inlay',[(square(51.17,3.7),43.53),(square(51.14,3.7),44.38)],D)
    hoop(m,'Porcelain rim',[(square(51.4,3.8),44.2),(square(51.96,4),44.49),
         (square(52.28,4),47.51),(square(52.06,4),47.89),
         (square(51.53,3.8),48.06),(square(47.95,2.7),48.06),
         (square(47.58,2.5),47.75),(square(47.58,2.5),44.2)],C)
    hoop(m,'Liner return',[(square(47.78,2.55),44.03),(square(47.78,2.55),47.31),
          (square(46.42,2.34),47.31),(square(46.35,2.34),44.03)],D)
    section(m,'Planting medium',[(square(47.69),43.8),(square(47.69),45.55)],K)
    # A nearly flush liquid-level window. Rake the inlay with the vessel wall.
    def window(name,outline,y0,y1,mat):
        obj=m.prism(name,outline,y0,y1,mat,.053)
        for v in obj.data.vertices:v.co.y-=.05*(v.co.z-.08)
    window('Service sleeve',frame(4.14,18,1.4,-15.9,20),23.71,24.21,B)
    window('Reservoir window',frame(2.7,16.7,.95,-15.9,20),24.16,24.39,K)
    window('Float',frame(.97,6.45,.37,-15.7,16.47),24.38,24.45,T)
    for z in [14,17,20,23,26]:
        window('Etched level',rect(-16.96,-16.43,z,z+.24),24.31,24.48,A)
    for i in range(11):
        for j in range(11):
            x,y=(i-5)*4.02+rng.uniform(-.74,.74),(j-5)*4.02+rng.uniform(-.74,.74)
            if x*x+y*y<36:continue
            rock(m,x,y,45.72+rng.uniform(-.22,.39),rng.uniform(1.92,2.67))
    for _ in range(28):
        a=rng.uniform(0,tau);r=rng.uniform(4,11)
        rock(m,r*cos(a),r*sin(a),46.25,rng.uniform(1.25,1.83))

def blade(m,origin,degrees,height,reach,lift,drop,width,twist,pigment,split=False):
    a=math.radians(degrees)
    R=V((cos(a),sin(a),0)); E=V((-sin(a),cos(a),0))
    base=V((origin[0],origin[1],45.03))
    neck=base+R*(reach*.36)+UP*(height-base.z)
    bend=rng.uniform(-2.8,2.8)
    path=[base+(neck-base)*t+R*(reach*.105*sin(t*pi)*-1)+E*(bend*.44*sin(pi*t)) for t in (0,.16,.39,.67,.88,1)]
    tube(m,'Sheathing petiole',path,[1.13,.94,.77,.58,.50,.41],G if pigment==L else W)
    tube(m,'Stalk sheath',path[:3],[1.22,1.04,.68],L)
    length=reach*.64
    roll=math.radians(twist)
    wave=rng.uniform(0,tau)
    sign=rng.choice([-1,1])
    def center(t):
        return neck+R*(length*(.24*t+.76*t**1.31))+E*(bend*sin(t*pi*.94))+UP*(lift*t-drop*t**2.43)
    def axes(t):
        t1=max(0,t-.005);t2=min(1,t+.005)
        along=(center(t2)-center(t1)).normalized()
        n=along.cross(E).normalized()
        bank=roll*(.22+1.09*t)+.13*sin(t*pi*1.45+wave)
        return along,E*cos(bank)+n*sin(bank),n*cos(bank)-E*sin(bank)
    def lamina(t,s):
        shape=(max(.004,sin(pi*t))**.57)*(.966+.071*t)
        along,axis,n=axes(t)
        half=width*.5*shape
        wobble=1+.037*sin(t*4*pi+wave+s*.84)+.016*sin(t*13*pi+wave)
        if split and s*sign>.1:
            # Age tears recede toward the midrib at the outer edge.
            for index,strength in ((.46,.46),(.73,.29)):
                wobble-=strength*max(0,1-abs(t-index)/.018)*abs(s)**2
        b=half*(.211*abs(s)-.32*s*s+.07*s*sin(2.9*pi*t+wave))
        b+=abs(s)**2*shape*(.45*sin(5*pi*t+wave+s)+.27*sin(11*pi*t+wave+s))
        return center(t)+axis*(s*half*wobble)+n*b+along*(s*s*.112*half)
    steps=[i/16 for i in range(17)]
    if split:steps=sorted(steps+[.442,.46,.478,.712,.73,.748])
    spans=[-1,-.81,-.52,-.26,-.05,0,.05,.26,.52,.81,1]
    points=[]
    for h in [-.032,.032]:
        for t in steps:
            n=axes(t)[2]
            for s in spans:
                points.append(lamina(t,s)+n*h)
    faces=[]
    N=len(spans); M=len(steps); total=N*M
    for i in range(M-1):
        for j in range(N-1):
            p=i*N+j
            f=(p,p+1,p+N+1,p+N)
            faces.extend([f,tuple(total+v for v in f)])
    path=list(range(N))+[N*k-1 for k in range(2,M+1)]+list(range(total-2,total-N-1,-1))+[i*N for i in range(M-2,0,-1)]
    for p,q in zip(path,path[1:]+path[:1]):faces.append((p,q,q+total,p+total))
    obj=m.geometry('Waxed lamina',points,faces,pigment)
    for f in list(obj.data.polygons)[:2*(M-1)*(N-1)]:f.use_smooth=True
    rail=[i/16 for i in range(17)]
    tube(m,'Midrib',[center(t)+axes(t)[2]*.023 for t in rail],[.329*(1-t)**1.38+.043 for t in rail],W,6)
    # Follow the actual grid rather than the continuous profile, including the
    # offsets of the split margins, so each lateral vein rests on the leaf.
    def surface(t,s):
        import bisect
        i=max(0,min(M-2,bisect.bisect_right(steps,t)-1))
        j=max(0,min(N-2,bisect.bisect_right(spans,s)-1))
        u=(t-steps[i])/(steps[i+1]-steps[i])
        v=(s-spans[j])/(spans[j+1]-spans[j])
        p=i*N+j
        a=points[p].lerp(points[p+1],v)
        b=points[p+N].lerp(points[p+N+1],v)
        return a.lerp(b,u)
    for side in [-1,1]:
        for i in range(7):
            t0=.089+i*.105+(side+1)*.016
            samples=[.035,.26,.52,.81,.89]
            def line(s):
                t=t0+(.116*s+.031*s*s)*(1.11-.43*t0)
                return surface(t,s*side)+axes(t)[2]*.028
            tube(m,'Secondary vein',[line(f) for f in samples],[.11,.098,.081,.059,.028],G if pigment==L else W,4)

def planter():
    m=Asset('SM_LiftPlanter')
    planter_shell(m)
    # The crown is made of three fans with upright, unfurling leaves and older curved leaves.
    for settings in [
        ((-.8,.4),141,101,19,51,8,19,34,G),
        ((.6,.2),-22,93,29,54,16,20,-21,L,True),
        ((1.5,-1),62,82,29,61,24,18,15,G),
        ((-.5,-1.3),-124,82,31,51,15,19,-16,L),
        ((-5,-.2),184,75,36,49,22,17,-49,G,True),
        ((-6,1),134,69,34,46,26,17,24,L),
        ((-5,2),96,66,35,39,28,16,36,G),
        ((5,1),17,76,35,55,25,20,-13,G,True),
        ((6,1),59,68,33,39,27,16,11,L),
        ((6,-2),-65,68,35,43,26,18,-31,G),
        ((1,-4),-99,66,36,39,30,15,26,L),
        ((-3,4),118,62,33,32,26,14,-13,L,True),
        ((3,5),72,60,30,30,24,13,-26,G)
    ]:blade(m,*settings)
    return m

def bin_prop():
    m=Asset('SM_LiftBin')
    section(m,'Rubber pad',[(frame(35.6,33.8,3),0),(frame(36.1,34.1,3),2.5)],K)
    section(m,'Kick rail',[(frame(37.2,35.5,3.5),1.87),(frame(39,37,3.74),3.31),
            (frame(39,37,3.74),5.15),(frame(38.36,36.4,3.52),5.47)],D)
    section(m,'Reveal',[(frame(38.6,36.2,3.46),4.71),(frame(39.08,36.9,3.51),5.3)],A)
    # Folded steel skin and two separate liners, right through to the bottom.
    def incline(o):
        for v in o.data.vertices:v.co.z+=v.co.y*.225
        o.data.update()
        return o
    def levels(name,profiles,material):
        o=hoop(m,name,profiles,material)
        for v in o.data.vertices:
            if v.co.z>.54:v.co.z+=v.co.y*.225
        o.data.update()
    levels('Stainless envelope',[(frame(39.31,37.26,3.83),5.41),
           (frame(39.71,37.66,3.98),5.73),(frame(39.71,37.66,3.98),71.23),
           (frame(39.31,37.26,3.83),71.43),(frame(37.4,35,3.2),71.43),
           (frame(37.4,35,3.2),5.40)],B)
    levels('Lid gasket',[(frame(39.34,37.35,3.86),71.28),(frame(39.34,37.35,3.86),72.19),
           (frame(37.25,35.5,3.62),72.19),(frame(37.25,35.5,3.62),71.28)],K)
    levels('Lid skirt',[(frame(39.33,37.4,3.83),72.09),(frame(40,38,4),72.44),
           (frame(40,38,4),74.58),(frame(39.8,37.8,3.94),74.96),
           (frame(36.66,34.8,3.4),74.96),(frame(36.66,34.8,3.4),72.09)],A)
    circles=lambda r:ellipse(9.1,.5,r,r,32)
    aperture1=circles(6.4)
    aperture2=frame(13.62,23.2,3.29,-9.1,.5,n=6)
    # Triangulate a single lid with two true apertures before tilting the deck.
    lid=m.perforated('Sloping deck',frame(39.8,37.8,3.94),[aperture1,aperture2],74.86,75.18,S,.045)
    for v in lid.data.vertices:
        y=v.co.z;z=-v.co.y-.225*y
        v.co.y=-y;v.co.z=z
    lid.data.update()
    # Ensure the lip and the vertical faces of both holes point outwards.
    import bmesh
    bm=bmesh.new();bm.from_mesh(lid.data)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(lid.data);bm.free()
    for s in [1,-1]:
        x=s*9
        outer=frame(17.97,34.4,2.7,x,0)
        inner=frame(17.01,33.32,2.31,x,0)
        levels('Collection liner',[(outer,6),(outer,73.52),(inner,73.52),(inner,6)],K)
        section(m,'Liner floor',[(outer,5.16),(outer,6.13)],K)
        def hole(d):
            return circles(6.42+d) if s==1 else frame(13.65+d*2,23.22+d*2,3.4+d,-9.1,.5,n=6)
        incline(hoop(m,'Rolled aperture',[(hole(-.27),71.89),(hole(-.29),75.31),
            (hole(-.13),75.57),(hole(.45),75.57),(hole(.52),75.34),(hole(.52),75.17),
            (hole(.02),75.14),(hole(.02),71.89)],D))
        incline(hoop(m,'Sorting colour',[(hole(.69),75.14),(hole(.69),75.26),
            (hole(1.33),75.26),(hole(1.33),75.14)],T if s==1 else C))
        # Powder coated icon inserts on the front. Same colour code as each aperture.
        m.prism('Icon pocket',frame(13.46,15.73,2.14,x,54.5),18.72,18.99,D,.08)
        m.prism('Badge',frame(12.49,14.72,1.79,x,54.5),18.96,19.16,K,.05)
        m.prism('Stream marker',frame(9.66,.95,.44,x,48.72),19.14,19.23,T if s==1 else C)
        def symbol(p):
            m.prism('Pictogram',[(x+i,55.6+j) for i,j in p],19.13,19.22,C)
        if s==1:
            for i in range(3):
                a=i*tau/3
                arrow=[(.5*u+.866*v,4.65-.866*u+.5*v) for u,v in
                       [(1.04,-.66),(4.69,-.66),(4.69,-1.56),(7.26,0),
                        (4.69,1.56),(4.69,.66),(1.04,.66)]]
                symbol([(p*cos(a)-q*sin(a),p*sin(a)+q*cos(a)) for p,q in arrow])
        else:
            symbol([(-3.11,2.53),(-1.37,2.53),(-1.11,3.39),(1.11,3.39),(1.37,2.53),
                    (3.11,2.53),(3.11,1.58),(-3.11,1.58)])
            symbol([(-2.61,1.01),(2.61,1.01),(2.01,-3.21),(-2.01,-3.21)])
            for off in [-1,0,1]:
                m.prism('Recessed marks',rect(x+off-.22,x+off+.22,53.21,55.84),19.2,19.27,K)
        x=s*11.7
        m.prism('Hinge foot',frame(6.5,4,.66,x,73.4),-19.35,-18.63,B,.17)
        m.loft('Pivot',[[ (u,-18.88+1.05*cos(i*tau/12),76.2+1.06*sin(i*tau/12))
                for i in range(12)] for u in (x-3.07,x+3.07)],D,.09)
    m.prism('Lock recess',ellipse(0,63.5,1.19,1.19,22),18.81,19.05,D,.05)
    m.prism('Lock',ellipse(0,63.5,.89,.89,20),19.02,19.16,A,.04)
    m.prism('Key slot',rect(-.12,.12,62.97,64.03),19.14,19.23,K)
    for x in [-13,13]:
        m.prism('Door lip',frame(3.12,.64,.27,x,9.07),18.81,18.91,A)
    return m

def combine(m):
    """One object per slot reduces import overhead. Never rescale the local pivot."""
    groups={}
    for o in m.objects:groups.setdefault(o.data.materials[0].name,[]).append(o)
    merged=[]
    for slot,obs in sorted(groups.items()):
        bpy.ops.object.select_all(action='DESELECT')
        for o in obs:o.select_set(True)
        bpy.context.view_layer.objects.active=obs[0]
        if len(obs)>1:bpy.ops.object.join()
        obs[0].name=m.name+'_'+slot
        merged.append(obs[0])
    m.objects=merged

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for key,data in colors.items():
        mat=bpy.data.materials.new(key)
        mat.diffuse_color=(*data['color_linear'],1)
        mat.metallic=data['metallic']
        mat.roughness=data['roughness']
        fab.MATERIALS[key]=mat
    result={}
    for m in (bin_prop(),planter()):
        combine(m)
        info=m.export()
        info['fbx']=m.name+'.fbx'
        info['footprint_cm']=[52.28,52.28,48.06] if m.name=='SM_LiftPlanter' else [40,39.2,79.4224]
        info['radial_extent_cm']=round(max((v.co.x**2+v.co.y**2)**.5*100 for o in m.objects for v in o.data.vertices),3)
        result[m.name]=info
    slots={s:('/Game/Environment/LabR17/Lifts/MI_' if s in plant_colors else '/Game/Environment/Chapter1/TemporalCalibration/Materials/MI_')+s
           for s in sorted({s for m in result.values() for s in m['slots']})}
    manifest={'models':result,'material_slots':slots,'custom_materials':plant_colors}
    (HERE/'decor.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(manifest))

if __name__=='__main__':
    main()
