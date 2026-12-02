"""Game-Ready Hero Assets: SM_CH_SupplyCrateOpen_A (Opened Pelican Med/Equipment Case) & SM_CH_Jerrycan_A."""
import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

TOOLS_DIR = Path(r"e:\Capstone\Test\TimeShuttle\Tools\AssetBridge")
sys.path.insert(0, str(TOOLS_DIR))
import blender_kit as bk

DEST_UE_ROOT = "/Game/Environment/Chapter1/CentralHall/Props"
BASE_BUNDLE_DIR = Path(r"e:\Capstone\Test\TimeShuttle\SourceAssets\Chapter1\CentralHall\Props")
PREVIEW_OPEN = Path(r"e:\Capstone\Test\output\time-shuttler\asset-bridge-benchmark\06_SupplyCrateOpen_Blender4View.png")
PREVIEW_CAN  = Path(r"e:\Capstone\Test\output\time-shuttler\asset-bridge-benchmark\07_Jerrycan_Blender4View.png")


def make_mat(name, base_rgba, rough=0.45, metal=0.0, bump_scale=220.0, bump_str=0.06):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = base_rgba
    bsdf.inputs["Roughness"].default_value = float(rough)
    bsdf.inputs["Metallic"].default_value = float(metal)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = bump_scale
    n.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = bump_str
    b.inputs["Distance"].default_value = 0.002
    nt.links.new(n.outputs["Fac"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def add_box(name, loc, size, mat, bevel=0.004, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = Vector(loc)
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    if bevel > 0.0:
        bk.apply_bevel_and_normals(obj, bevel_width=bevel, segments=2, angle_deg=30.0)
    else:
        bk.set_smooth_by_angle(obj, 40.0)
    return obj


def add_cyl(name, loc, r, h, mat, segs=18, rot=(0, 0, 0), bevel=0.002):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=h)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = Vector(loc)
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    if bevel > 0.0:
        bk.apply_bevel_and_normals(obj, bevel_width=bevel, segments=2, angle_deg=35.0)
    else:
        bk.set_smooth_by_angle(obj, 40.0)
    return obj


def build_open_crate():
    bk.init_scene(samples=32)
    m_shell  = make_mat("OpenShellGrey", (0.14, 0.16, 0.18, 1.0),   rough=0.46, metal=0.06, bump_str=0.08)
    m_foam   = make_mat("InsertFoam",    (0.032, 0.034, 0.038, 1.0),rough=0.88, metal=0.00, bump_scale=420.0, bump_str=0.14)
    m_white  = make_mat("MedWhite",      (0.78, 0.80, 0.81, 1.0),   rough=0.38, metal=0.02, bump_str=0.03)
    m_orange = make_mat("SafetyOrange",  (0.78, 0.20, 0.025, 1.0),  rough=0.36, metal=0.04, bump_str=0.04)
    m_red    = make_mat("MedCrossRed",   (0.72, 0.05, 0.04, 1.0),   rough=0.35, metal=0.02, bump_str=0.02)
    m_steel  = make_mat("SteelClips",    (0.55, 0.58, 0.61, 1.0),   rough=0.28, metal=0.90, bump_str=0.03)
    m_blue   = make_mat("CanisterTeal",  (0.10, 0.34, 0.42, 1.0),   rough=0.34, metal=0.18, bump_str=0.03)

    parts = []
    W, D, H = 0.78, 0.48, 0.26
    # Hollow base shell walls + floor + corner bumpers + external ribs
    parts.append(add_box("BaseBot", (0, 0, 0.025), (W, D, 0.05), m_shell, bevel=0.005))
    parts.append(add_box("WallF", (0, -D * 0.5 + 0.022, H * 0.5), (W, 0.044, H), m_shell, bevel=0.005))
    parts.append(add_box("WallB", (0,  D * 0.5 - 0.022, H * 0.5), (W, 0.044, H), m_shell, bevel=0.005))
    parts.append(add_box("WallL", (-W * 0.5 + 0.022, 0, H * 0.5), (0.044, D, H), m_shell, bevel=0.005))
    parts.append(add_box("WallR", ( W * 0.5 - 0.022, 0, H * 0.5), (0.044, D, H), m_shell, bevel=0.005))
    for rx in (-0.25, -0.09, 0.09, 0.25):
        parts.append(add_box(f"Rib_{rx:.2f}", (rx, -(D * 0.5 + 0.008), H * 0.5), (0.030, 0.018, H - 0.04), m_shell, bevel=0.003))
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(add_box(f"Bump_{sx}_{sy}", (sx * (W * 0.5 - 0.012), sy * (D * 0.5 - 0.012), 0.055), (0.068, 0.068, 0.08), m_foam, bevel=0.005))

    # Die-cut dark charcoal interior foam tray
    parts.append(add_box("FoamTray", (0, 0, 0.13), (W - 0.09, D - 0.09, 0.14), m_foam, bevel=0.003))

    # Packed Interior Medical & Field Equipment (clearly readable from Player POV!)
    # 1. White First-Aid Hardcase with red medical cross
    parts.append(add_box("MedKitBox", (-0.19, 0.01, 0.225), (0.24, 0.28, 0.09), m_white, bevel=0.006))
    parts.append(add_box("MedCrossH", (-0.19, 0.01, 0.272), (0.092, 0.028, 0.006), m_red, bevel=0.001))
    parts.append(add_box("MedCrossV", (-0.19, 0.01, 0.272), (0.028, 0.092, 0.006), m_red, bevel=0.001))
    # 2. Safety-orange diagnostic field kit
    parts.append(add_box("OrangeKit", (0.06, -0.05, 0.220), (0.18, 0.18, 0.085), m_orange, bevel=0.006))
    parts.append(add_box("OrangeClip",(0.06, -0.142, 0.225), (0.05, 0.012, 0.032), m_steel, bevel=0.002))
    # 3. 3 Cylindrical sterile cryo/oxygen canisters
    for idx, (cx, cy) in enumerate(((0.02, 0.11), (0.11, 0.11), (0.24, 0.09))):
        parts.append(add_cyl(f"Can_{idx}", (cx, cy, 0.235), 0.036, 0.125, m_blue if idx < 2 else m_white, 16, bevel=0.003))
        parts.append(add_cyl(f"Cap_{idx}", (cx, cy, 0.305), 0.020, 0.022, m_steel, 14, bevel=0.002))
    # 4. Rugged tactical battery/radio pack
    parts.append(add_box("BattPack", (0.23, -0.06, 0.225), (0.12, 0.16, 0.095), m_steel, bevel=0.005))
    parts.append(add_box("BattBand", (0.23, -0.06, 0.275), (0.124, 0.036, 0.010), m_orange, bevel=0.001))

    # Open Hinged Lid tilted back at +Y hinge (opening toward -Y viewer/player!)
    lid_rot = (math.radians(-106.0), 0.0, 0.0)
    parts.append(add_box("OpenLidShell", (0.0, 0.315, 0.495), (W, D, 0.075), m_shell, bevel=0.006, rot=lid_rot))
    # Egg-crate convoluted foam lining inside the open lid
    parts.append(add_box("OpenLidFoam",  (0.0, 0.272, 0.495), (W - 0.10, D - 0.10, 0.025), m_foam, bevel=0.003, rot=lid_rot))
    # Lid metal stay struts & rear hinges
    for hx in (-0.24, 0.24):
        parts.append(add_cyl(f"LidHinge_{hx:.2f}", (hx, D * 0.5, H), 0.012, 0.075, m_steel, 12, rot=(0, math.radians(90), 0), bevel=0.001))
        parts.append(add_box(f"LidStay_{hx:.2f}",  (hx * 1.42, 0.14, 0.34), (0.008, 0.22, 0.016), m_steel, bevel=0.001, rot=(math.radians(48), 0, 0)))

    obj = bk.join_objects(parts, "SM_CH_SupplyCrateOpen_A")
    sx, sy, sz = bk.center_pivot_bottom(obj)
    bk.unwrap_atlas(obj, island_margin=0.010, angle_deg=60.0)

    bdir = BASE_BUNDLE_DIR / "SM_CH_SupplyCrateOpen_A"
    baked = bk.bake_pbr_atlas(obj, bdir / "textures", "T_CH_SupplyCrateOpen_A", res=2048, ao_samples=24, normal_samples=16)
    bk.apply_baked_material(obj, "OpenCrateAtlas", baked, two_sided=False)
    ucx = bk.make_box_ucx("UCX_SM_CH_SupplyCrateOpen_A_01", (-sx * 0.48, -sy * 0.48, 0.0), (sx * 0.48, sy * 0.48, sz * 0.65))
    mat_spec = [{
        "slot_name": "OpenCrateAtlas",
        "material_name": "MI_CH_SupplyCrateOpen_A",
        "two_sided": False,
        "base_color_map": f"textures/{baked['base_color'].name}",
        "normal_map": f"textures/{baked['normal'].name}",
        "orm_map": f"textures/{baked['orm'].name}",
        "normal_strength": 1.0,
        "ao_strength": 0.9,
    }]
    j = bk.export_asset_bundle(obj, [ucx], bdir, "SM_CH_SupplyCrateOpen_A", DEST_UE_ROOT, mat_spec, collision="custom")
    bpy.ops.wm.save_as_mainfile(filepath=str(bdir / "SM_CH_SupplyCrateOpen_A.blend"))
    bk.render_4view_sheet(obj, PREVIEW_OPEN, res_w=800, res_h=450, samples=48)
    print(f"OPEN_CRATE_DONE: json={j} size_m=({sx:.3f},{sy:.3f},{sz:.3f})")


def build_jerrycan():
    bk.init_scene(samples=32)
    m_can = make_mat("JerrycanBlueGrey", (0.20, 0.25, 0.30, 1.0), rough=0.42, metal=0.28, bump_str=0.06)
    m_cap = make_mat("JerrycanCap",      (0.05, 0.055, 0.06, 1.0),rough=0.62, metal=0.10, bump_str=0.07)
    m_tag = make_mat("JerrycanStripe",   (0.76, 0.20, 0.03, 1.0), rough=0.40, metal=0.04, bump_str=0.04)

    parts = []
    # Main beveled welded body (0.35 x 0.175 x 0.40 m)
    parts.append(add_box("Body", (0, 0, 0.195), (0.35, 0.175, 0.39), m_can, bevel=0.016))
    # Welded perimeter flange seam
    parts.append(add_box("Seam", (0, 0, 0.195), (0.358, 0.012, 0.398), m_can, bevel=0.003))
    # Recessed / embossed X-stiffening panels on both flat sides
    for sy in (-0.090, 0.090):
        parts.append(add_box(f"XBar1_{sy}", (0, sy, 0.195), (0.25, 0.012, 0.030), m_can, bevel=0.003, rot=(0, math.radians(48), 0)))
        parts.append(add_box(f"XBar2_{sy}", (0, sy, 0.195), (0.25, 0.012, 0.030), m_can, bevel=0.003, rot=(0, math.radians(-48), 0)))
        parts.append(add_box(f"Tag_{sy}",   (0, sy * 1.02, 0.315), (0.16, 0.008, 0.036), m_tag, bevel=0.001))
    # Triple-bar top carry handle (2 end risers + 3 parallel grip tubes)
    parts.append(add_box("HandlePostL", (-0.135, 0, 0.425), (0.038, 0.135, 0.072), m_can, bevel=0.006))
    parts.append(add_box("HandlePostR", ( 0.035, 0, 0.425), (0.034, 0.135, 0.072), m_can, bevel=0.006))
    for hy in (-0.046, 0.0, 0.046):
        parts.append(add_cyl(f"HandleBar_{hy:.2f}", (-0.050, hy, 0.452), 0.012, 0.185, m_can, 12, rot=(0, math.radians(90), 0), bevel=0.002))
    # Angled pour spout + knurled cap
    parts.append(add_cyl("SpoutNeck", (0.125, 0, 0.415), 0.026, 0.068, m_can, 16, rot=(0, math.radians(24), 0), bevel=0.002))
    parts.append(add_cyl("SpoutCap",  (0.142, 0, 0.450), 0.032, 0.028, m_cap, 18, rot=(0, math.radians(24), 0), bevel=0.003))

    obj = bk.join_objects(parts, "SM_CH_Jerrycan_A")
    sx, sy, sz = bk.center_pivot_bottom(obj)
    bk.unwrap_atlas(obj, island_margin=0.012, angle_deg=60.0)

    bdir = BASE_BUNDLE_DIR / "SM_CH_Jerrycan_A"
    baked = bk.bake_pbr_atlas(obj, bdir / "textures", "T_CH_Jerrycan_A", res=1024, ao_samples=20, normal_samples=16)
    bk.apply_baked_material(obj, "JerrycanAtlas", baked, two_sided=False)
    ucx = bk.make_box_ucx("UCX_SM_CH_Jerrycan_A_01", (-sx * 0.48, -sy * 0.48, 0.0), (sx * 0.48, sy * 0.48, sz))
    mat_spec = [{
        "slot_name": "JerrycanAtlas",
        "material_name": "MI_CH_Jerrycan_A",
        "two_sided": False,
        "base_color_map": f"textures/{baked['base_color'].name}",
        "normal_map": f"textures/{baked['normal'].name}",
        "orm_map": f"textures/{baked['orm'].name}",
        "normal_strength": 1.0,
        "ao_strength": 0.9,
    }]
    j = bk.export_asset_bundle(obj, [ucx], bdir, "SM_CH_Jerrycan_A", DEST_UE_ROOT, mat_spec, collision="custom")
    bpy.ops.wm.save_as_mainfile(filepath=str(bdir / "SM_CH_Jerrycan_A.blend"))
    bk.render_4view_sheet(obj, PREVIEW_CAN, res_w=800, res_h=450, samples=48)
    print(f"JERRYCAN_DONE: json={j} size_m=({sx:.3f},{sy:.3f},{sz:.3f})")


if __name__ == "__main__":
    build_open_crate()
    build_jerrycan()
