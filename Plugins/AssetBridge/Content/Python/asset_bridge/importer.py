"""UE 5.6 importer for Blender Game-Ready AssetBridge bundles (asset.json + FBX + PBR textures)."""
import json
from pathlib import Path
import unreal as u

from .master_material import ensure_prop_master_materials, _import_texture

STATE_FILE = lambda: Path(u.Paths.project_saved_dir()).resolve() / "AssetBridge" / "last_bundle.json"


def _ensure_mi(dest_mat_dir: str, mi_name: str, parent_mat, spec: dict, bundle_dir: Path, dest_tex_dir: str):
    eal = u.EditorAssetLibrary
    mel = u.MaterialEditingLibrary

    # Reuse existing UE project material directly when requested (e.g., matching MI_LabShellPanel)
    ue_mat_path = spec.get("ue_material")
    if ue_mat_path:
        m = eal.load_asset(ue_mat_path)
        assert m, f"Requested ue_material not found: {ue_mat_path}"
        return m, []

    mi_path = f"{dest_mat_dir}/{mi_name}"
    if eal.does_asset_exist(mi_path):
        mi = eal.load_asset(mi_path)
    else:
        mi = u.AssetToolsHelpers.get_asset_tools().create_asset(
            mi_name, dest_mat_dir, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew()
        )
    assert mi and isinstance(mi, u.MaterialInstanceConstant), f"Failed creating MI {mi_path}"
    mi.modify()
    mel.set_material_instance_parent(mi, parent_mat)

    imported_textures = []
    tex_map_specs = [
        ("base_color_map", "BaseColorMap", "color"),
        ("normal_map",     "NormalMap",    "normal"),
        ("orm_map",        "ORMMap",       "orm"),
        ("emissive_map",   "EmissiveMap",  "color"),
    ]
    for json_key, param_name, kind in tex_map_specs:
        rel = spec.get(json_key)
        if not rel:
            continue
        src = (bundle_dir / rel).resolve()
        assert src.is_file(), f"Missing texture {src} referenced by {mi_name}.{json_key}"
        tex_name = "T_" + src.stem.lstrip("T_")
        tex = _import_texture(src, dest_tex_dir, tex_name, kind=kind)
        mel.set_material_instance_texture_parameter_value(mi, param_name, tex)
        imported_textures.append(tex.get_path_name())

    if "tint" in spec:
        c = spec["tint"]
        mel.set_material_instance_vector_parameter_value(mi, "Tint", u.LinearColor(c[0], c[1], c[2], c[3] if len(c) > 3 else 1.0))
    if "emissive_tint" in spec:
        c = spec["emissive_tint"]
        mel.set_material_instance_vector_parameter_value(mi, "EmissiveTint", u.LinearColor(c[0], c[1], c[2], 1.0))
    for json_key, param_name in (
        ("roughness_scale", "RoughnessScale"),
        ("metallic_scale", "MetallicScale"),
        ("ao_strength", "AOStrength"),
        ("normal_strength", "NormalStrength"),
        ("emissive_strength", "EmissiveStrength"),
        ("uv_tile", "UVTile"),
    ):
        if json_key in spec:
            mel.set_material_instance_scalar_parameter_value(mi, param_name, float(spec[json_key]))

    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi, False)
    return mi, imported_textures


def _import_fbx_mesh(fbx_path: Path, dest_mesh_dir: str, asset_name: str, collision_mode: str):
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    asset_path = f"{dest_mesh_dir}/{asset_name}"

    opts = u.FbxImportUI()
    opts.set_editor_property("automated_import_should_detect_type", False)
    opts.set_editor_property("original_import_type", u.FBXImportType.FBXIT_STATIC_MESH)
    opts.set_editor_property("mesh_type_to_import", u.FBXImportType.FBXIT_STATIC_MESH)
    opts.set_editor_property("import_mesh", True)
    opts.set_editor_property("import_as_skeletal", False)
    opts.set_editor_property("import_materials", False)
    opts.set_editor_property("import_textures", False)
    opts.set_editor_property("import_animations", False)

    sdata = opts.get_editor_property("static_mesh_import_data")
    import_cfg = {
        "combine_meshes": True,
        "auto_generate_collision": (collision_mode == "auto"),
        "one_convex_hull_per_ucx": True,
        "import_uniform_scale": 1.0,
        "convert_scene": True,
        "convert_scene_unit": True,
        "force_front_x_axis": False,
        "transform_vertex_to_absolute": True,
        "bake_pivot_in_vertex": False,
        "generate_lightmap_u_vs": True,
        "normal_import_method": u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS,
    }
    for k, v in import_cfg.items():
        sdata.set_editor_property(k, v)

    # Ensure clean reimport settings if mesh already exists
    if u.EditorAssetLibrary.does_asset_exist(asset_path):
        existing = u.EditorAssetLibrary.load_asset(asset_path)
        if existing:
            edata = existing.get_editor_property("asset_import_data")
            if not isinstance(edata, u.FbxStaticMeshImportData):
                edata = u.FbxStaticMeshImportData(outer=existing)
                edata.scripted_add_filename(str(fbx_path), 0, "AssetBridge")
                existing.set_editor_property("asset_import_data", edata)
            for k, v in import_cfg.items():
                edata.set_editor_property(k, v)

    task = u.AssetImportTask()
    task.set_editor_property("filename", str(fbx_path))
    task.set_editor_property("destination_path", dest_mesh_dir)
    task.set_editor_property("destination_name", asset_name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("replace_existing_settings", True)
    task.set_editor_property("save", False)
    task.set_editor_property("options", opts)
    task.set_editor_property("factory", u.FbxFactory())

    cvar = "Interchange.FeatureFlags.Import.FBX"
    prev = u.SystemLibrary.get_console_variable_int_value(cvar)
    try:
        u.SystemLibrary.execute_console_command(world, f"{cvar} 0")
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    finally:
        u.SystemLibrary.execute_console_command(world, f"{cvar} {prev}")

    mesh = u.EditorAssetLibrary.load_asset(asset_path)
    assert mesh and isinstance(mesh, u.StaticMesh), f"FBX import failed for {asset_path}"

    # Configure collision policy cleanly (guard StaticMeshEditorSubsystem in headless commandlets)
    sub = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    body = mesh.get_editor_property("body_setup")
    if collision_mode == "complex":
        if sub:
            sub.remove_collisions(mesh)
        if body:
            body.set_editor_property("collision_trace_flag", u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    elif collision_mode == "box":
        if sub:
            sub.remove_collisions(mesh)
            sub.add_simple_collisions(mesh, u.ScriptCollisionShapeType.BOX)
        if body:
            body.set_editor_property("collision_trace_flag", u.CollisionTraceFlag.CTF_USE_SIMPLE_AND_COMPLEX)
    elif collision_mode == "convex":
        if sub:
            sub.remove_collisions(mesh)
            sub.set_convex_decomposition_collisions(mesh, 8, 16, 100000)
        if body:
            body.set_editor_property("collision_trace_flag", u.CollisionTraceFlag.CTF_USE_SIMPLE_AND_COMPLEX)
    elif collision_mode == "custom":
        if body:
            body.set_editor_property("collision_trace_flag", u.CollisionTraceFlag.CTF_USE_SIMPLE_AND_COMPLEX)
    elif collision_mode == "none":
        if sub:
            sub.remove_collisions(mesh)

    return mesh


def import_bundle(bundle_json_path: str, *, force_rebuild_master=False) -> dict:
    """Import a single Game-Ready Blender asset bundle (asset.json) into UE 5.6."""
    jpath = Path(bundle_json_path).resolve()
    assert jpath.is_file(), f"Missing asset bundle json: {jpath}"
    data = json.loads(jpath.read_text(encoding="utf-8-sig"))
    bundle_dir = jpath.parent

    asset_name = data["asset_name"]
    dest_root = data["dest_root"].rstrip("/")
    fbx_path = (bundle_dir / data["fbx"]).resolve()
    assert fbx_path.is_file(), f"Missing FBX: {fbx_path}"
    collision_mode = data.get("collision", "convex")

    masters = ensure_prop_master_materials(force_rebuild=force_rebuild_master)
    dest_meshes = f"{dest_root}/Meshes"
    dest_mats = f"{dest_root}/Materials"
    dest_tex = f"{dest_root}/Textures"

    # 1. Build/update MaterialInstances + PBR textures
    slot_materials = {}
    ordered_mats = []
    all_textures = []
    for idx, mspec in enumerate(data.get("materials", [])):
        slot_name = mspec.get("slot_name", f"Slot_{idx}")
        mi_name = mspec.get("material_name") or f"MI_{asset_name.removeprefix('SM_')}_{slot_name}"
        parent = masters["two_sided"] if mspec.get("two_sided", False) else masters["opaque"]
        mat_asset, tex_paths = _ensure_mi(dest_mats, mi_name, parent, mspec, bundle_dir, dest_tex)
        slot_materials[slot_name] = mat_asset
        ordered_mats.append(mat_asset)
        all_textures.extend(tex_paths)

    # 2. Import FBX StaticMesh with normals/tangents, Lightmap UV2, and UCX collision
    mesh = _import_fbx_mesh(fbx_path, dest_meshes, asset_name, collision_mode)

    # 3. Assign MaterialInstances by matching imported slot name (fallback to slot index)
    bound_slots = []
    for idx, smat in enumerate(mesh.static_materials):
        imp_name = str(smat.get_editor_property("imported_material_slot_name"))
        cur_name = str(smat.get_editor_property("material_slot_name"))
        chosen = slot_materials.get(imp_name) or slot_materials.get(cur_name)
        if chosen is None and idx < len(ordered_mats):
            chosen = ordered_mats[idx]
        if chosen is not None:
            mesh.set_material(idx, chosen)
            bound_slots.append({"slot": idx, "imported_name": imp_name, "assigned": chosen.get_path_name()})

    u.EditorAssetLibrary.save_loaded_asset(mesh, False)

    bb = mesh.get_bounding_box()
    sz = bb.max - bb.min
    sub = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    report = {
        "asset_name": asset_name,
        "mesh_path": mesh.get_path_name(),
        "size_cm": [round(sz.x, 1), round(sz.y, 1), round(sz.z, 1)],
        "bbox_min": [round(bb.min.x, 1), round(bb.min.y, 1), round(bb.min.z, 1)],
        "bbox_max": [round(bb.max.x, 1), round(bb.max.y, 1), round(bb.max.z, 1)],
        "num_lods": sub.get_lod_count(mesh) if sub else mesh.get_num_lods(),
        "simple_collisions": sub.get_simple_collision_count(mesh) if sub else -1,
        "convex_collisions": sub.get_convex_collision_count(mesh) if sub else -1,
        "bound_slots": bound_slots,
        "textures": all_textures,
    }
    sf = STATE_FILE()
    sf.parent.mkdir(parents=True, exist_ok=True)
    sf.write_text(json.dumps({"bundle": str(jpath), "report": report}, indent=2), encoding="utf-8")
    u.log(f"ASSET_BRIDGE_IMPORTED: {asset_name} size={report['size_cm']} slots={len(bound_slots)} tex={len(all_textures)}")
    return report


def import_bundles(bundle_paths, *, force_rebuild_master=False) -> list:
    out = []
    for i, bp in enumerate(bundle_paths):
        out.append(import_bundle(bp, force_rebuild_master=(force_rebuild_master and i == 0)))
    return out


def sync_last_bundle():
    sf = STATE_FILE()
    if not sf.is_file():
        u.log_warning("AssetBridge: no last_bundle.json recorded yet.")
        return None
    last = json.loads(sf.read_text(encoding="utf-8"))
    return import_bundle(last["bundle"])


def place_manifest(placement_json_path: str, *, save_map=False) -> dict:
    """Idempotently place/update tagged StaticMeshActors from a JSON manifest in the currently open map."""
    p = Path(placement_json_path).resolve()
    data = json.loads(p.read_text(encoding="utf-8-sig"))
    tag = u.Name(data.get("tag", "AssetBridgeManaged"))
    actor_sub = u.get_editor_subsystem(u.EditorActorSubsystem)

    removed = 0
    for a in list(actor_sub.get_all_level_actors()):
        if tag in list(a.tags):
            actor_sub.destroy_actor(a)
            removed += 1

    spawned = []
    for item in data.get("actors", []):
        mesh = u.EditorAssetLibrary.load_asset(item["mesh"])
        assert mesh, f"Missing mesh for placement: {item['mesh']}"
        pos = item["location"]
        rot = item.get("rotation", [0.0, 0.0, 0.0])  # [pitch, yaw, roll]
        scl = item.get("scale", [1.0, 1.0, 1.0])
        a = actor_sub.spawn_actor_from_class(
            u.StaticMeshActor,
            u.Vector(float(pos[0]), float(pos[1]), float(pos[2])),
            u.Rotator(pitch=float(rot[0]), yaw=float(rot[1]), roll=float(rot[2])),
        )
        a.set_actor_label(item["label"])
        a.set_actor_scale3d(u.Vector(float(scl[0]), float(scl[1]), float(scl[2])))
        if item.get("folder"):
            a.set_folder_path(item["folder"])
        a.tags = [tag]
        c = a.static_mesh_component
        c.modify()
        c.set_static_mesh(mesh)
        c.set_lighting_channels(True, False, False)
        c.set_collision_profile_name(item.get("collision_profile", "BlockAll"))
        spawned.append(item["label"])

    saved = bool(u.EditorLoadingAndSavingUtils.save_current_level()) if save_map else False
    return {"removed": removed, "spawned": len(spawned), "saved": saved}
