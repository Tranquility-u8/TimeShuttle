"""Map_LabV39. UE centimetres. X points out of the lens, Y follows its long edge.
The Blender fittings and Unreal light placement use these same mounting coordinates.
"""
import math
X,Y,Z=(1,0,0),(0,1,0),(0,0,1)
D=(0,0,-1)
def add(p,q,k=1):return tuple(x+k*y for x,y in zip(p,q))
def unit(v):
    m=math.hypot(*v)
    return tuple(x/m for x in v)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def neg(v):return tuple(-i for i in v)
def transform(v,angles):
    r,p,y=map(math.radians,angles)
    cr,sr,cp,sp,cy,sy=math.cos(r),math.sin(r),math.cos(p),math.sin(p),math.cos(y),math.sin(y)
    a=(cp*cy,cp*sy,sp)
    b=(sr*sp*cy-cr*sy,sr*sp*sy+cr*cy,-sr*cp)
    c=cross(a,b)
    return tuple(sum(x*y for x,y in zip(v,row)) for row in zip(a,b,c))
def rotation(n,w):
    n=unit(n)
    w=unit(add(w,n,-dot(w,n)))
    yaw=math.atan2(n[1],n[0]) if math.hypot(*n[:2])>1e-6 else math.atan2(-w[0],w[1])
    pitch=math.asin(n[2])
    r0=(-math.sin(yaw),math.cos(yaw),0)
    roll=math.atan2(-dot(w,cross(n,r0)),dot(w,r0))
    r=tuple(map(math.degrees,(roll,pitch,yaw)))
    assert dot(transform(X,r),n)>.999999 and dot(transform(Y,r),w)>.999999
    return r
layout={}
models={}
extra={}
def spec(lamp,owner,surface,normal,width,size,stand=3,lumens=None,kind='RectLight'):
    n=unit(normal)
    w=unit(width)
    assert abs(dot(n,w))<.002,(lamp,n,w)
    key=lamp if not lamp.startswith('+') else 'Art_Aftershock_Light_'+lamp[1:]
    assert key not in layout
    layout[key]=dict(model=owner,lens=surface,normal=n,axis=w,position=add(surface,n,stand),
                     rpy=rotation(n,w),size=size,lumens=lumens,kind=kind)
def strip(key,owner,a,b,depth,stand=3,lumens=None):
    # Down-facing diffuser on a sloping bar. Project gravity onto the plane normal to its length.
    t=unit(add(b,a,-1))
    n=unit(add(D,t,-dot(D,t)))
    p=add(tuple((x+y)/2 for x,y in zip(a,b)),Z,-7.3)
    spec('+'+key,'Art_Aftershock_'+owner,add(p,n,1),n,t,(math.dist(a,b)-2,depth),stand,lumens)

# Particle and calibration rooms. Keep the existing light blueprints and the gameplay lights intact.
for key,i,x,y in [('DuctEdge',1,-3209.997,-1655),('ContainmentKey',3,-2450,-1655),
                  ('ContainmentFar',4,-2450,-2515),('Calibration',5,-4720.997,-1654),('WestBench',6,-5481,-1654)]:
    spec('+'+key,'Lab1_Fixture_Ceiling_'+str(i),(x,y,1360),D,X,(449,97),5)
strip('ContainmentRim','Containment',(-3430,-2762,1218),(-3080,-2650,1075),14)
strip('DoorReturn','Calibration',(-6110,-1023,878),(-5770,-1023,878),10,3,6900)
strip('CalibrationRim','Calibration',(-5940,-2840,1168),(-5480,-2840,1168),24,4,21300)
# Clock diffuser is horizontal and rotated -60 degrees. The long axis is the local Y.
for key,stand in [('+Reference',6),('Ch1_TC_ReferenceTaskLight',2)]:
    spec(key,'Ch1_TC_ReferenceTaskDiffuser',(-4499,-1787.61662,1068),D,transform(Y,(0,0,-60)),(80,8),stand)

strip('GalleryTurn','Skybridge',(-3550,-3422,925),(-3240,-3422,925),12,3,24600)
strip('LoosePendant','Suspension',(1161,-1091,927),(770,-989,788),20,5)
strip('TornCable','Gallery',(-1392,-724,460),(-1388,-532,421),10,4)
strip('DeskLamp','Dispatch',(-238,-630,145),(-91,-630,145),9,2)
strip('DoorWash','Gallery',(-147,418,486),(147,418,486),16,4,59900)

for key,i,x in [('West',-1,-2854.15),('East',1,2898.85)]:
    for end,y in [('Side',-1680),('End',342)]:
        spec('+'+end+key,'Art_Aftershock_Return'+key,(x-i*6.03,y,347.8),D,Y,(159,7),2)

hall='Art_CH1_HallAtriumLightFittings'
# The central ceiling bays have three emitting cells in a shared track.
for i,y in enumerate((-1500,-3400),1):
    for j,x in enumerate((-1450,-500,500,1450),1):
        if (i,j) in [(1,1),(1,4),(2,3)]:continue  # broken fixtures are switched off
        spec(f'CH_Light_Beam{i}_{j:02}',hall,(x,y,1333.375),D,X,(187,29),5)
spec('+WestStair',hall,(-1450,-3400,1333.375),D,X,(187,29),7)
for side,sign in [('East',1),('West',-1)]:
    for j,y in enumerate((-2750,-1650,-550,480),1):
        name='CH_Light_LowerWalk_'+side+f'_{j:02}'
        if j==3:continue
        owner='Art_CH_UnderGalleryFixture_'+side+f'_{j:02}'
        spec(name,owner,(sign*1640,y,491.5),D,Y,(125,16.5),2.5)
        if j==2 and sign==1:
            spec('+AidStation',owner,(sign*1640,y,491.5),D,Y,(125,16.5),5)
    # The imported fitting has a -Y bevel. Flip the uncollidable covers to face the dial and stair.
    for key,x,y,yaw in [('Omen',620,405,180),('Stair',900,389,0)]:
        owner='Art_CH_OmenBeamFixture_'+key+side
        bent=key=='Omen' and side=='West'
        rot=(11,4,yaw) if bent else (0,0,yaw)
        pivot=(x*sign,y,1329 if bent else 1336.2)
        models[owner]=(pivot,rot)
        p=add(pivot,transform((0,-7.33,-9.07),rot))
        spec('CH_Light_'+key+'Beam_'+side,owner,p,transform((0,-.66913,-.743145),rot),transform(X,rot),(202,9),3)
spec('Art_CH1_HallLight_S1_Turn',hall,(-1875.3,-3237,744),X,Y,(89,17),3)
for i,side in enumerate((-1,1),1):
    spec(f'Art_CH1_HallLight_FrontGallery{i}',hall,(side*990,388.3,500),neg(Y),X,(54,6),3)
    spec(f'Art_CH1_HallLight_CityGallery{i}',hall,(side*1040,-3387.3,510),Y,X,(37,7),3)
    for j,y in enumerate((-2040,-1280),1):
        spec('Art_CH1_HallLight_'+('East' if side>0 else 'West')+'Skirt'+str(j),hall,(side*1879.3,y,30),(-side,0,0),Y,(42,10),3)
for i,y in enumerate((-560,-1520,-2480),1):
    spec(f'Art_CH1_HallLight_EastRailFootlight{i}',hall,(1412.9,y,554.14),(13,0,14),Y,(44,13),2.5)
for k,p,yaw in [('LeftRepair',(1185.46,-491.44,182.03),-98.82637),('RightGenerator',(-1134.27,-1637.87,182.03),104.42078)]:
    spec('Dis_WorkLightSpot_'+k,'Dis_WorkLightMesh_'+k,p,transform(X,(0,-6.3,yaw)),transform(Y,(0,-6.3,yaw)),None,19,None,'SpotLight')

# Ceiling fixtures, observation coves, low level amber step guides and rear wall graze.
for j,y in enumerate((1680,3060,4740)):
    for i,side in enumerate((-1,1)):
        p=(side*1060,y,2380.5)
        spec(f'Light_Omen_Beam_{2*j+i+1:02}','Art_Omen_CeilingBeams',p,D,X,(620,19),4.5)
spec('Light_Omen_Center_01','Art_Omen_CeilingCenter',(0,4300,2435),D,X,(872,432),10)
for side,lr,ab in [(-1,'L','West'),(1,'R','East')]:
    for b,y in enumerate((2890,4290),1):
        for j,z in enumerate((868.5,1468.5),1):
            spec('Light_Omen_Window_'+lr+'_'+str(b)+'_'+str(j),'Art_Omen_ObservationInstruments',(side*2363.4,y,z),(-side,0,0),Y,(690,7),3)
    for j,y in enumerate((1745,2806,3650,4955),1):
        spec(f'Light_Omen_Foot_{lr}_{j}','Art_Omen_ObservationWallFinish',(side*1991.35,y,56),(-side,0,0),Y,(32,31),3)
    spec('Light_Omen_EntranceFoot_'+lr,'Art_Omen_EntranceInnerFinish',(side*645,1008.65,56),Y,X,(32,31),3)
    # Match the optics of the embedded source to the old wall-wash axis.
    owner='Art_Aftershock_Grazer'+ab
    p=(1350*side,5010,4.4)
    spec('Light_Omen_WallWash_'+('01' if side<0 else '02'),owner,p,(0,.22,.975),X,(216,11),4)
    extra[owner]=[p]
    # Lower side corridors share the deck above. Keep the area light below each new diffuser.
    owner='Art_Aftershock_Cove'+ab
    extra[owner]=[]
    for j,y in enumerate((600,-900,-2400,-1650)):
        x=side*(2220 if j==3 else 2400)
        name='LabV39_Light_LowerGallery_'+str(side*24)+'_'+str((-6,9,24,0)[j]) if j!=3 else f'LabR17_Light_H0{1 if side<0 else 2}_0_0'
        p=(x,y,487.5)
        spec(name,owner,p,D,Y,(162,24),4)
        extra[owner].append(p)


# Short visors preserve the narrative pools of light at the gates, including the damaged red signal.
shades={}
def visor(key,lamp,p,n,w,size,block,base,tint,lumens=None):
    owner='Art_Aftershock_'+key
    extra.setdefault(owner,[]).append(p)
    shades.setdefault(owner,[]).append((lamp,block,base,tint))
    spec(lamp,owner,p,n,w,size,3,lumens)
visor('SupplyVisors','Art_Aftershock_Light_LabSpill',(-1990,-1660,785.5),(-.24,0,-1),Y,(205,10),
      (24,217,7),(-1981,-1660,791.9),'cold',4750)
visor('SupplyVisors','Art_Aftershock_Light_BrokenFeed',(-1990,-2778,786),(-.24,0,-1),Y,(113,10),
      (25,126,7),(-1981,-2778,792.4),'led',4900)
visor('LintelVisor','Art_CH1_HallLight_C0_Lintel',(0,888,474),(0,-.26,-1),X,(481,13),
      (510,24,8),(0,896,480.6),'led')
visor('SignalVisor','Art_CH1_HallLight_S4_Signal',(1865,-245,739),(-.31,0,-1),Y,(88,9),
      (19,102,7),(1872,-245,745.5),'amber',20800)
visor('FaultVisor','Art_Aftershock_Light_BrokenWall',(-1827,-552,965),(.32,0,-1),Y,(25,14),
      (28,34,11),(-1834,-552,974),'cold',19100)
# Rear-facing step optic for the two-sided curb unit, pointed down the run to the first tread.
visor('StepShield','Art_CH1_HallLight_S4_FirstTread',(464,255,16),(.5,-.8660254,.05),(.8660254,.5,0),(36,9),
      (29,9,17),(454,265,16),'led')
