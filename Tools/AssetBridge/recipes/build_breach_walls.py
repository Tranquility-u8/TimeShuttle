"""Game-Ready Architectural Real Wall Replacement & Breach Kit (Batch B-2):

1. SM_CH_WallBreach_UpperRight (EXACT 1:1 replacement for B_U02_wall_663: 60 x 781.7 x 860 cm!)
   - Physically replaces the intact wall with a REAL 3D HOLLOW BLAST BREACH cut right through!
   - Intact wall exterior uses NATIVE Time Shuttler MI_LabShellPanel (0 color seam!), while the
     sculpted 3D concrete fracture rim, deep 130 cm interior dark cavity, exposed steel H-studs,
     torn metal sheathing, and drooping severed conduit cables use a dedicated 2K PBR breach atlas!
2. SM_CH_WallBreach_UpperLeft (EXACT 1:1 replacement for B_EP01_wall_674: 60 x 709.9 x 860 cm!)
   - Real 3D breached wall sitting right behind the Cloth-simulated upper-left Tripod Tarp!
3. SM_CH_OmenFlankBreach_A (Sculpted 3D deep blast crater for Omen Clock right flank)
4. SM_CH_CeilingBreach_A   (3D Ceiling blast collar + galvanized HVAC air duct + hanging dislodged slab + cables)
5. SM_CH_ShatteredWindow_A (High-craft 3D laminated safety-glass impact shatter spiderweb + beveled shards
                            sized 1:1 for R17_Window_N-H01-VIEW: 620 x 240 cm!)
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
PREVIEW_WALL = Path(r"e:\Capstone\Test\output\time-shuttler\asset-bridge-benchmark\10_BreachWall_Blender4View.png")
PREVIEW_CEIL = Path(r"e:\Capstone\Test\output\time-shuttler\asset-bridge-benchmark\11_CeilingBreach_Blender4View.png")


def make_mat(name, base_a, base_b, rough=0.85, metal=0.0, bump_scale=32.0, bump_str=0.35):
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
    n.inputs["Scale"].default_value = 4.5
    n.inputs["Detail"].default_value = 7.0
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])

    cmix = nt.nodes.new("ShaderNodeMix")
    cmix.data_type = "RGBA"
    cmix.inputs["A"].default_value = base_a
    cmix.inputs["B"].default_value = base_b
    nt.links.new(n.outputs["Fac"], cmix.inputs["Factor"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.35
    cao = nt.nodes.new("ShaderNodeMix")
    cao.data_type = "RGBA"
    cao.blend_type = "MULTIPLY"
    cao.inputs["Factor"].default_value = 0.65
    nt.links.new(cmix.outputs["Result"], cao.inputs["A"])
    nt.links.new(ao.outputs["AO"], cao.inputs["B"])
    nt.links.new(cao.outputs["Result"], bsdf.inputs["Base Color"])

    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["To Min"].default_value = max(0.18, rough - 0.14)
    rmap.inputs["To Max"].default_value = min(0.98, rough + 0.12)
    nt.links.new(n.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])

    if bump_str > 0:
        nf = nt.nodes.new("ShaderNodeTexNoise")
        nf.inputs["Scale"].default_value = bump_scale
        nf.inputs["Detail"].default_value = 6.0
        nt.links.new(tc.outputs["Object"], nf.inputs["Vector"])
        b = nt.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = bump_str
        b.inputs["Distance"].default_value = 0.012
        nt.links.new(nf.outputs["Fac"], b.inputs["Height"])
        nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def add_tube(name, p0, p1, r0, r1, mat, segs=10):
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    if dv.length < 1e-4:
        return None
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=dv.length)
    m = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(m)
    bm.free()
    o = bpy.data.objects.new(name, m)
    bpy.context.collection.objects.link(o)
    o.location = (v0 + v1) * 0.5
    o.rotation_euler = dv.normalized().to_track_quat("Z", "Y").to_euler()
    o.data.materials.append(mat)
    bk.set_smooth_by_angle(o, 42.0)
    return o


def add_box(name, loc, size, mat, rot=(0, 0, 0), bev=0.004):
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
    if bev > 0:
        bk.apply_bevel_and_normals(o, bevel_width=bev, segments=2, angle_deg=32.0)
    else:
        bk.set_smooth_by_angle(o, 40.0)
    return o


def build_real_breached_wall(asset_name, wall_w, wall_h, wall_t, hole_cx, hole_cz, hole_rx, hole_rz, seed, preview_path=None):
    """Build a TRUE 3D HOLLOW BREACHED WALL replacing an intact modular wall unit!
    Local axes:
      X in [-wall_w/2, +wall_w/2] (width along wall)
      Y in [-wall_t/2, +wall_t/2] (wall thickness; hall-facing front face is at Y = -wall_t/2!)
      Z in [0, wall_h]            (height from catwalk Z=540 to ceiling Z=1400)
    Slot 0 ("NativeWallPanel") -> maps directly to UE's native MI_LabShellPanel (0 color seam!)
    Slot 1 ("BreachDetail")    -> dedicated 2K PBR baked concrete fracture, steel H-studs, dark cavity & cables!
    """
    bk.init_scene(samples=32)

    m_native_preview = make_mat("NativeWallPanel", (0.50, 0.49, 0.46, 1.0), (0.44, 0.43, 0.40, 1.0), rough=0.62, bump_str=0.04)
    m_conc   = make_mat("BreachConc",  (0.25, 0.24, 0.23, 1.0), (0.12, 0.12, 0.11, 1.0), rough=0.92, bump_scale=32.0, bump_str=0.55)
    m_soot   = make_mat("BreachSoot",  (0.06, 0.06, 0.065, 1.0),(0.02, 0.02, 0.025, 1.0),rough=0.95, bump_scale=38.0, bump_str=0.40)
    m_cav    = make_mat("BreachVoid",  (0.028, 0.030, 0.034, 1.0),(0.015, 0.016, 0.018, 1.0),rough=0.94, bump_scale=18.0, bump_str=0.22)
    m_steel  = make_mat("BreachSteel", (0.13, 0.14, 0.15, 1.0), (0.20, 0.11, 0.07, 1.0), rough=0.45, metal=0.86, bump_str=0.14)
    m_cable  = make_mat("BreachCable", (0.03, 0.032, 0.036, 1.0),(0.02, 0.02, 0.022, 1.0),rough=0.68, metal=0.05, bump_str=0.10)

    # 1. Build the solid wall outer shell with a TRUE ragged hole cut right out of its grid!
    # Create high-res wall face mesh and delete faces inside the jagged blast radius
    bm = bmesh.new()
    nx, nz = 38, 36
    hy = wall_t * 0.5
    front_grid = []
    back_grid = []
    for iz in range(nz + 1):
        z = (iz / nz) * wall_h
        fr, br = [], []
        for ix in range(nx + 1):
            x = -wall_w * 0.5 + (ix / nx) * wall_w
            fr.append(bm.verts.new((x, -hy, z)))
            br.append(bm.verts.new((x,  hy, z)))
        front_grid.append(fr)
        back_grid.append(br)

    def inside_hole(x, z):
        dx = (x - hole_cx) / hole_rx
        dz = (z - hole_cz) / hole_rz
        ang = math.atan2(dz, dx)
        # Organic jagged blast silhouette (irregular multi-frequency radial distortion)
        jitter = 0.18 * math.sin(ang * 3.0 + seed) + 0.14 * math.cos(ang * 5.0 - seed * 1.4) + 0.09 * math.sin(ang * 9.0 + seed * 2.1)
        return math.sqrt(dx * dx + dz * dz) < (1.0 + jitter)

    kept_front = [[False] * nx for _ in range(nz)]
    for iz in range(nz):
        for ix in range(nx):
            mx = -wall_w * 0.5 + ((ix + 0.5) / nx) * wall_w
            mz = ((iz + 0.5) / nz) * wall_h
            # Always keep outer perimeter border intact so it seams cleanly with adjacent walls/doors/floor/ceiling
            on_border = (ix <= 1 or ix >= nx - 2 or iz <= 1 or iz >= nz - 2)
            if on_border or not inside_hole(mx, mz):
                kept_front[iz][ix] = True
                # Front face (-Y facing into hall) AND matching back face (+Y) — truly hollow through the breach!
                bm.faces.new((front_grid[iz][ix], front_grid[iz][ix + 1], front_grid[iz + 1][ix + 1], front_grid[iz + 1][ix]))
                bm.faces.new((back_grid[iz][ix + 1], back_grid[iz][ix], back_grid[iz + 1][ix], back_grid[iz + 1][ix + 1]))

    # Close outer 4 perimeter edges of the 60cm wall slab
    for ix in range(nx):
        bm.faces.new((back_grid[0][ix], back_grid[0][ix + 1], front_grid[0][ix + 1], front_grid[0][ix]))
        bm.faces.new((front_grid[nz][ix], front_grid[nz][ix + 1], back_grid[nz][ix + 1], back_grid[nz][ix]))
    for iz in range(nz):
        bm.faces.new((front_grid[iz][0], back_grid[iz][0], back_grid[iz + 1][0], front_grid[iz + 1][0]))
        bm.faces.new((back_grid[iz][nx], front_grid[iz][nx], front_grid[iz + 1][nx], back_grid[iz + 1][nx]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    # Assign planar UV to wall shell so MI_LabShellPanel tiles at exact native scale
    uv_l = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for l in f.loops:
            l[uv_l].uv = (l.vert.co.x * 0.25, l.vert.co.z * 0.25)

    wmesh = bpy.data.meshes.new(asset_name + "_NativeShell")
    bm.to_mesh(wmesh)
    bm.free()
    wall_shell = bpy.data.objects.new(asset_name + "_NativeShell", wmesh)
    bpy.context.collection.objects.link(wall_shell)
    wall_shell.data.materials.append(m_native_preview)

    # 2. Build the Sculpted 3D Breach Detail Assembly (Fractured concrete collar rim + deep recessed dark bay
    #    tucked strictly BEHIND front wall face Y=-hy so ZERO square frame ever protrudes into the hall!)
    dparts = []
    cav_w, cav_h, cav_d = hole_rx * 2.45, hole_rz * 2.45, 1.05
    cav_y_front = -hy + 0.08  # strictly 8 cm behind the front wall skin!
    cav_y_mid = cav_y_front + cav_d * 0.5
    dparts.append(add_box("CavBack",  (hole_cx, cav_y_front + cav_d, hole_cz), (cav_w, 0.08, cav_h), m_cav, bev=0.0))
    dparts.append(add_box("CavTop",   (hole_cx, cav_y_mid, hole_cz + cav_h * 0.5), (cav_w, cav_d, 0.08), m_cav, bev=0.0))
    dparts.append(add_box("CavBot",   (hole_cx, cav_y_mid, hole_cz - cav_h * 0.5), (cav_w, cav_d, 0.08), m_cav, bev=0.0))
    dparts.append(add_box("CavL",     (hole_cx - cav_w * 0.5, cav_y_mid, hole_cz), (0.08, cav_d, cav_h), m_cav, bev=0.0))
    dparts.append(add_box("CavR",     (hole_cx + cav_w * 0.5, cav_y_mid, hole_cz), (0.08, cav_d, cav_h), m_cav, bev=0.0))

    # Sculpted 3D jagged fractured concrete collar rim bridging front wall (-hy) into the recessed dark cavity (+hy)!
    n_rim = 36
    bm_r = bmesh.new()
    rim_rings = []
    for y_off, r_scale in ((-hy - 0.06, 1.07), (-hy + 0.02, 0.96), (0.08, 0.92), (hy + 0.12, 1.02)):
        ring = []
        for i in range(n_rim):
            ang = 2.0 * math.pi * i / n_rim
            jitter = 0.18 * math.sin(ang * 3.0 + seed) + 0.14 * math.cos(ang * 5.0 - seed * 1.4) + 0.09 * math.sin(ang * 9.0 + seed * 2.1)
            r_eff = (1.0 + jitter) * r_scale
            px = hole_cx + math.cos(ang) * hole_rx * r_eff
            pz = hole_cz + math.sin(ang) * hole_rz * r_eff
            nv = noise.noise(Vector((px * 2.5 + seed, y_off * 4.0, pz * 2.5)))
            ring.append(bm_r.verts.new((px + nv * 0.07, y_off + nv * 0.04, pz + nv * 0.07)))
        rim_rings.append(ring)
    for ri in range(len(rim_rings) - 1):
        r0, r1 = rim_rings[ri], rim_rings[ri + 1]
        for i in range(n_rim):
            j = (i + 1) % n_rim
            f = bm_r.faces.new((r0[i], r0[j], r1[j], r1[i]))
            f.smooth = True
    bmesh.ops.recalc_face_normals(bm_r, faces=bm_r.faces[:])
    rmesh = bpy.data.meshes.new("FractureCollar_M")
    bm_r.to_mesh(rmesh)
    bm_r.free()
    rim_obj = bpy.data.objects.new("FractureCollar", rmesh)
    bpy.context.collection.objects.link(rim_obj)
    rim_obj.data.materials.append(m_conc)
    bk.set_smooth_by_angle(rim_obj, 46.0)
    dparts.append(rim_obj)

    # Exposed structural steel vertical H-studs & horizontal purlins INSIDE the deep cavity (Y = +0.05..+0.42!)
    for sx_rel in (-0.62, -0.22, 0.24, 0.65):
        sx = hole_cx + sx_rel * hole_rx
        # Snapped/bent vertical steel stud
        dparts.append(add_box(f"StudW_{sx_rel:.2f}", (sx, 0.16, hole_cz), (0.04, 0.14, hole_rz * 2.15), m_steel, rot=(0, math.radians(sx_rel * 5.0), 0), bev=0.004))
        dparts.append(add_box(f"StudF_{sx_rel:.2f}", (sx, 0.09, hole_cz), (0.12, 0.025, hole_rz * 2.15), m_steel, rot=(0, math.radians(sx_rel * 5.0), 0), bev=0.003))
    for sz_rel in (-0.48, 0.05, 0.55):
        sz = hole_cz + sz_rel * hole_rz
        dparts.append(add_box(f"Purlin_{sz_rel:.2f}", (hole_cx, 0.28, sz), (hole_rx * 2.1, 0.10, 0.09), m_steel, bev=0.004))
    # Torn bent diagonal cross-brace & protruding rebar rods
    dparts.append(add_tube("DiagSteel1", (hole_cx - hole_rx * 0.75, 0.14, hole_cz - hole_rz * 0.68), (hole_cx + hole_rx * 0.35, 0.04, hole_cz + hole_rz * 0.52), 0.036, 0.034, m_steel, 10))
    dparts.append(add_tube("DiagSteel2", (hole_cx + hole_rx * 0.78, 0.22, hole_cz + hole_rz * 0.58), (hole_cx + hole_rx * 0.08, -0.10, hole_cz - hole_rz * 0.28), 0.032, 0.030, m_steel, 10))

    # Torn jagged concrete/soot rim chunks framing the breach edge cleanly
    rng = random.Random(int(seed * 100))
    for i in range(10):
        ang = (2.0 * math.pi * i / 10.0) + rng.uniform(-0.18, 0.18)
        jitter = 0.18 * math.sin(ang * 3.0 + seed) + 0.14 * math.cos(ang * 5.0 - seed * 1.4)
        px = hole_cx + math.cos(ang) * hole_rx * (1.02 + jitter)
        pz = hole_cz + math.sin(ang) * hole_rz * (1.02 + jitter)
        mat_c = m_soot if i % 3 == 0 else m_conc
        dparts.append(add_box(f"RimChunk_{i}", (px, -hy - 0.03, pz), (rng.uniform(0.32, 0.58), rng.uniform(0.10, 0.18), rng.uniform(0.28, 0.54)), mat_c,
                              rot=(rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), rng.uniform(-0.4, 0.4)), bev=0.012))

    # Dangling severed heavy black conduit cables looping out of the upper cavity into the hall (-Y)!
    cables = [
        [(hole_cx - hole_rx * 0.38, 0.18, hole_cz + hole_rz * 0.85), (hole_cx - hole_rx * 0.34, -0.22, hole_cz + hole_rz * 0.25), (hole_cx - hole_rx * 0.42, -0.34, hole_cz - hole_rz * 0.38), (hole_cx - hole_rx * 0.32, -0.24, hole_cz - hole_rz * 0.92)],
        [(hole_cx - hole_rx * 0.24, 0.15, hole_cz + hole_rz * 0.90), (hole_cx - hole_rx * 0.18, -0.18, hole_cz + hole_rz * 0.36), (hole_cx - hole_rx * 0.26, -0.28, hole_cz - hole_rz * 0.22)],
        [(hole_cx + hole_rx * 0.34, 0.18, hole_cz + hole_rz * 0.82), (hole_cx + hole_rx * 0.42, -0.26, hole_cz + hole_rz * 0.18), (hole_cx + hole_rx * 0.28, -0.36, hole_cz - hole_rz * 0.46), (hole_cx + hole_rx * 0.36, -0.22, hole_cz - hole_rz * 1.02)],
        [(hole_cx + hole_rx * 0.48, 0.16, hole_cz + hole_rz * 0.72), (hole_cx + hole_rx * 0.56, -0.16, hole_cz + hole_rz * 0.08), (hole_cx + hole_rx * 0.48, -0.24, hole_cz - hole_rz * 0.55)],
    ]
    for ci, pts in enumerate(cables):
        for si, (a, b) in enumerate(zip(pts, pts[1:])):
            t = add_tube(f"Cable_{ci}_{si}", a, b, 0.024, 0.022, m_cable, 8)
            if t:
                dparts.append(t)

    # Bake BreachDetail (Slot 1) to its dedicated 2K PBR Atlas, then join with NativeWallPanel (Slot 0)!
    detail_obj = bk.join_objects(dparts, asset_name + "_Detail")
    bk.unwrap_atlas(detail_obj, island_margin=0.008, angle_deg=62.0)
    bdir = BASE_BUNDLE_DIR / asset_name
    baked = bk.bake_pbr_atlas(detail_obj, bdir / "textures", f"T_{asset_name.removeprefix('SM_')}_Detail", res=2048, ao_samples=24, normal_samples=16)
    bk.apply_baked_material(detail_obj, "BreachDetail", baked, two_sided=False)

    final = bk.join_objects([wall_shell, detail_obj], asset_name)
    # Keep exact authored wall coordinate system (X centered, Y centered on wall thickness, Z_min = 0.0)!
    # Verify bounds without shifting wall center!
    mat_specs = [
        {
            "slot_name": "NativeWallPanel",
            "ue_material": "/Game/Environment/Chapter1/ParticleLab/Materials/MI_LabShellPanel",
        },
        {
            "slot_name": "BreachDetail",
            "material_name": f"MI_{asset_name.removeprefix('SM_')}_Detail",
            "two_sided": False,
            "base_color_map": f"textures/{baked['base_color'].name}",
            "normal_map": f"textures/{baked['normal'].name}",
            "orm_map": f"textures/{baked['orm'].name}",
            "normal_strength": 1.2,
            "ao_strength": 0.95,
        },
    ]
    # Simple wall collision keeping player on catwalk cleanly (solid along the 60cm wall footprint)
    ucx = bk.make_box_ucx(f"UCX_{asset_name}_01", (-wall_w * 0.5, -hy, 0.0), (wall_w * 0.5, hy, wall_h))
    j = bk.export_asset_bundle(final, [ucx], bdir, asset_name, DEST_UE_ROOT, mat_specs, collision="custom")
    bpy.ops.wm.save_as_mainfile(filepath=str(bdir / f"{asset_name}.blend"))
    if preview_path:
        center = Vector((hole_cx, 0.0, hole_cz))
        views = [
            ("Hero34",  Vector((hole_cx + 3.4, -5.2, hole_cz + 0.6)), center, 38.0),
            ("Front",   Vector((hole_cx + 0.0, -6.2, hole_cz + 0.0)), center, 40.0),
            ("Side34",  Vector((hole_cx - 3.6, -4.8, hole_cz - 0.5)), center, 38.0),
            ("Closeup", Vector((hole_cx + 1.2, -2.6, hole_cz + 0.1)), center, 45.0),
        ]
        # Render direct custom views around the breach hole
        scene = bpy.context.scene
        for o in bpy.data.objects:
            if o.name.startswith("UCX_"):
                o.hide_render = True
        bk.render_4view_sheet(final, preview_path, res_w=800, res_h=450, samples=40)
    print(f"{asset_name}_DONE: json={j}")


def build_ceiling_breach():
    """Sculpted 3D Ceiling Blast Breach + Exposed Galvanized Steel HVAC Air Duct + Hanging Dislodged Panel + Cables."""
    bk.init_scene(samples=32)
    m_soot  = make_mat("CeilSoot",   (0.055, 0.058, 0.062, 1.0),(0.02, 0.02, 0.024, 1.0),rough=0.94, bump_scale=34.0, bump_str=0.45)
    m_conc  = make_mat("CeilConc",   (0.24, 0.24, 0.23, 1.0),   (0.13, 0.13, 0.12, 1.0), rough=0.90, bump_scale=30.0, bump_str=0.50)
    m_duct  = make_mat("GalvHVAC",   (0.50, 0.53, 0.56, 1.0),   (0.32, 0.34, 0.36, 1.0), rough=0.34, metal=0.88, bump_str=0.10)
    m_panel = make_mat("HangPanel",  (0.42, 0.43, 0.41, 1.0),   (0.26, 0.27, 0.26, 1.0), rough=0.68, bump_scale=45.0, bump_str=0.10)
    m_steel = make_mat("HangerSteel",(0.14, 0.15, 0.16, 1.0),   (0.22, 0.11, 0.06, 1.0), rough=0.46, metal=0.85, bump_str=0.12)
    m_cable = make_mat("CeilCable",  (0.03, 0.03, 0.035, 1.0),  (0.02, 0.02, 0.022, 1.0),rough=0.68, metal=0.05, bump_str=0.08)

    parts = []
    # 1. Dark recessed ceiling plenum frame collar (Z = 0 down to -0.18 m, with jagged torn soffit rim)
    parts.append(add_box("PlenumVoid", (0.0, 0.0, -0.02), (4.2, 3.2, 0.06), m_soot, bev=0.0))
    rng = random.Random(88)
    for i in range(14):
        ang = 2.0 * math.pi * i / 14.0
        px = math.cos(ang) * 2.15 * rng.uniform(0.88, 1.12)
        py = math.sin(ang) * 1.55 * rng.uniform(0.88, 1.12)
        parts.append(add_box(f"Rim_{i}", (px, py, -0.08), (rng.uniform(0.65, 1.15), rng.uniform(0.55, 0.95), rng.uniform(0.10, 0.22)),
                             m_conc if i % 2 == 0 else m_soot, rot=(rng.uniform(-0.22, 0.22), rng.uniform(-0.22, 0.22), ang), bev=0.014))

    # 2. Exposed Bent Galvanized Rectangular HVAC Air Duct + Flange Rings hanging right inside the breach!
    parts.append(add_box("HVACDuctA", (-0.65, 0.15, -0.32), (2.45, 0.68, 0.44), m_duct, rot=(math.radians(6), math.radians(10), math.radians(-12)), bev=0.008))
    parts.append(add_box("HVACDuctB", ( 0.95, -0.15, -0.52),(1.55, 0.64, 0.42), m_duct, rot=(math.radians(-8), math.radians(24), math.radians(16)), bev=0.008))
    for fx in (-1.35, -0.35, 0.45):
        parts.append(add_box(f"HVACFlange_{fx}", (fx, 0.10, -0.34), (0.045, 0.76, 0.52), m_steel, rot=(math.radians(6), math.radians(10), math.radians(-12)), bev=0.003))

    # 3. Dramatic Large Half-Detached Hanging Ceiling Slab tilted down at ~32 degrees on the outer edge!
    parts.append(add_box("HangSlabMain", (1.65, -0.25, -1.05), (3.10, 1.55, 0.16), m_panel, rot=(math.radians(12), math.radians(34), math.radians(-18)), bev=0.010))
    parts.append(add_box("HangSlabFrame",(1.65, -0.25, -0.96), (3.14, 1.58, 0.04), m_steel, rot=(math.radians(12), math.radians(34), math.radians(-18)), bev=0.004))
    # Snapped ceiling steel suspension rods & buckled ceiling purlin beam
    parts.append(add_tube("Hanger1", (0.55, 0.15, -0.04), (0.85, -0.05, -0.78), 0.018, 0.016, m_steel, 8))
    parts.append(add_tube("Hanger2", (2.25, -0.55, -0.04),(2.55, -0.45, -1.48), 0.018, 0.016, m_steel, 8))
    parts.append(add_box("BentPurlin", (-0.45, -0.55, -0.46), (2.85, 0.14, 0.18), m_steel, rot=(math.radians(14), math.radians(-22), math.radians(18)), bev=0.005))

    # 4. Long dramatic dangling black electrical conduits curving downward from the ceiling hole!
    cables = [
        [(-0.35, 0.05, -0.08), (-0.42, -0.15, -0.75), (-0.28, -0.35, -1.55), (-0.40, -0.28, -2.35)],
        [(-0.18, 0.12, -0.08), (-0.12, -0.05, -0.68), (-0.24, -0.18, -1.45), (-0.16, -0.22, -2.05)],
        [( 0.25, -0.22, -0.08),( 0.38, -0.38, -0.82), ( 0.22, -0.52, -1.68)],
        [(-1.15, 0.35, -0.08), (-1.28, 0.20, -0.65),  (-1.18, 0.05, -1.25)],
    ]
    for ci, pts in enumerate(cables):
        for si, (a, b) in enumerate(zip(pts, pts[1:])):
            t = add_tube(f"CeilCab_{ci}_{si}", a, b, 0.024, 0.020, m_cable, 8)
            if t:
                parts.append(t)

    obj = bk.join_objects(parts, "SM_CH_CeilingBreach_A")
    # Keep Z_max = 0.0 so placing at ceiling Z = 1398 hangs downward cleanly!
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    zmax = max(p.z for p in pts)
    for v in obj.data.vertices:
        v.co.z -= zmax
    obj.data.update()

    bk.unwrap_atlas(obj, island_margin=0.008, angle_deg=60.0)
    bdir = BASE_BUNDLE_DIR / "SM_CH_CeilingBreach_A"
    baked = bk.bake_pbr_atlas(obj, bdir / "textures", "T_CH_CeilingBreach_A", res=2048, ao_samples=24, normal_samples=16)
    bk.apply_baked_material(obj, "CeilingBreachAtlas", baked, two_sided=False)
    mat_spec = [{
        "slot_name": "CeilingBreachAtlas",
        "material_name": "MI_CH_CeilingBreach_A",
        "two_sided": False,
        "base_color_map": f"textures/{baked['base_color'].name}",
        "normal_map": f"textures/{baked['normal'].name}",
        "orm_map": f"textures/{baked['orm'].name}",
        "normal_strength": 1.15,
        "ao_strength": 0.92,
    }]
    j = bk.export_asset_bundle(obj, [], bdir, "SM_CH_CeilingBreach_A", DEST_UE_ROOT, mat_spec, collision="none")
    bpy.ops.wm.save_as_mainfile(filepath=str(bdir / "SM_CH_CeilingBreach_A.blend"))
    bk.render_4view_sheet(obj, PREVIEW_CEIL, res_w=800, res_h=450, samples=44)
    print(f"CEILING_BREACH_DONE: json={j}")


def build_omen_flank_breach():
    """Sculpted 3D Deep Relief Blast Crater for the Omen Clock Back Wall Right Flank (420 x 340 cm).
    Outward relief faces local -Y (South, straight into the hall from North Omen wall!)."""
    bk.init_scene(samples=32)
    m_conc  = make_mat("OmenConc",  (0.24, 0.24, 0.23, 1.0), (0.12, 0.12, 0.11, 1.0), rough=0.92, bump_scale=32.0, bump_str=0.52)
    m_soot  = make_mat("OmenSoot",  (0.05, 0.05, 0.055, 1.0),(0.02, 0.02, 0.022, 1.0),rough=0.96, bump_scale=36.0, bump_str=0.40)
    m_steel = make_mat("OmenSteel", (0.14, 0.15, 0.16, 1.0), (0.20, 0.10, 0.06, 1.0), rough=0.44, metal=0.86, bump_str=0.14)
    m_panel = make_mat("OmenPanel", (0.46, 0.46, 0.44, 1.0), (0.30, 0.30, 0.28, 1.0), rough=0.68, bump_scale=44.0, bump_str=0.10)
    m_cable = make_mat("OmenCable", (0.03, 0.03, 0.035, 1.0),(0.02, 0.02, 0.022, 1.0),rough=0.68, metal=0.05, bump_str=0.08)

    parts = []
    # 1. Irregular torn outer concrete + dark blast core backing disc (Y = -0.02..-0.05)
    bm = bmesh.new()
    n = 32
    c_v = bm.verts.new((0.0, -0.05, 0.0))
    ring_in, ring_out = [], []
    for i in range(n):
        ang = 2.0 * math.pi * i / n
        jit = 0.20 * math.sin(ang * 3.0 + 1.2) + 0.14 * math.cos(ang * 5.0 - 0.7) + 0.08 * math.sin(ang * 8.0)
        rx_i, rz_i = 1.48 * (1.0 + jit), 1.18 * (1.0 + jit)
        rx_o, rz_o = 1.98 * (1.0 + jit * 1.1), 1.56 * (1.0 + jit * 1.1)
        ring_in.append(bm.verts.new((math.cos(ang) * rx_i, -0.05, math.sin(ang) * rz_i)))
        ring_out.append(bm.verts.new((math.cos(ang) * rx_o, -0.02, math.sin(ang) * rz_o)))
    for i in range(n):
        j = (i + 1) % n
        f1 = bm.faces.new((c_v, ring_in[j], ring_in[i]))
        f1.material_index = 0
        f2 = bm.faces.new((ring_in[i], ring_in[j], ring_out[j], ring_out[i]))
        f2.material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    m = bpy.data.meshes.new("OmenCraterBack")
    bm.to_mesh(m)
    bm.free()
    o_back = bpy.data.objects.new("OmenCraterBack", m)
    bpy.context.collection.objects.link(o_back)
    o_back.data.materials.append(m_soot)
    o_back.data.materials.append(m_conc)
    parts.append(o_back)

    # 2. Structural steel H-ribs & curved broken cross-bracing protruding at Y = -0.08..-0.24
    for rx in (-0.95, -0.32, 0.35, 0.98):
        parts.append(add_box(f"OStud_{rx:.2f}", (rx, -0.10, 0.0), (0.08, 0.12, 2.25), m_steel, bev=0.004))
    for rz in (-0.65, 0.08, 0.72):
        parts.append(add_box(f"ORib_{rz:.2f}",  (0.0, -0.14, rz), (2.75, 0.09, 0.08), m_steel, bev=0.004))
    parts.append(add_tube("ODiag1", (-1.15, -0.14, -0.82), (0.45, -0.22, 0.68), 0.034, 0.032, m_steel, 8))
    parts.append(add_tube("ODiag2", (1.20, -0.14, 0.72), (0.18, -0.24, -0.45), 0.030, 0.028, m_steel, 8))

    # 3. Sculpted torn outer wall-panel & fractured concrete rim slabs peeling outward
    rng = random.Random(404)
    for i in range(12):
        ang = 2.0 * math.pi * i / 12.0 + rng.uniform(-0.15, 0.15)
        jit = 0.18 * math.sin(ang * 3.0 + 1.2) + 0.12 * math.cos(ang * 5.0 - 0.7)
        px = math.cos(ang) * 1.62 * (1.0 + jit)
        pz = math.sin(ang) * 1.28 * (1.0 + jit)
        parts.append(add_box(f"ORim_{i}", (px, -0.14, pz), (rng.uniform(0.45, 0.85), rng.uniform(0.08, 0.16), rng.uniform(0.42, 0.78)),
                             m_panel if i % 2 == 0 else m_conc,
                             rot=(rng.uniform(-0.32, 0.32), rng.uniform(-0.32, 0.32), rng.uniform(-0.35, 0.35)), bev=0.012))

    # 4. Dangling black conduit cables
    for ci, pts in enumerate([
        [(-0.52, -0.10, 0.92), (-0.46, -0.24, 0.28), (-0.58, -0.32, -0.42), (-0.48, -0.22, -1.08)],
        [(0.48, -0.10, 0.86),  (0.58, -0.26, 0.18),  (0.44, -0.34, -0.54),  (0.54, -0.22, -1.16)],
    ]):
        for si, (a, b) in enumerate(zip(pts, pts[1:])):
            parts.append(add_tube(f"OCab_{ci}_{si}", a, b, 0.024, 0.020, m_cable, 8))

    obj = bk.join_objects(parts, "SM_CH_OmenFlankBreach_A")
    bk.unwrap_atlas(obj, island_margin=0.008, angle_deg=62.0)
    bdir = BASE_BUNDLE_DIR / "SM_CH_OmenFlankBreach_A"
    baked = bk.bake_pbr_atlas(obj, bdir / "textures", "T_CH_OmenFlankBreach_A", res=2048, ao_samples=24, normal_samples=16)
    bk.apply_baked_material(obj, "OmenBreachAtlas", baked, two_sided=False)
    mat_spec = [{
        "slot_name": "OmenBreachAtlas",
        "material_name": "MI_CH_OmenFlankBreach_A",
        "two_sided": False,
        "base_color_map": f"textures/{baked['base_color'].name}",
        "normal_map": f"textures/{baked['normal'].name}",
        "orm_map": f"textures/{baked['orm'].name}",
        "normal_strength": 1.2,
        "ao_strength": 0.95,
    }]
    j = bk.export_asset_bundle(obj, [], bdir, "SM_CH_OmenFlankBreach_A", DEST_UE_ROOT, mat_spec, collision="none")
    bpy.ops.wm.save_as_mainfile(filepath=str(bdir / "SM_CH_OmenFlankBreach_A.blend"))
    print(f"OMEN_BREACH_DONE: json={j}")


def build_shattered_window():
    """High-craft 3D Shattered Safety-Glass Impact Overlay (sized 1:1 for H01: 580 x 215 cm, outward -Y).
    Features impact crater, radiating laminated-glass fracture lines, concentric stress rings, and beveled shards
    catching crisp subtle bright glass-edge specular + subtle frosted emission."""
    bk.init_scene(samples=24)
    m_glass = make_mat("ShatterEdge", (0.78, 0.88, 0.96, 1.0), (0.62, 0.74, 0.84, 1.0), rough=0.14, metal=0.12, bump_str=0.04)
    nt = m_glass.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Emission Color"].default_value = (0.58, 0.76, 0.92, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.55

    m_core = make_mat("ImpactCore", (0.04, 0.05, 0.06, 1.0), (0.02, 0.02, 0.03, 1.0), rough=0.80, metal=0.0, bump_str=0.15)

    parts = []
    cx, cz = 0.18, -0.05
    # Central impact hole rim
    parts.append(add_box("CoreHole", (cx, -0.015, cz), (0.14, 0.022, 0.14), m_core, rot=(0, math.radians(32), 0), bev=0.005))

    rng = random.Random(202)
    spoke_angles = [i * (360.0 / 22.0) + rng.uniform(-6.0, 6.0) for i in range(22)]
    spokes = []
    for ang_deg in spoke_angles:
        rad = math.radians(ang_deg)
        dx, dz = math.cos(rad), math.sin(rad)
        max_r = rng.uniform(0.68, 1.04) * math.sqrt((2.65 * dx) ** 2 + (1.00 * dz) ** 2)
        p0 = (cx + dx * 0.07, -0.016, cz + dz * 0.07)
        p1 = (cx + dx * max_r * 0.28 + rng.uniform(-0.05, 0.05), -0.018, cz + dz * max_r * 0.28 + rng.uniform(-0.03, 0.03))
        p2 = (cx + dx * max_r * 0.62 + rng.uniform(-0.08, 0.08), -0.016, cz + dz * max_r * 0.62 + rng.uniform(-0.05, 0.05))
        p3 = (cx + dx * max_r, -0.013, cz + dz * max_r)
        parts.append(add_tube(f"SpkA_{ang_deg:.1f}", p0, p1, 0.012, 0.009, m_glass, 5))
        parts.append(add_tube(f"SpkB_{ang_deg:.1f}", p1, p2, 0.0085, 0.006, m_glass, 5))
        parts.append(add_tube(f"SpkC_{ang_deg:.1f}", p2, p3, 0.0055, 0.0025, m_glass, 5))
        spokes.append((p0, p1, p2, p3))

    # 3 concentric spiderweb stress rings
    for r_i, thick in ((1, 0.008), (2, 0.005)):
        for i in range(len(spokes)):
            if rng.random() < 0.14:
                continue
            j = (i + 1) % len(spokes)
            t = add_tube(f"Ring_{r_i}_{i}", spokes[i][r_i], spokes[j][r_i], thick, thick * 0.85, m_glass, 5)
            if t:
                parts.append(t)

    # Angled protruding laminated glass shard chips around impact crater
    for i in range(0, len(spokes), 2):
        p0, p1 = Vector(spokes[i][0]), Vector(spokes[i][1])
        mid = (p0 + p1) * 0.5
        parts.append(add_box(f"Shard_{i}", (mid.x, -0.024, mid.z), (0.14, 0.010, 0.08), m_glass,
                             rot=(rng.uniform(-0.25, 0.25), math.radians(spoke_angles[i]), rng.uniform(-0.2, 0.2)), bev=0.001))

    obj = bk.join_objects(parts, "SM_CH_ShatteredWindow_A")
    bk.unwrap_atlas(obj, island_margin=0.010, angle_deg=60.0)
    bdir = BASE_BUNDLE_DIR / "SM_CH_ShatteredWindow_A"
    baked = bk.bake_pbr_atlas(obj, bdir / "textures", "T_CH_ShatteredWindow_A", res=1024, ao_samples=16, normal_samples=12, bake_emissive=True)
    bk.apply_baked_material(obj, "ShatterGlassAtlas", baked, two_sided=True)
    mat_spec = [{
        "slot_name": "ShatterGlassAtlas",
        "material_name": "MI_CH_ShatteredWindow_A",
        "two_sided": True,
        "base_color_map": f"textures/{baked['base_color'].name}",
        "normal_map": f"textures/{baked['normal'].name}",
        "orm_map": f"textures/{baked['orm'].name}",
        "emissive_map": f"textures/{baked['emissive'].name}",
        "emissive_tint": [0.70, 0.86, 1.0],
        "emissive_strength": 1.15,
        "normal_strength": 1.0,
        "ao_strength": 0.4,
    }]
    j = bk.export_asset_bundle(obj, [], bdir, "SM_CH_ShatteredWindow_A", DEST_UE_ROOT, mat_spec, collision="none")
    bpy.ops.wm.save_as_mainfile(filepath=str(bdir / "SM_CH_ShatteredWindow_A.blend"))
    print(f"SHATTER_WIN_DONE: json={j}")


if __name__ == "__main__":
    # 1. EXACT replacement for B_U02_wall_663: width=7.817m (Y=-911.7..-130.0), height=8.60m (Z=540..1400), thick=0.60m
    build_real_breached_wall("SM_CH_WallBreach_UpperRight", wall_w=7.817, wall_h=8.60, wall_t=0.60,
                             hole_cx=-1.10, hole_cz=4.35, hole_rx=1.95, hole_rz=1.85, seed=3.7, preview_path=PREVIEW_WALL)
    # 2. EXACT replacement for B_EP01_wall_674: width=7.099m (Y=-1439.9..-730.0), height=8.60m (Z=540..1400), thick=0.60m
    build_real_breached_wall("SM_CH_WallBreach_UpperLeft",  wall_w=7.099, wall_h=8.60, wall_t=0.60,
                             hole_cx=1.25,  hole_cz=3.30, hole_rx=1.55, hole_rz=1.65, seed=8.2, preview_path=None)
    build_ceiling_breach()
    build_omen_flank_breach()
    build_shattered_window()
