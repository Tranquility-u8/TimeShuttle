"""Soffit continuations at both curved window walks. All lengths in UE centimetres."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_perimeter import *
profile=json.loads((root.parents[1]/'LabV39/R17/revised-layout-geometry.json').read_text(encoding='utf8'))['floor_lower'][0]['outer']
points=[(x*100,-y*100) for x,y in profile]
def boundary(x):
    return max(a1+(b1-a1)*(x-a0)/(b0-a0) for (a0,a1),(b0,b1) in zip(points,points[1:]+points[:1])
               if min(a0,b0)<=x<max(a0,b0) and max(a1,b1)<-3650)+3.5

def clip(poly,boundary,above):
    out=[]
    for last,point in zip(poly[-1:]+poly[:-1],poly):
        dl=(last[1]-boundary)*above
        dp=(point[1]-boundary)*above
        if dl*dp<0:out.append((last[0]+(point[0]-last[0])*dl/(dl-dp),boundary))
        if dp>=0:out.append(point)
    return out
m=bpy.data.materials.new('Ceiling')
m.diffuse_color=(.185,.195,.212,1)
for side in (-1,1):
    obj=Unit(side)
    obj.pivot=(side*3350,-4150,1400)
    obj.name='SM_AftershockSoffit'+('West' if side<0 else 'East')
    # Share the 380 cm ceiling courses of the central atrium. Clip both curves at all survey stations.
    for x0,x1,inside in ([(1884,3978.7,-3378.35),(3978.7,4901,-3055)] if side<0 else [(1884,2902.6,-3355),(2902.6,4901,-3750)]):
        count=round((x1-x0)/377)
        for i in range(count):
            for lip,height,slot in [(0,1399.66,'Joint'),(.44,1398.95,'Ceiling')]:
                left=x0+i*(x1-x0)/count+lip
                right=x0+(i+1)*(x1-x0)/count-lip
                cuts=sorted({left,right,*[side*x for x,y in points if left<side*x<right and y< -3650]})
                for a,b in zip(cuts,cuts[1:]):
                    if b-a<.03:continue
                    a*=side;b*=side
                    pa,pb=boundary(a)+lip,boundary(b)+lip
                    for row in range(6):
                        v=-5300+380*row
                        if v>=inside:continue
                        end=min(v+380,inside)-lip
                        start=v+lip
                        if end<=start or end<=min(pa,pb):continue
                        # Build each face once, never extending it into adjoining rooms.
                        poly=[(a,pa),(b,pb),(b,-2900),(a,-2900)]
                        poly=clip(clip(poly,start,1),end,-1)
                        if len(poly)<3:continue
                        area=abs(sum(p[0]*q[1]-q[0]*p[1] for p,q in zip(poly,poly[1:]+poly[:1])))/2
                        if area<.02:continue
                        obj.face([(x,y,height) for x,y in poly],(0,0,-1),slot)
    # Recessed vents in selected panel centres echo the shallow service covers below.
    for x,y in [(side*2410,-3592),(side*3500,-3970),(side*4230,-3970)]:
        def fascia(x,y,w,d,z,slot):
            obj.face([(x+a*w/2,y+b*d/2,z) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]],(0,0,-1),slot)
        fascia(x,y,113,39,1398.60,'Alloy')
        fascia(x,y,110,36,1398.35,'Graphite')
        for n in range(5):fascia(x,y+(n-2)*6,102,1.8,1398.05,'WallCool')
    obj.export()
(root/'soffits.json').write_text(json.dumps(layout,indent=2)+'\n',encoding='utf8')
bpy.ops.wm.save_as_mainfile(filepath=str(root/'GallerySoffits.blend'),compress=True)
