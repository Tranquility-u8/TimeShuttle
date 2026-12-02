"""Game-Ready Blender 5.3 -> Unreal Engine 5.6 AssetBridge Production Toolkit.

Provides reusable, token-saving primitives for:
- Cycles RTX OPTIX setup (auto-fallback to CPU)
- Hard-surface polish (Bevel + Weighted Normal + smooth-by-angle)
- Clean Game-Ready UV0 unwrap (non-overlapping atlas)
- True PBR Texture Baking (BaseColor via Emit so metals never turn black,
  Tangent DirectX -Y Normal, Raytraced AO, Roughness, Metallic -> packed ORM PNG)
- UCX custom convex collision export
- Exact metric-to-UE cm FBX export + AssetBridge asset.json manifest
- Studio 4-view RTX Cycles turnaround rendering for pre-UE visual sign-off
"""
import json
import math
import os
import struct
import zlib
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Vector, Euler


def init_scene(samples=32):
    """Reset to a clean metric scene configured for Cycles RTX OPTIX."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.render.engine = "CYCLES"
    scene.cycles.samples = int(samples)
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        gpu_found = False
        for d in prefs.devices:
            if d.type == "OPTIX":
                d.use = True
                gpu_found = True
            else:
                d.use = False
        if gpu_found:
            scene.cycles.device = "GPU"
        else:
            scene.cycles.device = "CPU"
    except Exception:
        scene.cycles.device = "CPU"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    return scene


def write_png_rgba(path: Path, arr_uint8: np.ndarray):
    """Write an HxWx4 uint8 numpy array (top-to-bottom) as a lossless PNG without needing Pillow."""
    path.parent.mkdir(parents=True, exist_ok=True)
    h, w, c = arr_uint8.shape
    assert c == 4
    # Prepend filter byte 0 to each scanline
    rows = np.concatenate([np.zeros((h, 1), dtype=np.uint8), arr_uint8.reshape(h, w * 4)], axis=1)
    raw = rows.tobytes()

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")
    path.write_bytes(png)


def _img_to_np(img: bpy.types.Image) -> np.ndarray:
    """Read Blender Image pixels into HxWx4 float32 array flipped top-to-bottom for PNG."""
    w, h = img.size[0], img.size[1]
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    return buf.reshape((h, w, 4))[::-1, :, :]


def set_smooth_by_angle(obj, angle_deg=38.0):
    """Set smooth shading and mark sharp edges by dihedral angle (Blender 4.2+/5.x safe)."""
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    thresh = math.radians(angle_deg)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) == 2:
            ang = e.calc_face_angle(0.0)
            e.smooth = ang < thresh
        else:
            e.smooth = False
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def apply_bevel_and_normals(obj, bevel_width=0.004, segments=2, angle_deg=32.0):
    """Add Bevel + WeightedNormal modifiers and apply cleanly for crisp specular highlights."""
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    if bevel_width > 0.0:
        bev = obj.modifiers.new("Bevel", "BEVEL")
        bev.width = bevel_width
        bev.segments = segments
        bev.limit_method = "ANGLE"
        bev.angle_limit = math.radians(angle_deg)
        bev.miter_outer = "MITER_ARC"
        bev.harden_normals = False
        bpy.ops.object.modifier_apply(modifier=bev.name)
    set_smooth_by_angle(obj, angle_deg=max(36.0, angle_deg + 4.0))
    wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    wn.keep_sharp = True
    wn.weight = 50
    bpy.ops.object.modifier_apply(modifier=wn.name)
    obj.select_set(False)


def join_objects(objs, name):
    """Join a list of mesh objects into one clean mesh object with applied transforms."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if len(objs) > 1:
        bpy.ops.object.join()
    res = bpy.context.view_layer.objects.active
    res.name = name
    res.data.name = name + "_Mesh"
    return res


def center_pivot_bottom(obj):
    """Place object origin at horizontal bounding-box center and Z_min = 0."""
    bpy.context.view_layer.update()
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    zs = [p.z for p in pts]
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    zmin = min(zs)
    shift = Vector((-cx, -cy, -zmin))
    for v in obj.data.vertices:
        v.co = (obj.matrix_world @ v.co) + shift
    obj.matrix_world.identity()
    obj.data.update()
    return (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))


def unwrap_atlas(obj, island_margin=0.014, angle_deg=62.0):
    """Generate clean non-overlapping UV0 (UVMap) across the joined mesh."""
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    if not obj.data.uv_layers:
        obj.data.uv_layers.new(name="UVMap")
    obj.data.uv_layers.active_index = 0
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(
        angle_limit=math.radians(angle_deg),
        island_margin=island_margin,
        area_weight=0.0,
        correct_aspect=True,
        scale_to_bounds=False,
    )
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.select_set(False)


def _find_principled_and_output(mat):
    nt = mat.node_tree
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    return nt, bsdf, out


def _bake_channel_via_emit(obj, img, input_name: str, is_color: bool, fallback_val):
    """Temporarily route Principled BSDF's socket (Base Color / Roughness / Metallic) into Emission and bake EMIT.
    This guarantees exact albedo even on Metallic=1.0 surfaces and exact linear Roughness/Metallic!
    """
    saved_links = []
    temp_nodes = []
    for mat in obj.data.materials:
        if not mat or not mat.use_nodes:
            continue
        nt, bsdf, out = _find_principled_and_output(mat)
        if not bsdf or not out:
            continue
        # Save original surface link
        orig_link = out.inputs["Surface"].links[0].from_socket if out.inputs["Surface"].is_linked else None
        saved_links.append((nt, out, orig_link))

        emit = nt.nodes.new("ShaderNodeEmission")
        emit.inputs["Strength"].default_value = 1.0
        temp_nodes.append((nt, emit))

        sock = bsdf.inputs[input_name]
        if sock.is_linked:
            src = sock.links[0].from_socket
            nt.links.new(src, emit.inputs["Color"])
        else:
            if is_color:
                emit.inputs["Color"].default_value = tuple(sock.default_value)
            else:
                v = float(sock.default_value)
                emit.inputs["Color"].default_value = (v, v, v, 1.0)
        nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])

        # Add/select target image node
        tnode = nt.nodes.new("ShaderNodeTexImage")
        tnode.image = img
        nt.nodes.active = tnode
        tnode.select = True
        temp_nodes.append((nt, tnode))

    scene = bpy.context.scene
    scene.cycles.samples = 8
    scene.render.bake.margin = 12
    bpy.ops.object.bake(type="EMIT")

    # Restore original material graphs
    for nt, out, orig_link in saved_links:
        for l in list(out.inputs["Surface"].links):
            nt.links.remove(l)
        if orig_link is not None:
            nt.links.new(orig_link, out.inputs["Surface"])
    for nt, node in temp_nodes:
        nt.nodes.remove(node)


def _bake_native(obj, img, bake_type: str, samples: int, directx_normal=False):
    temp_nodes = []
    for mat in obj.data.materials:
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        tnode = nt.nodes.new("ShaderNodeTexImage")
        tnode.image = img
        nt.nodes.active = tnode
        tnode.select = True
        temp_nodes.append((nt, tnode))

    scene = bpy.context.scene
    scene.cycles.samples = int(samples)
    scene.render.bake.margin = 12
    if directx_normal:
        scene.render.bake.normal_space = "TANGENT"
        scene.render.bake.normal_r = "POS_X"
        scene.render.bake.normal_g = "NEG_Y"  # DirectX normal map for Unreal Engine!
        scene.render.bake.normal_b = "POS_Z"
    bpy.ops.object.bake(type=bake_type)

    for nt, node in temp_nodes:
        nt.nodes.remove(node)


def bake_pbr_atlas(obj, tex_dir: Path, prefix: str, res=1024, ao_samples=24, normal_samples=16, bake_emissive=False) -> dict:
    """Bake BaseColor (sRGB), DirectX Normal (Linear), packed ORM (R=AO, G=Roughness, B=Metallic),
    and optional Emissive (sRGB) PNGs."""
    tex_dir.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    # Ensure a white World exists so Cycles AO bake raytraces true 0..1 Ambient Occlusion (empty world bakes 0!)
    scene = bpy.context.scene
    prev_world = scene.world
    bake_world = bpy.data.worlds.new("_BakeAOWorld")
    bake_world.use_nodes = True
    bg = bake_world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        bg.inputs["Strength"].default_value = 1.0
    scene.world = bake_world

    # Use Non-Color float buffers for ALL bake targets so Cycles never applies double-gamma!
    def new_img(name):
        im = bpy.data.images.new(name, width=res, height=res, alpha=False, float_buffer=True)
        im.colorspace_settings.name = "Non-Color"
        return im

    im_bc = new_img(prefix + "_BC")
    im_r = new_img(prefix + "_R")
    im_m = new_img(prefix + "_M")
    im_ao = new_img(prefix + "_AO")
    im_n = new_img(prefix + "_N")
    im_em = new_img(prefix + "_EM") if bake_emissive else None

    try:
        _bake_channel_via_emit(obj, im_bc, "Base Color", True, (0.5, 0.5, 0.5, 1.0))
        _bake_channel_via_emit(obj, im_r, "Roughness", False, 0.5)
        _bake_channel_via_emit(obj, im_m, "Metallic", False, 0.0)
        _bake_native(obj, im_ao, "AO", samples=ao_samples)
        _bake_native(obj, im_n, "NORMAL", samples=normal_samples, directx_normal=True)
        if bake_emissive:
            _bake_native(obj, im_em, "EMIT", samples=8)
    finally:
        scene.world = prev_world
        bpy.data.worlds.remove(bake_world)

    # Convert true linear BaseColor -> sRGB ONCE for 8-bit sRGB PNG
    bc_lin = np.clip(_img_to_np(im_bc), 0.0, 1.0)
    bc_srgb = np.where(bc_lin <= 0.0031308, bc_lin * 12.92, 1.055 * np.power(np.maximum(bc_lin, 1e-8), 1.0 / 2.4) - 0.055)
    bc_u8 = np.clip(np.round(bc_srgb * 255.0), 0, 255).astype(np.uint8)
    bc_u8[:, :, 3] = 255

    # Normal (already linear 0..1 from Cycles tangent bake)
    n_u8 = np.clip(np.round(np.clip(_img_to_np(im_n), 0.0, 1.0) * 255.0), 0, 255).astype(np.uint8)
    n_u8[:, :, 3] = 255

    # Pack ORM (Linear: R=AO, G=Roughness, B=Metallic)
    ao_arr = np.clip(_img_to_np(im_ao)[:, :, 0], 0.0, 1.0)
    r_arr = np.clip(_img_to_np(im_r)[:, :, 0], 0.0, 1.0)
    m_arr = np.clip(_img_to_np(im_m)[:, :, 0], 0.0, 1.0)
    orm = np.zeros((res, res, 4), dtype=np.uint8)
    orm[:, :, 0] = np.clip(np.round(ao_arr * 255.0), 0, 255).astype(np.uint8)
    orm[:, :, 1] = np.clip(np.round(r_arr * 255.0), 0, 255).astype(np.uint8)
    orm[:, :, 2] = np.clip(np.round(m_arr * 255.0), 0, 255).astype(np.uint8)
    orm[:, :, 3] = 255

    bc_path = tex_dir / f"{prefix}_BaseColor.png"
    n_path = tex_dir / f"{prefix}_Normal.png"
    orm_path = tex_dir / f"{prefix}_ORM.png"
    write_png_rgba(bc_path, bc_u8)
    write_png_rgba(n_path, n_u8)
    write_png_rgba(orm_path, orm)

    out = {"base_color": bc_path, "normal": n_path, "orm": orm_path}
    if bake_emissive and im_em is not None:
        em_lin = np.clip(_img_to_np(im_em), 0.0, 1.0)
        em_srgb = np.where(em_lin <= 0.0031308, em_lin * 12.92, 1.055 * np.power(np.maximum(em_lin, 1e-8), 1.0 / 2.4) - 0.055)
        em_u8 = np.clip(np.round(em_srgb * 255.0), 0, 255).astype(np.uint8)
        em_u8[:, :, 3] = 255
        em_path = tex_dir / f"{prefix}_Emissive.png"
        write_png_rgba(em_path, em_u8)
        out["emissive"] = em_path
        bpy.data.images.remove(im_em)

    for im in (im_bc, im_r, im_m, im_ao, im_n):
        bpy.data.images.remove(im)

    return out


def apply_baked_material(obj, slot_name: str, baked_paths: dict, two_sided=False):
    """Replace multi-slot procedural materials on obj with one clean single-slot baked PBR material."""
    mat = bpy.data.materials.new(name=slot_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # BaseColor
    t_bc = nt.nodes.new("ShaderNodeTexImage")
    t_bc.image = bpy.data.images.load(str(baked_paths["base_color"]), check_existing=True)
    t_bc.image.colorspace_settings.name = "sRGB"
    nt.links.new(t_bc.outputs["Color"], bsdf.inputs["Base Color"])

    # ORM (R=AO, G=Roughness, B=Metallic)
    t_orm = nt.nodes.new("ShaderNodeTexImage")
    t_orm.image = bpy.data.images.load(str(baked_paths["orm"]), check_existing=True)
    t_orm.image.colorspace_settings.name = "Non-Color"
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(t_orm.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    # Multiply AO gently into BaseColor for Blender preview parity with UE AO channel
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.55
    nt.links.new(t_bc.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(sep.outputs["Red"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    # Normal (DirectX -Y -> invert G for Blender OpenGL Cycles preview!)
    t_n = nt.nodes.new("ShaderNodeTexImage")
    t_n.image = bpy.data.images.load(str(baked_paths["normal"]), check_existing=True)
    t_n.image.colorspace_settings.name = "Non-Color"
    n_sep = nt.nodes.new("ShaderNodeSeparateColor")
    n_inv = nt.nodes.new("ShaderNodeMath")
    n_inv.operation = "SUBTRACT"
    n_inv.inputs[0].default_value = 1.0
    n_comb = nt.nodes.new("ShaderNodeCombineColor")
    nt.links.new(t_n.outputs["Color"], n_sep.inputs["Color"])
    nt.links.new(n_sep.outputs["Red"], n_comb.inputs["Red"])
    nt.links.new(n_sep.outputs["Green"], n_inv.inputs[1])
    nt.links.new(n_inv.outputs["Value"], n_comb.inputs["Green"])
    nt.links.new(n_sep.outputs["Blue"], n_comb.inputs["Blue"])
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(n_comb.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    # Optional Emissive map for Blender 4-view preview parity
    if baked_paths.get("emissive"):
        t_em = nt.nodes.new("ShaderNodeTexImage")
        t_em.image = bpy.data.images.load(str(baked_paths["emissive"]), check_existing=True)
        t_em.image.colorspace_settings.name = "sRGB"
        nt.links.new(t_em.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 3.5

    obj.data.materials.clear()
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.material_index = 0
    return mat


def make_box_ucx(name: str, min_xyz, max_xyz):
    """Create a simple convex UCX collision box mesh for Unreal FBX auto-import."""
    cx = 0.5 * (min_xyz[0] + max_xyz[0])
    cy = 0.5 * (min_xyz[1] + max_xyz[1])
    cz = 0.5 * (min_xyz[2] + max_xyz[2])
    sx = max(0.02, max_xyz[0] - min_xyz[0])
    sy = max(0.02, max_xyz[1] - min_xyz[1])
    sz = max(0.02, max_xyz[2] - min_xyz[2])
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = v.co.x * sx + cx
        v.co.y = v.co.y * sy + cy
        v.co.z = v.co.z * sz + cz
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def export_asset_bundle(mesh_obj, ucx_objs, bundle_dir: Path, asset_name: str, dest_ue_root: str, materials_spec: list, collision="custom") -> Path:
    """Export FBX (triangulated for MikkTSpace tangents, UCX hulls, face smoothing groups) and AssetBridge asset.json."""
    bundle_dir.mkdir(parents=True, exist_ok=True)
    fbx_path = bundle_dir / f"{asset_name}.fbx"

    # Add non-destructive Triangulate modifier keeping custom normals so Blender always exports exact MikkTSpace tangents!
    if not any(m.type == "TRIANGULATE" for m in mesh_obj.modifiers):
        tri = mesh_obj.modifiers.new("TriangulateMikk", "TRIANGULATE")
        tri.quad_method = "BEAUTY"
        tri.ngon_method = "BEAUTY"
        tri.keep_custom_normals = True

    bpy.ops.object.select_all(action="DESELECT")
    mesh_obj.select_set(True)
    for u in ucx_objs:
        u.select_set(True)
    bpy.context.view_layer.objects.active = mesh_obj

    bpy.ops.export_scene.fbx(
        filepath=str(fbx_path),
        use_selection=True,
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Y",
        axis_up="Z",
        object_types={"MESH"},
        use_mesh_modifiers=True,
        mesh_smooth_type="FACE",
        use_tspace=True,
        bake_anim=False,
        add_leaf_bones=False,
        path_mode="AUTO",
    )

    # Compute exact triangle count & bounds
    deps = bpy.context.evaluated_depsgraph_get()
    eval_obj = mesh_obj.evaluated_get(deps)
    eval_mesh = eval_obj.to_mesh()
    eval_mesh.calc_loop_triangles()
    tri_count = len(eval_mesh.loop_triangles)
    eval_obj.to_mesh_clear()

    pts = [mesh_obj.matrix_world @ Vector(c) for c in mesh_obj.bound_box]
    sx = (max(p.x for p in pts) - min(p.x for p in pts)) * 100.0
    sy = (max(p.y for p in pts) - min(p.y for p in pts)) * 100.0
    sz = (max(p.z for p in pts) - min(p.z for p in pts)) * 100.0

    manifest = {
        "schema_version": 1,
        "asset_name": asset_name,
        "dest_root": dest_ue_root,
        "fbx": fbx_path.name,
        "collision": collision,
        "stats": {
            "triangles": tri_count,
            "size_cm": [round(sx, 1), round(sy, 1), round(sz, 1)],
            "ucx_hulls": len(ucx_objs),
        },
        "materials": materials_spec,
    }
    json_path = bundle_dir / "asset.json"
    json_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return json_path


def render_4view_sheet(mesh_obj, out_png: Path, views=None, res_w=800, res_h=450, samples=48):
    """Render a crisp 4-panel RTX Cycles studio inspection sheet (2x2 grid = 1600x900) of mesh_obj."""
    scene = bpy.context.scene
    # Hide collision meshes during render
    for o in bpy.data.objects:
        if o.name.startswith("UCX_"):
            o.hide_render = True

    # Studio environment & ground plane
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.045, 0.052, 0.065, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    pts = [mesh_obj.matrix_world @ Vector(c) for c in mesh_obj.bound_box]
    sx = max(p.x for p in pts) - min(p.x for p in pts)
    sy = max(p.y for p in pts) - min(p.y for p in pts)
    sz = max(p.z for p in pts) - min(p.z for p in pts)
    zmin = min(p.z for p in pts)
    center = Vector((0.5 * (min(p.x for p in pts) + max(p.x for p in pts)),
                     0.5 * (min(p.y for p in pts) + max(p.y for p in pts)),
                     zmin + sz * 0.48))
    radius = max(0.35, math.sqrt(sx * sx + sy * sy + sz * sz) * 0.5)

    # Studio floor seated cleanly under object's actual zmin (supports ceiling-hanging meshes with Z<0!)
    bpy.ops.mesh.primitive_plane_add(size=max(12.0, radius * 14.0), location=(center.x, center.y, zmin - 0.002))
    floor = bpy.context.active_object
    fmat = bpy.data.materials.new("StudioFloor")
    fmat.use_nodes = True
    fbsdf = fmat.node_tree.nodes.get("Principled BSDF")
    fbsdf.inputs["Base Color"].default_value = (0.08, 0.088, 0.10, 1.0)
    fbsdf.inputs["Roughness"].default_value = 0.62
    floor.data.materials.append(fmat)

    # 3-Point studio lighting scaled proportionally to object radius
    def add_area(name, loc, target, energy, color, size):
        ldata = bpy.data.lights.new(name, type="AREA")
        ldata.energy = energy * (radius * radius)
        ldata.color = color
        ldata.size = size * radius
        lobj = bpy.data.objects.new(name, ldata)
        bpy.context.collection.objects.link(lobj)
        lobj.location = Vector(loc) * radius + center
        direction = (target - lobj.location).normalized()
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return lobj

    add_area("Key",  (2.4, -2.6, 2.2),  center, 220.0, (1.0, 0.96, 0.90), 1.8)
    add_area("Fill", (-2.6, -1.8, 1.4), center, 95.0,  (0.80, 0.90, 1.0), 2.4)
    add_area("Rim",  (-0.8, 2.8, 2.0),  center, 150.0, (0.90, 0.96, 1.0), 1.6)

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 48.0
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    scene.render.resolution_x = res_w
    scene.render.resolution_y = res_h
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.cycles.samples = int(samples)
    scene.cycles.use_denoising = True

    if views is None:
        views = [
            ("Hero34",  Vector((1.85, -2.35, 1.15)), center, 46.0),
            ("Front",   Vector((0.00, -2.75, 0.40)), center, 48.0),
            ("Back34",  Vector((-1.95, 2.15, 1.05)), center, 46.0),
            ("Closeup", Vector((1.05, -1.35, 0.62)), center + Vector((0.0, 0.0, sz * 0.06)), 55.0),
        ]

    panels = []
    tmp_dir = out_png.parent / "_tmp_panels"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    for tag, rel_pos, tgt, lens in views:
        cam_obj.location = rel_pos * radius + Vector((center.x, center.y, zmin + sz * 0.25))
        cam_data.lens = lens
        cam_obj.rotation_euler = (tgt - cam_obj.location).normalized().to_track_quat("-Z", "Y").to_euler()
        pfile = tmp_dir / f"{tag}.png"
        scene.render.filepath = str(pfile)
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(str(pfile), check_existing=False)
        arr = np.clip(np.round(np.clip(_img_to_np(im), 0.0, 1.0) * 255.0), 0, 255).astype(np.uint8)
        arr[:, :, 3] = 255
        bpy.data.images.remove(im)
        panels.append(arr)

    # Compose 2x2 grid cleanly
    grid = np.zeros((res_h * 2, res_w * 2, 4), dtype=np.uint8)
    grid[0:res_h, 0:res_w] = panels[0]
    grid[0:res_h, res_w:res_w * 2] = panels[1]
    grid[res_h:res_h * 2, 0:res_w] = panels[2]
    grid[res_h:res_h * 2, res_w:res_w * 2] = panels[3]
    # Thin subtle divider cross
    grid[res_h - 2:res_h + 2, :, :3] = 26
    grid[:, res_w - 2:res_w + 2, :3] = 26
    write_png_rgba(out_png, grid)
    return out_png
