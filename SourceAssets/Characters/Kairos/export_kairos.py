"""Export a rigged, unanimated Kairos FBX from Blender. See README.md."""
import array
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
from io_scene_fbx import data_types, encode_bin, parse_fbx
from mathutils import Matrix
import numpy as np


BASE = Path(__file__).resolve().parent
SLOTS = ("Head", "Trousers", "Hair", "Coat", "Trim", "Lenses")
MORPHS = {f"{stem}_{side}" for stem in (
    "Blink", "Sleeve_Abduct", "Sleeve_Flex", "Sleeve_Reach"
) for side in ("l", "r")}


def require(condition, message):
    if not condition:
        raise RuntimeError("Kairos | " + message)


def reset_pose(mesh, rig):
    rig.animation_data_clear()
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    keys = mesh.data.shape_keys
    keys.animation_data_clear()
    for key in keys.key_blocks:
        key.value = 0.0
    bpy.context.view_layer.update()


def check_skin(mesh, rig):
    deform = {b.name for b in rig.data.bones if b.use_deform}
    finger_bones = {f"{finger}_{joint:02d}_{side}" for side in ("l", "r")
                    for finger in ("thumb", "index", "middle", "ring", "pinky")
                    for joint in range(1, 4)}
    arm_bones = {f"{part}_{side}" for side in ("l", "r")
                 for part in ("upperarm", "lowerarm", "lowerarm_twist_01", "hand")}
    required = arm_bones | finger_bones
    require(required <= deform, f"Missing deform bones: {sorted(required - deform)}")
    groups = {g.index: g.name for g in mesh.vertex_groups if g.name in deform}
    used = set()
    for vertex in mesh.data.vertices:
        total = 0.0
        for item in vertex.groups:
            if item.group in groups and item.weight > 0:
                total += item.weight
                used.add(groups[item.group])
        require(abs(total - 1.0) < 0.001,
                f"Normalise bone weights on vertex {vertex.index} (total {total:.5f})")
    require(required <= used, f"Unweighted arm or finger bones: {sorted(required - used)}")


def prepare_character():
    bpy.ops.wm.open_mainfile(filepath=str(BASE / "Kairos.blend"))
    mesh = bpy.data.objects["SK_Kairos"]
    rig = mesh.parent
    require(rig and rig.type == "ARMATURE" and len(rig.data.bones) == 67,
            "Check the armature and its 67 bones")
    require([m.name for m in mesh.data.materials] == ["M_KAI_" + s for s in SLOTS],
            "Restore the six material slots in the order in README.md")
    keys = mesh.data.shape_keys
    require(keys and MORPHS <= set(keys.key_blocks.keys()), "Missing blink or sleeve shapes")
    for group in list(mesh.vertex_groups):
        if group.name.startswith("Edit."):
            mesh.vertex_groups.remove(group)
    check_skin(mesh, rig)

    # Convert metres to centimetres in the in-memory copy, including all
    # shape keys. UE expects a unit-scale root and strips Blender's Armature.
    reset_pose(mesh, rig)
    rig.name = "Armature"
    require(rig.name == "Armature", "An unrelated object is already named Armature")
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 0.01
    scale = Matrix.Scale(100.0, 4)
    rig.data.transform(scale)
    mesh.data.transform(scale, shape_keys=True)

    # Invalidate both pose caches. An old metre-scale pose gives the FBX
    # clusters and the bind pose different matrices even in a static export.
    rig.data.pose_position = "REST"
    rig.data.update_tag()
    rig.update_tag(refresh={"OBJECT", "DATA"})
    scene.frame_set(2)
    bpy.context.view_layer.update()
    rig.data.pose_position = "POSE"
    reset_pose(mesh, rig)
    scene.frame_set(1)
    bpy.context.view_layer.update()
    error = max((b.head - b.bone.head_local).length for b in rig.pose.bones)
    require(error < 0.001, f"Bind pose mismatch of {error} cm")
    bpy.ops.object.select_all(action="DESELECT")
    mesh.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig


class Matrix64:
    """Invert FBX skin cluster matrices at the same precision as the bind pose."""

    def __init__(self, value):
        self.value = np.asarray(value, dtype=np.float64)

    def transposed(self):
        return self.value.T

    def inverted_safe(self):
        return Matrix64(np.linalg.inv(self.value))

    def __matmul__(self, other):
        return Matrix64(self.value @ np.asarray(other, dtype=np.float64))


def rigid(matrix):
    # Remove tiny shear on near-vertical axes before FBX TRS decomposition.
    result = np.array(matrix, dtype=np.float64, copy=True)
    rotation = result[:3, :3]
    u, scale, v = np.linalg.svd(rotation)
    require(np.allclose(scale, 1, atol=0.00001) and np.linalg.det(rotation) > 0,
            "Check rig and mesh transforms. Expected unit scale and no mirroring.")
    result[:3, :3] = u @ v
    return result


def export_rig(path):
    # Blender 5.3 adds a redundant mesh-only bind pose for a mesh with
    # shape keys. Some FBX importers pick that pose instead of the full
    # skeleton. Override only this batch process and restore hooks on exit.
    from io_scene_fbx import export_fbx_bin as exporter
    original = exporter.fbx_data_bindpose_element
    counts = [0, 0]

    def one_pose(root, obj, data, scene_data, *args, **kwargs):
        if not args and kwargs.get("arm_obj") is None:
            counts[0] += 1
            return None
        counts[1] += 1
        to_array = exporter.matrix4_to_array
        exporter.matrix4_to_array = lambda m: tuple(rigid(m).T.ravel())
        try:
            base, bind = original(root, obj, data, scene_data, *args, **kwargs)
        finally:
            exporter.matrix4_to_array = to_array
        return rigid(base), {bone: Matrix64(rigid(m)) for bone, m in bind.items()}

    exporter.fbx_data_bindpose_element = one_pose
    try:
        result = bpy.ops.export_scene.fbx(
            filepath=str(path), use_selection=True, object_types={"MESH", "ARMATURE"},
            global_scale=1.0, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
            use_space_transform=True, bake_space_transform=False, axis_forward="-Z", axis_up="Y",
            use_mesh_modifiers=False, mesh_smooth_type="FACE", use_tspace=True,
            add_leaf_bones=False, use_armature_deform_only=True, primary_bone_axis="Y",
            secondary_bone_axis="X", armature_nodetype="NULL", use_custom_props=False,
            bake_anim=False, path_mode="RELATIVE", embed_textures=False,
        )
    finally:
        exporter.fbx_data_bindpose_element = original
    require("FINISHED" in result and counts[1] == 1 and counts[0] in (0, 1),
            f"Unexpected FBX export or bind pose counts {counts}")


def portable(value):
    if not isinstance(value, bytes):
        return value
    name = value.replace(b"\\", b"/")
    if name == b"/foobar.fbx":  # Blender's document placeholder
        return value
    if b":/" in name or name.startswith((b"../", b"Textures/", b"/")):
        filename = name.split(b"/")[-1]
        if filename.endswith(b".blend"):
            return b"Kairos.blend"
        require(filename.startswith(b"T_KAI_"), f"Unexpected embedded path {name!r}")
        return b"Textures/" + filename
    return value


# Preserve FBX scalar and array types when normalizing file references.
TYPES = ("BOOL", "CHAR", "INT8", "INT16", "INT32", "INT64", "FLOAT32", "FLOAT64",
         "BYTES", "STRING", "INT32_ARRAY", "INT64_ARRAY", "FLOAT32_ARRAY",
         "FLOAT64_ARRAY", "BOOL_ARRAY", "BYTE_ARRAY")
WRITERS = {
    getattr(data_types, t): getattr(encode_bin.FBXElem, "add_" + t.lower()) for t in TYPES
}


def copy_tree(node):
    output = encode_bin.FBXElem(node.id)
    for kind, value in zip(node.props_type, node.props):
        WRITERS[kind](output, portable(value) if kind == data_types.STRING else value)
    output.elems.extend(copy_tree(child) for child in node.elems)
    return output


def check_tree(source, output):
    require(source.id == output.id and source.props_type == output.props_type
            and len(source.elems) == len(output.elems), f"Changed FBX node {source.id}")
    for kind, original, written in zip(source.props_type, source.props, output.props):
        if isinstance(original, array.array):
            equal = original.tobytes() == written.tobytes()
        elif kind == data_types.STRING:
            equal = portable(original) == written
        else:
            equal = original == written
        require(equal, f"Changed FBX property in {source.id}")
    for a, b in zip(source.elems, output.elems):
        check_tree(a, b)


def main():
    require(bpy.app.background and "--" in sys.argv,
            "Run in a separate background Blender process. See README.md.")
    args = sys.argv[sys.argv.index("--") + 1:]
    require(len(args) == 1, "Pass one staging directory after --")
    folder = Path(args[0]).resolve()
    destination = folder / "SKM_Kairos.fbx"
    require(folder != BASE and not destination.exists(), "Choose a fresh export directory")
    folder.mkdir(exist_ok=True, parents=True)
    prepare_character()
    with TemporaryDirectory(dir=folder) as temporary:
        path = Path(temporary) / destination.name
        export_rig(path)
        root, version = parse_fbx.parse(str(path))
        with encode_bin.FBXElem.enable_multithreading_cm():
            tree = copy_tree(root)
        encode_bin.write(str(path), tree, version)
        verified, written_version = parse_fbx.parse(str(path))
        require(written_version == version, "FBX version changed")
        check_tree(root, verified)
        require(not destination.exists(), "Export destination already exists")
        path.rename(destination)
    print("Kairos mesh exported", destination)


if __name__ == "__main__":
    main()
