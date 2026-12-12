"""Run inside UE 5.6 on Map_LabV39 only. Preview imports private assets but never saves a map."""
import unreal as u
from pathlib import Path
import json,runpy,hashlib,math
from asset_bridge.importer import _ensure_mi
from asset_bridge.master_material import _import_texture
here=Path(__file__).resolve().parent
dest='/Game/Environment/Chapter1/Aftershock'
tag='Chapter1Aftershock'
prefix='Art_Aftershock_'
folder='Chapter1/Aftershock'
ea=u.EditorAssetLibrary
me=u.MaterialEditingLibrary
cool=(.57,.79,1.)
warm=(1.,.55,.28)
# Keep the lens and the emitted rectangle in the same coordinate system, including roll.
fixture=runpy.run_path(str(here/'install_fixtures.py'))
def emitter(label,default_lumens,rgb,radius):
    spec=fixture['cfg']['layout'][prefix+'Light_'+label]
    lumens=spec['lumens'] if spec['lumens'] is not None else default_lumens
    assert lumens is not None,label
    return label,spec['position'],spec['rpy'],lumens,spec['size'],rgb,radius
lights=[
    emitter('ContainmentKey',31000,(.95,.87,.74),1220),
    emitter('ContainmentFar',21600,(1.,.86,.72),1135),
    emitter('DuctEdge',27000,(.95,.87,.75),1080),
    emitter('ContainmentRim',39200,cool,980),
    emitter('BrokenFeed',None,warm,715),
    emitter('LabSpill',None,cool,723),
    emitter('Calibration',32700,(.95,.87,.77),1265),
    emitter('WestBench',18200,(.95,.87,.77),1225),
    emitter('DoorReturn',None,cool,894),
    emitter('CalibrationRim',None,(1.,.76,.53),1190),
    emitter('Reference',4500,cool,649),
    emitter('GalleryTurn',None,cool,992),
    emitter('LoosePendant',172000,cool,1350),
    emitter('AidStation',62000,(.72,.94,1.),816),
    emitter('TornCable',58000,(.98,.48,.21),905),
    emitter('BrokenWall',None,cool,798),
    emitter('DeskLamp',4900,(.97,.82,.69),348),
    emitter('DoorWash',None,(.94,.78,.6),975),
    emitter('WestStair',129000,cool,1370),
]
def materials():
    spec={k+'_map':'T_TSAftershock_'+v+'.png' for k,v in [('base_color','BaseColor'),('orm','ORM'),('normal','Normal'),('emissive','Emissive')]}
    spec['emissive_strength']=248
    master=ea.load_asset('/Game/Environment/Shared/Materials/M_TS_PropMaster')
    assert master
    skin,paths=_ensure_mi(dest+'/Materials','MI_AftershockAtlas',master,spec,here,dest+'/Textures')
    texture=ea.load_asset(next(path for path in paths if path.endswith('_Emissive')))
    texture.set_editor_property('mip_gen_settings',u.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    assert ea.save_loaded_asset(texture,False)
    mask=_import_texture(here/'T_TSAftershock_Residue.png',dest+'/Textures','T_TSAftershock_Residue',kind='color')
    path=dest+'/Materials/M_AftershockResidue'
    if ea.does_asset_exist(path):
        soot=ea.load_asset(path)
    else:
        soot=u.AssetToolsHelpers.get_asset_tools().create_asset('M_AftershockResidue',dest+'/Materials',u.Material,u.MaterialFactoryNew())
    soot.modify()
    me.delete_all_material_expressions(soot)
    soot.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
    soot.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
    t=me.create_material_expression(soot,u.MaterialExpressionTextureSample,-405,0)
    t.set_editor_property('texture',mask)
    assert me.connect_material_property(t,'RGB',u.MaterialProperty.MP_EMISSIVE_COLOR)
    assert me.connect_material_property(t,'A',u.MaterialProperty.MP_OPACITY)
    me.recompile_material(soot)
    assert ea.save_loaded_asset(soot,False)
    return {'Ceramics':skin,'Residue':soot}
def install(save=False,refresh=True):
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert world.get_path_name()=='/Game/Maps/Map_LabV39.Map_LabV39'
    level=u.get_editor_subsystem(u.LevelEditorSubsystem)
    assert not level.is_in_play_in_editor()
    assert not u.EditorLoadingAndSavingUtils.get_dirty_map_packages()
    actors=u.get_editor_subsystem(u.EditorActorSubsystem)
    lookup={a.get_actor_label():a for a in actors.get_all_level_actors()}
    assert all(n in lookup for n in ('Ch1_E1_Mission','Ch1_R2_Sequence','Dis_WallBreach_UpperRight','Dis_Sup_L_CrateOlive2','Art_CH_ReceptionDesk','Ch1_TemporalRegulator'))
    manifest=json.loads((here/'layout.json').read_text())
    meshes={}
    if refresh:
        installer=runpy.run_path(str(here.parent/'CentralHall/Environment/install_environment.py'))
        flag='Interchange.FeatureFlags.Import.FBX'
        prior=u.SystemLibrary.get_console_variable_int_value(flag)
        try:
            u.SystemLibrary.execute_console_command(world,flag+' 0')
            mats=materials()
            for name,part in manifest.items():
                assert hashlib.sha256((here/(name+'.fbx')).read_bytes()).hexdigest()==part['hash']
                meshes[name]=installer['import_mesh'](name,mats,world,part['slots'],source_dir=here,destination=dest)
        finally:
            u.SystemLibrary.execute_console_command(world,flag+' '+str(prior))
    else:
        meshes={k:ea.load_asset(dest+'/Meshes/'+k) for k in manifest}
    placed={}
    def get(label,cls,loc,rot,path):
        label=prefix+label
        a=lookup.get(label)
        if a:
            assert u.Name(tag) in list(a.tags) and isinstance(a,cls)
            a.modify()
            a.set_actor_location_and_rotation(loc,rot,False,True)
        else:
            a=actors.spawn_actor_from_class(cls,loc,rot)
            assert a and a.get_world()==world
            a.set_actor_label(label)
            a.tags=[u.Name(tag)]
        a.set_folder_path(folder+'/'+path)
        a.set_actor_enable_collision(False)
        placed[label]=a.get_name()
        return a
    with u.ScopedEditorTransaction('Chapter 1 - laboratory after the attack'):
        for name,part in manifest.items():
            sub=name[len('SM_Aftershock'):]
            path=sub if sub in ['Containment','Calibration','Skybridge'] else 'Atrium'
            a=get(sub,u.StaticMeshActor,u.Vector(*part['pivot']),u.Rotator(),path)
            c=a.static_mesh_component
            c.modify()
            assert meshes[name]
            c.set_static_mesh(meshes[name])
            c.set_collision_profile_name('NoCollision')
            c.set_editor_property('can_ever_affect_navigation',False)
            c.set_editor_property('generate_overlap_events',False)
            c.set_editor_property('cast_shadow',sub not in ['Meridian','Gallery'])
            c.set_lighting_channels(True,True,False)
            center,extent=a.get_actor_bounds(False)
            delta=max(math.dist(v.to_tuple(),s) for v,s in zip([center-extent,center+extent],part['bounds']))
            assert delta<2,(name,delta,center,extent)
            assert not a.get_actor_enable_collision() and c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
        for label,p,rpy,lum,size,rgb,radius in lights:
            pos=u.Vector(*p)
            a=get('Light_'+label,u.RectLight,pos,fixture['rot'](rpy),'Lighting')
            c=a.rect_light_component
            c.modify()
            c.set_mobility(u.ComponentMobility.MOVABLE)
            c.set_lighting_channels(True,True,False)
            c.set_intensity_units(u.LightUnits.LUMENS)
            c.set_intensity(float(lum))
            c.set_light_color(u.LinearColor(*rgb,1),False)
            c.set_attenuation_radius(float(radius))
            c.set_source_width(float(size[0]))
            c.set_source_height(float(size[1]))
            c.set_editor_property('specular_scale',.18)
            c.set_cast_shadows(False)
    if save:assert level.save_current_level()
    return placed
