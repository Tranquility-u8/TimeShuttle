"""Build only the two wall skins, preserving the corridor returns and original pivots."""
from pathlib import Path
import sys
OUT = Path(__file__).resolve().parent
project = Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else next(p for p in OUT.parents if (p/'TimeShuttle.uproject').exists())
source = project/'SourceAssets/Chapter1/CentralHall/GlassSideLinks/build_links.py'
lib = source.read_text(encoding='utf-8-sig').split('for direction,side in')[0]
exec(compile(lib.replace("HERE = Path(__file__).resolve().parent", "HERE = OUT").replace(next(x for x in lib.splitlines() if x.startswith('LAYOUT =')),'LAYOUT = None'),str(source),'exec'))
def marker(f,z,n):
    # Raised landing numeral. Never confuse the permanent landing with car LEDs.
    def plate(points):
        f.plate([(65+x,z+205+y) for x,y in points],3.42,'Marker')
    if n==1:
        plate([(-16,19),(-1,35),(8,35),(8,-34),(-2,-34),(-2,22),(-16,8)])
    else:
        plate([(-20,23),(-9,35),(12,35),(23,24),(23,9),(-11,-24),(23,-24),(23,-34),(-23,-34),(-23,-22),(13,12),(13,20),(8,25),(-5,25),(-13,17)])
    f.rect(43,88,z+148,z+149,3.38,'Alloy')
    for k in range(n):
        f.rect(43+k*9,49+k*9,z+141,z+144,3.42,'Marker')
def bank(p,side):
    c=2130*side
    front,rear=-3901,-4190
    l,r=c-650,c+650
    f=Face(p,(l,front),(r,front),(0,1))
    # One full-width backing with openings. All reveals align across the bank.
    cuts=[(i*260+39,i*260+221,z,z+290) for i in range(5) for z in (0,540)]
    levels=[0,18,166,290,311,472,495,540,558,706,830,851,1048,1220,1377,1400]
    for z,Z in zip(levels,levels[1:]):
        for a,b in subtract_ranges([(0,1300)],[(a,b) for a,b,h,H in cuts if z<H and h<Z]):
            f.rect(a,b,z,Z,.78,'Joint')
            base=z in (0,540,1377)
            for A,B in subranges(a,b,260):
                f.rect(A+.42,B-.42,z+.42,Z-.42,2.05 if base else 1.64,
                   'Graphite' if base else 'WallCool' if z in (290,830,472,495,1220) else 'Panel')
                if base:f.rect(A+1.6,B-1.6,Z-4,Z-3,2.26,'Alloy')
    for z in (0,540):
        f.rect(0,1300,z+304,z+310,1.85,'Graphite')
        f.rect(0,1300,z+305.6,z+306.8,2.21,'Alloy')
        for i in range(5):
            x=i*260+130
            f.rect(x-43,x+43,z+305.6,z+306.8,2.31,'Marker')
    Face(p,(l-126,rear),(r+126,rear),(0,-1)).panels(0,1400,pitch=260,trims=(EDGE,EDGE))
    for x,s in [(l,-1),(r,1)]:
        # 40 cm recessed end bays keep the lift controls and the corner paths clear.
        outer=x+s*126; y=front-40
        Face(p,(outer,rear),(outer,y),(s,0)).panels(0,1400,pitch=145,endcap=True,trims=(EDGE,EDGE))
        a,b=sorted([x,outer])
        cap=Face(p,(a,y),(b,y),(0,1))
        cap.rect(0,126,0,1400,.68,'Joint')
        for z,Z in zip([0,18,290,311,495,540,558,830,851,1220,1377],[18,290,311,495,540,558,830,851,1220,1377,1400]):
            cap.rect(3.1,122.9,z+.48,Z-.48,1.66,'WallCool' if z in (18,558,311,851) else 'Graphite')
        for z in (0,540):
            for k in [11,16,21,105,110,115]:
                cap.rect(k,k+1,z+18,z+290,2.05,'Graphite')
            marker(cap,z,1 if z==0 else 2)
        Face(p,(x,y),(x,front),(s,0)).panels(0,1400,pitch=40,trims=(0,EDGE))
        fold_corner(p,x,front,s,1,0,1400)
        for Y,ny in [(rear,-1),(y,1)]:fold_corner(p,outer,Y,s,ny,0,1400)
for direction,side in [('West',-1),('East',1)]:
    p=Skin('SM_LiftGallery'+direction,(side*3000,-3930,700))
    bank(p,side)
    corridor_walls(p,side)
    p.export()
(OUT/'gallery.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')

