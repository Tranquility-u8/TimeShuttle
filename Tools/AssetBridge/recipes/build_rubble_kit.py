"""Game-Ready Architectural Destruction Kit (Batch B-1):
- SM_CH_CollapsedSlab_A : Massive snapped architectural matte-grey lab wall slab (290x195x32cm) with
  real 3D noise-displaced fractured concrete cross-section, architectural seam grooves matching
  MI_LabShellPanel, scorched blast rim, and twisted ribbed steel rebar.
- SM_CH_CollapsedSlab_B : Secondary jagged corner wall chunk / fractured pillar slab (245x170x34cm)
  for varied organic rubble piling without repetition.
- SM_CH_SteelBeamBent_A : Heavy buckled structural wide-flange H-beam (360x28x30cm) with bolted
  gusset splice plates, sheared rivet stubs, scorch marks & industrial dark steel PBR.
- SM_CH_RubblePile_A    : Multi-scale concrete & broken lab-panel debris pile (210x165x48cm) with
  sculpted chipped concrete boulders, snapped panel shards, protruding rebar bits & fine rubble scatter.
"""
import math
import random
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector, Euler, noise

TOOLS_DIR = Path(r"e:\Capstone\Test\TimeShuttle\Tools\AssetBridge")
sys.path.insert(0, str(TOOLS_DIR))
import blender_kit as bk

DEST_UE_ROOT = "/Game/Environment/Chapter1/CentralHall/Props"
BASE_BUNDLE_DIR = Path(r"e:\Capstone\Test\TimeShuttle\SourceAssets\Chapter1\CentralHall\Props")
PREVIEW_SLAB = Path(r"e:\Capstone\Test\output\time-shuttler\asset-bridge-benchmark\08_CollapsedSlab_Blender4View.png")
PREVIEW_BEAM = Path(r"e:\Capstone\Test\output\time-shuttler\asset-bridge-benchmark\09_BeamAndRubble_Blender4View.png")


def make_concrete_mat(name, base_a, base_b, rough=0.88, bump_scale=28.0, bump_str=0.42):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_coarse = nt.nodes.new("ShaderNodeTexNoise")
    n_coarse.inputs["Scale"].default_value = 4.2
    n_coarse.inputs["Detail"].default_value = 8.0
    n_coarse.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], n_coarse.inputs["Vector"])

    n_fine = nt.nodes.new("ShaderNodeTexVoronoi")
    n_fine.inputs["Scale"].default_value = bump_scale
    nt.links.new(tc.outputs["Object"], n_fine.inputs["Vector"])

    cmix = nt.nodes.new("ShaderNodeMix")
    cmix.data_type = "RGBA"
    cmix.inputs["A"].default_value = base_a
    cmix.inputs["B"].default_value = base_b
    nt.links.new(n_coarse.outputs["Fac"], cmix.inputs["Factor"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.25
    cao = nt.nodes.new("ShaderNodeMix")
    cao.data_type = "RGBA"
    cao.blend_type = "MULTIPLY"
    cao.inputs["Factor"].default_value = 0.65
    nt.links.new(cmix.outputs["Result"], cao.inputs["A"])
    nt.links.new(ao.outputs["AO"], cao.inputs["B"])
    nt.links.new(cao.outputs["Result"], bsdf.inputs["Base Color"])

    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["To Min"].default_value = max(0.55, rough - 0.14)
    rmap.inputs["To Max"].default_value = min(0.98, rough + 0.08)
    nt.links.new(n_coarse.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])

    h_comb = nt.nodes.new("ShaderNodeMath")
    h_comb.operation = "MULTIPLY_ADD"
    h_comb.inputs[1].default_value = 0.45
    nt.links.new(n_fine.outputs["Distance"], h_comb.inputs[0])
    nt.links.new(n_coarse.outputs["Fac"], h_comb.inputs[2])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_str
    bump.inputs["Distance"].default_value = 0.014
    nt.links.new(h_comb.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_lab_cladding_mat(name="LabCladdingScuffed"):
    """Matches Time Shuttler's MI_LabShellPanel clean matte architectural wall finish with blast dust & scuffs."""
    return make_concrete_mat(name, (0.48, 0.47, 0.44, 1.0), (0.32, 0.31, 0.29, 1.0), rough=0.68, bump_scale=55.0, bump_str=0.07)


def make_steel_mat(name, base_rgba=(0.14, 0.15, 0.16, 1.0), rust_rgba=(0.18, 0.11, 0.07, 1.0), rough=0.46, metal=0.82):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = float(metal)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 5.5
    n.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])

    cmix = nt.nodes.new("ShaderNodeMix")
    cmix.data_type = "RGBA"
    cmix.inputs["A"].default_value = base_rgba
    cmix.inputs["B"].default_value = rust_rgba
    nt.links.new(n.outputs["Fac"], cmix.inputs["Factor"])
    nt.links.new(cmix.outputs["Result"], bsdf.inputs["Base Color"])

    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["To Min"].default_value = max(0.22, rough - 0.14)
    rmap.inputs["To Max"].default_value = min(0.88, rough + 0.24)
    nt.links.new(n.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(n.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def add_tube(name, p0, p1, r0, r1, mat, segs=10):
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


def build_fractured_slab(asset_name, poly_xz, thickness, rebar_specs, seed, preview_path=None):
    """Build a thick architectural wall slab with clean intact lab-panel faces (matching MI_LabShellPanel)
    and deeply chipped 3D noise-displaced fractured concrete break edges + bent protruding steel rebar."""
    bk.init_scene(samples=32)
    m_panel = make_lab_cladding_mat("WallCladding")
    m_conc  = make_concrete_mat("ConcreteBreak", (0.26, 0.25, 0.24, 1.0), (0.12, 0.12, 0.11, 1.0), rough=0.92, bump_scale=36.0, bump_str=0.55)
    m_soot  = make_concrete_mat("BlastScorch",   (0.08, 0.08, 0.085, 1.0),(0.03, 0.03, 0.035, 1.0),rough=0.95, bump_scale=42.0, bump_str=0.45)
    m_trim  = make_steel_mat("SeamDark",         (0.06, 0.065, 0.07, 1.0),(0.04, 0.04, 0.045, 1.0),rough=0.50, metal=0.65)
    m_rebar = make_steel_mat("RebarSteel",       (0.16, 0.14, 0.13, 1.0), (0.24, 0.11, 0.06, 1.0), rough=0.58, metal=0.84)

    # Subdivide the perimeter polygon into dense segments along broken edges so 3D noise carves REAL chipped concrete!
    dense_pts = []
    n = len(poly_xz)
    for i in range(n):
        p0, broken0 = poly_xz[i]
        p1, _ = poly_xz[(i + 1) % n]
        segs = 6 if broken0 else 2
        for s in range(segs):
            t = s / segs
            x = p0[0] + (p1[0] - p0[0]) * t
            z = p0[1] + (p1[1] - p0[1]) * t
            dense_pts.append((x, z, broken0))

    hy = thickness * 0.5
    bm = bmesh.new()
    # Create 4 thickness slices across Y (-hy, -hy*0.35, +hy*0.35, +hy) so the broken concrete edge has REAL 3D craggy relief!
    y_slices = [-hy, -hy * 0.35, hy * 0.35, hy]
    rings = []
    for si, yval in enumerate(y_slices):
        ring = []
        for x, z, is_broken in dense_pts:
            p = Vector((x, yval, z))
            if is_broken:
                nv = noise.noise(Vector((x * 2.6 + seed, yval * 4.5, z * 2.6 - seed)))
                nv2 = noise.noise(Vector((x * 6.5 - seed, yval * 7.0, z * 6.5 + seed)))
                # Recess interior concrete layer slightly craggier than outer cladding skin
                inner_boost = 1.4 if si in (1, 2) else 0.75
                rad_dir = Vector((x, 0.0, z)).normalized()
                p += rad_dir * (nv * 0.095 + nv2 * 0.042) * inner_boost
                p.y += nv2 * 0.024 * (0.25 if si in (0, 3) else 1.0)
            ring.append(bm.verts.new(p))
        rings.append(ring)

    # Front & Back flat architectural cladding faces (triangulated around centroid)
    m_list = [m_panel, m_conc, m_soot, m_trim, m_rebar]
    m_idx = {m: i for i, m in enumerate(m_list)}
    cx = sum(p[0] for p in dense_pts) / len(dense_pts)
    cz = sum(p[1] for p in dense_pts) / len(dense_pts)
    vf_c = bm.verts.new((cx, hy, cz))
    vb_c = bm.verts.new((cx, -hy, cz))
    M = len(dense_pts)
    for i in range(M):
        j = (i + 1) % M
        ff = bm.faces.new((vf_c, rings[3][i], rings[3][j]))
        ff.material_index = m_idx[m_panel]
        ff.smooth = False
        fb = bm.faces.new((vb_c, rings[0][j], rings[0][i]))
        fb.material_index = m_idx[m_panel]
        fb.smooth = False

    # Perimeter broken concrete thickness walls across the 3 Y-strips
    for si in range(3):
        r0, r1 = rings[si], rings[si + 1]
        for i in range(M):
            j = (i + 1) % M
            is_brk = dense_pts[i][2]
            f = bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
            if not is_brk:
                f.material_index = m_idx[m_trim]
                f.smooth = False
            else:
                f.material_index = m_idx[m_soot] if (i % 7 == 0) else m_idx[m_conc]
                f.smooth = True

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(asset_name + "_Core")
    bm.to_mesh(mesh)
    bm.free()

    slab_obj = bpy.data.objects.new(asset_name + "_Core", mesh)
    bpy.context.collection.objects.link(slab_obj)
    for m in m_list:
        slab_obj.data.materials.append(m)
    bk.set_smooth_by_angle(slab_obj, 42.0)

    parts = [slab_obj]
    # Architectural panel seam groove trim strips on front & back faces (matches Time Shuttler's wall grid!)
    for sy in (-hy - 0.004, hy + 0.004):
        bm_s = bmesh.new()
        bmesh.ops.create_cube(bm_s, size=1.0)
        for v in bm_s.verts:
            v.co.x *= 2.0
            v.co.y *= 0.008
            v.co.z *= 0.018
        ms = bpy.data.meshes.new(f"SeamH_{sy}")
        bm_s.to_mesh(ms)
        bm_s.free()
        os_ = bpy.data.objects.new(f"SeamH_{sy}", ms)
        bpy.context.collection.objects.link(os_)
        os_.location = Vector((-0.12, sy, -0.08))
        os_.data.materials.append(m_trim)
        parts.append(os_)

    # Protruding bent steel rebar rods emerging from fractured concrete edges
    for ridx, pts in enumerate(rebar_specs):
        for seg_i, (a, b) in enumerate(zip(pts, pts[1:])):
            parts.append(add_tube(f"Rebar_{ridx}_{seg_i}", a, b, 0.014, 0.012, m_rebar, segs=8))

    final = bk.join_objects(parts, asset_name)
    sx, sy, sz = bk.center_pivot_bottom(final)
    bk.unwrap_atlas(final, island_margin=0.010, angle_deg=60.0)

    bdir = BASE_BUNDLE_DIR / asset_name
    baked = bk.bake_pbr_atlas(final, bdir / "textures", f"T_{asset_name.removeprefix('SM_')}", res=2048, ao_samples=24, normal_samples=16)
    bk.apply_baked_material(final, "SlabAtlas", baked, two_sided=False)

    ucx = bk.make_box_ucx(f"UCX_{asset_name}_01", (-sx * 0.44, -sy * 0.45, 0.0), (sx * 0.44, sy * 0.45, sz * 0.92))
    mat_spec = [{
        "slot_name": "SlabAtlas",
        "material_name": f"MI_{asset_name.removeprefix('SM_')}",
        "two_sided": False,
        "base_color_map": f"textures/{baked['base_color'].name}",
        "normal_map": f"textures/{baked['normal'].name}",
        "orm_map": f"textures/{baked['orm'].name}",
        "normal_strength": 1.15,
        "ao_strength": 0.92,
    }]
    j = bk.export_asset_bundle(final, [ucx], bdir, asset_name, DEST_UE_ROOT, mat_spec, collision="custom")
    bpy.ops.wm.save_as_mainfile(filepath=str(bdir / f"{asset_name}.blend"))
    if preview_path:
        bk.render_4view_sheet(final, preview_path, res_w=800, res_h=450, samples=48)
    print(f"{asset_name}_DONE: json={j} size_m=({sx:.3f},{sy:.3f},{sz:.3f})")


def build_bent_beam():
    bk.init_scene(samples=32)
    m_steel = make_steel_mat("HBeamSteel", (0.11, 0.12, 0.13, 1.0), (0.20, 0.10, 0.06, 1.0), rough=0.44, metal=0.86)
    m_soot  = make_concrete_mat("BeamScorch", (0.04, 0.04, 0.045, 1.0), (0.02, 0.02, 0.025, 1.0), rough=0.90, bump_str=0.25)

    def add_b(name, loc, size, mat, rot=(0, 0, 0), bev=0.004):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co.x *= size[0]
            v.co.y *= size[1]
            v.co.z *= size[2]
        m = bpy.data.meshes.new(name + "_M")
        bm.to_mesh(m)
        bm.free()
        o = bpy.data.objects.new(name, m)
        bpy.context.collection.objects.link(o)
        o.location = Vector(loc)
        o.rotation_euler = rot
        o.data.materials.append(mat)
        bk.apply_bevel_and_normals(o, bevel_width=bev, segments=2, angle_deg=30.0)
        return o

    parts = []
    # Two heavy wide-flange I-beam halves meeting at a buckled structural kink + bolted splice plate + stiffener webs!
    for side, pitch_deg in ((-1, -7.0), (1, 7.0)):
        cx = side * 0.90
        cz = -abs(side) * 0.06
        rot = (0.0, math.radians(pitch_deg), 0.0)
        parts.append(add_b(f"Web_{side}",    (cx, 0, cz),        (1.84, 0.032, 0.25), m_steel, rot, 0.003))
        parts.append(add_b(f"FlangeT_{side}",(cx, 0, cz + 0.135),(1.84, 0.26, 0.032), m_steel, rot, 0.004))
        parts.append(add_b(f"FlangeB_{side}",(cx, 0, cz - 0.135),(1.84, 0.26, 0.032), m_steel, rot, 0.004))
        # Structural vertical stiffener ribs & bolted end flange plates
        for sx in (0.45, 1.15, 1.72):
            px = side * sx
            pz = -sx * math.tan(math.radians(7.0)) * 0.55
            parts.append(add_b(f"Stiff_{side}_{sx}", (px, 0, pz), (0.022, 0.24, 0.24), m_steel, rot, 0.002))

    # Central buckled scorched gusset splice plates + hexagonal bolt heads
    parts.append(add_b("SpliceF", (0, -0.028, 0.0), (0.34, 0.022, 0.22), m_soot, bev=0.003))
    parts.append(add_b("SpliceB", (0,  0.028, 0.0), (0.34, 0.022, 0.22), m_soot, bev=0.003))
    for bx in (-0.11, -0.04, 0.04, 0.11):
        for bz in (-0.06, 0.06):
            parts.append(add_tube(f"Bolt_{bx}_{bz}", (bx, -0.050, bz), (bx, 0.050, bz), 0.012, 0.012, m_steel, 6))

    obj = bk.join_objects(parts, "SM_CH_SteelBeamBent_A")
    sx, sy, sz = bk.center_pivot_bottom(obj)
    bk.unwrap_atlas(obj, island_margin=0.010, angle_deg=60.0)
    bdir = BASE_BUNDLE_DIR / "SM_CH_SteelBeamBent_A"
    baked = bk.bake_pbr_atlas(obj, bdir / "textures", "T_CH_SteelBeamBent_A", res=1024, ao_samples=20, normal_samples=16)
    bk.apply_baked_material(obj, "BeamAtlas", baked, two_sided=False)
    ucx = bk.make_box_ucx("UCX_SM_CH_SteelBeamBent_A_01", (-sx * 0.48, -sy * 0.48, 0.0), (sx * 0.48, sy * 0.48, sz))
    mat_spec = [{
        "slot_name": "BeamAtlas",
        "material_name": "MI_CH_SteelBeamBent_A",
        "two_sided": False,
        "base_color_map": f"textures/{baked['base_color'].name}",
        "normal_map": f"textures/{baked['normal'].name}",
        "orm_map": f"textures/{baked['orm'].name}",
        "normal_strength": 1.1,
        "ao_strength": 0.9,
    }]
    j = bk.export_asset_bundle(obj, [ucx], bdir, "SM_CH_SteelBeamBent_A", DEST_UE_ROOT, mat_spec, collision="custom")
    bpy.ops.wm.save_as_mainfile(filepath=str(bdir / "SM_CH_SteelBeamBent_A.blend"))
    print(f"STEEL_BEAM_DONE: json={j} size_m=({sx:.3f},{sy:.3f},{sz:.3f})")


def build_rubble_pile():
    bk.init_scene(samples=32)
    m_conc  = make_concrete_mat("RubbleConc",  (0.27, 0.26, 0.25, 1.0), (0.14, 0.14, 0.13, 1.0), rough=0.92, bump_scale=34.0, bump_str=0.52)
    m_panel = make_lab_cladding_mat("RubblePanel")
    m_soot  = make_concrete_mat("RubbleSoot",  (0.09, 0.09, 0.095, 1.0),(0.04, 0.04, 0.045, 1.0),rough=0.94, bump_scale=40.0, bump_str=0.45)
    m_rebar = make_steel_mat("RubbleRebar",    (0.16, 0.14, 0.13, 1.0), (0.24, 0.12, 0.06, 1.0), rough=0.58, metal=0.84)

    def make_rock(name, loc, scale, seed, mat):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in bm.verts:
            p = v.co
            n1 = noise.noise(p * 1.45 + Vector((seed, seed * 0.7, -seed * 0.5)))
            n2 = noise.noise(p * 3.4 - Vector((seed * 1.3, -seed, seed * 0.4)))
            # Angular chipped concrete planes via abs/power shaping
            f = 0.78 + n1 * 0.34 + n2 * 0.12
            v.co = Vector((p.x * scale[0] * f, p.y * scale[1] * f, p.z * scale[2] * f))
            # Flatten bottom slightly so chunks seat naturally on the hall floor
            if v.co.z < -scale[2] * 0.45:
                v.co.z = -scale[2] * 0.45
        m = bpy.data.meshes.new(name + "_M")
        bm.to_mesh(m)
        bm.free()
        o = bpy.data.objects.new(name, m)
        bpy.context.collection.objects.link(o)
        # Seat every chunk firmly onto the ground plane (Z_min = 0.0) so zero rocks ever float!
        min_vz = min(v.co.z for v in o.data.vertices)
        o.location = Vector((loc[0], loc[1], -min_vz - 0.008))
        o.data.materials.append(mat)
        bk.set_smooth_by_angle(o, 32.0)
        return o

    parts = []
    rng = random.Random(303)
    # 1. Hero multi-scale concrete chunks (large center boulders + medium mid-ring + fine outer scatter)
    specs = [
        ((0.0, 0.0, 0.22),    (0.42, 0.34, 0.26), m_conc),
        ((-0.44, 0.22, 0.16), (0.30, 0.26, 0.20), m_soot),
        ((0.48, -0.18, 0.18), (0.34, 0.28, 0.21), m_conc),
        ((-0.26, -0.38, 0.12),(0.24, 0.20, 0.15), m_conc),
        ((0.28, 0.36, 0.13),  (0.26, 0.22, 0.16), m_soot),
        ((0.76, 0.14, 0.09),  (0.18, 0.16, 0.11), m_conc),
        ((-0.72, -0.12, 0.09),(0.20, 0.17, 0.12), m_soot),
        ((0.12, -0.58, 0.07), (0.15, 0.13, 0.09), m_conc),
        ((-0.56, 0.52, 0.07), (0.16, 0.13, 0.09), m_conc),
    ]
    for i, (loc, scl, mat) in enumerate(specs):
        parts.append(make_rock(f"Chunk_{i}", loc, scl, seed=10 + i * 17, mat=mat))
    # 14 small chipped gravel pebbles around the outer perimeter for organic transition onto floor
    for i in range(14):
        ang = rng.uniform(0, math.pi * 2)
        rad = rng.uniform(0.45, 1.05)
        r = rng.uniform(0.045, 0.095)
        parts.append(make_rock(f"Pebble_{i}", (math.cos(ang) * rad, math.sin(ang) * rad * 0.78, r * 0.45), (r * 1.3, r, r * 0.7), 200 + i * 11, m_conc if i % 3 else m_soot))

    # 2. 3 Broken flat architectural matte lab cladding shards resting on/against the pile
    for idx, (loc, sz, rot) in enumerate([
        ((-0.18, 0.48, 0.06), (0.58, 0.36, 0.055), (math.radians(12), math.radians(-8), math.radians(26))),
        ((0.46, -0.46, 0.05), (0.48, 0.32, 0.050), (math.radians(-9), math.radians(14), math.radians(-38))),
        ((-0.62, -0.34, 0.04),(0.38, 0.26, 0.045), (math.radians(6),  math.radians(8),  math.radians(52))),
    ]):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co.x *= sz[0]
            v.co.y *= sz[1]
            v.co.z *= sz[2]
        m = bpy.data.meshes.new(f"Shard_{idx}_M")
        bm.to_mesh(m)
        bm.free()
        o = bpy.data.objects.new(f"Shard_{idx}", m)
        bpy.context.collection.objects.link(o)
        o.location = Vector(loc)
        o.rotation_euler = rot
        o.data.materials.append(m_panel)
        bk.apply_bevel_and_normals(o, bevel_width=0.006, segments=2, angle_deg=30.0)
        parts.append(o)

    # 3. 3 Snapped protruding steel rebar pieces sticking out of the rubble
    parts.append(add_tube("RubRebar1", (-0.12, 0.05, 0.20), (0.34, 0.24, 0.44), 0.011, 0.010, m_rebar, 8))
    parts.append(add_tube("RubRebar2", (0.28, -0.14, 0.14), (0.68, -0.32, 0.28), 0.011, 0.010, m_rebar, 8))
    parts.append(add_tube("RubRebar3", (-0.36, 0.16, 0.12), (-0.72, 0.38, 0.22), 0.010, 0.010, m_rebar, 8))

    obj = bk.join_objects(parts, "SM_CH_RubblePile_A")
    sx, sy, sz = bk.center_pivot_bottom(obj)
    bk.unwrap_atlas(obj, island_margin=0.008, angle_deg=64.0)
    bdir = BASE_BUNDLE_DIR / "SM_CH_RubblePile_A"
    baked = bk.bake_pbr_atlas(obj, bdir / "textures", "T_CH_RubblePile_A", res=2048, ao_samples=24, normal_samples=16)
    bk.apply_baked_material(obj, "RubbleAtlas", baked, two_sided=False)
    ucx = bk.make_box_ucx("UCX_SM_CH_RubblePile_A_01", (-sx * 0.40, -sy * 0.40, 0.0), (sx * 0.40, sy * 0.40, sz * 0.78))
    mat_spec = [{
        "slot_name": "RubbleAtlas",
        "material_name": "MI_CH_RubblePile_A",
        "two_sided": False,
        "base_color_map": f"textures/{baked['base_color'].name}",
        "normal_map": f"textures/{baked['normal'].name}",
        "orm_map": f"textures/{baked['orm'].name}",
        "normal_strength": 1.25,
        "ao_strength": 0.95,
    }]
    j = bk.export_asset_bundle(obj, [ucx], bdir, "SM_CH_RubblePile_A", DEST_UE_ROOT, mat_spec, collision="custom")
    bpy.ops.wm.save_as_mainfile(filepath=str(bdir / "SM_CH_RubblePile_A.blend"))
    bk.render_4view_sheet(obj, PREVIEW_BEAM, res_w=800, res_h=450, samples=48)
    print(f"RUBBLE_PILE_DONE: json={j} size_m=({sx:.3f},{sy:.3f},{sz:.3f})")


if __name__ == "__main__":
    # Slab A: Crisp 90-deg left/bottom intact architectural panel edges, violently snapped top-right fracture
    poly_a = [
        ((-1.45, -0.96), False),
        (( 1.38, -0.96), False),
        (( 1.42, -0.20), True),
        (( 1.12,  0.28), True),
        (( 1.20,  0.64), True),
        (( 0.65,  0.96), True),
        (( 0.14,  0.76), True),
        ((-0.44,  0.98), True),
        ((-0.98,  0.80), True),
        ((-1.45,  0.90), False),
    ]
    rebar_a = [
        [(1.16, 0.0, 0.50), (1.52, 0.06, 0.62), (1.72, 0.14, 0.56)],
        [(1.28, -0.03, 0.04), (1.68, -0.09, -0.04)],
        [(0.68, 0.04, 0.86), (0.94, 0.12, 1.18), (1.06, 0.18, 1.24)],
        [(-0.38, 0.02, 0.92), (-0.48, 0.08, 1.28)],
        [(-0.92, -0.03, 0.78), (-1.12, -0.08, 1.14)],
    ]
    build_fractured_slab("SM_CH_CollapsedSlab_A", poly_a, 0.30, rebar_a, seed=11.3, preview_path=PREVIEW_SLAB)

    # Slab B: Diagonal jagged architectural corner chunk (different silhouette for varied barricade piling!)
    poly_b = [
        ((-1.20, -0.82), False),
        (( 1.16, -0.82), True),
        (( 1.24, -0.10), True),
        (( 0.84,  0.48), True),
        (( 0.32,  0.84), True),
        ((-0.34,  0.78), True),
        ((-0.88,  0.46), True),
        ((-1.20,  0.68), False),
    ]
    rebar_b = [
        [(0.86, 0.03, 0.42), (1.24, 0.10, 0.60)],
        [(0.32, -0.02, 0.76), (0.48, -0.08, 1.12)],
        [(-0.78, 0.04, 0.48), (-1.08, 0.12, 0.66)],
    ]
    build_fractured_slab("SM_CH_CollapsedSlab_B", poly_b, 0.32, rebar_b, seed=47.8, preview_path=None)

    build_bent_beam()
    build_rubble_pile()
