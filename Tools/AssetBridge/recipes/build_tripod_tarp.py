"""Game-Ready Benchmark Asset #2: SM_CH_TripodTarp_A (Telescoping Dual Tripod + Cloth-Simulated Canvas Tarp).

Authored in Blender 5.3 with:
- Detailed 3-stage telescoping industrial dual tripods, rubber feet, stabilizer struts, thumbscrew collar locks,
  anodized crossbar, and 6 A-frame spring clamps + grommets
- REAL Blender Cloth physics simulation (55 frames with 6 clamp pin anchors, gravity sag, floor collision,
  and subtle air-draft drape) for authentic catenary folds and pleated heavy canvas silhouette
- Clean 2-slot 2K Cycles RTX PBR baking:
    Slot 0: TripodHardware (Brushed aluminum, powder-coated black steel, orange lock rings, rubber)
    Slot 1: CanvasTarp (Woven heavy canvas warp/weft normal, stitched hem, fold AO, bottom dust gradient)
- Authored UCX collision + AssetBridge asset.json + 4-view RTX Cycles turnaround preview.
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

ASSET_NAME = "SM_CH_TripodTarp_A"
DEST_UE_ROOT = "/Game/Environment/Chapter1/CentralHall/Props"
BUNDLE_DIR = Path(r"e:\Capstone\Test\TimeShuttle\SourceAssets\Chapter1\CentralHall\Props") / ASSET_NAME
PREVIEW_PNG = Path(r"e:\Capstone\Test\output\time-shuttler\asset-bridge-benchmark\02_TripodTarp_Blender4View.png")


def make_metal_mat(name, base_rgba, rough=0.36, metal=0.82, bump_scale=220.0, bump_str=0.04):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = float(metal)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = bump_scale
    noise.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    macro = nt.nodes.new("ShaderNodeTexNoise")
    macro.inputs["Scale"].default_value = 4.5
    macro.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], macro.inputs["Vector"])

    col_mix = nt.nodes.new("ShaderNodeMix")
    col_mix.data_type = "RGBA"
    col_mix.inputs["A"].default_value = base_rgba
    col_mix.inputs["B"].default_value = (base_rgba[0] * 0.72, base_rgba[1] * 0.72, base_rgba[2] * 0.72, 1.0)
    nt.links.new(macro.outputs["Fac"], col_mix.inputs["Factor"])
    nt.links.new(col_mix.outputs["Result"], bsdf.inputs["Base Color"])

    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["From Min"].default_value = 0.2
    rmap.inputs["From Max"].default_value = 0.8
    rmap.inputs["To Min"].default_value = max(0.10, rough - 0.10)
    rmap.inputs["To Max"].default_value = min(0.92, rough + 0.14)
    nt.links.new(macro.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_str
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_canvas_mat():
    """Heavy industrial woven containment canvas with crisp warp/weft thread normal,
    fold AO crevice shading, subtle lower-hem floor dust, and perimeter stitched border."""
    mat = bpy.data.materials.new("CanvasProcedural")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.35
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep_uv = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep_uv.inputs["Vector"])

    # Warp + Weft fine woven fabric pattern using Wave textures along U and V
    w_u = nt.nodes.new("ShaderNodeTexWave")
    w_u.wave_type = "BANDS"
    w_u.bands_direction = "X"
    w_u.inputs["Scale"].default_value = 185.0
    w_u.inputs["Distortion"].default_value = 0.6
    nt.links.new(tc.outputs["UV"], w_u.inputs["Vector"])

    w_v = nt.nodes.new("ShaderNodeTexWave")
    w_v.wave_type = "BANDS"
    w_v.bands_direction = "Y"
    w_v.inputs["Scale"].default_value = 185.0
    w_v.inputs["Distortion"].default_value = 0.6
    nt.links.new(tc.outputs["UV"], w_v.inputs["Vector"])

    weave_add = nt.nodes.new("ShaderNodeMath")
    weave_add.operation = "ADD"
    nt.links.new(w_u.outputs["Fac"], weave_add.inputs[0])
    nt.links.new(w_v.outputs["Fac"], weave_add.inputs[1])
    weave = nt.nodes.new("ShaderNodeMath")
    weave.operation = "MULTIPLY"
    weave.inputs[1].default_value = 0.5
    nt.links.new(weave_add.outputs["Value"], weave.inputs[0])

    # Macro fabric variation + bottom dust gradient (V near 0 = bottom hem!)
    macro = nt.nodes.new("ShaderNodeTexNoise")
    macro.inputs["Scale"].default_value = 3.2
    macro.inputs["Detail"].default_value = 6.0
    macro.inputs["Roughness"].default_value = 0.6
    nt.links.new(tc.outputs["UV"], macro.inputs["Vector"])

    # Bottom dust mask (strongest from V=0.0 to V=0.22)
    dust_grad = nt.nodes.new("ShaderNodeMapRange")
    dust_grad.inputs["From Min"].default_value = 0.0
    dust_grad.inputs["From Max"].default_value = 0.24
    dust_grad.inputs["To Min"].default_value = 0.68
    dust_grad.inputs["To Max"].default_value = 0.0
    nt.links.new(sep_uv.outputs["Y"], dust_grad.inputs["Value"])

    dust_fac = nt.nodes.new("ShaderNodeMath")
    dust_fac.operation = "MULTIPLY"
    nt.links.new(dust_grad.outputs["Result"], dust_fac.inputs[0])
    nt.links.new(macro.outputs["Fac"], dust_fac.inputs[1])

    # Heavy matte warm-stone containment canvas color (matches concept art!)
    base_mix = nt.nodes.new("ShaderNodeMix")
    base_mix.data_type = "RGBA"
    base_mix.inputs["A"].default_value = (0.44, 0.41, 0.35, 1.0)
    base_mix.inputs["B"].default_value = (0.34, 0.31, 0.26, 1.0)
    nt.links.new(macro.outputs["Fac"], base_mix.inputs["Factor"])

    # Mix in subtle weave shading
    weave_mix = nt.nodes.new("ShaderNodeMix")
    weave_mix.data_type = "RGBA"
    weave_mix.inputs["Factor"].default_value = 0.14
    nt.links.new(base_mix.outputs["Result"], weave_mix.inputs["A"])
    nt.links.new(weave.outputs["Value"], weave_mix.inputs["B"])

    # Mix bottom concrete-dust grime near floor hem
    dust_mix = nt.nodes.new("ShaderNodeMix")
    dust_mix.data_type = "RGBA"
    dust_mix.inputs["B"].default_value = (0.16, 0.15, 0.13, 1.0)
    nt.links.new(dust_fac.outputs["Value"], dust_mix.inputs["Factor"])
    nt.links.new(weave_mix.outputs["Result"], dust_mix.inputs["A"])

    # Fold Ambient Occlusion depth baked into BaseColor subtly
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.28
    col_ao = nt.nodes.new("ShaderNodeMix")
    col_ao.data_type = "RGBA"
    col_ao.blend_type = "MULTIPLY"
    col_ao.inputs["Factor"].default_value = 0.45
    nt.links.new(dust_mix.outputs["Result"], col_ao.inputs["A"])
    nt.links.new(ao.outputs["AO"], col_ao.inputs["B"])
    nt.links.new(col_ao.outputs["Result"], bsdf.inputs["Base Color"])

    # Matte canvas roughness (0.82..0.94)
    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["From Min"].default_value = 0.0
    rmap.inputs["From Max"].default_value = 1.0
    rmap.inputs["To Min"].default_value = 0.80
    rmap.inputs["To Max"].default_value = 0.94
    nt.links.new(macro.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])

    # Combine micro fabric weave + medium canvas crinkle into Normal
    crinkle = nt.nodes.new("ShaderNodeTexNoise")
    crinkle.inputs["Scale"].default_value = 18.0
    crinkle.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["UV"], crinkle.inputs["Vector"])

    h_comb = nt.nodes.new("ShaderNodeMath")
    h_comb.operation = "MULTIPLY_ADD"
    h_comb.inputs[1].default_value = 0.65
    nt.links.new(weave.outputs["Value"], h_comb.inputs[0])
    nt.links.new(crinkle.outputs["Fac"], h_comb.inputs[2])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.24
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(h_comb.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def add_tube(name, p0, p1, r0, r1, mat, segs=16):
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    L = dv.length
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=L)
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


def add_box(name, loc, size, mat, bevel=0.0025, rot=(0, 0, 0)):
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
        bk.apply_bevel_and_normals(obj, bevel_width=bevel, segments=2, angle_deg=32.0)
    else:
        bk.set_smooth_by_angle(obj, 40.0)
    return obj


def build_cloth_tarp(top_z=3.18, width=2.92, hang_span=2.42, height=3.24, mat=None):
    """Create a real Blender Cloth-simulated draped heavy canvas sheet hung primarily from
    the two outer corner clamps (+ light mid-corner gather) with extra horizontal slack so
    gravity pulls authentic deep U-shaped catenary folds & diagonal drapery creases!"""
    nx, nz = 56, 64
    bm = bmesh.new()
    verts_grid = []
    for iz in range(nz + 1):
        v_t = iz / nz  # 0 at bottom, 1 at top
        z = (top_z - height) + v_t * height
        row = []
        for ix in range(nx + 1):
            u_t = ix / nx
            # Extra slack gathered smoothly along top, slightly rippled in Y so Cloth buckles into rich organic pleats
            x = -width * 0.5 + u_t * width
            y = -0.055 - 0.045 * math.sin(u_t * math.pi * 5.0 + 0.35) * (0.35 + 0.65 * (1.0 - v_t)) \
                       - 0.025 * math.cos(u_t * math.pi * 9.0) * (1.0 - v_t)
            row.append(bm.verts.new((x, y, z)))
        verts_grid.append(row)

    uv_layer = bm.loops.layers.uv.new("UVMap")
    for iz in range(nz):
        for ix in range(nx):
            f = bm.faces.new((
                verts_grid[iz][ix],
                verts_grid[iz][ix + 1],
                verts_grid[iz + 1][ix + 1],
                verts_grid[iz + 1][ix],
            ))
            f.smooth = True
            uvs = [
                (ix / nx, iz / nz),
                ((ix + 1) / nx, iz / nz),
                ((ix + 1) / nx, (iz + 1) / nz),
                (ix / nx, (iz + 1) / nz),
            ]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv

    mesh = bpy.data.meshes.new("ClothTarp_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    cloth_obj = bpy.data.objects.new("ClothTarp", mesh)
    bpy.context.collection.objects.link(cloth_obj)
    cloth_obj.data.materials.append(mat)

    # Pin ONLY the two outer top corners (left & right clamp clusters) + add a Shape Key that gently
    # gathers the two pinned corners inward from +-1.46m to +-1.21m over frames 1..18!
    # That extra 50cm of gathered slack creates REAL deep U-shaped catenary drapes & vertical pleats!
    pin_vg = cloth_obj.vertex_groups.new(name="PinClamps")
    pin_indices = []
    half_w = width * 0.5
    for v in cloth_obj.data.vertices:
        if v.co.z >= top_z - 0.095 and abs(v.co.x) >= half_w - 0.24:
            pin_indices.append(v.index)
    pin_vg.add(pin_indices, 1.0, "REPLACE")

    # Shape key to pull pinned corners inward from width -> hang_span so cloth gathers realistically!
    sk_basis = cloth_obj.shape_key_add(name="Basis", from_mix=False)
    sk_gather = cloth_obj.shape_key_add(name="GatherInward", from_mix=False)
    shrink_ratio = hang_span / width
    for idx in pin_indices:
        v0 = sk_basis.data[idx].co
        sk_gather.data[idx].co = Vector((v0.x * shrink_ratio, -0.055, v0.z))

    sk_gather.value = 0.0
    sk_gather.keyframe_insert(data_path="value", frame=1)
    sk_gather.value = 1.0
    sk_gather.keyframe_insert(data_path="value", frame=18)

    # Temporary floor collider so bottom hem pools naturally on Z=0.015
    bpy.ops.mesh.primitive_plane_add(size=8.0, location=(0.0, 0.0, 0.015))
    floor_col = bpy.context.active_object
    floor_col.name = "_TempFloorCollider"
    floor_col.modifiers.new("Collision", "COLLISION")

    # Gentle breeze so folds settle slightly asymmetrically
    bpy.ops.object.effector_add(type="WIND", location=(0.35, 0.95, 1.4), rotation=(math.radians(-82), 0.0, math.radians(-12)))
    wind = bpy.context.active_object
    wind.name = "_TempWind"
    wind.field.strength = 3.2
    wind.field.noise = 1.8

    # Configure Blender native Cloth physics (heavy draped canvas)
    cmod = cloth_obj.modifiers.new("Cloth", "CLOTH")
    cs = cmod.settings
    cs.quality = 10
    cs.mass = 0.55
    cs.tension_stiffness = 18.0
    cs.compression_stiffness = 18.0
    cs.shear_stiffness = 10.0
    cs.bending_stiffness = 0.75
    cs.air_damping = 1.5
    cs.vertex_group_mass = "PinClamps"
    cmod.collision_settings.use_collision = True
    cmod.collision_settings.use_self_collision = True
    cmod.collision_settings.self_distance_min = 0.014
    cmod.collision_settings.distance_min = 0.015

    # Step simulation forward 58 frames so the gathered catenary drapes settle organically
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 62
    for f in range(1, 59):
        scene.frame_set(f)

    # Bake Shape Keys + simulated Cloth state cleanly into a static mesh in one call!
    bpy.ops.object.select_all(action="DESELECT")
    cloth_obj.select_set(True)
    bpy.context.view_layer.objects.active = cloth_obj
    bpy.ops.object.convert(target="MESH")

    sm = cloth_obj.modifiers.new("Smooth", "SMOOTH")
    sm.factor = 0.30
    sm.iterations = 2
    bpy.ops.object.modifier_apply(modifier="Smooth")

    # Keep clean single-sided cloth mesh (zero front/back UV overlap during AO/Normal bake,
    # half the triangle count, and rendered cleanly both sides by M_TS_PropMaster_TwoSided in UE!)
    for p in cloth_obj.data.polygons:
        p.use_smooth = True

    bpy.data.objects.remove(floor_col, do_unlink=True)
    bpy.data.objects.remove(wind, do_unlink=True)
    return cloth_obj


def build_tripod_tarp():
    bk.init_scene(samples=32)

    m_black_steel = make_metal_mat("BlackSteel",  (0.055, 0.060, 0.066, 1.0), rough=0.38, metal=0.72, bump_scale=240.0, bump_str=0.04)
    m_alum        = make_metal_mat("BrushedAlum", (0.58, 0.61, 0.64, 1.0),    rough=0.28, metal=0.90, bump_scale=280.0, bump_str=0.05)
    m_rubber      = make_metal_mat("RubberFoot",  (0.030, 0.032, 0.035, 1.0), rough=0.78, metal=0.00, bump_scale=300.0, bump_str=0.08)
    m_orange_ring = make_metal_mat("SafetyRing",  (0.78, 0.22, 0.03, 1.0),    rough=0.40, metal=0.05, bump_scale=180.0, bump_str=0.03)
    m_brass       = make_metal_mat("BrassGrommet",(0.68, 0.52, 0.22, 1.0),    rough=0.32, metal=0.92, bump_scale=220.0, bump_str=0.03)
    m_canvas      = make_canvas_mat()

    hw_parts = []
    top_z = 3.22
    # 4 corner-grouped spring clamps (2 on left corner, 2 on right corner) matching real catenary draped canvas!
    clamp_xs = [-1.18, -1.04, 1.04, 1.18]

    # 1. Dual 3-stage telescoping industrial studio tripods at X = +-1.38 m
    for sx in (-1.38, 1.38):
        # 3-stage vertical telescoping mast (base tube, mid chrome/alum, upper mast)
        hw_parts.append(add_tube(f"Mast1_{sx}", (sx, 0, 0.42), (sx, 0, 1.55), 0.023, 0.023, m_black_steel, 16))
        hw_parts.append(add_tube(f"Mast2_{sx}", (sx, 0, 1.55), (sx, 0, 2.48), 0.0185, 0.0185, m_alum, 16))
        hw_parts.append(add_tube(f"Mast3_{sx}", (sx, 0, 2.48), (sx, 0, top_z + 0.06), 0.0145, 0.0145, m_black_steel, 16))
        # Center leg spider hub + bottom bumper cap
        hw_parts.append(add_tube(f"HubTop_{sx}", (sx, 0, 0.56), (sx, 0, 0.66), 0.044, 0.040, m_black_steel, 18))
        hw_parts.append(add_tube(f"HubLow_{sx}", (sx, 0, 0.22), (sx, 0, 0.30), 0.036, 0.036, m_black_steel, 18))
        hw_parts.append(add_tube(f"MastCap_{sx}",(sx, 0, 0.38), (sx, 0, 0.43), 0.026, 0.026, m_rubber, 14))
        # Telescoping locking collars with thumbscrew T-knobs + subtle orange safety collar rings
        for cz, cr in ((1.55, 0.032), (2.48, 0.027)):
            hw_parts.append(add_tube(f"Collar_{sx}_{cz}", (sx, 0, cz - 0.045), (sx, 0, cz + 0.045), cr, cr, m_black_steel, 16))
            hw_parts.append(add_tube(f"ColRing_{sx}_{cz}",(sx, 0, cz + 0.032), (sx, 0, cz + 0.046), cr + 0.002, cr + 0.002, m_orange_ring, 16))
            # Side thumbscrew lock knob
            s_dir = 1.0 if sx > 0 else -1.0
            hw_parts.append(add_tube(f"KnobStem_{sx}_{cz}", (sx, 0, cz), (sx + s_dir * 0.062, 0, cz), 0.007, 0.007, m_alum, 10))
            hw_parts.append(add_box(f"KnobT_{sx}_{cz}", (sx + s_dir * 0.068, 0, cz), (0.016, 0.056, 0.022), m_rubber, bevel=0.003))

        # Top crossbar saddle head
        hw_parts.append(add_box(f"TopSaddle_{sx}", (sx, 0, top_z + 0.01), (0.072, 0.062, 0.068), m_black_steel, bevel=0.004))

        # 3 Splayed tripod legs with stabilizer struts & angled rubber feet
        for ang_deg in (30, 150, 270):
            rad = math.radians(ang_deg)
            dx, dy = math.cos(rad), math.sin(rad)
            fx, fy = sx + dx * 0.52, dy * 0.52
            # Main splayed leg
            hw_parts.append(add_tube(f"Leg_{sx}_{ang_deg}", (sx + dx * 0.032, dy * 0.032, 0.61), (fx, fy, 0.022), 0.014, 0.012, m_alum, 12))
            # Mid stabilizer brace from lower hub to leg mid-point
            mx, my, mz = sx + dx * 0.28, dy * 0.28, 0.30
            hw_parts.append(add_tube(f"Brace_{sx}_{ang_deg}", (sx + dx * 0.028, dy * 0.028, 0.26), (mx, my, mz), 0.009, 0.009, m_black_steel, 10))
            # Anti-slip rubber foot pad flat on floor
            hw_parts.append(add_tube(f"Foot_{sx}_{ang_deg}", (fx, fy, 0.0), (fx, fy, 0.032), 0.024, 0.018, m_rubber, 14))

    # 2. Heavy anodized horizontal crossbar extending slightly past tripods + end caps
    hw_parts.append(add_tube("Crossbar", (-1.58, 0, top_z), (1.58, 0, top_z), 0.018, 0.018, m_alum, 18))
    hw_parts.append(add_tube("BarCapL", (-1.61, 0, top_z), (-1.57, 0, top_z), 0.022, 0.022, m_rubber, 14))
    hw_parts.append(add_tube("BarCapR", ( 1.57, 0, top_z), ( 1.61, 0, top_z), 0.022, 0.022, m_rubber, 14))

    # 3. 6 Heavy-duty A-frame spring clamps gripping the canvas onto the crossbar + brass grommets
    for cx in clamp_xs:
        # Upper clamp barrel around crossbar
        hw_parts.append(add_box(f"ClampTop_{cx:.2f}", (cx, -0.010, top_z + 0.004), (0.042, 0.056, 0.048), m_black_steel, bevel=0.003))
        # Clamp spring jaw pinching the cloth at Y=-0.055
        hw_parts.append(add_box(f"ClampJawF_{cx:.2f}", (cx, -0.068, top_z - 0.038), (0.036, 0.014, 0.068), m_black_steel, bevel=0.002, rot=(math.radians(10), 0, 0)))
        hw_parts.append(add_box(f"ClampJawB_{cx:.2f}", (cx, -0.040, top_z - 0.038), (0.036, 0.014, 0.068), m_black_steel, bevel=0.002, rot=(math.radians(-10), 0, 0)))
        # Orange rubberized clamp finger tips
        hw_parts.append(add_box(f"ClampTip_{cx:.2f}",  (cx, -0.055, top_z - 0.072), (0.038, 0.024, 0.018), m_orange_ring, bevel=0.002))
        # Brass grommet ring below clamp
        hw_parts.append(add_tube(f"Grommet_{cx:.2f}",  (cx, -0.064, top_z - 0.052), (cx, -0.046, top_z - 0.052), 0.012, 0.012, m_brass, 14))

    # Join hardware into 1 object, unwrap & bake 2K Hardware PBR Atlas
    hw_obj = bk.join_objects(hw_parts, "TripodHardwareObj")
    bk.unwrap_atlas(hw_obj, island_margin=0.012, angle_deg=60.0)
    tex_dir = BUNDLE_DIR / "textures"
    baked_hw = bk.bake_pbr_atlas(hw_obj, tex_dir, "T_CH_TripodTarp_Hardware", res=2048, ao_samples=32, normal_samples=16)
    bk.apply_baked_material(hw_obj, "TripodHardware", baked_hw, two_sided=False)

    # 4. Simulate real Cloth canvas tarp with gathered corner slack for dramatic U-shaped catenary drapes!
    cloth_obj = build_cloth_tarp(top_z=top_z - 0.04, width=2.92, hang_span=2.42, height=3.24, mat=m_canvas)
    baked_cloth = bk.bake_pbr_atlas(cloth_obj, tex_dir, "T_CH_TripodTarp_Canvas", res=2048, ao_samples=24, normal_samples=16)
    bk.apply_baked_material(cloth_obj, "CanvasTarp", baked_cloth, two_sided=True)

    # 5. Join Hardware (Slot 0) + Cloth Tarp (Slot 1) into 1 clean Game-Ready StaticMesh
    final_obj = bk.join_objects([hw_obj, cloth_obj], ASSET_NAME)
    sx, sy, sz = bk.center_pivot_bottom(final_obj)

    # 6. Clean UCX collision hull covering the frame footprint
    ucx = bk.make_box_ucx(f"UCX_{ASSET_NAME}_01", (-sx * 0.48, -sy * 0.42, 0.0), (sx * 0.48, sy * 0.42, sz))

    # 7. Export FBX + AssetBridge asset.json (2 crisp PBR MaterialInstances: Hardware + TwoSided Canvas)
    mat_specs = [
        {
            "slot_name": "TripodHardware",
            "material_name": "MI_CH_TripodTarp_Hardware",
            "two_sided": False,
            "base_color_map": f"textures/{baked_hw['base_color'].name}",
            "normal_map": f"textures/{baked_hw['normal'].name}",
            "orm_map": f"textures/{baked_hw['orm'].name}",
            "normal_strength": 1.0,
            "ao_strength": 0.9,
        },
        {
            "slot_name": "CanvasTarp",
            "material_name": "MI_CH_TripodTarp_Canvas",
            "two_sided": True,
            "base_color_map": f"textures/{baked_cloth['base_color'].name}",
            "normal_map": f"textures/{baked_cloth['normal'].name}",
            "orm_map": f"textures/{baked_cloth['orm'].name}",
            "normal_strength": 1.25,
            "ao_strength": 0.90,
        },
    ]
    jpath = bk.export_asset_bundle(final_obj, [ucx], BUNDLE_DIR, ASSET_NAME, DEST_UE_ROOT, mat_specs, collision="custom")

    bpy.ops.wm.save_as_mainfile(filepath=str(BUNDLE_DIR / f"{ASSET_NAME}.blend"))

    # Full-frame 4-view camera framing showing feet to crossbar + corner clamp drapery close-up
    center = Vector((0.0, 0.0, sz * 0.50))
    views = [
        ("Hero34",  Vector((1.85, -2.55, 0.65)), center, 36.0),
        ("Front",   Vector((0.00, -3.10, 0.40)), center, 38.0),
        ("Back34",  Vector((-1.95, 2.55, 0.65)), center, 36.0),
        ("Closeup", Vector((0.75, -1.25, 0.95)), Vector((-0.20, -0.10, sz * 0.72)), 48.0),
    ]
    bk.render_4view_sheet(final_obj, PREVIEW_PNG, views=views, res_w=800, res_h=450, samples=48)
    print(f"TRIPOD_TARP_DONE: json={jpath} size_m=({sx:.3f},{sy:.3f},{sz:.3f}) preview={PREVIEW_PNG}")


if __name__ == "__main__":
    build_tripod_tarp()
