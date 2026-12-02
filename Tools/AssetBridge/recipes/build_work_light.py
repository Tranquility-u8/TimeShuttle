"""Game-Ready Hero Asset: SM_CH_WorkLight_A (Portable Dual-Head Telescoping LED Tripod Work Light).
Emitting LED lenses face local +X (matching UE SpotLight default forward +X) with genuine 2K EmissiveMap.
"""
import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

TOOLS_DIR = Path(r"e:\Capstone\Test\TimeShuttle\Tools\AssetBridge")
sys.path.insert(0, str(TOOLS_DIR))
import blender_kit as bk

ASSET_NAME = "SM_CH_WorkLight_A"
DEST_UE_ROOT = "/Game/Environment/Chapter1/CentralHall/Props"
BUNDLE_DIR = Path(r"e:\Capstone\Test\TimeShuttle\SourceAssets\Chapter1\CentralHall\Props") / ASSET_NAME
PREVIEW_PNG = Path(r"e:\Capstone\Test\output\time-shuttler\asset-bridge-benchmark\03_WorkLight_Blender4View.png")


def make_mat(name, base_rgba, rough=0.4, metal=0.0, bump_scale=220.0, bump_str=0.04, emit_rgba=None, emit_str=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = base_rgba
    bsdf.inputs["Roughness"].default_value = float(rough)
    bsdf.inputs["Metallic"].default_value = float(metal)
    if emit_rgba and emit_str > 0:
        bsdf.inputs["Emission Color"].default_value = emit_rgba
        bsdf.inputs["Emission Strength"].default_value = float(emit_str)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if bump_str > 0:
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


def add_tube(name, p0, p1, r0, r1, mat, segs=16):
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=dv.length)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = (v0 + v1) * 0.5
    obj.rotation_euler = dv.normalized().to_track_quat("Z", "Y").to_euler()
    obj.data.materials.append(mat)
    bk.set_smooth_by_angle(obj, 42.0)
    return obj


def add_box(name, loc, size, mat, bevel=0.003, rot=(0, 0, 0)):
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


def build_work_light():
    bk.init_scene(samples=32)

    m_black  = make_mat("PowderBlack",  (0.045, 0.048, 0.052, 1.0), rough=0.40, metal=0.72, bump_str=0.04)
    m_alum   = make_mat("BrushedAlum",  (0.56, 0.60, 0.64, 1.0),    rough=0.28, metal=0.90, bump_str=0.04)
    m_orange = make_mat("SafetyOrange", (0.80, 0.20, 0.025, 1.0),   rough=0.38, metal=0.08, bump_str=0.05)
    m_rubber = make_mat("RubberCable",  (0.028, 0.030, 0.033, 1.0), rough=0.76, metal=0.00, bump_str=0.08)
    m_lens   = make_mat("WarmLEDLens",  (1.00, 0.88, 0.66, 1.0),    rough=0.14, metal=0.00, bump_str=0.02, emit_rgba=(1.0, 0.78, 0.46, 1.0), emit_str=1.0)

    parts = []
    # 1. Telescoping 3-stage vertical tripod mast (Z=0.34..1.66 m)
    parts.append(add_tube("MastBase", (0, 0, 0.32), (0, 0, 1.08), 0.022, 0.022, m_black, 18))
    parts.append(add_tube("MastMid",  (0, 0, 1.08), (0, 0, 1.44), 0.017, 0.017, m_alum, 18))
    parts.append(add_tube("MastTop",  (0, 0, 1.44), (0, 0, 1.66), 0.014, 0.014, m_black, 18))
    parts.append(add_tube("MastCap",  (0, 0, 0.29), (0, 0, 0.33), 0.025, 0.025, m_rubber, 14))
    # Spider hubs & locking collars with thumbscrew knobs
    parts.append(add_tube("HubUp",  (0, 0, 0.44), (0, 0, 0.54), 0.042, 0.038, m_black, 18))
    parts.append(add_tube("HubLo",  (0, 0, 0.18), (0, 0, 0.25), 0.034, 0.034, m_black, 18))
    for cz, cr in ((1.08, 0.030), (1.44, 0.025)):
        parts.append(add_tube(f"Col_{cz}", (0, 0, cz - 0.038), (0, 0, cz + 0.038), cr, cr, m_orange, 16))
        parts.append(add_tube(f"ColKnob_{cz}", (0, 0, cz), (-0.056, 0, cz), 0.006, 0.006, m_alum, 10))
        parts.append(add_box(f"ColT_{cz}", (-0.062, 0, cz), (0.014, 0.046, 0.018), m_rubber, bevel=0.003))

    # 2. 3 Splayed tripod legs with braces & rubber feet
    for ang_deg in (0, 120, 240):
        rad = math.radians(ang_deg)
        dx, dy = math.cos(rad), math.sin(rad)
        fx, fy = dx * 0.46, dy * 0.46
        parts.append(add_tube(f"Leg_{ang_deg}", (dx * 0.03, dy * 0.03, 0.49), (fx, fy, 0.022), 0.013, 0.011, m_orange, 14))
        parts.append(add_tube(f"Brace_{ang_deg}", (dx * 0.025, dy * 0.025, 0.21), (dx * 0.25, dy * 0.25, 0.25), 0.0085, 0.0085, m_black, 10))
        parts.append(add_tube(f"Foot_{ang_deg}", (fx, fy, 0.0), (fx, fy, 0.030), 0.022, 0.016, m_rubber, 14))

    # 3. Top crossbar T-bar + junction box + carrying handle
    parts.append(add_box("TBar", (0, 0, 1.66), (0.048, 0.50, 0.044), m_black, bevel=0.005))
    parts.append(add_box("TBarGrip", (-0.015, 0, 1.715), (0.024, 0.14, 0.024), m_rubber, bevel=0.005))
    parts.append(add_box("JuncBox", (-0.038, 0, 1.62), (0.046, 0.088, 0.064), m_orange, bevel=0.004))

    # 4. Dual Die-Cast Ribbed LED Floodlight Heads facing +X (tilted slightly down/forward)
    tilt = math.radians(6.0)
    for side, ly in (("L", -0.175), ("R", 0.175)):
        # U-yoke mount & side lock knobs
        parts.append(add_box(f"YokeBase_{side}", (0.0, ly, 1.695), (0.036, 0.225, 0.014), m_black, bevel=0.002))
        for sy in (-0.106, 0.106):
            parts.append(add_box(f"YokeArm_{side}_{sy:.2f}", (0.0, ly + sy, 1.755), (0.032, 0.012, 0.125), m_black, bevel=0.002))
            parts.append(add_tube(f"YokeKnob_{side}_{sy:.2f}", (0.0, ly + sy, 1.790), (0.0, ly + sy * 1.25, 1.790), 0.014, 0.014, m_rubber, 12))
        # Main die-cast aluminum housing body
        parts.append(add_box(f"HeadShell_{side}", (-0.018, ly, 1.790), (0.085, 0.195, 0.155), m_orange, bevel=0.007, rot=(0, tilt, 0)))
        # Rear aluminum heatsink cooling fins (7 crisp vertical fins!)
        for fy in (-0.072, -0.048, -0.024, 0.0, 0.024, 0.048, 0.072):
            parts.append(add_box(f"Fin_{side}_{fy:.3f}", (-0.068, ly + fy, 1.795), (0.026, 0.008, 0.128), m_black, bevel=0.001, rot=(0, tilt, 0)))
        # Dark front bezel + glowing warm LED array lens facing +X
        parts.append(add_box(f"Bezel_{side}", (0.026, ly, 1.786), (0.018, 0.188, 0.148), m_black, bevel=0.004, rot=(0, tilt, 0)))
        parts.append(add_box(f"Lens_{side}",  (0.034, ly, 1.785), (0.008, 0.162, 0.122), m_lens, bevel=0.001, rot=(0, tilt, 0)))
        # Protective steel front wire guard grid (2 horizontal + 2 vertical bars)
        for gz in (-0.032, 0.032):
            parts.append(add_tube(f"GuardH_{side}_{gz:.2f}", (0.044, ly - 0.084, 1.784 + gz), (0.044, ly + 0.084, 1.784 + gz), 0.0032, 0.0032, m_alum, 8))
        for gy in (-0.046, 0.046):
            parts.append(add_tube(f"GuardV_{side}_{gy:.2f}", (0.044, ly + gy, 1.720), (0.044, ly + gy, 1.848), 0.0032, 0.0032, m_alum, 8))

    # 5. Coiled heavy black power cord spiraling down mast and resting neatly near base
    cord_pts = []
    for i in range(22):
        t = i / 21.0
        ang = t * math.pi * 6.0
        z = 1.60 - t * 1.38
        r = 0.034 + t * 0.020
        cord_pts.append((math.cos(ang) * r, math.sin(ang) * r, z))
    for i in range(14):
        ang = i * (2.0 * math.pi / 14.0)
        cord_pts.append((math.cos(ang) * 0.24 - 0.10, math.sin(ang) * 0.22 + 0.06, 0.012))
    for i, (a, b) in enumerate(zip(cord_pts, cord_pts[1:])):
        parts.append(add_tube(f"Cord_{i}", a, b, 0.0075, 0.0075, m_rubber, 8))

    wl = bk.join_objects(parts, ASSET_NAME)
    sx, sy, sz = bk.center_pivot_bottom(wl)
    bk.unwrap_atlas(wl, island_margin=0.010, angle_deg=60.0)

    tex_dir = BUNDLE_DIR / "textures"
    baked = bk.bake_pbr_atlas(wl, tex_dir, "T_CH_WorkLight_A", res=2048, ao_samples=24, normal_samples=16, bake_emissive=True)
    bk.apply_baked_material(wl, "WorkLightAtlas", baked, two_sided=False)

    ucx = bk.make_box_ucx(f"UCX_{ASSET_NAME}_01", (-sx * 0.42, -sy * 0.42, 0.0), (sx * 0.42, sy * 0.42, sz))
    mat_spec = [{
        "slot_name": "WorkLightAtlas",
        "material_name": "MI_CH_WorkLight_A",
        "two_sided": False,
        "base_color_map": f"textures/{baked['base_color'].name}",
        "normal_map": f"textures/{baked['normal'].name}",
        "orm_map": f"textures/{baked['orm'].name}",
        "emissive_map": f"textures/{baked['emissive'].name}",
        "emissive_tint": [1.0, 0.82, 0.50],
        "emissive_strength": 8.0,
        "normal_strength": 1.0,
        "ao_strength": 0.9,
    }]
    jpath = bk.export_asset_bundle(wl, [ucx], BUNDLE_DIR, ASSET_NAME, DEST_UE_ROOT, mat_spec, collision="custom")
    bpy.ops.wm.save_as_mainfile(filepath=str(BUNDLE_DIR / f"{ASSET_NAME}.blend"))

    center = Vector((0.0, 0.0, sz * 0.52))
    views = [
        ("Hero34",  Vector((1.75, -1.75, 0.85)), center, 40.0),
        ("Front",   Vector((2.40,  0.00, 0.55)), center, 42.0),
        ("Back34",  Vector((-1.75, 1.75, 0.85)), center, 40.0),
        ("Closeup", Vector((0.75, -0.55, 1.35)), Vector((0.0, 0.0, sz * 0.90)), 52.0),
    ]
    bk.render_4view_sheet(wl, PREVIEW_PNG, views=views, res_w=800, res_h=450, samples=48)
    print(f"WORK_LIGHT_DONE: json={jpath} size_m=({sx:.3f},{sy:.3f},{sz:.3f})")


if __name__ == "__main__":
    build_work_light()
