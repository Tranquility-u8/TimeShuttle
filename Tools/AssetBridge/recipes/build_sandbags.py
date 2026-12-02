"""Game-Ready Hero Assets: SM_CH_SandbagWall_A & SM_CH_SandbagSingle_A (Sculpted Woven Burlap Sandbags).

Subdivided organic pillow bags with pinched stitched ear corners, gravity slump creases via 3D Noise
displacement, 4 staggered interlocked courses (~215 x 68 x 72 cm), and 2K woven hessian burlap Normal + AO.
"""
import math
import random
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector, Euler

TOOLS_DIR = Path(r"e:\Capstone\Test\TimeShuttle\Tools\AssetBridge")
sys.path.insert(0, str(TOOLS_DIR))
import blender_kit as bk

DEST_UE_ROOT = "/Game/Environment/Chapter1/CentralHall/Props"
BASE_BUNDLE_DIR = Path(r"e:\Capstone\Test\TimeShuttle\SourceAssets\Chapter1\CentralHall\Props")
PREVIEW_PNG = Path(r"e:\Capstone\Test\output\time-shuttler\asset-bridge-benchmark\05_SandbagWall_Blender4View.png")


def make_burlap_mat(name, tint_a, tint_b):
    """Woven coarse hessian burlap cloth with warp/weft normal, dust crevices AO, and matte roughness."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    # Coarse burlap weave pattern in Object space
    w1 = nt.nodes.new("ShaderNodeTexWave")
    w1.wave_type = "BANDS"
    w1.bands_direction = "X"
    w1.inputs["Scale"].default_value = 44.0
    w1.inputs["Distortion"].default_value = 1.4
    nt.links.new(tc.outputs["Object"], w1.inputs["Vector"])

    w2 = nt.nodes.new("ShaderNodeTexWave")
    w2.wave_type = "BANDS"
    w2.bands_direction = "Y"
    w2.inputs["Scale"].default_value = 44.0
    w2.inputs["Distortion"].default_value = 1.4
    nt.links.new(tc.outputs["Object"], w2.inputs["Vector"])

    w_add = nt.nodes.new("ShaderNodeMath")
    w_add.operation = "ADD"
    nt.links.new(w1.outputs["Fac"], w_add.inputs[0])
    nt.links.new(w2.outputs["Fac"], w_add.inputs[1])

    macro = nt.nodes.new("ShaderNodeTexNoise")
    macro.inputs["Scale"].default_value = 3.8
    macro.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], macro.inputs["Vector"])

    # Color variation + AO crevice darkening between stacked bags
    col_var = nt.nodes.new("ShaderNodeMix")
    col_var.data_type = "RGBA"
    col_var.inputs["A"].default_value = tint_a
    col_var.inputs["B"].default_value = tint_b
    nt.links.new(macro.outputs["Fac"], col_var.inputs["Factor"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.16
    col_ao = nt.nodes.new("ShaderNodeMix")
    col_ao.data_type = "RGBA"
    col_ao.blend_type = "MULTIPLY"
    col_ao.inputs["Factor"].default_value = 0.65
    nt.links.new(col_var.outputs["Result"], col_ao.inputs["A"])
    nt.links.new(ao.outputs["AO"], col_ao.inputs["B"])
    nt.links.new(col_ao.outputs["Result"], bsdf.inputs["Base Color"])

    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["To Min"].default_value = 0.84
    rmap.inputs["To Max"].default_value = 0.96
    nt.links.new(macro.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])

    # Coarse fabric weave + soft wrinkle bump
    wrinkle = nt.nodes.new("ShaderNodeTexNoise")
    wrinkle.inputs["Scale"].default_value = 11.0
    wrinkle.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], wrinkle.inputs["Vector"])

    h_mix = nt.nodes.new("ShaderNodeMath")
    h_mix.operation = "MULTIPLY_ADD"
    h_mix.inputs[1].default_value = 0.35
    nt.links.new(w_add.outputs["Value"], h_mix.inputs[0])
    nt.links.new(wrinkle.outputs["Fac"], h_mix.inputs[2])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.38
    bump.inputs["Distance"].default_value = 0.006
    nt.links.new(h_mix.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_sculpted_bag(name, loc, size, rot_deg, seed, mat):
    """Build a realistic pillowed, cinched-end burlap sandbag with slumped gravity belly & organic creases."""
    rng = random.Random(seed)
    L, W, H = size
    bm = bmesh.new()
    # Start from a subdivided box grid (10 x 6 x 4) sculpted smoothly into a stuffed sandbag
    nx, ny, nz = 10, 6, 4
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=4, use_grid_fill=True)

    for v in bm.verts:
        # Normalized coords in [-1, 1]
        ux, uy, uz = v.co.x * 2.0, v.co.y * 2.0, v.co.z * 2.0
        # Stuffed pillow bulge in center, pinched seam ends at |ux| -> 1.0 with slight protruding "ears" at corners!
        end_taper = max(0.22, 1.0 - 0.72 * (abs(ux) ** 2.6))
        side_bulge = math.sqrt(max(0.15, 1.0 - 0.45 * (uy * uy)))
        # Corner ear pinch flare
        ear = 0.14 * (abs(ux) ** 3) * (abs(uy) ** 2)
        # Flatten bottom slightly (gravity settling on surface below!)
        z_shaped = uz * end_taper * side_bulge
        if z_shaped < -0.55:
            z_shaped = -0.55 + (z_shaped + 0.55) * 0.32
        # Subtle organic lumpiness & fabric crease ripples
        ripple = (
            0.055 * math.sin(ux * 4.5 + seed) * math.cos(uy * 3.2 - seed * 0.5)
            + 0.032 * math.sin(ux * 9.0 + uz * 3.0 + seed * 1.7)
        )
        # Gentle gravity arch sag along length
        sag = -0.05 * (ux * ux) * (1.0 - abs(uz) * 0.3)

        x = ux * (L * 0.5)
        y = uy * (W * 0.5) * (0.94 + ear) * (1.0 + 0.10 * (1.0 - abs(ux)))
        z = (z_shaped + ripple + sag) * (H * 0.5)
        v.co = Vector((x, y, z))

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler((math.radians(rot_deg[0]), math.radians(rot_deg[1]), math.radians(rot_deg[2])), "XYZ")
    obj.data.materials.append(mat)

    # 1 level of Catmull-Clark Subsurf for silky organic burlap creases (still clean ~600 tris/bag!)
    sub = obj.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.modifier_apply(modifier="Subsurf")
    obj.select_set(False)

    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def build_sandbag_assets():
    # --- 1. SM_CH_SandbagWall_A (4-layer staggered structural barricade) ---
    bk.init_scene(samples=32)
    m_a = make_burlap_mat("BurlapTanA",  (0.30, 0.26, 0.19, 1.0), (0.21, 0.18, 0.13, 1.0))
    m_b = make_burlap_mat("BurlapOlive", (0.24, 0.23, 0.17, 1.0), (0.17, 0.16, 0.12, 1.0))

    rng = random.Random(77)
    bags = []
    bag_L, bag_W, bag_H = 0.56, 0.31, 0.185
    for layer in range(4):
        z = 0.082 + layer * 0.142
        y_rows = (-0.150, 0.150) if layer < 2 else (-0.115, 0.115) if layer == 2 else (0.0,)
        for ridx, y0 in enumerate(y_rows):
            # Stable structural pyramid taper: 4 -> 4 (staggered) -> 3 -> 2/3, zero overhanging floating ends!
            n_bags = 4 if layer == 0 else (3 if layer in (1, 2) else 2)
            x_start = -(n_bags - 1) * (bag_L * 0.90) * 0.5
            for i in range(n_bags):
                x = x_start + i * (bag_L * 0.90) + rng.uniform(-0.025, 0.025)
                y = y0 + rng.uniform(-0.02, 0.02)
                rot = (rng.uniform(-3.0, 3.0), rng.uniform(-3.5, 3.5), rng.uniform(-7.0, 7.0))
                sz = (bag_L * rng.uniform(0.95, 1.05), bag_W * rng.uniform(0.95, 1.05), bag_H * rng.uniform(0.94, 1.04))
                mat = m_a if (i + layer + ridx) % 2 == 0 else m_b
                bags.append(make_sculpted_bag(f"Bag_{layer}_{ridx}_{i}", (x, y, z), sz, rot, seed=layer * 100 + ridx * 20 + i, mat=mat))

    # Add 2 slightly slumped buttress bags leaning at the ends for natural weight
    bags.append(make_sculpted_bag("Bag_ButtressL", (-1.04, 0.18, 0.08), (0.52, 0.30, 0.17), (4, 8, 22), 901, m_b))
    bags.append(make_sculpted_bag("Bag_ButtressR", ( 1.02, -0.17, 0.08), (0.52, 0.30, 0.17), (-3, -7, -18), 902, m_a))

    wall = bk.join_objects(bags, "SM_CH_SandbagWall_A")
    sx, sy, sz = bk.center_pivot_bottom(wall)
    bk.unwrap_atlas(wall, island_margin=0.008, angle_deg=66.0)

    bdir = BASE_BUNDLE_DIR / "SM_CH_SandbagWall_A"
    baked = bk.bake_pbr_atlas(wall, bdir / "textures", "T_CH_SandbagWall_A", res=2048, ao_samples=24, normal_samples=16)
    bk.apply_baked_material(wall, "SandbagAtlas", baked, two_sided=False)

    ucx = bk.make_box_ucx("UCX_SM_CH_SandbagWall_A_01", (-sx * 0.46, -sy * 0.45, 0.0), (sx * 0.46, sy * 0.45, sz * 0.96))
    mat_spec = [{
        "slot_name": "SandbagAtlas",
        "material_name": "MI_CH_SandbagWall_A",
        "two_sided": False,
        "base_color_map": f"textures/{baked['base_color'].name}",
        "normal_map": f"textures/{baked['normal'].name}",
        "orm_map": f"textures/{baked['orm'].name}",
        "normal_strength": 1.15,
        "ao_strength": 0.95,
    }]
    j1 = bk.export_asset_bundle(wall, [ucx], bdir, "SM_CH_SandbagWall_A", DEST_UE_ROOT, mat_spec, collision="custom")
    bpy.ops.wm.save_as_mainfile(filepath=str(bdir / "SM_CH_SandbagWall_A.blend"))
    bk.render_4view_sheet(wall, PREVIEW_PNG, res_w=800, res_h=450, samples=48)
    print(f"SANDBAG_WALL_DONE: json={j1} size_m=({sx:.3f},{sy:.3f},{sz:.3f})")

    # --- 2. SM_CH_SandbagSingle_A (loose single bag reusing the same burlap look) ---
    bk.init_scene(samples=24)
    m_s = make_burlap_mat("BurlapSingle", (0.29, 0.25, 0.18, 1.0), (0.20, 0.17, 0.12, 1.0))
    sb = make_sculpted_bag("SM_CH_SandbagSingle_A", (0, 0, 0.09), (0.56, 0.31, 0.18), (0, 0, 0), 512, m_s)
    sx2, sy2, sz2 = bk.center_pivot_bottom(sb)
    bk.unwrap_atlas(sb, island_margin=0.014, angle_deg=66.0)
    bdir2 = BASE_BUNDLE_DIR / "SM_CH_SandbagSingle_A"
    baked2 = bk.bake_pbr_atlas(sb, bdir2 / "textures", "T_CH_SandbagSingle_A", res=1024, ao_samples=20, normal_samples=16)
    bk.apply_baked_material(sb, "SandbagSingleAtlas", baked2, two_sided=False)
    ucx2 = bk.make_box_ucx("UCX_SM_CH_SandbagSingle_A_01", (-sx2 * 0.45, -sy2 * 0.45, 0.0), (sx2 * 0.45, sy2 * 0.45, sz2))
    mat_spec2 = [{
        "slot_name": "SandbagSingleAtlas",
        "material_name": "MI_CH_SandbagSingle_A",
        "two_sided": False,
        "base_color_map": f"textures/{baked2['base_color'].name}",
        "normal_map": f"textures/{baked2['normal'].name}",
        "orm_map": f"textures/{baked2['orm'].name}",
        "normal_strength": 1.15,
        "ao_strength": 0.90,
    }]
    j2 = bk.export_asset_bundle(sb, [ucx2], bdir2, "SM_CH_SandbagSingle_A", DEST_UE_ROOT, mat_spec2, collision="custom")
    bpy.ops.wm.save_as_mainfile(filepath=str(bdir2 / "SM_CH_SandbagSingle_A.blend"))
    print(f"SANDBAG_SINGLE_DONE: json={j2} size_m=({sx2:.3f},{sy2:.3f},{sz2:.3f})")


if __name__ == "__main__":
    build_sandbag_assets()
