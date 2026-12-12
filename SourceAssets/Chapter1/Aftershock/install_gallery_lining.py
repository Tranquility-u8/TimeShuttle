"""Run in Map_LabV39 after install.py. Reuse the glass-side gallery materials."""
import hashlib,json,math,runpy
from pathlib import Path
import unreal as u
here=Path(__file__).resolve().parent
dest='/Game/Environment/Chapter1/Aftershock'
tag='Chapter1Aftershock'
folder='Chapter1/Aftershock/Skybridge/Soffits'

def install(save=False,refresh=True):
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert world.get_path_name()=='/Game/Maps/Map_LabV39.Map_LabV39'
    level=u.get_editor_subsystem(u.LevelEditorSubsystem)
    assert not level.is_in_play_in_editor()
    assert not u.EditorLoadingAndSavingUtils.get_dirty_map_packages()
    actors=u.get_editor_subsystem(u.EditorActorSubsystem)
    lookup={a.get_actor_label():a for a in actors.get_all_level_actors()}
    assert all(n in lookup for n in ('Art_Aftershock_Gallery','Art_CH_GlassSide_WallEast','Art_CH_GlassSide_WallWest','Art_CH_C0LowerWallPanels'))
    layout=json.loads((here/'soffits.json').read_text())
    src=here.parent/'CentralHall'
    mats=runpy.run_path(str(src/'GlassSideLinks/install_links.py'))['MATERIALS'].copy()
    mats['Ceiling']='/Game/Environment/Chapter1/CentralHall/Environment/Materials/MI_HallSoffit'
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
    with u.ScopedEditorTransaction('Align the gallery soffits and indoor floor lighting'):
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

        # Broad sky return through each curved bay. Keep it above the floor, with no shadow or specular highlights.
        for s in (-1,1):
            pos=u.Vector(s*3250,-4780,941)
            target=u.Vector(s*3000,-3990,1460)
            lamp=get('Light_Glazing'+('West' if s<0 else 'East'),u.RectLight,pos,u.MathLibrary.find_look_at_rotation(pos,target))
            c=lamp.rect_light_component
            c.modify()
            c.set_mobility(u.ComponentMobility.MOVABLE)
            c.set_lighting_channels(False,True,False)
            c.set_intensity_units(u.LightUnits.LUMENS)
            c.set_intensity(65000.)
            c.set_light_color(u.LinearColor(.68,.835,1.,1.),False)
            c.set_source_width(1740.)
            c.set_source_height(462.)
            c.set_attenuation_radius(1850.)
            c.set_editor_property('specular_scale',0.)
            c.set_editor_property('indirect_lighting_intensity',0.)
            c.set_cast_shadows(False)
        # A single centre floor mesh spans both levels. Restore the dedicated hall channel on the
        # three adjoining finishes and both glazing extensions, retaining all local hall sources.
        def channels(c):
            return tuple(getattr(c.get_editor_property('lighting_channels'),'channel'+str(i)) for i in range(3))
        report={}
        def assign(a,c,mask):
            before=channels(c)
            if before!=mask:
                assert before==(True,False,False),(a.get_actor_label(),before)
                a.modify()
                c.modify()
                c.set_lighting_channels(*mask)
                assert channels(c)==mask
            report[a.get_actor_label()]=list(channels(c))
        for label in ('Art_CH_Glazing_DeckWest','Art_CH_Glazing_DeckEast','Art_CH_GlassSide_FloorWest','Art_CH_GlassSide_FloorEast','Art_CH1_HallAtriumFloor'):
            a=lookup[label]
            assign(a,a.static_mesh_component,(False,True,False))
        for name,a in lookup.items():
            if (name.startswith(('LabV39_Light_LowerGallery_','CH_Light_','Art_CH1_HallLight_')) or
                    str(a.get_folder_path())=='Chapter1/CentralHall/Disaster/Lighting'):
                c=a.get_component_by_class(u.LightComponent)
                if c and isinstance(c,u.LocalLightComponent):
                    assign(a,c,(True,True,False))
        assert channels(lookup['LabV39_Sun'].get_component_by_class(u.DirectionalLightComponent))==(True,False,False)
    if save:assert level.save_current_level()
    return report
