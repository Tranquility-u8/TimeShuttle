"""Build matching Chapter 1 fixtures in Blender 5.3, using the existing Aftershock atlas."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build import *
from fixture_layout import extra,shades,layout
for key,points in extra.items():
    name=key.removeprefix('Art_Aftershock_')
    if name.startswith('Grazer'):
        # Flush dark-anodized trim with three cells and a shallow louver. Floor finish tops out at z=2.
        x,y,z=points[0]
        batch(name,(x,y,2))
        def pad(dx,dy,h,d,c,bevel=0): box((x+dx,y+dy,h),d,c,0,bevel)
        pad(0,0,2.45,(244,22,1.4),'rail',.55)
        pad(0,0,3,(238,19,1.15),'ink',.42)
        r=spin(-math.degrees(math.atan2(.22,.975)),'X')
        for cell in (-72,0,72):
            p=V((x+cell,y,z))
            box(p-r@Z*.47,(71,12,.9),'steel',r,.37)
            box(p,(68,10.4,.31),'cold',r,.11)
            for k in (-28,-14,0,14,28):
                box(p+r@Z*.22+X*k,(.85,11,.16),'rail',r)
        for j in (-1,1):
            pad(0,j*8.4,3.55,(226,1.5,1.2),'ink',.3)
            for loc in (-72,0,72):
                pad(loc,j*7.25,4.16,(66,1.4,.65),'white',.16)
            for i in (-1,1):
                pad(i*115,j*5,3.7,(3.3,3,1),'rail',.23)
                pad(i*115,j*5,4.3,(1.7,.51,.27),'ink')
    elif key in shades:
        batch(name,points[0])
        # A folded, open-bottom shroud. The lip repeats the direction of its physical emitter.
        for lamp,offset,base,tint in shades[key]:
            a=layout[lamp]
            p=V(a['lens'])
            n=V(a['normal'])
            w=V(a['axis'])
            u=n.cross(w)
            length,depth=a['size']
            r=Matrix((w,u,n)).transposed()
            box(base,offset,'rail',0,.75)
            box(p-n*2.46,(length+7,depth+4,4.2),'ink',r,.72)
            box(p-n*.76,(length+3,depth+1.8,1.5),'steel',r,.4)
            cells=4 if length>300 else 2 if length>104 else 1
            gap=length/cells
            for j in range(cells):
                box(p+w*gap*(j-(cells-1)*.5),(gap-1.1,depth,.55),tint,r,.19)
            for j in (-1,1):
                box(p+w*j*(length*.5+3.2)-n*1.2,(1.6,depth+4.5,4),'rail',r,.4)
                tube(p+w*j*(length*.5+3.15)+n*.7,p+w*j*(length*.5+3.15)+n*1.05,.58,'steel',8)
    else:
        batch(name,(points[0][0],-900,495))
        for x,y,z in points:
            # Ribbed flush cartridge, two retaining screws per end. Never projects into the door head.
            box((x,y,493.55),(36,189,4.75),'ink',0,1.1)
            box((x,y,491.6),(33,184,3.7),'rail',0,.95)
            box((x,y,490.05),(28,171,2.3),'steel',0,.57)
            box((x,y,489.16),(26,168,1.9),'ink',0,.43)
            for j in (-1,0,1):
                box((x,y+55*j,488.28),(23.5,52.2,1.56),'white',0,.56)
            for j in (-1,1):
                for k in (-1,1):
                    tube((x+11*j,y+88*k,489.42),(x+11*j,y+88*k,490.1),1.06,'steel',8)
                for k in range(6):
                    box((x+j*14.72,y+8*k-20,489.62),(1.9,3.1,.43),'ink',0,.1)
export('GalleryLuminaires','luminaires.json',(-2325,950,420))
