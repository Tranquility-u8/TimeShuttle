"""Lower hall wall returns. Build with Blender in UE centimetres. No collision geometry."""
import bpy, math, json, hashlib
from mathutils import Vector
from pathlib import Path
root=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=.01
bpy.context.preferences.filepaths.save_version=0
layout={}
swatches={'Panel':(.61,.6,.56),'Joint':(.13,.14,.16),'Graphite':(.052,.062,.071),'Alloy':(.24,.28,.3),'WallCool':(.34,.37,.38),'Lens':(.85,.92,1.)}
for name,col in swatches.items():
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*col,1)
class Unit:
    def __init__(self,side):
        self.name='SM_AftershockReturn'+('West' if side<0 else 'East')
        self.pivot=(side*2400,-1060,240)
        self.points=[];self.faces=[];self.slots=[];self.indices=[]
    def face(self,pts,n,slot):
        local=[Vector((x-self.pivot[0],self.pivot[1]-y,z-self.pivot[2])) for x,y,z in pts]
        cross=(local[1]-local[0]).cross(local[2]-local[0])
        assert cross.length>.001,(pts,n,slot)
        if cross.dot(Vector((n[0],-n[1],n[2])))<0:local.reverse()
        self.faces.append(tuple(range(len(self.points),len(self.points)+len(pts))))
        self.points+=local
        if slot not in self.slots:self.slots.append(slot)
        self.indices.append(self.slots.index(slot))
    def export(self):
        mesh=bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.points,[],self.faces)
        mesh.update()
        assert not mesh.validate()
        for slot in self.slots:mesh.materials.append(bpy.data.materials[slot])
        uv=mesh.uv_layers.new(name='Surface')
        unique=set()
        for f,k in zip(mesh.polygons,self.indices):
            signature=tuple(sorted(tuple(round(x,4) for x in mesh.vertices[j].co) for j in f.vertices))
            assert signature not in unique and f.area>.001
            unique.add(signature)
            f.material_index=k
            axis=max(range(3),key=lambda i:abs(f.normal[i]))
            p,q=[i for i in range(3) if i!=axis]
            for l in f.loop_indices:
                v=mesh.vertices[mesh.loops[l].vertex_index].co
                uv.data[l].uv=v[p]/160,v[q]/160
        ob=bpy.data.objects.new(self.name,mesh)
        scene.collection.objects.link(ob)
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        bpy.context.view_layer.objects.active=ob
        dest=root/(self.name+'.fbx')
        bpy.ops.export_scene.fbx(filepath=str(dest),use_selection=True,object_types={'MESH'},axis_forward='-Y',axis_up='Z',
            apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',mesh_smooth_type='FACE',bake_anim=False,add_leaf_bones=False)
        ob.location=(self.pivot[0],-self.pivot[1],self.pivot[2])
        pts=[(v.x+self.pivot[0],self.pivot[1]-v.y,v.z+self.pivot[2]) for v in self.points]
        layout[self.name]=dict(pivot=self.pivot,slots=self.slots,bounds=[[fn(x) for x in zip(*pts)] for fn in (min,max)],
            triangles=sum(len(f)-2 for f in self.faces),hash=hashlib.sha256(dest.read_bytes()).hexdigest())

class Run:
    # a,b are distances on the other horizontal axis in world space.
    def __init__(self,axis,base,sign):
        self.axis=axis;self.base=base;self.sign=sign
    def xyz(self,a,z,d):
        s=self.base+self.sign*d
        return (s,a,z) if self.axis==0 else (a,s,z)
    def face(self,p,slot,n=(0,0,1)):
        x,y,d=n
        shape.face([self.xyz(*v) for v in p],(self.sign*d,x,y) if self.axis==0 else (x,self.sign*d,y),slot)
    def rect(self,a,b,c,d,k,slot):
        self.face([(a,c,k),(b,c,k),(b,d,k),(a,d,k)],slot)
    def block(self,a,b,c,d,k,t,slot):
        self.rect(a,b,c,d,t,slot)
        for x,n in [(a,-1),(b,1)]:
            self.face([(x,c,k),(x,d,k),(x,d,t),(x,c,t)],slot,(n,0,0))
        for z,n in [(c,-1),(d,1)]:
            self.face([(a,z,k),(b,z,k),(b,z,t),(a,z,t)],slot,(0,n,0))
    def wall(self,a,b,holes=(),pitch=222):
        zs=sorted({0,18,166,311,472,495,*[z for _,_,l,h in holes for z in (l,h)]})
        for z,Z in zip(zs,zs[1:]):
            solids=[(a,b)]
            for x,y,l,h in holes:
                if l<Z and h>z:
                    solids=[r for i,j in solids for r in ((i,min(j,x)),(max(i,y),j)) if r[1]-r[0]>.01]
            for i,j in solids:
                self.rect(i,j,z,Z,1.39,'Joint')
                count=max(1,round((j-i)/pitch))
                for k in range(count):
                    start=i+k*(j-i)/count
                    end=i+(k+1)*(j-i)/count
                    slot='Graphite' if z==0 else ('WallCool' if z>=472 else 'Panel')
                    lip=.32
                    self.rect(start+lip,end-lip,z+lip,Z-lip,2.05 if z==0 else 1.64,slot)
                    if z==0 and end-start>24:self.rect(start+1.4,end-1.4,14.2,15.1,2.26,'Alloy')
        return self
    def lamp(self,y):
        self.block(y-89,y+89,347,365,1.34,8.2,'Graphite')
        self.block(y-83,y+83,348,355,7.9,9.4,'Alloy')
        self.rect(y-80,y+80,349,354,9.64,'Lens')
        self.face([(y-80,347.8,9.65),(y+80,347.8,9.65),(y+80,347.8,2.4),(y-80,347.8,2.4)],'Lens',(0,-1,0))
    def access(self,y):
        for rad,h,k,slot in [(48,24,1.91,'Graphite'),(47.4,23.4,2.15,'WallCool')]:
            self.face([(y+a,96+b,k) for a,b in [(-rad+5,-h),(rad,-h),(rad,h-5),(rad-5,h),(-rad,h),(-rad,5-h)]],slot)
        self.block(y+21,y+36,82,84,2.14,2.48,'Graphite')
        for i in range(6):
            self.rect(y-37,y-18,93+2.2*i,94+2.2*i,2.42,'Joint')

if __name__=='__main__':
    for s in [-1,1]:
        shape=Unit(s)
        # Flatten the 37 mm steps in the template wall. Each door retains its complete clear aperture.
        if s<0:
            exterior=Run(0,-2854.15,1).wall(-3733.32,1454,[(-3366.8,-3166.6,0,340),(-430.1,-109.9,0,340)])
            Run(1,1454,-1).wall(-2854.15,-2545)
            Run(0,-2545,-1).wall(943,1454)
            Run(1,943,-1).wall(-2545,-2075)
            Run(0,-2075,-1).wall(925,943)
        else:
            exterior=Run(0,2898.85,-1).wall(-3733.32,910,[(-3053.4,-2813.2,0,380),(-560.1,-239.9,0,380)])
            Run(1,910,-1).wall(2497.1,2898.85)
            Run(0,2497.1,-1).wall(910,943)
            Run(1,943,-1).wall(2075,2497.1)
            Run(0,2075,1).wall(925,943)
        # Cover exposed shell inside each jamb and the underside of the lintel.
        x0,x1=(-2852.3,-2890) if s<0 else (2897,2935)
        portals=[(-3366.8,-3166.6,340),(-430.1,-109.9,340)] if s<0 else [(-3053.4,-2813.2,380),(-560.1,-239.9,380)]
        for low,high,head in portals:
            for y,n in [(low,1),(high,-1)]:
                Run(1,y,n).rect(min(x0,x1),max(x0,x1),0,head,.26,'Graphite')
            shape.face([(x0,low,head-.3),(x0,high,head-.3),(x1,high,head-.3),(x1,low,head-.3)],(0,0,-1),'Graphite')
        for y1,y2 in [(-2231.9,-2183.3),(-1116.7,-1068.1)]:
            for x,n in [(s*2099.9,s),(s*2340.1,-s)]:
                Run(0,x,n).rect(y1,y2,0,340,.26,'Graphite')
            shape.face([(s*2099.9,y1,339.72),(s*2340.1,y1,339.72),(s*2340.1,y2,339.72),(s*2099.9,y2,339.72)],(0,0,-1),'Graphite')
        exterior.lamp(342)
        exterior.lamp(-1680)
        exterior.access(343)
        exterior.access(-1348)
        a,b=sorted((s*1890,s*2550))
        j,k=sorted((s*2099.9,s*2340.1))
        Run(1,925,-1).wall(*sorted((s*1950,s*2075)))
        # Exterior returns, plus the faces seen through the existing observation glass.
        Run(1,-1070,1).wall(a,b,[(j,k,0,340)])
        Run(0,2550*s,s).wall(-2230,-1070).access(-1310)
        Run(0,2505*s,-s).wall(-2185,-1115).access(-1830)
        Run(0,1935*s,s).wall(-2185,-1115,[(-1960.1,-1339.9,90,330)])
        for y,normal in [(-1115,-1),(-2185,1)]:
            Run(1,y,normal).wall(*sorted((s*1935,s*2505)),[(j,k,0,340)])
        # Narrow graphite nosings fold over exposed vertical edges, including the join to the existing glass link.
        for x in (1890*s,2550*s):
            run=Run(0,x,s if abs(x)>2000 else -s)
            for y in (-2230,-1070):
                run.block(y-2.55,y+2.55,0,495,-2.55,2.55,'Graphite')
        Run(0,-2854.15 if s<0 else 2898.85,-s).block(-3736,-3732.1,0,495,-4.2,2.55,'Graphite')
        shape.export()
    (root/'perimeter.json').write_text(json.dumps(layout,indent=2)+'\n',encoding='utf8')
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'HallReturns.blend'),compress=True)
