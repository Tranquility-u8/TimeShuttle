"""Game-Ready Benchmark Asset #1: SM_CH_SupplyCrate_A (Pelican Tactical Emergency Case).

Authored in Blender 5.3 with real molded shell chamfers, structural ribs, rubber corner bumpers,
double-throw tactical latches, rear barrel hinges, ergonomic carry handles, pressure purge valve,
Bevel + Weighted Normal, 2K Cycles RTX PBR texture baking (BaseColor + DirectX Normal + ORM),
UCX collision, and studio 4-view turnaround preview.
"""
import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector, Matrix

TOOLS_DIR = Path(r"e:\Capstone\Test\TimeShuttle\Tools\AssetBridge")
sys.path.insert(0, str(TOOLS_DIR))
import blender_kit as bk

ASSET_NAME = "SM_CH_SupplyCrate_A"
DEST_UE_ROOT = "/Game/Environment/Chapter1/CentralHall/Props"
BUNDLE_DIR = Path(r"e:\Capstone\Test\TimeShuttle\SourceAssets\Chapter1\CentralHall\Props") / ASSET_NAME
PREVIEW_PNG = Path(r"e:\Capstone\Test\output\time-shuttler\asset-bridge-benchmark\01_SupplyCrate_Blender4View.png")


def make_pbr_mat(name, base_rgba, rough=0.45, metal=0.0, wear_rgba=None, bump_scale=180.0, bump_str=0.06, grime_dark=0.35):
    """Procedural Game-Ready PBR Shader with Pointiness edge-wear, AO crevice dirt, and micro-surface bump."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = float(metal)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Object coordinates for seamless procedural micro-detail
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise_fine = nt.nodes.new("ShaderNodeTexNoise")
    noise_fine.inputs["Scale"].default_value = bump_scale
    noise_fine.inputs["Detail"].default_value = 8.0
    noise_fine.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], noise_fine.inputs["Vector"])

    noise_macro = nt.nodes.new("ShaderNodeTexNoise")
    noise_macro.inputs["Scale"].default_value = 7.5
    noise_macro.inputs["Detail"].default_value = 5.0
    noise_macro.inputs["Roughness"].default_value = 0.55
    nt.links.new(tc.outputs["Object"], noise_macro.inputs["Vector"])

    # Edge wear via Geometry Pointiness + macro breakup
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    ramp_edge = nt.nodes.new("ShaderNodeValToRGB")
    ramp_edge.color_ramp.elements[0].position = 0.515
    ramp_edge.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp_edge.color_ramp.elements[1].position = 0.565
    ramp_edge.color_ramp.elements[1].color = (1, 1, 1, 1)
    nt.links.new(geom.outputs["Pointiness"], ramp_edge.inputs["Fac"])

    edge_mul = nt.nodes.new("ShaderNodeMath")
    edge_mul.operation = "MULTIPLY"
    nt.links.new(ramp_edge.outputs["Color"], edge_mul.inputs[0])
    nt.links.new(noise_macro.outputs["Fac"], edge_mul.inputs[1])

    # Crevice AO darkening
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.08
    ao_ramp = nt.nodes.new("ShaderNodeMapRange")
    ao_ramp.inputs["From Min"].default_value = 0.25
    ao_ramp.inputs["From Max"].default_value = 0.95
    ao_ramp.inputs["To Min"].default_value = 1.0 - grime_dark
    ao_ramp.inputs["To Max"].default_value = 1.0
    nt.links.new(ao.outputs["AO"], ao_ramp.inputs["Value"])

    # Base color modulated by macro smudge + AO + edge wear
    col_var = nt.nodes.new("ShaderNodeMix")
    col_var.data_type = "RGBA"
    col_var.inputs["Factor"].default_value = 0.16
    col_var.inputs["A"].default_value = base_rgba
    col_var.inputs["B"].default_value = (base_rgba[0] * 0.72, base_rgba[1] * 0.72, base_rgba[2] * 0.72, 1.0)
    nt.links.new(noise_macro.outputs["Fac"], col_var.inputs["Factor"])

    col_ao = nt.nodes.new("ShaderNodeMix")
    col_ao.data_type = "RGBA"
    col_ao.blend_type = "MULTIPLY"
    col_ao.inputs["Factor"].default_value = 0.85
    nt.links.new(col_var.outputs["Result"], col_ao.inputs["A"])
    nt.links.new(ao_ramp.outputs["Result"], col_ao.inputs["B"])

    wear_col = wear_rgba if wear_rgba else (min(1.0, base_rgba[0] * 1.45 + 0.08), min(1.0, base_rgba[1] * 1.45 + 0.08), min(1.0, base_rgba[2] * 1.45 + 0.08), 1.0)
    col_final = nt.nodes.new("ShaderNodeMix")
    col_final.data_type = "RGBA"
    col_final.inputs["B"].default_value = wear_col
    nt.links.new(edge_mul.outputs["Value"], col_final.inputs["Factor"])
    nt.links.new(col_ao.outputs["Result"], col_final.inputs["A"])
    nt.links.new(col_final.outputs["Result"], bsdf.inputs["Base Color"])

    # Roughness variation (smoother on worn edges, rougher in smudges/crevices)
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.inputs["From Min"].default_value = 0.25
    r_map.inputs["From Max"].default_value = 0.75
    r_map.inputs["To Min"].default_value = max(0.08, rough - 0.12)
    r_map.inputs["To Max"].default_value = min(0.95, rough + 0.14)
    nt.links.new(noise_macro.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

    # Micro-grain bump into Normal
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_str
    bump.inputs["Distance"].default_value = 0.0025
    nt.links.new(noise_fine.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def add_box(name, loc, size, mat, bevel=0.005, segs=2, rot=(0, 0, 0), chamfer_z=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    if chamfer_z > 0.0:
        # Chamfer the 4 vertical corners first for rugged Pelican octagonal footprint
        v_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > size[2] * 0.5]
        bmesh.ops.bevel(bm, geom=v_edges, offset=chamfer_z, segments=2, affect="EDGES", clamp_overlap=True)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = Vector(loc)
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    if bevel > 0.0:
        bk.apply_bevel_and_normals(obj, bevel_width=bevel, segments=segs, angle_deg=28.0)
    else:
        bk.set_smooth_by_angle(obj, 38.0)
    return obj


def add_cyl(name, loc, radius, depth, mat, verts=20, rot=(0, 0, 0), bevel=0.002):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts, radius1=radius, radius2=radius, depth=depth)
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


def build_crate():
    bk.init_scene(samples=32)

    # Cohesive Time Shuttler Tactical Lab palette
    m_shell  = make_pbr_mat("ShellOlive",   (0.14, 0.17, 0.12, 1.0), rough=0.46, metal=0.04, wear_rgba=(0.24, 0.27, 0.21, 1.0), bump_scale=220.0, bump_str=0.09, grime_dark=0.42)
    m_rubber = make_pbr_mat("RubberBlack",  (0.035, 0.038, 0.042, 1.0), rough=0.72, metal=0.00, wear_rgba=(0.09, 0.095, 0.10, 1.0), bump_scale=320.0, bump_str=0.11, grime_dark=0.30)
    m_orange = make_pbr_mat("SafetyOrange", (0.76, 0.19, 0.025, 1.0), rough=0.38, metal=0.04, wear_rgba=(0.90, 0.36, 0.12, 1.0), bump_scale=160.0, bump_str=0.05, grime_dark=0.35)
    m_steel  = make_pbr_mat("GunmetalSteel",(0.36, 0.39, 0.42, 1.0), rough=0.32, metal=0.88, wear_rgba=(0.68, 0.70, 0.72, 1.0), bump_scale=260.0, bump_str=0.04, grime_dark=0.40)
    m_latch  = make_pbr_mat("LatchDark",    (0.06, 0.065, 0.07, 1.0), rough=0.42, metal=0.18, wear_rgba=(0.18, 0.19, 0.20, 1.0), bump_scale=200.0, bump_str=0.06, grime_dark=0.35)
    m_label  = make_pbr_mat("LabelPlate",   (0.72, 0.73, 0.70, 1.0), rough=0.42, metal=0.10, wear_rgba=(0.82, 0.82, 0.80, 1.0), bump_scale=120.0, bump_str=0.03, grime_dark=0.25)

    parts = []
    W, D, H_base, H_lid = 0.84, 0.50, 0.31, 0.095

    # 1. Main molded lower shell + recessed bottom skid base
    parts.append(add_box("SkidBase",   (0, 0, 0.012),  (W - 0.04, D - 0.04, 0.024), m_rubber, bevel=0.004, chamfer_z=0.025))
    parts.append(add_box("LowerShell", (0, 0, 0.024 + H_base * 0.5), (W, D, H_base), m_shell, bevel=0.008, segs=3, chamfer_z=0.034))
    # Lower rim lip flange (pelican waterproof valence)
    parts.append(add_box("LowerFlange",(0, 0, 0.324),  (W + 0.026, D + 0.026, 0.028), m_shell, bevel=0.005, chamfer_z=0.038))
    # Black rubber O-ring gasket seal groove
    parts.append(add_box("GasketSeal", (0, 0, 0.341),  (W + 0.014, D + 0.014, 0.010), m_rubber, bevel=0.002, chamfer_z=0.035))
    # Upper lid flange + stepped dome lid
    parts.append(add_box("LidFlange",  (0, 0, 0.359),  (W + 0.026, D + 0.026, 0.026), m_shell, bevel=0.005, chamfer_z=0.038))
    parts.append(add_box("LidBody",    (0, 0, 0.372 + H_lid * 0.42), (W - 0.006, D - 0.006, H_lid * 0.84), m_shell, bevel=0.008, segs=3, chamfer_z=0.034))
    # Raised inner lid plateau with bevel
    parts.append(add_box("LidTopCap",  (0, 0, 0.442),  (W - 0.10, D - 0.10, 0.018), m_shell, bevel=0.006, chamfer_z=0.024))

    # 2. 6 Molded vertical + wrap-over structural ribs (front, back, top)
    for rx in (-0.31, -0.19, -0.07, 0.07, 0.19, 0.31):
        # Vertical lower-shell ribs (front & back)
        parts.append(add_box(f"RibBody_{rx:.2f}", (rx, 0, 0.175), (0.034, D + 0.026, 0.275), m_shell, bevel=0.005, segs=2))
        # Lid top wrap-over ribs (interlocking stacking guides)
        parts.append(add_box(f"RibTop_{rx:.2f}",  (rx, 0, 0.448), (0.038, D - 0.04, 0.022), m_shell, bevel=0.004, segs=2))

    # Side horizontal reinforcement ribs
    for rz in (0.11, 0.24):
        parts.append(add_box(f"SideRib_{rz:.2f}", (0, 0, rz), (W + 0.024, D - 0.16, 0.024), m_shell, bevel=0.004, segs=2))

    # 3. 8 Heavy rubber corner impact bumpers (top & bottom corners)
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(add_box(f"BumpBot_{sx}_{sy}", (sx * (W * 0.5 - 0.022), sy * (D * 0.5 - 0.022), 0.052), (0.088, 0.088, 0.082), m_rubber, bevel=0.006, chamfer_z=0.022))
            parts.append(add_box(f"BumpTop_{sx}_{sy}", (sx * (W * 0.5 - 0.022), sy * (D * 0.5 - 0.022), 0.415), (0.086, 0.086, 0.056), m_rubber, bevel=0.006, chamfer_z=0.022))

    # 4. Safety-Orange tactical identification stripe & emergency ID placard on front & top
    parts.append(add_box("FrontStripe",   (0.0, -(D * 0.5 + 0.011), 0.220), (0.28, 0.008, 0.052), m_orange, bevel=0.002))
    parts.append(add_box("FrontIdPlate",  (0.0, -(D * 0.5 + 0.014), 0.220), (0.12, 0.006, 0.030), m_label,  bevel=0.001))
    # Subtle emergency cross / status accent bar on top lid
    parts.append(add_box("TopPlacard",    (0.0, -0.02, 0.456), (0.24, 0.13, 0.008), m_rubber, bevel=0.002))
    parts.append(add_box("TopOrangeTag",  (0.0, -0.02, 0.460), (0.19, 0.085, 0.005), m_orange, bevel=0.001))
    parts.append(add_box("TopMedCrossH",  (0.0, -0.02, 0.463), (0.056, 0.018, 0.003), m_label, bevel=0.0005))
    parts.append(add_box("TopMedCrossV",  (0.0, -0.02, 0.463), (0.018, 0.056, 0.003), m_label, bevel=0.0005))

    # 5. 4 Double-throw tactical toggle latches on front (-Y) + steel hinge pins
    for lx in (-0.25, 0.25):
        # Recessed protective guard cheeks left/right of latch
        for gx in (-0.036, 0.036):
            parts.append(add_box(f"LGuard_{lx:.2f}_{gx:.3f}", (lx + gx, -(D * 0.5 + 0.016), 0.342), (0.014, 0.030, 0.105), m_shell, bevel=0.003))
        # Main latch body
        parts.append(add_box(f"LatchBody_{lx:.2f}",  (lx, -(D * 0.5 + 0.022), 0.340), (0.054, 0.020, 0.086), m_latch, bevel=0.004))
        # Lower flip trigger tab (safety orange tactical pull-tab!)
        parts.append(add_box(f"LatchTab_{lx:.2f}",   (lx, -(D * 0.5 + 0.030), 0.296), (0.044, 0.016, 0.028), m_orange, bevel=0.003, rot=(math.radians(16), 0, 0)))
        # Stainless steel pivot pins
        parts.append(add_cyl(f"LatchPinT_{lx:.2f}",  (lx, -(D * 0.5 + 0.019), 0.372), 0.0045, 0.068, m_steel, verts=12, rot=(0, math.radians(90), 0), bevel=0.0))
        parts.append(add_cyl(f"LatchPinB_{lx:.2f}",  (lx, -(D * 0.5 + 0.024), 0.312), 0.0040, 0.058, m_steel, verts=12, rot=(0, math.radians(90), 0), bevel=0.0))

    # 6. Padlock hasps (2 stainless reinforced eyelets beside front latches)
    for hx in (-0.135, 0.135):
        parts.append(add_box(f"HaspBase_{hx:.2f}", (hx, -(D * 0.5 + 0.018), 0.341), (0.028, 0.024, 0.046), m_steel, bevel=0.002))

    # 7. Pressure equalization purge valve on front-left (-X, -Y)
    parts.append(add_cyl("ValveHousing", (-0.34, -(D * 0.5 + 0.014), 0.255), 0.022, 0.016, m_rubber, verts=18, rot=(math.radians(90), 0, 0), bevel=0.002))
    parts.append(add_cyl("ValveCore",    (-0.34, -(D * 0.5 + 0.021), 0.255), 0.012, 0.010, m_steel,  verts=16, rot=(math.radians(90), 0, 0), bevel=0.001))

    # 8. 3 Heavy-duty rear barrel hinges (+Y)
    for bx in (-0.26, 0.0, 0.26):
        parts.append(add_box(f"HingeBack_{bx:.2f}", (bx, D * 0.5 + 0.018, 0.341), (0.082, 0.026, 0.068), m_latch, bevel=0.004))
        parts.append(add_cyl(f"HingePin_{bx:.2f}",  (bx, D * 0.5 + 0.026, 0.341), 0.008, 0.092, m_steel, verts=14, rot=(0, math.radians(90), 0), bevel=0.001))

    # 9. Ergonomic front & side folding carry handles (steel bail + molded rubber grip)
    # Front handle
    parts.append(add_box("FHandleMountL", (-0.092, -(D * 0.5 + 0.016), 0.145), (0.022, 0.026, 0.032), m_latch, bevel=0.003))
    parts.append(add_box("FHandleMountR", ( 0.092, -(D * 0.5 + 0.016), 0.145), (0.022, 0.026, 0.032), m_latch, bevel=0.003))
    parts.append(add_cyl("FHandleArmL",   (-0.088, -(D * 0.5 + 0.032), 0.116), 0.0065, 0.064, m_steel, verts=12, rot=(math.radians(24), 0, 0), bevel=0.0))
    parts.append(add_cyl("FHandleArmR",   ( 0.088, -(D * 0.5 + 0.032), 0.116), 0.0065, 0.064, m_steel, verts=12, rot=(math.radians(24), 0, 0), bevel=0.0))
    parts.append(add_cyl("FHandleGrip",   ( 0.000, -(D * 0.5 + 0.044), 0.090), 0.0155, 0.172, m_rubber, verts=16, rot=(0, math.radians(90), 0), bevel=0.003))

    # Side heavy-lift handles (-X and +X)
    for sx in (-1, 1):
        px = sx * (W * 0.5 + 0.016)
        parts.append(add_box(f"SHandleML_{sx}", (px, -0.095, 0.215), (0.024, 0.022, 0.036), m_latch, bevel=0.003))
        parts.append(add_box(f"SHandleMR_{sx}", (px,  0.095, 0.215), (0.024, 0.022, 0.036), m_latch, bevel=0.003))
        parts.append(add_cyl(f"SHandleAL_{sx}", (px + sx * 0.015, -0.092, 0.186), 0.0065, 0.064, m_steel, verts=12, rot=(0, math.radians(-sx * 24), 0), bevel=0.0))
        parts.append(add_cyl(f"SHandleAR_{sx}", (px + sx * 0.015,  0.092, 0.186), 0.0065, 0.064, m_steel, verts=12, rot=(0, math.radians(-sx * 24), 0), bevel=0.0))
        parts.append(add_cyl(f"SHandleG_{sx}",  (px + sx * 0.027,  0.000, 0.160), 0.0155, 0.180, m_rubber, verts=16, rot=(math.radians(90), 0, 0), bevel=0.003))

    # Join into one clean Game-Ready StaticMesh, center pivot at bottom (Z=0), unwrap single 2K atlas
    crate = bk.join_objects(parts, ASSET_NAME)
    sx, sy, sz = bk.center_pivot_bottom(crate)
    bk.unwrap_atlas(crate, island_margin=0.010, angle_deg=60.0)

    # Bake 2K PBR Atlas (BaseColor + DirectX Normal + packed ORM) on RTX 5080 OPTIX
    tex_dir = BUNDLE_DIR / "textures"
    baked = bk.bake_pbr_atlas(crate, tex_dir, "T_CH_SupplyCrate_A", res=2048, ao_samples=32, normal_samples=16)

    # Apply the exact baked maps back onto 1 clean material slot so Blender preview matches UE 1:1
    slot_name = "CrateAtlas"
    bk.apply_baked_material(crate, slot_name, baked, two_sided=False)

    # Create clean convex UCX collision box
    ucx = bk.make_box_ucx(f"UCX_{ASSET_NAME}_01", (-sx * 0.5, -sy * 0.5, 0.0), (sx * 0.5, sy * 0.5, sz))

    # Export FBX + AssetBridge asset.json
    mat_spec = [{
        "slot_name": slot_name,
        "material_name": "MI_CH_SupplyCrate_A",
        "two_sided": False,
        "base_color_map": f"textures/{baked['base_color'].name}",
        "normal_map": f"textures/{baked['normal'].name}",
        "orm_map": f"textures/{baked['orm'].name}",
        "normal_strength": 1.0,
        "ao_strength": 0.9,
        "roughness_scale": 1.0,
        "metallic_scale": 1.0,
    }]
    jpath = bk.export_asset_bundle(crate, [ucx], BUNDLE_DIR, ASSET_NAME, DEST_UE_ROOT, mat_spec, collision="custom")

    # Save .blend archive for future tweaks
    bpy.ops.wm.save_as_mainfile(filepath=str(BUNDLE_DIR / f"{ASSET_NAME}.blend"))

    # Render crisp 4-view studio RTX Cycles inspection sheet
    bk.render_4view_sheet(crate, PREVIEW_PNG, res_w=800, res_h=450, samples=48)
    print(f"SUPPLY_CRATE_DONE: json={jpath} size_m=({sx:.3f},{sy:.3f},{sz:.3f}) preview={PREVIEW_PNG}")


if __name__ == "__main__":
    build_crate()
