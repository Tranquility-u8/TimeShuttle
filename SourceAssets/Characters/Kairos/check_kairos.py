"""Check Kairos after an Unreal 5.6 FBX reimport. Never saves packages."""
from pathlib import Path
import sys

import unreal as ue


FOLDER = "/Game/Characters/Kairos"
SLOTS = ("Head", "Trousers", "Hair", "Coat", "Trim", "Lenses")
MORPHS = {f"{stem}_{side}" for stem in (
    "Blink", "Sleeve_Abduct", "Sleeve_Flex", "Sleeve_Reach"
) for side in ("l", "r")}
CLOTH_SECTIONS = (3, 4)


def require(condition, message):
    if not condition:
        raise RuntimeError("Kairos | " + message)


def check_mesh(mesh, *, player, expected_source):
    require(isinstance(mesh, ue.SkeletalMesh), "Missing skeletal mesh")
    name = mesh.get_name()
    skeleton = ue.load_asset(FOLDER + "/SK_Kairos")
    require(skeleton and mesh.get_editor_property("skeleton") == skeleton,
            f"{name} must use SK_Kairos")
    data = mesh.get_editor_property("asset_import_data")
    file = Path(data.get_first_filename()).resolve()
    require(file.is_file() and file == expected_source.resolve(),
            f"{name} has a different reimport source: {file}")
    component = ue.SkeletalMeshComponent()
    component.set_skeletal_mesh_asset(mesh)
    require(component.get_num_bones() == 67, f"{name} bone count changed")
    bones = {str(component.get_bone_name(i)) for i in range(67)}
    required = {"root", "pelvis", "head", "hand_l", "hand_r",
                "lowerarm_l", "lowerarm_r", "lowerarm_twist_01_l", "lowerarm_twist_01_r"}
    required.update(f"{finger}_{index:02d}_{side}"
                    for finger in ("thumb", "index", "middle", "ring", "pinky")
                    for index in range(1, 4) for side in ("l", "r"))
    require(required <= bones, f"{name} missing bones: {sorted(required - bones)}")
    for side in ("l", "r"):
        for finger in ("thumb", "index", "middle", "ring", "pinky"):
            parent = f"hand_{side}"
            for i in range(1, 4):
                joint = f"{finger}_{i:02d}_{side}"
                require(str(component.get_parent_bone(joint)) == parent,
                        f"{joint} must be a child of {parent}")
                parent = joint
    targets = {x.get_name() for x in mesh.get_editor_property("morph_targets")}
    require(MORPHS <= targets, f"{name} missing shape keys: {sorted(MORPHS - targets)}")

    materials = mesh.get_editor_property("materials")
    require(len(materials) == len(SLOTS), f"{name} material count changed")
    for index, (slot, material) in enumerate(zip(SLOTS, materials)):
        expected = ue.load_asset(f"{FOLDER}/Materials/M_Kairos_{slot}")
        require(str(material.material_slot_name) == "M_KAI_" + slot
                and expected and material.material_interface == expected,
                f"{name} material mismatch in slot {index} ({slot})")
        if player and index in CLOTH_SECTIONS:
            require(expected.get_editor_property("used_with_clothing"),
                    f"Enable Used with Clothing on {expected.get_name()}")

    sections = ue.get_editor_subsystem(ue.SkeletalMeshEditorSubsystem).get_num_sections(mesh, 0)
    require(sections == len(SLOTS), f"{name} LOD 0 has {sections} sections")
    cloth = mesh.get_editor_property("mesh_clothing_assets")
    if player:
        require(len(cloth) == 2, "Missing coat or edging data. Restore the mesh before saving.")
        physics = ue.load_asset(FOLDER + "/PHYS_KairosCoat")
        require(physics and all(c.get_editor_property("physics_asset") == physics for c in cloth),
                "Both cloth assets must use PHYS_KairosCoat")
    else:
        require(not cloth, "Unexpected cloth simulation on the menu mesh")
    ue.log(f"Kairos | {name} skeleton, fingers, shape keys and materials OK")


def check_cloth(player, *, refresh=False):
    def active():
        return tuple(i for i in range(len(SLOTS)) if player.is_section_using_cloth(i))

    sections = active()
    if refresh and sections != CLOTH_SECTIONS:
        # Interchange may restore the clothing objects but leave the render
        # sections stale. Reapply the unchanged build settings to refresh LOD 0.
        build = ue.SkeletalMeshEditorSubsystem
        settings = build.get_lod_build_settings(player, 0)
        build.set_lod_build_settings(player, 0, settings)
        sections = active()
    require(sections == CLOTH_SECTIONS,
            f"Active cloth sections {sections}, expected (3, 4). See README.md before saving.")
    ue.log("Kairos | Coat and Trim use cloth on the render mesh")


def check_retarget():
    asset = ue.load_asset("/Game/Animations/Kairos/RTG_MannyToKairos")
    require(asset, "Missing Chapter 1 retargeter")
    rig = ue.IKRetargeterController.get_controller(asset)
    expected = [("Track finger joints and palm anchors", 32),
                ("Fit left palm", 1), ("Fit right palm", 1),
                ("Follow wrist positions", 2), ("Restore forearm offsets", 2)]
    operations = {str(rig.get_op_name(i)): i for i in range(rig.get_num_retarget_ops())}
    previous = -1
    for name, count in expected:
        index = operations.get(name, -1)
        require(index > previous and rig.get_retarget_op_enabled(index),
                f"Check the name, order and enabled state of {name}")
        settings = rig.get_op_controller(index).get_settings()
        require(len(settings.get_editor_property("bones_to_pin")) == count,
                f"Check bone pins on {name}")
        previous = index
    ue.log("Kairos | Chapter 1 hand and cuff retarget operations OK")


def main():
    require(not ue.get_editor_subsystem(ue.LevelEditorSubsystem).is_in_play_in_editor(),
            "Stop PIE before checking imported assets")
    source = Path(__file__).resolve().with_name("SKM_Kairos.fbx")
    menu = ue.load_asset(FOLDER + "/SKM_Kairos")
    player = ue.load_asset(FOLDER + "/SKM_KairosPlayer")
    check_mesh(menu, player=False, expected_source=source)
    check_mesh(player, player=True, expected_source=source)
    check_retarget()
    check_cloth(player, refresh="--refresh-cloth" in sys.argv[1:])
    ue.log("Kairos | Checks passed. No packages saved.")


if __name__ == "__main__":
    main()
