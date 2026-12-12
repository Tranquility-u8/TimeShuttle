"""Final step after installing the laboratory, hall and Omen art. Preview unless save=True.
Run from the Unreal editor. Rebuilding geometry is separate from applying existing assets.
"""
import unreal as u
import runpy,hashlib,json,math
from pathlib import Path
here=Path(__file__).resolve().parent
cfg=runpy.run_path(str(here/'fixture_layout.py'))
dest='/Game/Environment/Chapter1/Aftershock'
tag='Chapter1Aftershock'
def rot(r):return u.Rotator(roll=r[0],pitch=r[1],yaw=r[2])
def light(a):
    return a.get_component_by_class(u.LocalLightComponent)
def apply_source(a,spec):
    c=light(a)
    assert c and a.get_class().get_name()==spec['kind'],a.get_actor_label()
    assert c.get_editor_property('mobility')==u.ComponentMobility.MOVABLE
    a.modify()
    c.modify()
    a.set_actor_location_and_rotation(u.Vector(*spec['position']),rot(spec['rpy']),False,True)
    if spec['size']:
        w,h=spec['size']
        c.set_source_width(float(w))
        c.set_source_height(float(h))
    if spec['lumens'] is not None:
        assert c.get_editor_property('intensity_units')==u.LightUnits.LUMENS
        c.set_intensity(float(spec['lumens']))
def check(lookup):
    result={}
    for label,s in cfg['layout'].items():
        assert s['model'] in lookup,s['model']
        c=light(lookup[label])
        dot=cfg['dot']
        f=dot(c.get_forward_vector().to_tuple(),s['normal'])
        r=dot(c.get_right_vector().to_tuple(),s['axis'])
        diff=math.dist(c.get_world_location().to_tuple(),s['position'])
        assert f>.99999 and abs(r)>.99999 and diff<.08,(label,f,r,diff)
        if s['size']:
            assert all(abs(c.get_editor_property(n)-v)<.02 for n,v in zip(('source_width','source_height'),s['size']))
        if s['lumens'] is not None:assert abs(c.get_editor_property('intensity')-s['lumens'])<.02
        result[label]=dict(owner=s['model'],normal_dot=f,width_dot=r,center_error_cm=diff,offset_cm=math.dist(s['position'],s['lens']))
    for label,(pivot,angles) in cfg['models'].items():
        a=lookup[label]
        assert not a.get_actor_enable_collision() and a.static_mesh_component.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
        assert math.dist(a.get_actor_location().to_tuple(),pivot)<.1
        assert cfg['dot'](a.get_actor_forward_vector().to_tuple(),cfg['transform'](cfg['X'],angles))>.99999
    for label in cfg['extra']:
        a=lookup[label]
        c=a.static_mesh_component
        assert u.Name(tag) in a.tags and c.static_mesh and not a.get_actor_enable_collision()
        assert c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION and not c.get_editor_property('generate_overlap_events')
        assert not c.get_editor_property('can_ever_affect_navigation')
    return result
def install(save=False,refresh=False):
    level=u.get_editor_subsystem(u.LevelEditorSubsystem)
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert world.get_path_name()=='/Game/Maps/Map_LabV39.Map_LabV39'
    assert not level.is_in_play_in_editor() and not u.EditorLoadingAndSavingUtils.get_dirty_map_packages()
    subsystem=u.get_editor_subsystem(u.EditorActorSubsystem)
    actors=subsystem.get_all_level_actors()
    lookup={a.get_actor_label():a for a in actors}
    for label,s in cfg['layout'].items():
        a=lookup[label]
        assert a.get_class().get_name()==s['kind'] and light(a) and light(a).is_visible(),label
        assert s['model'] in lookup or s['model'] in cfg['extra'],label
        assert math.dist(a.get_actor_location().to_tuple(),s['position'])<160,label
    for label in cfg['models']:
        assert not lookup[label].get_actor_enable_collision()
    manifest=json.loads((here/'luminaires.json').read_text())
    loader=runpy.run_path(str(here.parent/'CentralHall/Environment/install_environment.py'))['import_mesh']
    mats={'Ceramics':u.load_asset(dest+'/Materials/MI_AftershockAtlas')}
    assert all(mats.values())
    flag='Interchange.FeatureFlags.Import.FBX'
    prior=u.SystemLibrary.get_console_variable_int_value(flag)
    meshes={}
    try:
        if refresh:u.SystemLibrary.execute_console_command(world,flag+' 0')
        for name,part in manifest.items():
            assert hashlib.sha256((here/(name+'.fbx')).read_bytes()).hexdigest()==part['hash']
            meshes[name]=loader(name,mats,world,part['slots'],source_dir=here,destination=dest) if refresh else u.load_asset(dest+'/Meshes/'+name)
            assert meshes[name]
    finally:
        if refresh:u.SystemLibrary.execute_console_command(world,flag+' '+str(prior))
    with u.ScopedEditorTransaction('Align luminaires with Chapter 1 light sources'):
        for name,part in manifest.items():
            key=name.removeprefix('SM_Aftershock')
            label='Art_Aftershock_'+key
            p=u.Vector(*part['pivot'])
            a=lookup.get(label)
            if not a:
                a=subsystem.spawn_actor_from_class(u.StaticMeshActor,p,u.Rotator())
                a.set_actor_label(label)
                a.tags=[u.Name(tag)]
                lookup[label]=a
            else:
                assert u.Name(tag) in a.tags
                a.modify()
                a.set_actor_location_and_rotation(p,u.Rotator(),False,True)
            a.set_actor_enable_collision(False)
            a.set_folder_path('Chapter1/Aftershock/Fixtures')
            c=a.static_mesh_component
            c.modify()
            c.set_static_mesh(meshes[name])
            c.set_collision_profile_name('NoCollision')
            c.set_editor_property('can_ever_affect_navigation',False)
            c.set_editor_property('generate_overlap_events',False)
            c.set_lighting_channels(True,True,False)
            c.set_cast_shadow(False)
            center,extent=a.get_actor_bounds(False)
            assert max(math.dist(pt.to_tuple(),q) for pt,q in zip((center-extent,center+extent),part['bounds']))<1
        for label,(p,angles) in cfg['models'].items():
            a=lookup[label]
            a.modify()
            a.static_mesh_component.modify()
            a.set_actor_location_and_rotation(u.Vector(*p),rot(angles),False,True)
        for label,s in cfg['layout'].items():
            apply_source(lookup[label],s)
        result=check(lookup)
    if save:assert level.save_current_level()
    return result
