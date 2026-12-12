"""Rebuild the Lab R17 wide lift cabin with Blender 4.5 or its bpy module.

Pass the TimeShuttle project directory after '--'. All measurements are in UE
centimetres. +Y is the landing. Each FBX keeps its own actor-local pivot.
"""
import importlib.util
import json
import math
from pathlib import Path
import sys
import bpy

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else next(p for p in HERE.parents if (p/'TimeShuttle.uproject').exists())
KIT = ROOT/'SourceAssets/Chapter1/CentralHall/DoorKit/build_door_kit.py'
spec = importlib.util.spec_from_file_location('lab_kit', KIT)
kit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kit)
fab = kit.fabrication
fab.ROOT = HERE
Asset, rect = fab.Asset, fab.rect
palette = dict(fab.PALETTE)
palette['TC_Lens'] = dict(color_linear=(.72,.91,1), metallic=.04, roughness=.29)
colors = {k: '/Game/Environment/Chapter1/TemporalCalibration/Materials/MI_'+k for k in palette}
colors['TC_Lens'] = '/Game/Environment/LabR17/Lifts/M_LiftCabLights'
A, B, C, D = 'TC_Alloy','TC_Brushed','TC_Ceramic','TC_Graphite'
S, K, G, L, P = 'TC_Slate','TC_Seal','TC_Optic','TC_Lens','TC_Support'


def side_plate(m, name, side, yz, a, b, material, bevel=0):
    """Extrude a YZ profile, reflecting across the passage centre if required."""
    n = len(yz)
    pts = [(side*x,y,z) for x in (a,b) for y,z in yz]
    faces = [list(range(n)),list(range(n,2*n))]
    faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return m.geometry(name,pts,faces,material,bevel)


def entrance(m):
    # The outer lips mask the stiles. The jamb return never intersects the track.
    for s in (-1,1):
        def p(name,outline,y0,y1,mat,b=.22):
            m.prism(name,[(s*x,z) for x,z in outline],y0,y1,mat,b)
        p('Jamb post',rect(80.2,90.95,.2,273.6,.5),-4.8,7.3,D)
        p('Interior reveal',rect(79.6,95.6,.2,269,.5),-8.3,-3.2,B)
        p('Jamb lip',rect(79.5,82.95,.82,270,.2),5.22,8.65,K,.14)
        p('Porcelain stile',[(82.2,1.4),(90.2,1.4),(90.2,275),(83,282.2),(82.2,275)],7.05,10.28,C,.52)
        p('Vertical track',rect(81.18,82.28,2.3,268.3,.28),8.19,9.3,A,.13)
        p('Heel guard',rect(82.2,90.2,.55,22,.35),9.72,10.75,A,.23)
        p('Heel gasket',rect(82.2,90.2,22.25,23.2,.15),10.16,10.52,D,.08)
        p('Lintel locator',rect(81.9,83.8,221.6,264.8,.68),10.04,10.49,G,.12)
        p('Soft locator filament',rect(82.34,83.35,222.8,263.6,.4),10.42,10.58,L,.055)
        p('Lintel shoulder',[(34,270.5),(80.48,270.5),(80.48,275),(84,278.52),
                               (78.72,283.8),(34,283.8)],7.32,10.45,C,.35)
        p('Header split line',rect(43.5,70.8,273.1,274.2,.42),10.28,10.62,P,.09)
        p('Status rim',rect(41.9,44.1,276,282,.65),10.32,10.89,A,.105)
        p('Upper guide ramp',[(79.5,264.8),(83,264.8),(83,273),(72,273),(72,269),(76.9,269)],
          5.18,7.45,D,.18)
    m.box('Head pocket',-95.8,95.8,-9.8,1.02,269,282,D,.25)
    m.prism('Spandrel',rect(-90.96,90.96,269.82,289.95,4),.22,7.09,D,.32)
    m.box('Upper runner',-80.5,80.5,5.22,7.64,269,271.04,K,.15)
    m.prism('LED escutcheon',rect(-39.1,39.1,271.4,291.6,3.05),7.02,11.64,A,.32)
    m.prism('Floating shadow',rect(-38.36,38.36,272.09,290.91,2.66),11.31,12.52,K,.21)
    m.prism('Bonded display glass',rect(-36,36,273.5,289.5,1.7),12.25,13,G,.14)
    m.box('Walkable sill',-80.2,80.2,-12.8,10.6,.02,.85,A,.12)
    for y in (-5.6,-2.6,1.4,4.4,7.4):
        m.box('Sill channel',-79.54,79.54,y-.34,y+.34,.79,.91,K,.032)
    m.prism('Keypad back box',rect(-114.6,-93.4,93.25,139.75,3.4),1.02,4.55,D,.39)
    m.prism('Keypad rolled edge',rect(-114.32,-93.68,93.8,139.2,2.9),4.38,5.97,A,.26)
    m.prism('Continuous dead front',rect(-113.46,-94.54,94.77,138.23,2.45),5.82,6.7,G,.17)
    for z in (106,127):
        m.prism('Satin key rim',rect(-112.15,-95.85,z-8.15,z+8.15,2.6),6.44,7.49,B,.18)
        m.prism('Smoked key',rect(-111.61,-96.39,z-7.61,z+7.61,2.46),7.32,8.39,D,.21)
    for x in (-110.6,-97.4):
        m.fastener(x,6.62,116.5,.53,'Call station')



def front_wall(m):
    # The entire station is on the door return. It faces -Y into the car.
    for s in (-1,1):
        def f(n,x0,x1,z0,z1,y0,y1,mat,c=.45,b=.1):
            m.prism(n,[(s*x,z) for x,z in rect(x0,x1,z0,z1,c)],y0,y1,mat,b)
        f('Front closure',79.83,119.57,.1,281.2,-9.05,-4.1,D,0,0)
        f('Front leg',80.15,119.53,1.12,18.94,-9.46,-8.99,A)
        f('Front fold',80.15,119.53,19.48,266.74,-9.42,-8.93,B,.84,.14)
        f('Slam edge',79.61,81.02,.87,268.9,-9.52,-8.1,K,.25,.092)
        f('Brushed reveal',81.08,81.98,1.27,267.77,-9.55,-9.08,A)
        f('Corner channel',117.92,119.56,1,277,-9.64,-8.33,D)
        f('Corner fold',119.11,119.58,.08,281.5,-18.29,-7.14,P,.09,.044)
        f('Crown block',79.89,119.51,267.2,278.12,-9.72,-8.98,P)
        f('Vertical service seam',83.78,116.23,30.2,34.5,-9.64,-9.39,P,.81)
        for j in range(4):
            f('Inset fastener',86+j*8.22,87.91+j*8.22,31.6,33.1,-9.78,-9.46,D,.55,.06)
    m.box('Reverse lintel',-79.8,79.8,-10.4,-9.47,269.12,276.83,A,.12)
    m.prism('Header slot',rect(-54,54,270,275.2,1.3),-10.72,-10.17,K,.18)
    m.prism('Header light',rect(-52,52,271.76,273.44,.58),-10.91,-10.57,L,.09)
    # Service pocket opposite the buttons does not suggest another switch.
    m.prism('Maintenance reveal',rect(85,115.3,45.4,84.22,2.3),-9.56,-9.34,D,.08)
    m.prism('Access door',rect(85.65,114.65,46.08,83.58,1.73),-9.68,-9.46,B,.091)
    for i in range(4):
        z=51.03+2.4*i
        m.prism('Return perforation',rect(90.3,110.1,z,z+.69,.3),-9.82,-9.61,P,.054)
    # CNC insert with a single glass plate, bonded display, acoustic slots and a
    # recessed directional rocker. Both illuminated parts use the TC_Lens slot.
    def q(n,width,z0,z1,a,b,mat,clip=1,bevel=.07):
        m.prism(n,rect(-100-width/2,-100+width/2,z0,z1,clip),a,b,mat,bevel)
    q('Console shadow',35.56,89.9,183.1,-9.63,-9.27,K,3.8)
    q('Diamond cut bezel',34.98,90.32,182.68,-10.05,-9.52,A,3.66,.12)
    q('Anodised inner step',32.76,91.33,181.67,-10.31,-9.98,D,2.94)
    q('Flush dark glass',31.4,92,181,-10.4,-10.21,G,2.54,.052)
    q('Upper display surround',29.6,152,168,-10.52,-10.33,K,1.08,.052)
    q('Display aperture',28.73,152.51,167.49,-10.56,-10.46,G,.68,.038)
    q('Lower display trace',26.2,148.45,148.85,-10.58,-10.31,B,.18,.04)
    q('Selector rim',22.52,110.62,135.38,-10.71,-10.26,A,3.12)
    q('Selector gasket',21.74,111.01,134.99,-10.86,-10.66,K,2.94)
    q('Change floor',20,112,134,-11.01,-10.76,D,2.5,.076)
    for s in (-1,1):
        arrow=[(-6.4,3.64),(0,9.35),(6.4,3.64),(4.72,1.96),(0,6.15),(-4.72,1.96)]
        m.prism('Switch glyph',[(x-100,123+s*z) for x,z in arrow],-11.16,-10.88,L,.06)
    for j in range(9):
        x=-111+j*2.75
        m.prism('Voice slot',rect(x-.54,x+.54,172.19,175.39,.46),-10.53,-10.36,K,.052)
    q('Confirmation trim',18.2,102.58,105.42,-10.47,-10.26,K,.8)
    q('Confirmation light',16,103.35,104.65,-10.55,-10.42,L,.5,.044)


def car_sides(m):
    for s in (-1,1):
        def ywall(n,pr,a,b,mat,bevel=0):
            side_plate(m,n,s,pr,a,b,mat,bevel)
        # The exterior cladding starts at X=120.78. The shell stays behind it.
        ywall('Side seal',rect(-265,-12.08,-.77,281.96),120.08,120.48,D)
        for i,(y,Y) in enumerate(((-263.1,-202.56),(-202.04,-136.61),
                                   (-136.09,-70.66),(-70.14,-12.17))):
            ywall('Skirt cassette',rect(y,Y,.9,16.49,.37),119.67,120.2,A,.09)
            ywall('Lower capsule',rect(y,Y,19.08,88.69,.85),119.96,120.18,S,.08)
            ywall('Wainscot cap',rect(y,Y,86.83,88.45,.33),119.72,120.06,B,.08)
            ywall('Sidewall panel',rect(y,Y,98.33,259.23,1.2),119.95,120.23,C,.093)
            ywall('Ceiling edge',rect(y,Y,261,277.15,.54),119.65,120.25,B,.13)
        ywall('Rail backing',rect(-263,-12.17,89.2,97.82,.51),119.82,120.26,K,.13)
        ywall('Lower cove',rect(-256,-18,17.12,17.88,.34),119.92,120.15,L,.052)
        ywall('Upper cove',rect(-257,-17,259.69,260.47,.35),119.86,120.18,L,.054)
        for yc in (-231.61,-39.65):
            # Slender flush vertical cassettes: no interactive panel on either side.
            ywall('Indirect light channel',rect(yc-3.17,yc+3.17,105.53,252.14,2.34),119.48,120.04,P,.18)
            ywall('Reflector',rect(yc-2.32,yc+2.32,106.4,251.28,1.59),119.13,119.55,A,.09)
            ywall('Slim cove',rect(yc-.92,yc+.92,108.56,249.13,.67),118.94,119.32,L,.076)
        for yc in (-136.35,):
            for z in (106,247):
                ywall('Panel registration',rect(yc-1.46,yc+1.46,z,z+4.8,.57),119.48,120.13,A,.13)
        for y in (-228,-138,-44):
            ywall('Rail bracket',rect(y-2.91,y+2.91,90.46,96.55,.82),115.1,120.1,A,.24)
            ywall('Isolation collar',rect(y-3.55,y+3.55,89.95,97.04,1.21),118.79,120.03,B,.2)


def car_back(m):
    # Five cladding modules with inset returns and independent illumination.
    m.box('Rear tub',-120.39,120.39,-266.1,-263.68,-.67,281.76,D)
    spans=[(-119.98,-82.35),(-81.71,-56.96),(-56.35,56.35),
           (56.96,81.71),(82.35,119.98)]
    for x,X in spans:
        m.prism('Rear toe kick',rect(x,X,.96,16.48,.46),-264,-262.91,A,.18)
        m.prism('Rear skirt',rect(x,X,19.13,88.63,1.05),-264.04,-263,S,.22)
        m.prism('Rear rail seam',rect(x,X,86.87,88.47,.42),-263.5,-262.78,B,.094)
        m.prism('Back cap',rect(x,X,261.03,277.37,.62),-263.84,-262.85,B,.16)
        accent=57<abs(.5*(x+X))<82
        m.prism('Rear light cassettes' if accent else 'Rear porcelain',rect(x,X,98.35,259.24,1.3),
                -264.05,-263,S if accent else C,.24)
    m.prism('Rear impact strip',rect(-120,120,89.2,97.83,.61),-263.82,-263.11,K,.14)
    m.prism('Rear courtesy light',rect(-114,114,17.12,17.88,.29),-263.82,-263.12,L,.089)
    m.prism('Rear cornice light',rect(-114,114,259.69,260.47,.29),-263.82,-263.11,L,.091)
    for x in (-85,0,85):
        m.prism('Rear rail pad',rect(x-3.6,x+3.6,89.95,97.04,1.21),-263.39,-262.14,B,.21)
        m.prism('Rear rail bracket',rect(x-2.91,x+2.91,90.46,96.55,.82),-263.24,-258.12,A,.23)
    for s in (-1,1):
        def side(n,outline,y0,y1,mat,b=.13):
            m.prism(n,[(s*x,z) for x,z in outline],y0,y1,mat,b)
        side('Inset trim',[(58.1,98.95),(63.07,103.92),(63.07,253.69),(58.1,258.66)],-263.19,-262.62,A)
        side('Rear channel',rect(65.12,75.12,104.74,252.81,3.02),-263.13,-262.64,D)
        side('Rear light rail',rect(68.33,71.92,108.45,249.17,1.03),-262.79,-262.34,L,.12)
        side('Rear accent',rect(79.57,80.85,102.19,255.43,.58),-263.3,-262.82,A,.069)
        for j in range(4):
            x=92.42+4.11*j
            side('Inset return grille',rect(x,x+1.67,36.24,70.17,.67),-263.29,-262.77,P,.09)
        # Reuse the cast hourglass silhouette, enlarged for the wider car.
        outline=[(-18,17),(18,17),(18,13.4),(5.2,.84),(1.44,4.47),(10.42,13.4),
                 (-10.42,13.4),(-1.44,4.47),(-5.2,.84),(-18,13.4)]
        m.prism('Hourglass chamfer',[(x*1.29,179+s*z*1.29) for x,z in outline],-263.18,-262.32,P,.19)
        m.prism('Index wedge',[(x*1.29,179+s*z*1.29) for x,z in [(-5.41,10.96),(5.41,10.96),(0,5.5)]],
                -263.22,-262.27,S,.13)
    m.prism('Time point',[(0,175.32),(3.68,179),(0,182.68),(-3.68,179)],-263.19,-262.21,L,.13)


def rail(m):
    # Continuous bent handrail, including both returns against the side walls.
    path=[(-119.91,-28.05,-1,0)]
    for i in range(6):
        a=i*math.pi/10
        path.append((-118.5+3.44*math.sin(a),-31.49+3.44*math.cos(a),-math.sin(a),-math.cos(a)))
    for i in range(8):
        a=i*math.pi/14
        path.append((-105.06-10*math.cos(a),-248.06-10*math.sin(a),-math.cos(a),-math.sin(a)))
    path+= [(-x,y,-a,b) for x,y,a,b in path[::-1]]
    # Tangent frame begins on the outer side of the tube.
    path[0]=(-119.97,-28.05,0,-1)
    path[-1]=(119.97,-28.05,0,-1)
    sections=[[(x+a*2.06*math.cos(i*math.tau/12),y+b*2.06*math.cos(i*math.tau/12),
                93.43+1.94*math.sin(i*math.tau/12)) for i in range(12)] for x,y,a,b in path]
    m.loft('Continuous steel handrail',sections,A)


def deck(m):
    def tile(n,outline,lo,hi,mat,b=.033):
        m.prism(n,outline,lo,hi,mat,b,axis='Z')
    m.box('Floor pan',-119.97,119.97,-264.47,-12.05,-1.08,.36,D)
    m.box('Floor joint',-119.76,119.76,-263.67,-12.81,.29,.65,K)
    for s in (-1,1):
        for y,Y in ((-263.19,-138.13),(-137.77,-12.84)):
            tile('Anti-slip slab',[(s*x,h) for x,h in rect(.17,119.76,y,Y,.37)],.58,.85,S,.072)
        tile('Corner shoe',[(s*x,y) for x,y in rect(80.11,119.57,-12.93,-8.87)],.12,.84,A)
        edge=[(0,-254.02),(98.58,-254.02),(109.87,-242.73),(109.87,-33.17),(99.04,-22.34),
              (80.21,-22.34),(80.21,-24.16),(98.18,-24.16),(108.06,-34.04),(108.06,-241.86),
              (97.73,-252.19),(0,-252.19)]
        tile('Perimeter inlay',[(s*x,y) for x,y in edge],.79,.968,A)
        for j in range(3):
            x=74.51-j*4.17
            tile('Sill registration',[(s*x,y) for x,y in [(x,-22.34),(x-2.38,-22.34),
                 (x-4.19,-24.16),(x-1.81,-24.16)]],.78,.97,A)


def ceiling(m):
    def p(n,outline,z,Z,slot,b=.09):
        m.prism(n,outline,z,Z,slot,b,axis='Z')
    m.box('Roof',-120.02,120.02,-265,-12.19,280.6,283.14,D)
    m.box('Front roof seal',-119.45,119.45,-15.2,-8.74,278.02,281.07,P)
    for s in (-1,1):
        def q(n,poly,z,Z,mat,b=.13):
            p(n,[(s*x,y) for x,y in poly],z,Z,mat,b)
        q('Overhead shoulder',rect(96.96,120.04,-264.12,-12.5,2.88),275.53,281.05,B,.28)
        q('Overhead inset',rect(99.52,116.72,-256.56,-19.43,2.01),275.2,275.67,D)
        q('Wall washer',rect(108.36,111.23,-253,-22.98,1.08),275.05,275.68,L,.09)
        for y,Y in ((-264.18,-138.92),(-137.96,-10.16)):
            q('Floating ceiling',rect(21.28,95.65,y,Y,4.18),277.87,281.16,C,.26)
            q('Light recess',rect(39.66,77.11,y+4.47,Y-4.47,5.32),277.32,278.14,P,.19)
            q('Recess bevel',rect(41.02,75.75,y+5.83,Y-5.83,4.31),276.71,277.52,A,.18)
            q('Diffusing blade',rect(43.54,73.23,y+8.35,Y-8.35,3.76),276.28,277.01,L,.21)
        q('Air return rails',rect(15.1,19.89,-259.34,-14.74,1.93),276.21,281.07,A)
    p('Air return',rect(-14.03,14.03,-258.32,-16.59,3.32),277.81,281.11,P,.17)
    for y in (-204,-71):
        p('Intake',rect(-10.7,10.7,y-44.2,y+44.2,2.03),277.19,278.12,D,.12)
        for j in range(-5,6):
            p('Intake grille',rect(-9.05,9.05,y+7.58*j-1.46,y+7.58*j+1.46,.56),276.86,277.39,B,.11)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for key,data in palette.items():
        mat=bpy.data.materials.new(key)
        mat.diffuse_color=(*data['color_linear'],1)
        mat.metallic=data['metallic']
        mat.roughness=data['roughness']
        fab.MATERIALS[key]=mat
    m=Asset('SM_LiftCabWide')
    for part in (entrance,front_wall,car_sides,car_back,rail,deck,ceiling):
        part(m)
    info=m.export()
    info['fbx']=m.name+'.fbx'
    manifest={'models':{m.name:info},'material_slots':{k:colors[k] for k in info['slots']}}
    (HERE/'lifts.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(manifest))
    return [m]


if __name__=='__main__':
    main()
