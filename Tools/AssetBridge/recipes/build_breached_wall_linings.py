"""Surgically cut exact jagged 3D breach openings in SM_HallGalleryWallLinings.fbx in Blender 5.3
so our real hollow wall replacements (SM_CH_WallBreach_UpperRight & UpperLeft) burst cleanly
through the native Mirror's Edge Catalyst wall linings with ZERO occlusion and ZERO color seam!

Because SM_HallGalleryWallLinings uses thin single-sided quads (X = +-18.83..18.84), we cleanly
remesh ONLY the ~14 quads overlapping the 2 breach zones into fine UV-interpolated grids, remove
all cells inside each exact jagged blast contour, and snap boundary vertices directly onto the
jagged contour. All other ~380 faces, all 7 native UE materials, UVs, and normals stay 100% intact!
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bpy
import bmesh
from mathutils import Vector
import blender_kit as bk

SRC_FBX = Path(r"E:\Capstone\Test\TimeShuttle\SourceAssets\Chapter1\CentralHall\Environment\SM_HallGalleryWallLinings.fbx")
DEST_UE_ROOT = "/Game/Environment/Chapter1/CentralHall/Props"
OUT_DIR = Path(r"e:\Capstone\Test\TimeShuttle\SourceAssets\Chapter1\CentralHall\Props\SM_CH_HallGalleryWallLinings_Breached")

SLOT_TO_UE_MAT = {
    "Joint":    "/Game/Environment/Chapter1/CentralHall/Environment/Materials/MI_HallSeam",
    "Graphite": "/Game/Environment/Chapter1/ParticleLab/Materials/MI_LabShellGraphite",
    "Alloy":    "/Game/Environment/Chapter1/ParticleLab/Materials/MI_LabShellSteel",
    "Panel":    "/Game/Environment/Chapter1/ParticleLab/Materials/MI_LabShellPanel",
    "WallCool": "/Game/Environment/Chapter1/ParticleLab/Materials/MI_LabShellShadow",
    "Seal":     "/Game/Environment/Chapter1/ParticleLab/Materials/MI_LabShellSeal",
    "Status":   "/Game/Environment/Chapter1/CentralHall/Environment/Materials/MI_HallStatusLens",
}

# Exact breach definitions in SM_HallGalleryWallLinings Blender coordinates (meters):
# Upper-Right (-X): Y_world = -410.85 -> Y_b = -9.8915, Z_world = 975 -> Z_b = +3.75
# Upper-Left  (+X): Y_world = -959.95 -> Y_b = -4.4005, Z_world = 870 -> Z_b = +2.70
HOLES = [
    {"name": "UpperRight", "side": -1, "y_c": -9.8915, "z_c": 3.75, "r_y": 1.95, "r_z": 1.85, "seed": 3.7, "flip_y": False, "margin": 1.03},
    {"name": "UpperLeft",  "side":  1, "y_c": -4.4005, "z_c": 2.70, "r_y": 1.55, "r_z": 1.65, "seed": 8.2, "flip_y": True,  "margin": 1.03},
]


def hole_radial_wave(ang, seed, margin):
    return (1.0 + 0.16 * math.sin(ang * 3.0 + seed) + 0.10 * math.cos(ang * 5.0 - seed * 0.7) + 0.06 * math.sin(ang * 7.0)) * margin


def hole_metric(y, z, h):
    dy = (y - h["y_c"]) / h["r_y"]
    if h["flip_y"]:
        dy = -dy
    dz = (z - h["z_c"]) / h["r_z"]
    ang = math.atan2(dz, dy)
    w = hole_radial_wave(ang, h["seed"], h["margin"])
    return math.hypot(dy, dz) / w


def bbox_overlaps_hole(verts, h):
    xs = [v.co.x for v in verts]
    ys = [v.co.y for v in verts]
    zs = [v.co.z for v in verts]
    if h["side"] < 0 and max(xs) > -18.2:
        return False
    if h["side"] > 0 and min(xs) < 18.2:
        return False
    pad_y = h["r_y"] * 1.45
    pad_z = h["r_z"] * 1.45
    if max(ys) < h["y_c"] - pad_y or min(ys) > h["y_c"] + pad_y:
        return False
    if max(zs) < h["z_c"] - pad_z or min(zs) > h["z_c"] + pad_z:
        return False
    return True


def cut_quad_with_hole(bm, uv_layer, face, h):
    """Replace an axis-aligned planar wall quad with a fine grid clipped cleanly outside hole h."""
    loops = list(face.loops)
    assert len(loops) == 4, f"Expected quad, got {len(loops)}-gon"
    p0, p1, p2, p3 = [l.vert.co.copy() for l in loops]
    u0, u1, u2, u3 = [l[uv_layer].uv.copy() for l in loops] if uv_layer else [Vector((0, 0))] * 4
    mat_idx = face.material_index
    orig_n = face.normal.copy()

    # Resolution proportional to quad span (~18 cm grid spacing, capped cleanly)
    span_a = (p1 - p0).length
    span_b = (p3 - p0).length
    nu = max(12, min(48, int(round(span_a / 0.18))))
    nv = max(12, min(48, int(round(span_b / 0.18))))

    def bilerp(a, b, c, d, s, t):
        return (a * (1.0 - s) + b * s) * (1.0 - t) + (d * (1.0 - s) + c * s) * t

    grid_v = [[None] * (nu + 1) for _ in range(nv + 1)]
    grid_uv = [[None] * (nu + 1) for _ in range(nv + 1)]
    in_hole = [[False] * (nu + 1) for _ in range(nv + 1)]

    for j in range(nv + 1):
        t = j / nv
        for i in range(nu + 1):
            s = i / nu
            pt = bilerp(p0, p1, p2, p3, s, t)
            uv = bilerp(u0, u1, u2, u3, s, t)
            grid_v[j][i] = bm.verts.new(pt)
            grid_uv[j][i] = uv
            in_hole[j][i] = hole_metric(pt.y, pt.z, h) < 1.0

    # Keep all cells whose center lies outside the hole; snap vertices just inside the hole onto the exact contour!
    kept_cells = []
    used_verts = set()
    for j in range(nv):
        for i in range(nu):
            c = (grid_v[j][i].co + grid_v[j][i + 1].co + grid_v[j + 1][i + 1].co + grid_v[j + 1][i].co) * 0.25
            if hole_metric(c.y, c.z, h) >= 1.0:
                kept_cells.append((j, i))
                for dj, di in ((0, 0), (0, 1), (1, 1), (1, 0)):
                    used_verts.add((j + dj, i + di))

    # Snap any used vertex that fell inside the hole radially outward onto the exact jagged contour!
    ymin = min(p0.y, p1.y, p2.y, p3.y)
    ymax = max(p0.y, p1.y, p2.y, p3.y)
    zmin = min(p0.z, p1.z, p2.z, p3.z)
    zmax = max(p0.z, p1.z, p2.z, p3.z)
    for (j, i) in used_verts:
        if in_hole[j][i]:
            v = grid_v[j][i]
            dy = (v.co.y - h["y_c"]) / h["r_y"]
            if h["flip_y"]:
                dy = -dy
            dz = (v.co.z - h["z_c"]) / h["r_z"]
            ang = math.atan2(dz, dy)
            w = hole_radial_wave(ang, h["seed"], h["margin"])
            ny = h["y_c"] + (-1.0 if h["flip_y"] else 1.0) * math.cos(ang) * h["r_y"] * w
            nz = h["z_c"] + math.sin(ang) * h["r_z"] * w
            v.co.y = max(ymin, min(ymax, ny))
            v.co.z = max(zmin, min(zmax, nz))

    created = 0
    for (j, i) in kept_cells:
        vs = (grid_v[j][i], grid_v[j][i + 1], grid_v[j + 1][i + 1], grid_v[j + 1][i])
        uvs = (grid_uv[j][i], grid_uv[j][i + 1], grid_uv[j + 1][i + 1], grid_uv[j + 1][i])
        nf = bm.faces.new(vs)
        nf.material_index = mat_idx
        if nf.normal.dot(orig_n) < 0.0:
            nf.normal_flip()
        if uv_layer:
            for l, uv in zip(nf.loops, uvs):
                l[uv_layer].uv = uv
        created += 1

    # Remove unused interior vertices
    for j in range(nv + 1):
        for i in range(nu + 1):
            if (j, i) not in used_verts:
                bm.verts.remove(grid_v[j][i])
    return created


def main():
    bk.init_scene(samples=16)
    bpy.ops.import_scene.fbx(filepath=str(SRC_FBX))
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    assert len(meshes) == 1, f"Expected 1 mesh in {SRC_FBX}, got {len(meshes)}"
    obj = meshes[0]
    obj.name = "SM_CH_HallGalleryWallLinings_Breached"

    # Apply the 0.01 FBX import scale cleanly into vertex coordinates (preserving origin at 0,0,0!)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv_layer = bm.loops.layers.uv.active
    faces_before = len(bm.faces)

    # Cut both holes cleanly
    cut_stats = {}
    for h in HOLES:
        targets = [f for f in list(bm.faces) if len(f.verts) == 4 and bbox_overlaps_hole(f.verts, h)]
        # Also remove any tiny non-quad faces strictly inside the hole
        del_small = [f for f in list(bm.faces) if len(f.verts) != 4 and bbox_overlaps_hole(f.verts, h) and hole_metric(f.calc_center_median().y, f.calc_center_median().z, h) < 1.0]
        added_total = 0
        for f in targets:
            added_total += cut_quad_with_hole(bm, uv_layer, f, h)
        bmesh.ops.delete(bm, geom=targets + del_small, context="FACES")
        cut_stats[h["name"]] = {"replaced_quads": len(targets), "removed_small": len(del_small), "new_grid_faces": added_total}

    # Verify ZERO face centers remain inside either hole!
    leftover = 0
    for f in bm.faces:
        c = f.calc_center_median()
        for h in HOLES:
            if (h["side"] < 0 and c.x < -18.2) or (h["side"] > 0 and c.x > 18.2):
                if hole_metric(c.y, c.z, h) < 0.98:
                    leftover += 1
    assert leftover == 0, f"Found {leftover} faces still inside cut holes!"

    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()

    faces_after = len(obj.data.polygons)
    print(f"BREACHED_LININGS_CUT: faces {faces_before} -> {faces_after}, stats={cut_stats}, leftover={leftover}")

    mat_spec = []
    for m in obj.data.materials:
        assert m is not None
        sname = m.name.split(".")[0]
        ue_mat = SLOT_TO_UE_MAT.get(sname)
        assert ue_mat, f"Unknown slot material {sname}"
        mat_spec.append({"slot_name": m.name, "ue_material": ue_mat})

    j = bk.export_asset_bundle(obj, [], OUT_DIR, "SM_CH_HallGalleryWallLinings_Breached", DEST_UE_ROOT, mat_spec, collision="none")
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_DIR / "SM_CH_HallGalleryWallLinings_Breached.blend"))
    print(f"BREACHED_LININGS_DONE: json={j}")


if __name__ == "__main__":
    main()
