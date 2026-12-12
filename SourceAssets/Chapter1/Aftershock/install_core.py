"""Install only the two reversible visual details in the current Map_LabV39."""
from pathlib import Path
import unreal as u
import json,hashlib,runpy,math
here=Path(__file__).resolve().parent
dest='/Game/Environment/Chapter1/Aftershock'
tag='Chapter1Aftershock'
def install(save=False,refresh=True):
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert world.get_path_name()=='/Game/Maps/Map_LabV39.Map_LabV39'
    level=u.get_editor_subsystem(u.LevelEditorSubsystem)
    assert not level.is_in_play_in_editor() and not u.EditorLoadingAndSavingUtils.get_dirty_map_packages()
    actors=u.get_editor_subsystem(u.EditorActorSubsystem)
    lookup={a.get_actor_label():a for a in actors.get_all_level_actors()}
    root=lookup['LabV39_Omen_ShellUpper']
    assert root.static_mesh_component.static_mesh.get_name()=='SM_OmenV4ShellUpper'
    assert root.static_mesh_component.mobility==u.ComponentMobility.MOVABLE
    assert lookup['LabV39_OmenObserver'].get_editor_property('OmenRoot')==root
    assert math.dist(root.get_actor_location().to_tuple(),(0,3700,700))<.1
    assert abs(abs(root.get_actor_rotation().yaw)-180)<.01
    layout=json.loads((here/'core.json').read_text())
    mats={k:u.load_asset(dest+'/Materials/'+v) for k,v in [('Ceramics','MI_AftershockAtlas'),('Residue','M_AftershockResidue')]}
    assert all(mats.values())
    importer=runpy.run_path(str(here.parent/'CentralHall/Environment/install_environment.py'))['import_mesh']
    flag='Interchange.FeatureFlags.Import.FBX'
    previous=u.SystemLibrary.get_console_variable_int_value(flag)
    meshes={}
    try:
        u.SystemLibrary.execute_console_command(world,flag+' 0')
        for name,part in layout.items():
            assert hashlib.sha256((here/(name+'.fbx')).read_bytes()).hexdigest()==part['hash']
            meshes[name]=importer(name,mats,world,part['slots'],source_dir=here,destination=dest) if refresh else u.load_asset(dest+'/Meshes/'+name)
            assert meshes[name]
    finally:u.SystemLibrary.execute_console_command(world,flag+' '+str(previous))
    with u.ScopedEditorTransaction('Chapter 1 - observation bay glass and shell abrasion'):
        for name,part in layout.items():
            label='Art_Aftershock_'+name[len('SM_Aftershock'):]
            a=lookup.get(label)
            if a:assert u.Name(tag) in a.tags
            else:
                a=actors.spawn_actor_from_class(u.StaticMeshActor,u.Vector(*part['pivot']),u.Rotator())
                a.set_actor_label(label)
                a.tags=[u.Name(tag)]
                a.set_folder_path('Chapter1/Aftershock/Control')
            a.modify()
            a.set_actor_enable_collision(False)
            c=a.static_mesh_component
            c.modify()
            c.set_static_mesh(meshes[name])
            c.set_collision_profile_name('NoCollision')
            c.set_editor_property('can_ever_affect_navigation',False)
            c.set_editor_property('generate_overlap_events',False)
            c.set_editor_property('cast_shadow',False)
            c.set_lighting_channels(True,False,False)
            if name.endswith('Patina'):
                c.set_mobility(u.ComponentMobility.MOVABLE)
                if not a.get_attach_parent_actor():
                    rule=u.AttachmentRule.KEEP_WORLD
                    a.attach_to_actor(root,'None',rule,rule,rule,False)
                assert a.get_attach_parent_actor()==root
            center,extent=a.get_actor_bounds(False)
            delta=max(math.dist(v.to_tuple(),s) for v,s in zip([center-extent,center+extent],part['bounds']))
            assert delta<2,(name,delta,center,extent)
            assert c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
    if save:assert level.save_current_level()
    return list(layout)
