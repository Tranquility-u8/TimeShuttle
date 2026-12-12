"""Run in Map_LabV39 after install.py. Reuse the glass-side gallery materials."""
import hashlib,json,math,runpy
from pathlib import Path
import unreal as u
here=Path(__file__).resolve().parent
dest='/Game/Environment/Chapter1/Aftershock'
tag='Chapter1Aftershock'
folder='Chapter1/Aftershock/Atrium/Perimeter'

def install(save=False,refresh=True):
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert world.get_path_name()=='/Game/Maps/Map_LabV39.Map_LabV39'
    level=u.get_editor_subsystem(u.LevelEditorSubsystem)
    assert not level.is_in_play_in_editor()
    assert not u.EditorLoadingAndSavingUtils.get_dirty_map_packages()
    actors=u.get_editor_subsystem(u.EditorActorSubsystem)
    lookup={a.get_actor_label():a for a in actors.get_all_level_actors()}
    assert all(n in lookup for n in ('Art_Aftershock_Gallery','Art_CH_GlassSide_WallEast','Art_CH_GlassSide_WallWest','Art_CH_C0LowerWallPanels'))
    layout=json.loads((here/'perimeter.json').read_text())
    src=here.parent/'CentralHall'
    mats=runpy.run_path(str(src/'GlassSideLinks/install_links.py'))['MATERIALS'].copy()
    mats['Lens']='/Game/Environment/Chapter1/CentralHall/Environment/Materials/MI_HallCeilingDiffuser'
    materials={k:u.load_asset(mats[k]) for part in layout.values() for k in part['slots']}
    assert all(materials.values())
    importer=runpy.run_path(str(src/'Environment/install_environment.py'))['import_mesh']
    flag='Interchange.FeatureFlags.Import.FBX'
    previous=u.SystemLibrary.get_console_variable_int_value(flag)
    meshes={}
    try:
        u.SystemLibrary.execute_console_command(world,flag+' 0')
        for name,part in layout.items():
            assert hashlib.sha256((here/(name+'.fbx')).read_bytes()).hexdigest()==part['hash']
            meshes[name]=importer(name,materials,world,part['slots'],source_dir=here,destination=dest) if refresh else u.load_asset(dest+'/Meshes/'+name)
            assert meshes[name]
    finally:
        u.SystemLibrary.execute_console_command(world,flag+' '+str(previous))
    def get(label,cls,p,r):
        label='Art_Aftershock_'+label
        a=lookup.get(label)
        if a:
            assert isinstance(a,cls) and u.Name(tag) in a.tags
            a.modify()
            a.set_actor_location_and_rotation(p,r,False,True)
        else:
            a=actors.spawn_actor_from_class(cls,p,r)
            a.set_actor_label(label)
            a.tags=[u.Name(tag)]
        a.set_folder_path(folder)
        a.set_actor_enable_collision(False)
        return a
    with u.ScopedEditorTransaction('Finish lower atrium wall returns'):
        for name,part in layout.items():
            a=get(name[len('SM_Aftershock'):],u.StaticMeshActor,u.Vector(*part['pivot']),u.Rotator())
            c=a.static_mesh_component
            c.modify()
            c.set_static_mesh(meshes[name])
            c.set_collision_profile_name('NoCollision')
            c.set_editor_property('can_ever_affect_navigation',False)
            c.set_editor_property('generate_overlap_events',False)
            c.set_editor_property('cast_shadow',False)
            c.set_lighting_channels(True,True,False)
            center,extent=a.get_actor_bounds(False)
            delta=max(math.dist(v.to_tuple(),s) for v,s in zip([center-extent,center+extent],part['bounds']))
            assert delta<2,(name,delta,center,extent)
            assert not a.get_actor_enable_collision() and c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
            side='East' if 'East' in name else 'West'
            fixtures=runpy.run_path(str(here/'install_fixtures.py'))
            for place,reach,output in [('Side',545,22600),('End',806,38100)]:
                key='Light_'+place+side
                spec=fixtures['cfg']['layout']['Art_Aftershock_'+key]
                light=get(key,u.RectLight,u.Vector(*spec['position']),fixtures['rot'](spec['rpy']))
                c=light.rect_light_component
                c.modify()
                c.set_mobility(u.ComponentMobility.MOVABLE)
                c.set_lighting_channels(False,True,False)
                c.set_intensity_units(u.LightUnits.LUMENS)
                c.set_intensity(float(output))
                c.set_light_color(u.LinearColor(.79,.901,1.,1.),False)
                c.set_attenuation_radius(float(reach))
                c.set_source_width(float(spec['size'][0]))
                c.set_source_height(float(spec['size'][1]))
                c.set_editor_property('specular_scale',.12)
                c.set_editor_property('indirect_lighting_intensity',0.)
                c.set_cast_shadows(False)
    if save:assert level.save_current_level()
    return list(layout)
