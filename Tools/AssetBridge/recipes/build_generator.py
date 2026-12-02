"""Game-Ready Hero Asset: SM_CH_Generator_A (Portable Tactical Field Power Generator).
Features beveled welded steel roll-cage, finned engine & alternator core, matte safety-orange fuel tank,
angled backlit control panel with glowing status LCD/LEDs (EmissiveMap), exhaust muffler guard,
anti-vibration rubber feet, and heavy coiled power cable.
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

ASSET_NAME = "SM_CH_Generator_A"
DEST_UE_ROOT = "/Game/Environment/Chapter1/CentralHall/Props"
BUNDLE_DIR = Path(r"e:\Capstone\Test\TimeShuttle\SourceAssets\Chapter1\CentralHall\Props") / ASSET_NAME
PREVIEW_PNG = Path(r"e:\Capstone\Test\output\time-shuttler\asset-bridge-benchmark\04_Generator_Blender4View.png")


def make_mat(name, base_rgba, rough=0.45, metal=0.0, bump_scale=220.0, bump_str=0.05, emit_rgba=None, emit_str=0.0):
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


def build_generator():
    bk.init_scene(samples=32)

    m_cage   = make_mat("CageGraphite", (0.075, 0.082, 0.090, 1.0), rough=0.40, metal=0.78, bump_str=0.05)
    m_engine = make_mat("EngineCast",   (0.24, 0.26, 0.28, 1.0),    rough=0.44, metal=0.84, bump_str=0.08)
    m_orange = make_mat("TankOrange",   (0.76, 0.20, 0.025, 1.0),   rough=0.38, metal=0.14, bump_str=0.04)
    m_olive  = make_mat("ShroudOlive",  (0.13, 0.16, 0.12, 1.0),    rough=0.46, metal=0.22, bump_str=0.05)
    m_rubber = make_mat("RubberBase",   (0.028, 0.030, 0.034, 1.0), rough=0.76, metal=0.00, bump_str=0.09)
    m_steel  = make_mat("SteelDetail",  (0.55, 0.58, 0.61, 1.0),    rough=0.28, metal=0.92, bump_str=0.03)
    m_screen = make_mat("StatusScreen", (0.18, 0.78, 0.52, 1.0),    rough=0.18, metal=0.00, bump_str=0.00, emit_rgba=(0.18, 0.92, 0.56, 1.0), emit_str=1.0)
    m_led    = make_mat("AmberLED",     (1.00, 0.52, 0.08, 1.0),    rough=0.20, metal=0.00, bump_str=0.00, emit_rgba=(1.0, 0.50, 0.06, 1.0), emit_str=1.0)

    parts = []
    # 1. Heavy welded tubular steel roll-cage (0.82 x 0.54 x 0.60 m) + corner gussets & rubber feet
    xs, ys, zs = (-0.39, 0.39), (-0.25, 0.25), (0.055, 0.57)
    r_pipe = 0.019
    for x in xs:
        for y in ys:
            parts.append(add_tube(f"Post_{x}_{y}", (x, y, zs[0]), (x, y, zs[1]), r_pipe, r_pipe, m_cage, 14))
            parts.append(add_tube(f"Foot_{x}_{y}", (x, y, 0.0), (x, y, zs[0]), 0.030, 0.026, m_rubber, 14))
            # Welded corner collar caps
            for z in zs:
                parts.append(add_box(f"Joint_{x}_{y}_{z}", (x, y, z), (0.044, 0.044, 0.044), m_cage, bevel=0.006))
    for z in zs:
        parts.append(add_tube(f"RailX0_{z}", (xs[0], ys[0], z), (xs[1], ys[0], z), r_pipe, r_pipe, m_cage, 14))
        parts.append(add_tube(f"RailX1_{z}", (xs[0], ys[1], z), (xs[1], ys[1], z), r_pipe, r_pipe, m_cage, 14))
        parts.append(add_tube(f"RailY0_{z}", (xs[0], ys[0], z), (xs[0], ys[1], z), r_pipe, r_pipe, m_cage, 14))
        parts.append(add_tube(f"RailY1_{z}", (xs[1], ys[0], z), (xs[1], ys[1], z), r_pipe, r_pipe, m_cage, 14))
    # Lower cross-tray support beams
    parts.append(add_box("BasePlate", (0.0, 0.0, 0.072), (0.76, 0.48, 0.028), m_cage, bevel=0.004))

    # 2. Top contoured matte safety-orange fuel tank + recessed filler neck + knurled cap
    parts.append(add_box("FuelTank", (-0.05, 0.0, 0.475), (0.62, 0.42, 0.135), m_orange, bevel=0.016))
    parts.append(add_box("TankBandL", (-0.22, 0.0, 0.475), (0.028, 0.432, 0.142), m_cage, bevel=0.003))
    parts.append(add_box("TankBandR", ( 0.12, 0.0, 0.475), (0.028, 0.432, 0.142), m_cage, bevel=0.003))
    parts.append(add_tube("FuelNeck", (-0.18, -0.06, 0.540), (-0.18, -0.06, 0.578), 0.036, 0.034, m_rubber, 18))
    parts.append(add_tube("FuelGauge",( 0.02, -0.06, 0.542), ( 0.02, -0.06, 0.556), 0.022, 0.022, m_steel, 16))

    # 3. Cast-aluminum cylindrical alternator drum + finned OHV engine block + recoil starter + airbox
    parts.append(add_tube("Alternator", (0.02, 0.0, 0.235), (0.26, 0.0, 0.235), 0.125, 0.125, m_engine, 24))
    parts.append(add_tube("AltEndCap",  (0.25, 0.0, 0.235), (0.29, 0.0, 0.235), 0.115, 0.095, m_olive, 24))
    parts.append(add_box("EngineBlock", (-0.16, 0.02, 0.235), (0.26, 0.28, 0.26), m_engine, bevel=0.008))
    # Cooling fins on cylinder head
    for fz in (0.17, 0.20, 0.23, 0.26, 0.29, 0.32):
        parts.append(add_box(f"CylFin_{fz:.2f}", (-0.16, 0.02, fz), (0.285, 0.305, 0.009), m_engine, bevel=0.001))
    # Recoil starter housing on -Y side
    parts.append(add_tube("StarterDrum", (-0.16, -0.14, 0.225), (-0.16, -0.195, 0.225), 0.098, 0.092, m_olive, 20))
    parts.append(add_box("StarterPull",  (-0.22, -0.205, 0.270), (0.072, 0.024, 0.024), m_rubber, bevel=0.005))
    # Perforated exhaust muffler heat shield on +Y rear
    parts.append(add_box("MufflerBox",   (-0.24, 0.155, 0.305), (0.19, 0.11, 0.145), m_cage, bevel=0.008))
    parts.append(add_tube("ExhaustPipe", (-0.32, 0.18, 0.305), (-0.37, 0.18, 0.305), 0.022, 0.022, m_steel, 14))

    # 4. Recessed Control Panel Faceplate on +X end (with backlit LCD, breakers, dual AC sockets, amber LED)
    parts.append(add_box("PanelFrame",  (0.355, 0.0, 0.295), (0.055, 0.44, 0.34), m_cage, bevel=0.005))
    parts.append(add_box("PanelFace",   (0.382, 0.0, 0.295), (0.012, 0.40, 0.30), m_olive, bevel=0.003))
    # Backlit digital voltage/load readout LCD
    parts.append(add_box("LCDFrame",    (0.388, -0.095, 0.365), (0.012, 0.135, 0.072), m_rubber, bevel=0.002))
    parts.append(add_box("LCDScreen",   (0.394, -0.095, 0.365), (0.006, 0.115, 0.054), m_screen, bevel=0.001))
    # Status amber indicator LED + heavy rocker switch
    parts.append(add_tube("AmberInd",   (0.386, 0.025, 0.380), (0.398, 0.025, 0.380), 0.011, 0.011, m_led, 12))
    parts.append(add_box("MainSwitch",  (0.390, 0.105, 0.365), (0.024, 0.042, 0.052), m_orange, bevel=0.003))
    # 3 Heavy industrial waterproof AC outlet covers along lower row
    for oy in (-0.115, 0.0, 0.115):
        parts.append(add_box(f"Outlet_{oy:.2f}", (0.390, oy, 0.225), (0.022, 0.076, 0.076), m_rubber, bevel=0.004))
        parts.append(add_tube(f"PlugCap_{oy:.2f}", (0.395, oy, 0.225), (0.408, oy, 0.225), 0.024, 0.024, m_steel, 14))

    # 5. Coiled heavy-gauge industrial power cord loop resting cleanly beside base
    cpts = []
    for i in range(24):
        ang = i * (2.0 * math.pi / 24.0)
        cpts.append((0.18 + math.cos(ang) * 0.28, -0.34 + math.sin(ang) * 0.15, 0.016))
    for i in range(len(cpts)):
        a, b = cpts[i], cpts[(i + 1) % len(cpts)]
        parts.append(add_tube(f"CoilA_{i}", a, b, 0.011, 0.011, m_rubber, 8))

    gen = bk.join_objects(parts, ASSET_NAME)
    sx, sy, sz = bk.center_pivot_bottom(gen)
    bk.unwrap_atlas(gen, island_margin=0.010, angle_deg=60.0)

    tex_dir = BUNDLE_DIR / "textures"
    baked = bk.bake_pbr_atlas(gen, tex_dir, "T_CH_Generator_A", res=2048, ao_samples=24, normal_samples=16, bake_emissive=True)
    bk.apply_baked_material(gen, "GeneratorAtlas", baked, two_sided=False)

    ucx = bk.make_box_ucx(f"UCX_{ASSET_NAME}_01", (-sx * 0.46, -sy * 0.44, 0.0), (sx * 0.46, sy * 0.44, sz))
    mat_spec = [{
        "slot_name": "GeneratorAtlas",
        "material_name": "MI_CH_Generator_A",
        "two_sided": False,
        "base_color_map": f"textures/{baked['base_color'].name}",
        "normal_map": f"textures/{baked['normal'].name}",
        "orm_map": f"textures/{baked['orm'].name}",
        "emissive_map": f"textures/{baked['emissive'].name}",
        "emissive_tint": [1.0, 1.0, 1.0],
        "emissive_strength": 5.0,
        "normal_strength": 1.0,
        "ao_strength": 0.9,
    }]
    jpath = bk.export_asset_bundle(gen, [ucx], BUNDLE_DIR, ASSET_NAME, DEST_UE_ROOT, mat_spec, collision="custom")
    bpy.ops.wm.save_as_mainfile(filepath=str(BUNDLE_DIR / f"{ASSET_NAME}.blend"))

    bk.render_4view_sheet(gen, PREVIEW_PNG, res_w=800, res_h=450, samples=48)
    print(f"GENERATOR_DONE: json={jpath} size_m=({sx:.3f},{sy:.3f},{sz:.3f})")


if __name__ == "__main__":
    build_generator()
