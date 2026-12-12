"""Light damage at the observation bay and conformal abrasion on Omen. Blender 5.3."""
import sys,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build import *
# Sparse sample of the left brow of the installed shell, transformed to world cm in its rest pose.
pts,tris=json.loads((here/'shell-sample.json').read_text())
tree=BVHTree.FromPolygons(pts,tris)
rnd.seed(6132)
batch('Patina',(0,3700,700))
def project(x,z,gap):
    p,n,f,d=tree.ray_cast((x,2900,z),(0,1,0))
    assert p and p.y<3610 and abs((p-V((0,3700,700))).length-600)<4,(x,z,p)
    return p-Y*gap
def score(nodes,clr,layer,bias=0):
    vs=[]
    for i,((x,z,w),(xx,zz,ww)) in enumerate(zip(nodes,nodes[1:])):
        step=math.ceil(math.hypot(xx-x,zz-z)/2.9)
        for j in range(step+1):
            if i and not j: continue
            t=j/step
            w0=max(.1,(w+(ww-w)*t)/2)
            for off in (-w0,w0):
                vs.append(project(x+(xx-x)*t,z+(zz-z)*t+off+bias,layer))
    emit(vs,[(i,i+2,i+3,i+1) for i in range(0,len(vs)-2,2)],clr)
# Soft blackened trough, bright chipped lower lip and two very short exposed filaments.
path=[(-433,890,.35),(-400,926,4),(-384,947,5),(-363,958,13),(-352,975,9),(-335,981,14),(-319,993,10),(-307,1008,11),(-295,1010,5),(-274,1030,6),(-242,1043,2),(-197,1084,.25)]
score([(x,z,w*1.48) for x,z,w in path],'rail',.64)
score([(x,z-.7,w*1.25) for x,z,w in path],'steel',.91)
score(path,'black',1.24)
score([(x,z,w*.44) for x,z,w in path[2:-2]],'ink',1.47)
score([(-364,959,.2),(-355,970,1.65),(-352,974,1.25),(-340,978,.15)],'warn',1.64)
score([(-331,982,.3),(-323,989,1.26),(-320,991,.2)],'amber',1.61)
score([(-300,1009,.2),(-292,1013,.75),(-277,1027,.18)],'rust',1.64)
for nodes in [
 [(-416,928,.25),(-378,971,1.7),(-349,994,.2)],
 [(-384,926,.1),(-352,949,2.3),(-338,969,.2)],
 [(-338,1006,.16),(-309,1025,3.6),(-285,1049,.12)],
 [(-373,943,.15),(-358,952,2.1),(-336,979,.15)],
 [(-295,998,.23),(-249,1027,.98),(-223,1038,.15)],
 [(-423,889,.15),(-395,918,1.7),(-379,933,.25)]]:
    score(nodes,'steel',.78)
for i in range(68):
    x=R(-421,-232)
    z=924+(x+400)*.793+R(-36,36)
    r=R(.44,3.6)
    q=[project(x-r,z-r*.6,1.14),project(x+r*.72,z+r*.14,1.25),project(x+r*1.3,z+r*1.18,1.37)]
    if (q[1]-q[0]).cross(q[2]-q[0]).y>0:q.reverse()
    emit(q,[(0,1,2)],rnd.choice(['ink','steel','rail','ash','black']))
# A safety-glass star. Long branches follow the pane and stop before the seals.
batch('Observation',(-1880,2660,240))
y0,z0=2632,722
def glass(y,z):return V((-2033.23,y,z))
rays=[]
for i in range(12):
    a=(i+R(-.28,.28))*pi/6
    length=R(63,210)
    prev=glass(y0,z0)
    pts=[prev]
    for j in range(1,8):
        phi=a+R(-.074,.074)
        end=glass(y0+cos(phi)*length*j/7,z0+sin(phi)*length*j/7)
        if not 641<end.z<921 or not 2414<end.y<3365:break
        strip(prev,end,(8-j)*.185,'paint' if (i+j)%4 else 'glass',X)
        if j in (2,5):
            p=end+V((.03,cos(phi+.63)*length*.115,sin(phi+.63)*length*.115))
            if 640<p.z<922:strip(end,p,.54,'steel',X)
        prev=end
        pts.append(end)
    rays.append(pts)
for i in range(12):
    for j in [1,2,4]:
        a,b=rays[i],rays[i-1]
        if min(len(a),len(b))>j and (j==1 or R(0,1)>.4):
            strip(a[j],b[j],.58,'ivory' if j==1 else 'glass',X)
for i in range(23):
    p=glass(y0+R(-16,16),z0+R(-15,15))
    emit([p,p+Y*R(.2,6),p+Z*R(1,8)],[(0,1,2)],rnd.choice(['glass','ivory','steel']))
# One sprung ceramic inspection cover below the affected window, pooled dust and small shards.
soot((-1991.25,2620,495),Y*331,Z*238)
crack((-1991.1,2642,479),Y,Z,127)
box((-1990.2,2620,480),(7,211,88),'rail',0,1.7)
box((-1986,2620,480),(3,200,79),'ink',0,.8)
for z in [456,474,492,508]:
    line((-1983,2527,z),(-1983,2716,z),3,3,'steel',.25)
for i in range(4):
    y=2550+i*39
    wire([(-1983,y,510),(-1970,y+12,485),(-1966,y+24,443),(-1956,y-2,422-i*13),(-1966,y-15,409-i*14)],2.25,'rust' if i==2 else 'black')
for i in (-1,1):
    tube((-1983,2620+i*92,509),(-1963,2620+i*89,451),2,'steel')
angle=spin(-22,'Y')@spin(-4,'X')
p=V((-1966,2619,447))
box(p,(5,207,67),'tile',angle,1.6)
for j in range(7):
    box(p+angle@V((2.65,57+j*5,-3)),(.55,2.2,24),'rail',angle)
for j in range(3):
    box((-1983.8,2554+j*9,501),(2,6,2.5),'warn' if j==2 else 'ink')
for i in range(8):
    y=R(2507,2707)
    strip((-1991.2,y,512),(-1991.2,y+R(2,19),R(540,578)),R(.8,3),'ash',X)
soot((-1802,2624,1.83),X*211,Y*165)
rubble((-1920,2650,1.43),19,475,132,45,22,True)
rubble((-1948,2631,1.44),8,379,168,29,16)
for i in range(4):
    p=V((-1770+R(-83,71),2621+R(-87,90),4))
    box(p,(R(11,48),R(7,16),R(5,7)),'tile' if i%2 else 'steel',R(-40,20),.55)
# A shallow diagonal scrape beneath the rim, with a few chips along the same line of travel.
for i in range(6):
    p=V((-1594+R(-76,70),2780+R(-34,24),1.72+i*.025))
    q=p+V((R(82,259),R(20,79),0))
    strip(p,q,R(1.2,3.5),'ash' if i%2==0 else 'rail')
rubble((-1441,2828,1.45),14,381,60,18,10,True)
export('OmenAftershock','core.json',(-712,-3220,729))
