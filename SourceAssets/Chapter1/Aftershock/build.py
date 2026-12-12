"""Rebuild the lab's additive set dressing with Blender 5.3 -b -P build.py.
World coordinates and sockets are in UE centimetres. Each collection exports as one mesh.
"""
import bpy, bmesh, json, random, struct, zlib, math, hashlib, sys
from pathlib import Path
from mathutils import Vector as V, Matrix
from math import pi, sin, cos, radians, atan2
import numpy as np

here=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=.01
bpy.context.preferences.filepaths.save_version=0
rnd=random.Random(3409)
R=rnd.uniform
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
I=Matrix.Identity(3)
def spin(angle,axis='Z'):
    return Matrix.Rotation(radians(angle),3,axis)
# Each tile has a different surface finish. The lighting masks share the base UVs.
# (colour, microsurface roughness, metalness, emission colour)
swatches={
 'ink':('151c22',.54,.21,''),'rail':('354451',.31,.78,''),
 'steel':('9cacb0',.32,.85,''),'ivory':('d4d9d5',.45,.09,''),
 'porcelain':('f1eee4',.32,.03,''),'teal':('176974',.49,.07,''),
 'orange':('ea5422',.42,.13,''),'rust':('9a301d',.68,.23,''),
 'canvas':('658087',.89,0,''),'vinyl':('20545c',.57,.06,''),
 'black':('10161a',.84,0,''),'ash':('555353',.97,0,''),
 'stone':('979087',.88,0,''),'tile':('bcbab1',.76,.02,''),
 'paper':('f1edd6',.92,0,''),'glass':('80a9b2',.11,.68,''),
 'amber':('fe7622',.34,0,'fa4808'),'cold':('dcffff',.25,0,'b9f9ff'),
 'trace':('65dded',.33,.12,'317c87'),'warn':('f68334',.52,.02,'b34c13'),
 'white':('f9fafa',.31,0,'8aaba9'),'screen':('143741',.16,.12,'0b1f24'),
 'paint':('c2d2ce',.6,.04,''),'ember':('fc531c',.4,.04,'ff3a03'),
 'wine':('712c21',.58,.14,''),'sand':('c1b49a',.95,0,''),
 'clay':('827873',.97,0,''),'shell':('e8c28d',.47,.1,''),
 'fabric':('d4d5c6',.98,0,''),'rubber':('222c2f',.9,.03,''),
 'blue':('436478',.38,.22,''),'led':('fffbe2',.28,0,'ffdeac')}
def rgb(s):return np.array(list(bytes.fromhex(s or '000000')))
def png(path,array):
    h,w,d=array.shape
    def chunk(k,data):return struct.pack('>I',len(data))+k+data+struct.pack('>I',zlib.crc32(k+data)&0xffffffff)
    raw=b''.join(b'\0'+line.tobytes() for line in array.clip(0,255).astype('uint8'))
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6 if d==4 else 2,0,0,0))+chunk(b'IDAT',zlib.compress(raw,9))+chunk(b'IEND',b''))
def grain(size,step,rng):
    a=rng.standard_normal((math.ceil(size/step)+1,)*2)
    u=np.arange(size)/step
    ix=u.astype(int)
    f=u-ix
    b=a[:,ix]*(1-f)+a[:,ix+1]*f
    return b[ix,:]*(1-f[:,None])+b[ix+1,:]*f[:,None]
def textures():
    g=np.random.default_rng(510)
    s=256
    C,ORM,N,E=[np.zeros((4*s,8*s,3)) for i in range(4)]
    for i,(key,(c,rough,metal,emit)) in enumerate(swatches.items()):
        x,y=i%8*s,i//8*s
        t=np.s_[y:y+s,x:x+s,:]
        v=grain(s,32,g)*.33+grain(s,6,g)*.33+grain(s,2,g)*.24+grain(s,1,g)*.42
        fabric=key in ('canvas','fabric','vinyl','sand')
        if fabric:
            yy,xx=np.indices((s,s))
            v+=np.sin(xx*pi*.55)*np.cos(yy*pi*.53)*1.2
        if metal>.5:v+=g.normal(size=(s,1))*.52
        weather=rough>.7 or key in ('rust','orange','ink','rail')
        C[t]=rgb(c)*(1+v[:,:,None]*(.094 if weather else .024))
        ORM[t]=np.stack((246+v*6,rough*255+v*11,metal*255+v*2),axis=-1)
        dy,dx=np.gradient(v)
        k=15 if weather else 3
        N[t]=np.stack((128-k*dx,128+k*dy,np.ones_like(dx)*254),axis=-1)
        E[t]=rgb(emit)
    for k,v in [('BaseColor',C),('ORM',ORM),('Normal',N),('Emissive',E)]:png(here/('T_TSAftershock_'+k+'.png'),v)
    # Soft-edged, streaked impact dust from a central spall. Opacity varies independently of albedo.
    s=512
    yy,xx=np.indices((s,s))/255.5-1
    a=np.arctan2(yy,xx)
    d=np.hypot(xx,yy)
    warp=sum(np.sin(a*k+R(-pi,pi))*.04 for k in (5,8,13,23,41))
    v=grain(s,64,g)*.09+grain(s,16,g)*.081+grain(s,4,g)*.065+grain(s,1,g)*.092
    falloff=np.clip((.97-d)/.28,0,1)
    alpha=falloff*np.clip(1.2-d*1.57+warp+v+np.maximum(0,np.sin(86*a+warp*4))**10*.16,0,1)
    png(here/'T_TSAftershock_Residue.png',np.stack((21+v*10,19+v*9,18+v*8,alpha*211),axis=-1))
if __name__=='__main__':textures()
groups={}
def batch(name,pivot):
    global group
    group=name
    groups[name]=[V(pivot),[],[],[],[]]
def emit(pts,faces,c,bev=0):
    pivot,vs,fs,cs,bs=groups[group]
    n=len(vs)
    vs.extend([V(pt)-pivot for pt in pts])
    fs.extend([tuple(n+i for i in f) for f in faces])
    cs.extend([c]*len(faces))
    if bev:bs.append((n,len(vs),bev))
def box(p,d,c,angle=0,bev=0):
    m=spin(angle) if isinstance(angle,(int,float)) else angle
    a,b,h=V(d)*.5
    pts=[V(p)+m@V((i,j,k)) for k in (-h,h) for i,j in ((-a,-b),(a,-b),(a,b),(-a,b))]
    emit(pts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],c,min(bev,min(d)*.42))
def line(p,q,width,height,c,bev=0):
    p,q=V(p),V(q)
    m=(q-p).to_track_quat('X','Z').to_matrix()
    box((p+q)/2,((q-p).length,width,height),c,m,bev)
def tube(p,q,r,c,n=10,r2=None):
    p,q=V(p),V(q)
    w=(q-p).normalized()
    a=w.cross(X if abs(w.x)<.85 else Y).normalized()
    b=w.cross(a)
    pts=[v+rad*(a*cos(i*2*pi/n)+b*sin(i*2*pi/n)) for v,rad in ((p,r),(q,r if r2==None else r2)) for i in range(n)]
    emit(pts,[tuple(reversed(range(n))),tuple(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],c)
def wire(points,r,c='rubber',samples=5):
    pts=list(map(V,points))
    path=[]
    for i,(p,q) in enumerate(zip(pts,pts[1:])):
        a,b=pts[max(0,i-1)],pts[min(len(pts)-1,i+2)]
        for k in range(samples):
            t=k/samples
            path.append(p+((q-a)*t+(2*a-5*p+4*q-b)*t*t+(3*(p-q)+b-a)*t**3)*.5)
    path.append(pts[-1])
    vs=[]
    for j,p in enumerate(path):
        w=(path[min(j+1,len(path)-1)]-path[max(0,j-1)]).normalized()
        if j==0:a=w.cross(X if abs(w.x)<.8 else Y).normalized()
        a=(a-w*a.dot(w)).normalized()
        b=w.cross(a)
        for i in range(8):vs.append(p+r*(a*cos(i*pi/4)+b*sin(i*pi/4)))
    emit(vs,[(j+i,j+(i+1)%8,j+8+(i+1)%8,j+8+i) for j in range(0,len(vs)-8,8) for i in range(8)],c)
def strip(p,q,w,c,normal=Z):
    a,b=V(p),V(q)
    h=V(normal).cross(b-a).normalized()*w*.5
    emit([a-h,b-h,b+h,a+h],[(0,1,2,3)],c)
def arc(p,r,width,a,b,c,s=4):
    count=math.ceil(abs(b-a)/s)
    vs=[V(p)+V((cos(t)*rr,sin(t)*rr,0)) for t in [radians(a+(b-a)*i/count) for i in range(count+1)] for rr in (r-width/2,r+width/2)]
    emit(vs,[(i,i+1,i+3,i+2) for i in range(0,count*2,2)],c)
def soot(p,u,v):
    p,u,v=V(p),V(u),V(v)
    emit([p-u-v,p+u-v,p+u+v,p-u+v],[(0,1,2,3)],'Residue')
def label(p,text,size,c,right=-X,up=Z):
    data=bpy.data.curves.new('Lettering','FONT')
    data.body=text
    data.size=size
    data.align_x='CENTER';data.align_y='CENTER'
    data.space_character=1.09
    data.resolution_u=3
    ob=bpy.data.objects.new('Mark',data)
    scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    mesh=ob.to_mesh()
    emit([V(p)+v.co.x*right+v.co.y*up for v in mesh.vertices],[list(reversed(f.vertices)) for f in mesh.polygons],c)
    ob.to_mesh_clear()
    bpy.data.objects.remove(ob,do_unlink=True)
    bpy.data.curves.remove(data)
def rubble(p,angle,distance,width,count,maxsize,glass=False):
    # A graded fan: tile facings and broken aggregate collect near the source.
    m=spin(angle)
    for i in range(count):
        t=R(0,1)**1.4
        mid=V(p)+m@V((t*distance,R(-1,1)*width*(.35+t),0))
        s=maxsize*R(.15,1)*(1-t*.79)
        n=rnd.randint(3,6)
        h=s*R(.13,.55) if not glass else max(.22,s*R(.018,.1))
        u=spin(R(0,360))
        z=R(.21,.65)
        pts=[u@V((s*R(.68,1.15)*cos(i*2*pi/n),s*z*sin(i*2*pi/n),0)) for i in range(n)]
        vs=[mid+v-Z*.15 for v in pts]+[mid+v*.8+Z*h*R(.4,1.35) for v in pts]
        mat=rnd.choice(['glass','glass','steel','ink','paint'] if glass else ['tile','stone','clay','ash','rail','stone','tile'])
        emit(vs,[tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],mat)
def pages(p,num,spread,angle=0):
    for j in range(num):
        m=spin(angle+R(-58,58))
        q=V(p)+V((R(-spread,spread),R(-spread,spread),.11*j))
        # One corner is turned up. Ink and the header follow the paper's orientation.
        a,b=m@X,m@Y
        emit([q+a*x+b*y+Z*z for x,y,z in [(-10,-14,.0),(10,-14,0),(10,10,.02),(6,14,.04),(-10,14,0),(9,13,1.8)]],[(0,1,2,3,4),(2,5,3)],'paper')
        for k in range(7):
            l=q-a*7+b*(10-2*k)+Z*.09
            strip(l,l+a*(R(5,14) if k else 10),.38 if k else 1.6,'rail' if k else rnd.choice(['rust','teal']))
def cross(p,side,size,c='white'):
    p=V(p)
    for u,v in [(size,size*.31),(size*.31,size)]:
        strip(p-side*u*.5,p+side*u*.5,v,c,Z.cross(side))


def monitor(p,angle=0,fault=False):
    m=spin(angle)
    at=lambda x,y,z: V(p)+m@V((x,y,z))
    def part(x,y,z,w,d,h,c,b=.3):box(at(x,y,z),(w,d,h),c,m,b)
    part(0,0,1.7,38,23,3.4,'ink',1)
    part(0,5,10,8,6,18,'steel')
    part(0,0,27,61,9,38,'ivory',2)
    part(0,-5,27,58,2,35,'ink')
    part(0,-6.2,27,53,.6,29,'screen')
    part(11,-6.6,37,25,.2,3,'warn' if fault else 'trace')
    for j in range(4):part(-20+j*3,-6.6,37,2,.25,2,'amber' if j==0 and fault else 'teal')
    for j in range(11):part(19,-6.7,15+j*1.55,8,.18,.6,'teal' if j>5 else 'trace')
    for j in range(2):
        linepts=[at(10-i*1.35,-6.86,21+j*8+sin(i*.58+j)*1.6+(3 if i%8==3 else 0)) for i in range(26)]
        for v,w in zip(linepts,linepts[1:]):strip(v,w,.56,'warn' if fault else 'trace',m@(-Y))
    for k in range(3):
        tube(at(24-k*4,-5,10),at(24-k*4,-6.7,10),.8,'cold' if not fault and k==1 else 'steel',8)
    if fault:
        for b in (0,120,232):
            prev=at(-7,-6.98,24)
            for j in range(1,7):
                a=radians(b+R(-10,12))
                q=at(-7+2.5*j*cos(a),-6.98,24+2.1*j*sin(a))
                strip(prev,q,.36,'glass',m@(-Y))
                prev=q
def instruments(p,angle=0):
    m=spin(angle)
    at=lambda x,y,z:V(p)+m@V((x,y,z))
    box(at(0,0,1),(39,26,2),'steel',m,.9)
    for y in [-11,11]:box(at(0,y,4),(38,1.6,6),'ivory',m,.55)
    for x in range(-15,16,6):
        for y in [-6,1,7]:
            h=R(8,15)
            if rnd.random()<.32:continue
            tube(at(x,y,2),at(x,y,h),2.1,'glass')
            tube(at(x,y,3),at(x,y,5),2.16,'paper')
            tube(at(x,y,h),at(x,y,h+2.4),2.35,rnd.choice(['teal','orange','ink']))
def spill(p,angle):
    for i in range(12):
        q=V(p)+spin(angle)@V((R(-10,70),R(-37,37),2.4))
        d=spin(R(0,360))@Y
        tube(q,q+12*d,2.25,'glass')
        tube(q+4*d,q+7*d,2.35,'ivory')
        tube(q+12*d,q+14*d,2.45,rnd.choice(['rust','teal','orange']))
def crack(p,u,v,r):
    for i in range(9):
        a=R(0,2*pi)
        ll=R(.4,1.45)*r
        prev=V(p)
        for j in range(1,8):
            b=a+R(-.078,.078)
            q=V(p)+ll*j/7*(u*cos(b)+v*sin(b))
            strip(prev,q,(8-j)*.39,'ash',u.cross(v))
            if j==4:strip(q,q+ll*.24*(u*cos(b-.67)+v*sin(b-.67)),.95,'ash',u.cross(v))
            prev=q
def trays(p,length,rotation,broken):
    for s in (-1,1):
        box(p+rotation@(Y*23*s),(length,4,13),'rail',rotation,.9)
        box(p+rotation@(Y*23*s-Z*5),(length,5,2),'steel',rotation,.65)
    for i in range(int(length/26)):
        box(p+rotation@(X*(i*26-length/2+13)-Z*4),(6,44,4),'steel',rotation,.6)
    for i in range(3):
        a,b=[p+rotation@(X*length*sign*.5+Y*(i-1)*11+Z*2) for sign in (-1,1)]
        tube(a,b,4.6,'orange' if i==1 else 'black')
        if broken:
            wire([b,b+rotation@X*16-Z*6,b+rotation@X*43+Y*R(-21,21)-Z*R(42,85),b+rotation@X*R(18,57)+Y*R(-47,45)-Z*R(131,242)],3.9,'orange' if i==1 else 'black')
def lightbar(a,b,w=15,on='cold'):
    p,q=V(a),V(b)
    line(p,q,w+10,12,'ink',1.6)
    line(p-Z*4.8,q-Z*4.8,w+4,5,'steel',1)
    line(p-Z*7.3,q-Z*7.3,w,2,on,.6)
def pathlight(a,b,clr='warn',w=4):
    p,q=V(a),V(b)
    strip(p,q,w+4,'ink')
    strip(p+Z*.12,q+Z*.12,w,clr)

if __name__=='__main__':
    batch('Containment',(-2470,-2090,541))
    # A blown service cover and failed conduits directly opposite the ruptured particle vessel.
    soot((-1950,-2210,822),-Y*425,Z*349)
    crack((-1951,-2170,807),-Y,Z,206)
    for z in (820,894):
        for y,d in ((-1660,540),(-2800,725)):
            box((-1960,y,z),(21,d,23),'rail',0,2)
            box((-1971,y,z+7),(2,d,3),'steel')
            for i in range(-2,3):
                box((-1973,y+i*d*.21,z),(5,7,26),'ink',0,.65)
        for i in range(3):
            wire([(-1958,-1914,z+5*i),(-1997,-1987,z-18*i),(-2044,-2074-i*29,z-51*i-23),(-2075-i*3,-2096-i*39,z-50*i-62)],3.7,'orange' if i==2 else 'rubber')
    box((-2005,-2365,831),(18,205,107),'ivory',-34,2)
    box((-2015,-2359,799),(1.5,193,14),'orange',-34)
    for y in (-1660,-2790):
        box((-1973,y,798),(16,221,15),'ink',0,1)
        box((-1981,y,794),(3,214,7),'cold' if y==-1660 else 'warn')
    # Equipment and samples were still in use.
    monitor((-2467,-1771,640.5),114,True)
    instruments((-2471,-2308,640.3),77)
    instruments((-2035,-2480,640.4),-95)
    monitor((-2035,-1890,640.3),-114)
    pages((-2041,-2007,640.5),4,16)
    pages((-2145,-2107,541.3),8,116)
    spill((-2406,-2219,541),-18)
    rubble((-2510,-2130,541.25),-10,387,158,135,13,True)
    rubble((-2030,-2235,541.1),176,414,185,85,13)
    soot((-2374,-2186,541.08),X*319,Y*221)
    soot((-2498,-2234,640.8),X*70,Y*120)
    wire([(-2648,-2242,789),(-2591,-2189,709),(-2490,-2193,661),(-2437,-2171,646),(-2424,-2116,566),(-2363,-2071,544),(-2239,-2105,544),(-2171,-2232,544)],2.9)
    for i in range(4):
        wire([(-2650,-2190+21*i,806),(-2608,-2185+32*i,748),(-2604,-2162+29*i,709),(-2625+19*i,-2091+16*i,654)],1.8,'orange' if i==0 else 'rail')
    # Restrained service markings leave the actual duct and crawl passage open.
    for y in (-2895,-1690):
        for j in range(6):
            x=-2418+12*j
            strip((x,y-31,541.6),(x+24,y+31,541.6),6,'orange' if j<2 else 'paint')
    for y in (-3070,-1350):
        pathlight((-2100,y-95,541.3),(-2100,y+95,541.3),'trace',2)
    lightbar((-3430,-2762,1218),(-3080,-2650,1075),15,'cold')
    for p in [(-3430,-2762,1223),(-3080,-2650,1081)]:
        wire([(p[0]+25,p[1],1400),(p[0]+21,p[1]+12,p[2]+52),p],2.1)
    wire([(-3430,-2770,1223),(-3470,-2821,1112),(-3522,-2810,1037),(-3590,-2729,1399)],3.5)
    batch('Calibration',(-5400,-1660,540))
    # Damage is limited to the stationary perimeter, away from the four moving ceiling plates.
    soot((-5667,-982,877),-X*392,Z*292)
    crack((-5659,-984,894),-X,Z,176)
    for x,l in [(-5992,430),(-4838,770),(-4200,240)]:
        box((x,-992,927),(l,26,86),'rail',0,3)
        box((x,-1008,931),(l-14,12,63),'ivory',0,2)
        box((x,-1015,906),(l-18,3,9),'teal')
        for i in range(6):
            box((x+l*.37-i*8,-1016,939),(4,4,32),'ink')
    for i in range(5):
        wire([(-5788,-993,897+i*9),(-5701,-1044,889-i*7),(-5652,-1034,786-i*11),(-5560,-1026,727+i*21),(-5435,-997,923+i*6)],3.5,'orange' if i in (0,3) else 'black')
    m=spin(21,'Y')@spin(23)
    q=V((-5511,-1034,857))
    box(q,(275,18,101),'tile',m,1.2)
    box(q-m@Y*10-m@Z*33,(262,3,11),'teal',m,.6)
    for i in range(7):
        box(q+m@V((67+i*8,-10,12)),(4,4,42),'ink',m)
    for i in (-1,1):
        a=q+m@V((105*i,9,28))
        tube(a,(-5460+i*57,-980,928),3,'steel')

    lightbar((-6110,-1023,878),(-5770,-1023,878),10,'cold')
    rubble((-5650,-1138,541.35),-75,365,230,118,17)
    rubble((-5890,-1860,541.27),13,314,110,91,14)
    pages((-5770,-1500,541.5),6,95)
    pages((-6085,-1650,640.7),6,14)
    instruments((-4600,-1100,640.5),9)
    monitor((-4360,-1105,640.5),-10,True)
    spill((-5820,-1780,541.3),114)
    soot((-5809,-1881,541.1),X*240,Y*215)
    for i in range(3):
        arc((-4540,-1640,541.45),290+i*10,3,199,250,'paint' if i<2 else 'orange')
    # Gallery. Broken trunking sits on the outside of the wall, clear of the exit.
    batch('Skybridge',(-2950,-3400,540))
    for x,l in [(-3720,452),(-2660,1170),(-2000,145)]:
        box((x,-3391,661),(l,17,66),'rail',0,2)
        box((x,-3402,665),(l-4,9,49),'tile',0,1.25)
        box((x,-3406,647),(l-8,3,9),'teal')
        box((x,-3400,626),(l-5,10,5),'trace')
    for i in range(4):
        wire([(-3510,-3397,646+i*6),(-3438,-3422,603+i*4),(-3324,-3416,563+i*6),(-3257,-3412,660+i*3),(-3233,-3399,663+i*6)],2.7,'orange' if i==1 else 'black')
    box((-3440,-3411,599),(165,10,53),'tile',spin(35,'Y'),1.6)
    soot((-3350,-3386,678),-X*305,Z*255)
    rubble((-3418,-3417,541.18),-43,266,112,82,12)
    pages((-3100,-3560,541.4),7,101)
    for i in range(8):
        p=V((-4030+i*290,-3700,541.25))
        pathlight(p,p+X*194,'trace' if i!=2 else 'ink',2.2)
    box((-2555,-3393,862),(485,16,86),'ink',0,3)
    label((-2555,-3402,863),'MAIN CONTROL',40,'white')
    for j in range(3):
        x=-2328-j*22
        for s in (-1,1):strip((x,-3402,863+s*19),(x+14,-3402,863),6,'cold',-Y)


    batch('Suspension',(1130,-1020,1190))
    # Dislocated cable ladder and a half-lit pendant still hanging from two different anchor points.
    m=spin(12)@spin(36,'Y')
    p=V((886,-1051,1173))
    trays(p,665,m,True)
    for t in (-270,95):
        q=p+m@(X*t)
        for side in (-1,1):
            a=q+m@(Y*side*25)
            tube(a,(a.x-10,a.y,1399),2.1,'steel')
            box((a.x-10,a.y,1394),(26,15,10),'rail',0,1)
    for i in range(3):
        wire([(1270+i*32,-1050,1270),(1220+i*29,-1100,955),(1020+i*25,-1129,769+i*47),(844+i*31,-1108,830+i*42),(696+i*15,-1072,1325)],4.5,'black' if i!=1 else 'orange',9)
    lightbar((1161,-1091,927),(770,-989,788),21,'cold')
    for a,b in [((1161,-1091,929),(1240,-1040,1250)),((770,-989,789),(910,-992,1148))]:
        tube(a,b,2.7,'rail')
    for i in range(2):
        wire([(1351,-1001,1240),(1332,-930,979),(1280+i*25,-945,846),(1268+i*22,-999,665+i*86)],2.5,'black')
    soot((1200,-1060,1397.8),X*606,-Y*445)
    batch('Shear',(-1680,-520,505))
    # Secondary fracture lines and trailing cables carry the upper floor impact down to the blockage.
    soot((-1876,-511,950),Y*449,Z*428)
    crack((-1874,-505,970),Y,Z,287)
    soot((-1193,866,955),-X*380,Z*330)
    crack((-1185,865,972),-X,Z,172)
    for i in range(5):
        wire([(-1895,-535-17*i,1050),(-1790,-551-24*i,962),(-1810,-542-i*28,808+i*11),(-1834,-515-17*i,702+25*i)],3,'orange' if i==1 else 'black')
    rubble((-1780,-571,541.15),-8,360,211,91,13)
    rubble((-1130,804,541.1),-127,299,165,67,13)
    soot((-1710,-550,541.04),X*262,Y*337)
    soot((-1420,-632,1.02),X*662,Y*519)
    soot((-1590,-1570,1.03),X*361,Y*295)
    rubble((-1445,-590,1.12),-17,945,369,243,33)
    rubble((-1480,-665,1.2),-65,614,267,143,23)
    rubble((-1640,-1620,1.1),-14,478,225,139,13,True)
    for i in range(4):
        wire([(-1455,-440-i*50,510),(-1380,-450-i*57,435),(-1302,-510-i*51,281),(-1355,-623-i*54,156+i*31)],4.3,'orange' if i==1 else 'ink')
    line((-1522,-927,450),(-1190,-418,226),47,14,'rail',1)
    line((-1522,-927,458),(-1190,-418,234),33,4,'orange')
    for i in range(8):
        a=V((-1522,-927,462))+V((332,509,-224))*(.09+i*.11)
        box(a,(12,35,5),'ink',spin(57)@spin(20,'Y')@spin(22))
    # Faulted underside of the balcony. One bay is bent down and dark.
    batch('Gallery', (0,-1200,515))
    for side in (-1,1):
        for j in range(8):
            y=-3175+394*j
            broken=(side<0 and j in [6,7])
            a,b=V((side*1396,y-179,506)),V((side*1396,y+178,506))
            if broken:a.z-=56 if j==6 else 9;b.z-=18 if j==6 else 85
            line(a,b,14,26,'rail',1)
            line(a-X*side*7,b-X*side*7,5,6,'warn' if broken and j==6 else 'ink' if broken else 'trace')
            for k in range(3):
                q=a.lerp(b,.83+k*.048)
                box(q-X*side*9,(4,10,12),'orange' if broken else 'steel',0,.5)
    for i in range(3):
        wire([(-1404,-888,504),(-1375,-780,378-i*19),(-1365,-599,315-i*28),(-1404,-418,503)],2.5,'black')
    for side in (-1,1):
        for i in range(3):
            p=V((side*(560+329*i),393,515))
            box(p,(308,12,24),'rail',0,1.6)
            box(p-Y*7,(291,3,4),'trace' if side>0 or i<2 else 'ink')
        # Emphasize the door jambs without extending across the door leaves.
        box((425*side,912,237),(30,13,450),'rail',0,2)
        for i in range(3):
            box((425*side,903,95+144*i),(5,4,115),'white' if i!=0 else 'trace')
    box((0,389,516),(762,27,56),'ink',0,2)
    label((0,374,516),'M A I N   C O N T R O L',36,'white')
    for side in [-1,1]:
        for j in range(4):box((side*(259+22*j),374,516),(13,4,6+6*j),'trace' if j<3 else 'cold')
    # Clock index / radial stone inlay at the atrium. Kept below eye level and clear of the control threshold.
    batch('Meridian',(0,-637,1))
    for r,w,c in [(505,3,'paint'),(532,8,'rail'),(894,3,'steel'),(924,6,'paint')]:
        for a,b in ((193,247),(250,265),(275,311),(314,345)):
            arc((0,-637,1.21),r,w,a,b,c)
    for j in range(51):
        a=195+j*3
        if 264<=a<=276:continue
        d=spin(a)@X
        p=V((0,-637,1.32))
        strip(p+d*(832 if j%5==0 else 865),p+d*888,7 if j%5==0 else 2.7,'orange' if j%5==0 else 'paint')
    for side in (-1,1):
        for i in range(4):
            p=V((side*369,-140+i*248,1.18))
            pathlight(p,p+Y*173,'trace',2)
        for y in (-2810,-2510,-2210,-1910):
            strip((side*258,y,1.25),(side*258,y+185,1.25),4,'steel')
    # Thin dark skid traces under the damaged wing.
    for i in range(11):
        x,y=R(-1250,-1060),R(-1030,-390)
        strip((x,y,1.47),(x+R(100,430),y-R(32,234),1.47),R(.6,3),'ash')
    batch('Dispatch',(0,-610,100))
    monitor((176,-613,104.4),-14,True)
    pages((114,-612,104.6),4,9)
    pages((-201,-610,104.7),3,8)
    pages((-301,-776,1.62),10,151)
    pages((137,-823,1.6),6,86)
    # Evacuation roll and connected leads. No new interaction target.
    for j in range(13):
        box((67-j*9,-617,104.55),(7,25,.31),'warn' if j in [0,1,8] else 'screen')
    for i in range(2):
        wire([(162+i*15,-609,116),(195+i*18,-576,106),(242+i*11,-543,98),(265+i*8,-544,48),(255,-527,3),(159+i*14,-506,2.4)],1.4)
    for i in range(3):
        box((179-14*i,-670,50),(9,3,52),'teal',spin(-21,'Y'))
    batch('Relief',(860,-1340,1))
    # Cased triage station, powered from the stack. A folded stretcher rests flat on its rubber mat.
    box((825,-1326,1.4),(575,454,1.2),'vinyl',-5,.5)
    for i in (-1,1):
        q=V((825,-1326,2.1))
        m=spin(-5)
        strip(q+m@V((-278,i*218,0)),q+m@V((278,i*218,0)),4.5,'paint')
        strip(q+m@V((i*278,-218,0)),q+m@V((i*278,218,0)),4.5,'paint')
    monitor((759,-1314,92.4),-14)
    for i in (-1,1):
        box((760+i*32,-1312,161),(4,5,148),'rail',0,.5)
        box((760+i*32,-1312,223),(5,6,18),'steel')
    box((760,-1312,204),(104,12,71),'ivory',0,3)
    for s in (-1,1):
        box((760,-1312+s*6,204),(95,3,62),'teal',0,1)
        cross((760,-1312+s*9,209),X*s,34,'white')
        label((760,-1312+s*9.1,184),'MEDICAL',10,'cold',X*s)
    box((760,-1312,240),(93,13,5),'cold',0,1)
    box((895,-1385,62.3),(70,43,29),'orange',-8,3)
    for z in (50,73):box((895,-1385,z),(71,44,4),'rail',-8,1)
    box((895,-1385,78),(32,6,3),'rubber')
    instruments((880,-1350,2.6),25)
    p=V((967,-1208,2.35))
    m=spin(-7)
    at=lambda x,y,z:p+m@V((x,y,z))
    box(at(0,0,4),(186,62,6),'orange',m,2)
    box(at(0,0,8),(174,53,6),'fabric',m,2.35)
    for s in (-1,1):
        tube(at(-113,s*32,5),at(113,s*32,5),3.1,'steel',12)
        for i in (-1,1):tube(at(93*i,s*32,5),at(114*i,s*32,5),3.6,'rubber')
    for x in (-47,16,66):
        box(at(x,0,11),(7,62,2),'ink',m,.65)
        box(at(x,3,12),(9,12,1.9),'steel',m,.75)
    box(at(-71,0,14),(31,46,10),'porcelain',m,4.1)
    # Soft privacy textile fixed to the sandbagged side. Alternating folds, creases and a clean medical mark.
    for i in range(3):
        p=V((1740,-1590-i*204,0))
        tube(p,p+Z*311,3.7,'steel')
        tube(p+Z*301,p+Z*311,4.2,'led')
    for j in range(2):
        p=V((1740,-1590-j*204,0))
        tube(p+Z*304,p-Y*204+Z*304,3,'steel')
        for i in range(32):
            def drape(t,z):
                return p+V((sin(t*pi/4)*7-8-(300-z)*.094,-t*6.375,z-7*sin(t*pi/32)))
            for z,h,c in [(75,108,'teal'),(108,271,'canvas'),(271,278,'ivory'),(278,301,'teal')]:
                emit([drape(i,z),drape(i+1,z),drape(i+1,h),drape(i,h)],[(0,1,2,3)],c)
    box((1700,-1794,222),(10,311,80),'teal',0,3)
    cross((1694,-1704,222),Y,51)
    label((1694,-1840,222),'TRIAGE',36,'white',Y)
    for i in range(4):
        box((1694,-1944+i*9,222),(3,5,48),'orange')
    pages((631,-1530,2.5),5,56)
    rubble((1490,-899,1.2),-147,341,145,67,13)
    batch('Repair',(-976,-1550,0))
    # Loose service loops, strain reliefs, a tool roll and a dropped cover on the generator side.
    for i in range(2):
        wire([(-990,-1540,47),(-940,-1605,8),(-1021,-1723-i*25,4),(-1210-i*28,-1625,4),(-1181,-1457,3.5),(-1152,-1421,4),(-1165,-1607,4),(-1137,-1632,42)],2.25,'orange' if i==0 else 'rubber',9)
    wire([(-996,-1490,35),(-984,-1423,4),(-1159,-1240,4),(-1034,-927,5),(-1242,-786,14),(-1370,-833,103)],3.8)
    box((-850,-1665,1.8),(161,85,2.6),'canvas',12,1)
    for i in range(6):
        a=V((-899+i*19,-1692+i*4,5.4))
        tube(a,a+Y*(30+i*2),2.2,'steel')
        tube(a,a+Y*15,3.4,'rubber' if i%2 else 'orange')
    box((-930,-1280,4),(166,72,5),'tile',22,1)
    for i in range(11):
        m=spin(22)
        box(V((-930,-1280,7))+m@(X*(i-5)*10),(5,48,2),'rail',m,.67)
    pages((-770,-1560,1.6),6,66)
    soot((-1019,-1535,1.01),X*263,Y*218)


    # Match surviving lamp housings, show the torn branch and leave both door volumes free.
    group='Containment'
    for x in [-3310,-2780,-2230]:
        box((x,-3311,1093),(489,18,57),'ink',0,3)
        box((x,-3301,1103),(455,5,7),'steel',0,1)
        for k in range(13):
            pos=x+204-34*k
            box((pos,-3299,1083),(4,4,29 if k%3==0 else 14),'paint' if k%3 else 'warn')
    box((-2740,-3306,1000),(710,22,84),'ivory',0,3)
    label((-2740,-3293,999),'PARTICLE  LAB',57,'rail',X)
    for s in (-1,1):
        box((-2740+s*294,-3294,998),(56,6,16),'orange',0,1)
    for x in [-3422,-3088]:
        box((x,-2706 if x==-3422 else -2654,1392),(49,47,16),'rail',0,2)
    for y in (-1930,-2360):
        for z in (820,894):
            box((-1958,y,z),(36,21,31),'steel',0,2)
            box((-1979,y,z),(7,14,23),'ink')
    for i in range(3):
        a=V((-2005,-2365,831))+spin(-34)@V((-10,37,15*i-15))
        box(a,(4,65,4),'ink',-34)
    for y in (-2319,-2440):
        a=V((-2005,-2365,831))+spin(-34)@V((8,y+2365,30))
        tube(a,(-1946,y,867),4,'steel')
    # Edge of the torn distribution panel, still held by its upper bracket.
    tube((-1952,-2287,868),(-1960,-2292,868),7,'steel')
    for z in (818,887):
        wire([(-1960,-2421,z),(-1970,-2369,z),(-2003,-2345,z-28)],4,'rubber')
    # Pinches of broken porcelain below the snapped duct, away from the crawl opening.
    rubble((-2968,-1308,541.2),-42,283,109,81,14)
    rubble((-3290,-2420,541.2),178,360,180,95,17)
    pages((-3475,-2346,541.3),6,99)
    wire([(-2877,-1006,1184),(-2927,-1156,1068),(-2909,-1197,971),(-2910,-1144,902)],2.3)
    # Bent emergency lamp under the service rail. Match the emitter in the warm pocket.
    box((-1981,-2778,797),(5,122,9),'led')
    group='Calibration'
    # The bank at the back is fed by a wall-mounted inspection light, independent of the falling roof.
    box((-5710,-2970,1119),(480,23,89),'rail',0,3)
    for x in (-5912,-5510):
        line((x,-2960,1140),(x,-2840,1170),14,16,'steel',1.5)
    lightbar((-5940,-2840,1168),(-5480,-2840,1168),24,'led')
    wire([(-5812,-2963,1120),(-5737,-2920,1065),(-5524,-2865,1105),(-5509,-2842,1170)],4,'rubber')
    box((-6171,-984,873),(98,27,26),'rail',0,2)
    for x in (-6072,-5844):
        box((x,-1010,897),(13,45,49),'rail',0,1)
        box((x,-1029,892),(5,4,20),'orange')
    # Fractions of the calibration scale are still lit.
    for j in range(33):
        x=-6122+14*j
        box((x,-982,1084),(3.1,4,56 if j%4==0 else 23),'white' if j in [4,8,12] else 'paint')
    box((-5910,-983,1041),(436,6,4),'orange')
    for i in range(3):
        box((-5889-i*20,-989,780),(9,10,124),'teal',spin(26,'Y'))
    rubble((-4750,-1240,541.2),-143,234,137,77,10,True)
    for side in (-1,1):
        for j in range(3):
            box((-6240,-1160+side*197,660+84*j),(10,10,58),'trace' if j!=2 else 'white')
    # Narrow overhead work light at the bend and a split in the fascia beside the inactive viewing window.
    group='Skybridge'
    lightbar((-3550,-3422,925),(-3240,-3422,925),12)
    for x in (-3520,-3270):box((x,-3400,940),(14,56,35),'steel',0,1)
    group='Gallery'
    # Bridge lettering is parallel to the west gallery, facing the city approach.
    box((-1879,-2100,857),(13,641,113),'rail',0,2)
    box((-1870,-2100,823),(6,634,7),'teal')
    label((-1870,-2052,870),'PARTICLE   LAB',47,'white',-Y)
    for k in range(8):box((-1870,-2370+k*12,873),(6,7,50 if k%3==0 else 27),'orange' if k%3==0 else 'steel')
    # Linear source below the intact edge of the front gallery.
    lightbar((-147,418,486),(147,418,486),16,'led')
    # A small working stretch of the ruptured amber conduit just above the collapsed wing.
    lightbar((-1392,-724,460),(-1388,-532,421),10,'amber')
    for y,z in [(-724,460),(-532,421)]:tube((-1415,y,502),(-1390,y,z),3,'ink')
    group='Suspension'
    # The long pendant and cable tray have independent anchors.
    for i in range(3):
        box((1300-i*35,-1039,1223),(20,33,23),'rail',0,2)
    group='Dispatch'
    # Side-lit desk task strip. The shell remains entirely inside the old counter footprint.
    for x in (-226,-103):
        tube((x,-609,104),(x,-609,114),1.8,'steel')
        tube((x,-609,114),(x,-630,145),1.8,'steel')
    lightbar((-238,-630,145),(-91,-630,145),9,'led')
    group='Repair'
    # Two compact cable couplers and the remaining tie band.
    for i in range(3):
        x=-865+i*15
        tube((x,-1580,6),(x,-1612,6),5,'rail')
        tube((x,-1583,6),(x,-1590,6),5.7,'orange')

    # Soot is aligned to the level's original fire actors. The trails stop short of the access route.
    for group,points in [('Containment',[(-2134,-2894),(-3426,-2993),(-3195,-2704)]),
                         ('Calibration',[(-5417,-2531),(-4857,-1306),(-4544,-1460)])]:
        for j,(x,y) in enumerate(points):
            soot((x,y,541.05+.07*j),X*174,Y*137)
            rubble((x,y,541.35),R(-155,45),187,94,28,10)
    for group,point in [('Containment',(-3192,-2698,541.8)),('Calibration',(-4855,-1321,541.8))]:
        for i in range(9):
            p=V(point)+V((R(-71,71),R(-83,83),1.1))
            box(p,(R(6,18),R(12,28),R(.9,2.1)),'ash' if i%3 else 'ink',R(-121,125))
    group='Relief'
    # The low equipment roll, straps and tie-downs are visible from the descent.
    for i in (-1,1):
        tube((1703,-1794+115*i,221),(1741,-1794+115*i,221),4,'steel')
    group='Shear'
    box((-1861,-552,999),(44,34,69),'rail',0,3)
    box((-1838,-552,999),(6,21,58),'cold',0,2)
    wire([(-1876,-590,1143),(-1800,-544,1089),(-1860,-552,1015)],3.3)
def export(stem='LaboratoryAftershock',filename='layout.json',focus=(-150,846,507)):
    report={}
    colors=list(swatches)+['Residue']
    slot=bpy.data.materials.new('Ceramics')
    slot.use_nodes=True
    texture=slot.node_tree.nodes.new('ShaderNodeTexImage')
    texture.image=bpy.data.images.load(str(here/'T_TSAftershock_BaseColor.png'))
    texture.image.pack()
    slot.node_tree.links.new(texture.outputs['Color'],slot.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
    dirt=bpy.data.materials.new('Residue')
    dirt.diffuse_color=(.018,.01,.009,.42)
    for key,(pivot,vs,fs,cs,bs) in groups.items():
        name='SM_Aftershock'+key
        mesh=bpy.data.meshes.new(name)
        # UE Y is reflected for FBX. Reverse triangle winding, including generated text faces.
        mesh.from_pydata([(p.x,-p.y,p.z) for p in vs],[],[tuple(reversed(f)) for f in fs])
        mesh.update()
        for f,c in zip(mesh.polygons,cs):f.material_index=colors.index(c)
        bm=bmesh.new()
        bm.from_mesh(mesh)
        bm.verts.ensure_lookup_table()
        sets={}
        for a,b,size in bs:
            sets.setdefault(round(size,3),[]).extend(bm.verts[i] for i in range(a,b))
        for amount,verts in sets.items():
            edges=list({e for v in verts for e in v.link_edges})
            bmesh.ops.bevel(bm,geom=edges+verts,offset=amount,segments=2 if amount>=1 else 1,affect='EDGES',clamp_overlap=True)
        bm.normal_update()
        bm.to_mesh(mesh);bm.free()
        mesh.update()
        slot_ids=[f.material_index for f in mesh.polygons]
        mesh.materials.append(slot)
        if 32 in slot_ids:mesh.materials.append(dirt)
        uv=mesh.uv_layers.new(name='Atlas')
        for f,i in zip(mesh.polygons,slot_ids):
            f.material_index=int(i==32)
            if i==32:
                for k,co in zip(f.loop_indices,[(0,1),(1,1),(1,0),(0,0)]):uv.data[k].uv=co
                continue
            dim=max(range(3),key=lambda j:abs(f.normal[j]))
            a,b=[j for j in range(3) if j!=dim]
            coords=[mesh.vertices[v].co for v in f.vertices]
            x,y=min(p[a] for p in coords),min(p[b] for p in coords)
            scale=max(max(p[a] for p in coords)-x,max(p[b] for p in coords)-y,28)
            for l,p in zip(f.loop_indices,coords):
                uv.data[l].uv=((i%8+.11+.78*(p[a]-x)/scale)/8,1-(i//8+.11+.78*(p[b]-y)/scale)/4)
        assert not mesh.validate(verbose=True),name
        mesh.calc_loop_triangles()
        ob=bpy.data.objects.new(name,mesh)
        scene.collection.objects.link(ob)
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True);bpy.context.view_layer.objects.active=ob
        if '--gallery-only' not in sys.argv or key=='Gallery':
            bpy.ops.export_scene.fbx(filepath=str(here/(name+'.fbx')),use_selection=True,object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',mesh_smooth_type='FACE',use_triangles=True,bake_anim=False,add_leaf_bones=False)
        report[name]=dict(pivot=list(pivot),slots=[m.name for m in mesh.materials],triangles=len(mesh.loop_triangles),size=list(ob.dimensions),bounds=[[fn(p[i] for p in vs)+pivot[i] for i in range(3)] for fn in (min,max)],hash=hashlib.sha256((here/(name+'.fbx')).read_bytes()).hexdigest())
        ob.location=(pivot.x,-pivot.y,pivot.z)
        print(name,len(mesh.loop_triangles),set(slot_ids))
    bpy.ops.object.select_all(action='DESELECT')
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                view=area.spaces.active
                view.clip_end=50000;view.clip_start=1
                view.region_3d.view_distance=2950
                view.region_3d.view_location=focus
                view.region_3d.view_rotation=V((-.2,-1,-.35)).to_track_quat('-Z','Y')
                view.overlay.show_overlays=False
                view.shading.color_type='TEXTURE'
    (here/filename).write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    bpy.ops.wm.save_as_mainfile(filepath=str(here/(stem+'.blend')),compress=True)
if __name__=='__main__':export()
