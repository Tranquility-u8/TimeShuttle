"""Rebuild the Lab R17 two-leaf lift kit with Blender 4.5 or its bpy module.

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
ROOT = Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else HERE.parents[3]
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
colors['TC_Lens'] = '/Game/Environment/Chapter1/CentralHall/Environment/Materials/MI_HallStatusLens'
A, B, C, D = 'TC_Alloy','TC_Brushed','TC_Ceramic','TC_Graphite'
S, K, G, L, P = 'TC_Slate','TC_Seal','TC_Optic','TC_Lens','TC_Support'


def side_plate(m, name, side, yz, a, b, material, bevel=0):
    """Extrude a YZ profile, reflecting across the passage centre if required."""
    n = len(yz)
    pts = [(side*x,y,z) for x in (a,b) for y,z in yz]
    faces = [list(range(n)),list(range(n,2*n))]
    faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return m.geometry(name,pts,faces,material,bevel)


def profile(x0,x1,z0,z1,t=0):
    return rect(x0,x1,z0,z1,t)


def leaf(side, stock):
    m=Asset('SM_LiftLeaf'+('A' if side<0 else 'B'))
    def plate(name, outline, back, front, mat, bevel=.14):
        m.prism(name,[(side*x,z) for x,z in outline],back,front,mat,bevel)
    kit.stock_panel(m,min(side*.45,side*79.95),max(side*.45,side*79.95),1.13,269.33,1.55,2.8,P,stock)
    plate('Folded inner face',rect(.44,79.92,1.08,269.35,.42),1.23,1.84,S)
    plate('Inner reveal',rect(3.8,75.2,12.4,264.4,1.2),.87,1.33,B)
    plate('Interlock',rect(.18,2.56,1.09,269.34,.22),1.03,4.63,K)
    plate('Steel meeting stile',rect(1.32,3.06,1.42,269.2,.16),2.45,4.94,A)
    plate('Rolled face',[(3.47,22),(63.7,22),(72.1,30.4),(72.1,256.4),(62,266.5),(3.47,266.5)],2.61,4.14,B,.32)
    plate('Outer vertical reveal',[(64.6,22),(78.9,22),(78.9,266.5),(63,266.5),
                                    (72.96,256.54),(72.96,30.36)],2.7,4.42,S,.24)
    plate('Exposed rail edge',rect(76.1,78.7,23.7,264.7,.8),4.23,4.99,A,.12)
    plate('Skirt',[(3.48,2.42),(78.9,2.42),(78.9,21),(3.48,21)],2.68,4.26,A,.28)
    plate('Inset band',rect(5.45,76.8,5.1,6.1,.26),4.1,4.42,P,.08)
    plate('Narrow marker',[(58.2,263.2),(61.2,263.2),(68.4,256),(65.4,256)],4.1,4.36,A,.08)
    plate('Vertical joint shadow',rect(5.25,5.99,45,230,.28),4.1,4.31,P,.045)
    plate('Grip channel',rect(5.02,6.33,119,152,.48),4.26,4.65,K,.1)
    plate('Locator',rect(5.26,6.09,121,150,.3),4.61,4.87,'TC_Index',.065)
    return m


def call_arrow(up):
    m=Asset('SM_LiftCall'+('Up' if up else 'Down'))
    form=[(-5.07,-1.85),(0,3.22),(5.07,-1.85),(3.7,-3.22),(0,.48),(-3.7,-3.22)]
    m.prism('Backlit directional key',[(x,z*(1 if up else -1)) for x,z in form],-.13,.13,L,.065)
    return m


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


def car(m):
    # Solid cladding keeps the void and the neighbouring carriages out of sight.
    m.box('Floor pan',-97,97,-204,-10,-1.1,.56,K)
    for s in (-1,1):
        lo,hi=sorted((s*.19,s*94.89))
        m.box('Slip-resistant floor',lo,hi,-200,-12.95,.42,.85,S,.09)
        lo,hi=sorted((s*88.3,s*90.1))
        m.box('Floor edge',lo,hi,-194.5,-12.98,.79,.943,A,.04)
        lo,hi=sorted((s*94.9,s*99.7))
        m.box('Side tub',lo,hi,-206,-5,-.41,282,D)
        def plane(name,a,b,c,d,x0,x1,mat,clip=.55,bevel=.11):
            side_plate(m,name,s,rect(a,b,c,d,clip),x0,x1,mat,bevel)
        for y0,y1 in [(-201.5,-142),(-141.3,-80),(-79.3,-7.6)]:
            plane('Car interior skirt',y0,y1,1.1,18.6,93.6,95.4,A)
            plane('Below handrail',y0,y1,19.23,88.8,93.9,95.1,S,1.1,.19)
            plane('Upper wall capsule',y0,y1,97,262.8,93.63,95.3,C,1.3,.2)
            plane('Head trim',y0,y1,263.3,279.3,93.12,95.2,B)
        plane('Handrail mounting channel',-197,-9,89.7,96.26,93.97,95.39,K)
        plane('Kick light',-190,-19,18.64,19.18,93.82,94.76,L,.18,.04)
        # Elliptic rolled rail with three standoffs.
        for y in (-178,-131,-92):
            plane('Handrail lug',y-2.38,y+2.38,90,96,86.07,94.48,A,.66,.31)
        ring=[(s*(86.02+2.11*math.cos(math.tau*i/12)),93.42+1.92*math.sin(math.tau*i/12))
              for i in range(12)]
        m.loft('Side handrail',[[(x,y,z) for x,z in ring] for y in (-184,-85)],A,.12)
        plane('Service air grille',-72,-24,71,83,93.31,94.68,D,1.22)
        for z in (73.1,75.7,78.3,80.9):
            plane('Return fin',-69.9,-26.1,z-.41,z+.41,92.94,93.42,P,.3,.05)
        for y in (-191,-18):
            plane('Perimeter reveal',y-1.93,y+1.93,106,256,93.18,94,D,1.2)
            plane('Perimeter line',y-.84,y+.84,109,253,92.93,93.41,L,.67,.09)
    m.box('Rear sandwich',-98,98,-205,-201.7,.1,281,D)
    m.prism('Rear fascia',rect(-93.5,93.5,1.17,18.63,.8),-202,-199.66,A,.24)
    for x0,x1 in [(-93.45,-54.5),(-53.74,53.74),(54.5,93.45)]:
        m.prism('Lower rear cassette',rect(x0,x1,19.26,88.8,1.2),-202,-199.8,S,.25)
        m.prism('Rear acoustic panel',rect(x0,x1,97.4,262.8,1.32),-202,-199.78,C,.26)
        m.prism('Rear head rail',rect(x0,x1,263.3,278.5,1.5),-202,-199.28,B,.25)
    m.box('Rear low louvre',-93.21,93.21,-201.79,-199.87,89.39,96.77,K,.11)
    for x in (-73,0,73):
        m.box('Rail mount',x-2.7,x+2.7,-200.64,-191.74,90.2,95.95,A,.4)
    m.loft('Back handrail',[[(x,-191.21+2.15*math.cos(math.tau*i/12),93.42+1.92*math.sin(math.tau*i/12))
                             for i in range(12)] for x in (-83.3,83.3)],A,.14)
    for s in (-1,1):
        x=s*55.9
        m.prism('Backlight rail',rect(x-1.2,x+1.2,104,255,.6),-200.2,-199.47,D,.13)
        m.prism('Backlight',rect(x-.57,x+.57,106,253,.47),-199.58,-199.32,L,.08)
    # A machined hourglass inlay on the rear wall. No contextual floor label.
    for s in (-1,1):
        outline=[(-18,17),(18,17),(18,13.4),(5.2,.84),(1.44,4.47),(10.42,13.4),
                 (-10.42,13.4),(-1.44,4.47),(-5.2,.84),(-18,13.4)]
        m.prism('Hourglass chamfer',[(x,179+s*z) for x,z in outline],-200,-199.36,P,.15)
        m.prism('Index wedge',[(x,179+s*z) for x,z in [(-5.41,10.96),(5.41,10.96),(0,5.5)]],
                -199.83,-199.31,S,.1)
    m.prism('Time point',[(0,176.13),(2.87,179),(0,181.87),(-2.87,179)],-199.84,-199.22,L,.12)
    m.box('Closed roof',-98,98,-206,-6,279.04,282.34,D,.12)
    for s in (-1,1):
        x=s*56.5
        for y in (-155,-59):
            m.prism('Ceiling coffer',rect(x-35.8,x+35.8,y-46.8,y+46.8,3),277.8,279.3,B,.28,axis='Z')
            m.prism('Light recess',rect(x-10.4,x+10.4,y-44.7,y+44.7,3),277.12,278.01,D,.19,axis='Z')
            m.prism('Overhead strip',rect(x-8.1,x+8.1,y-42.1,y+42.1,2.32),276.85,277.26,L,.15,axis='Z')
    m.box('Ventilation spine',-19.91,19.91,-201,-9,277.81,279.18,P,.26)
    for i in range(9):
        m.box('Supply slot',-14.8,14.8,-129+6*i,-126.62+6*i,277.43,277.91,D,.14)
    # Entering the car facing -Y, the switch is to the passenger's left (-X).
    def inside(name,yz,lo,hi,mat,b=.12):
        side_plate(m,name,-1,yz,lo,hi,mat,b)
    inside('Transfer console',rect(-73.6,-44.4,99,155,3.26),90.78,94.2,D,.38)
    inside('Anodised sleeve',rect(-72.9,-45.1,99.8,154.2,3),89.66,90.91,A,.18)
    inside('Transfer glass',rect(-71.84,-46.16,100.78,153.22,2.7),89.02,89.79,G,.21)
    inside('Rim',rect(-69.7,-48.3,112.3,141.7,3.6),88.59,89.25,B,.14)
    inside('Switch',rect(-68.82,-49.18,113.2,140.8,2.9),87.99,88.76,D,.16)
    for s in (-1,1):
        f=[(-6.4,4.73),(0,11.13),(6.4,4.73),(4.77,3.1),(0,7.87),(-4.77,3.1)]
        inside('Shuttle arrow',[(y-59,127+s*z) for y,z in f],87.74,88.12,L,.08)
    for i in range(5):
        y=-66.9+3.48*i
        inside('Station grille',rect(y,y+1.81,145,149.6,.65),88.78,89.25,P,.11)
    inside('Status',rect(-63.1,-54.9,106.12,107.39,.42),88.78,89.25,L,.085)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for key,data in palette.items():
        mat=bpy.data.materials.new(key)
        mat.diffuse_color=(*data['color_linear'],1)
        mat.metallic=data['metallic']
        mat.roughness=data['roughness']
        fab.MATERIALS[key]=mat
    stock=kit.source_meshes(kit.TRAINING/'SM_TR_Door_inset_front_panel.fbx')[0]
    portal=Asset('SM_LiftPortal')
    entrance(portal)
    car(portal)
    models=[portal,leaf(-1,stock),leaf(1,stock),call_arrow(True),call_arrow(False)]
    result={}
    for m in models:
        info=m.export()
        info['fbx']=m.name+'.fbx'
        result[m.name]=info
    manifest={'models':result,'material_slots':{k:colors[k] for k in sorted({s for m in result.values() for s in m['slots']})}}
    (HERE/'lifts.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(manifest))
    return models


if __name__=='__main__':
    main()
