"""Assemble the Game-Ready Blender-to-UE Central Hall Post-Attack Disaster Version in /Game/Maps/Map_LabV39.

- Preserves /Game/Maps/Map_LabV39_rebuilded untouched as the bright intact lab backup.
- Non-destructively hides & replaces native intact upper wall panels (B_U02_wall_663 & B_EP01_wall_674)
  with TRUE 3D hollow breached wall replacements built in Blender 5.3 using native MI_LabShellPanel!
- Places all 16 Game-Ready 2K PBR Blender assets (imported via AssetBridge) across all 6 disaster zones
  with idempotent tag Chapter1CentralHallDisasterV2.
- Transitions Central Hall lighting into cinema-grade post-attack emergency mood with ONLY 2 hero
  SM_CH_WorkLight_A tripod floodlights.
"""
import json
import math
from pathlib import Path
import unreal as u

PROPS_MESH = "/Game/Environment/Chapter1/CentralHall/Props/Meshes"
PROPS_MAT  = "/Game/Environment/Chapter1/CentralHall/Props/Materials"
TAG = "Chapter1CentralHallDisasterV2"
REPORT_PATH = Path(r"e:\Capstone\Test\output\time-shuttler\hall-disaster-v2\assembly_report.json")
REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

REPLACED_NATIVE_WALLS = [
    "B_U02_wall_663",                 # Upper-Right (-X) wall -> replaced by SM_CH_WallBreach_UpperRight
    "B_EP01_wall_674",                # Upper-Left (+X) wall behind tarp -> replaced by SM_CH_WallBreach_UpperLeft
    "Art_CH1_HallGalleryWallLinings", # Inner wall cladding -> replaced by SM_CH_HallGalleryWallLinings_Breached (exact jagged cutouts!)
]


def load_mesh(name):
    p = f"{PROPS_MESH}/{name}"
    m = u.EditorAssetLibrary.load_asset(p)
    assert m, f"Missing Game-Ready mesh (run AssetBridge sync first): {p}"
    return m


def ensure_crate_variant_mi(name, tint_rgb):
    """Create lightweight MaterialInstanceConstant color variants inheriting MI_CH_SupplyCrate_A."""
    eal = u.EditorAssetLibrary
    mel = u.MaterialEditingLibrary
    parent = eal.load_asset(f"{PROPS_MAT}/MI_CH_SupplyCrate_A")
    assert parent, "Missing MI_CH_SupplyCrate_A"
    path = f"{PROPS_MAT}/{name}"
    mi = eal.load_asset(path) if eal.does_asset_exist(path) else u.AssetToolsHelpers.get_asset_tools().create_asset(
        name, PROPS_MAT, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew()
    )
    mi.modify()
    mel.set_material_instance_parent(mi, parent)
    mel.set_material_instance_vector_parameter_value(mi, "Tint", u.LinearColor(*tint_rgb, 1.0))
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi, False)
    return mi


def ensure_dark_seal_mi():
    eal = u.EditorAssetLibrary
    mel = u.MaterialEditingLibrary
    parent = eal.load_asset("/Game/Environment/Shared/Materials/M_TS_PropMaster")
    assert parent, "Missing M_TS_PropMaster"
    path = f"{PROPS_MAT}/MI_CH_BarricadeLightSeal"
    mi = eal.load_asset(path) if eal.does_asset_exist(path) else u.AssetToolsHelpers.get_asset_tools().create_asset(
        "MI_CH_BarricadeLightSeal", PROPS_MAT, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew()
    )
    mi.modify()
    mel.set_material_instance_parent(mi, parent)
    mel.set_material_instance_vector_parameter_value(mi, "Tint", u.LinearColor(0.015, 0.016, 0.018, 1.0))
    mel.set_material_instance_scalar_parameter_value(mi, "RoughnessScale", 1.5)
    mel.set_material_instance_scalar_parameter_value(mi, "MetallicScale", 0.0)
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi, False)
    return mi


def set_light_state(lookup, label, *, visible=True, intensity=None, color=None, rad=None, indirect=None):
    a = lookup.get(label)
    if not a:
        return False
    a.modify()
    for lc in a.get_components_by_class(u.LocalLightComponent):
        lc.modify()
        lc.set_visibility(bool(visible))
        lc.set_lighting_channels(True, False, False)
        if intensity is not None:
            lc.set_intensity(float(intensity))
        if color is not None:
            lc.set_light_color(u.LinearColor(*color, 1.0), False)
        if rad is not None:
            lc.set_attenuation_radius(float(rad))
        if indirect is not None:
            lc.set_editor_property("indirect_lighting_intensity", float(indirect))
    return True


def main():
    u.EditorLoadingAndSavingUtils.load_map("/Game/Maps/Map_LabV39")
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert world and world.get_name() == "Map_LabV39"
    actor_sub = u.get_editor_subsystem(u.EditorActorSubsystem)

    # Idempotency: destroy any previous V2 disaster actors cleanly
    removed_prev = 0
    for a in list(actor_sub.get_all_level_actors()):
        if u.Name(TAG) in list(a.tags):
            actor_sub.destroy_actor(a)
            removed_prev += 1

    lookup = {a.get_actor_label(): a for a in actor_sub.get_all_level_actors()}

    # Load all 15 Game-Ready Blender StaticMeshes
    M = {k: load_mesh(k) for k in [
        "SM_CH_SupplyCrate_A",
        "SM_CH_SupplyCrateOpen_A",
        "SM_CH_Jerrycan_A",
        "SM_CH_TripodTarp_A",
        "SM_CH_WorkLight_A",
        "SM_CH_Generator_A",
        "SM_CH_SandbagWall_A",
        "SM_CH_SandbagSingle_A",
        "SM_CH_CollapsedSlab_A",
        "SM_CH_CollapsedSlab_B",
        "SM_CH_SteelBeamBent_A",
        "SM_CH_RubblePile_A",
        "SM_CH_WallBreach_UpperRight",
        "SM_CH_WallBreach_UpperLeft",
        "SM_CH_HallGalleryWallLinings_Breached",
        "SM_CH_CeilingBreach_A",
        "SM_CH_OmenFlankBreach_A",
        "SM_CH_ShatteredWindow_A",
    ]}

    mi_crate_grey   = ensure_crate_variant_mi("MI_CH_SupplyCrate_Grey",   (1.12, 0.88, 1.42))
    mi_crate_orange = ensure_crate_variant_mi("MI_CH_SupplyCrate_Orange", (5.50, 0.52, 0.08))
    mi_light_seal   = ensure_dark_seal_mi()
    mi_cracked_glass = u.EditorAssetLibrary.load_asset("/Game/Environment/Chapter1/TemporalCalibration/Materials/MI_TC_StorageFrontGlassCracked")

    placed = []

    def add(label, mkey, pos, rot=(0, 0, 0), scale=(1, 1, 1), folder="Chapter1/CentralHall/Disaster", collision="BlockAll", cast_shadow=True, mat_overrides=None):
        r = u.Rotator(pitch=float(rot[0]), yaw=float(rot[1]), roll=float(rot[2]))
        a = actor_sub.spawn_actor_from_class(u.StaticMeshActor, u.Vector(*pos), r)
        a.set_actor_label(label)
        a.set_actor_scale3d(u.Vector(*scale))
        a.set_folder_path(folder)
        a.tags = [u.Name(TAG)]
        c = a.static_mesh_component
        c.modify()
        c.set_static_mesh(M[mkey])
        c.set_lighting_channels(True, False, False)
        c.set_editor_property("cast_shadow", bool(cast_shadow))
        if collision == "NoCollision":
            c.set_collision_profile_name("NoCollision")
            c.set_editor_property("can_ever_affect_navigation", False)
            a.set_actor_enable_collision(False)
        else:
            c.set_collision_profile_name(collision)
            a.set_actor_enable_collision(True)
        if mat_overrides:
            for slot_idx, mat in mat_overrides.items():
                if slot_idx < c.get_num_materials():
                    c.set_material(slot_idx, mat)
        placed.append(label)
        return a

    # =========================================================================
    # STEP 1: TRUE 3D WALL REPLACEMENTS (Hide intact wall units, swap in real hollow breached walls!)
    # =========================================================================
    replaced_walls = []
    for wlbl in REPLACED_NATIVE_WALLS:
        wa = lookup.get(wlbl)
        if wa:
            wa.modify()
            wa.set_actor_hidden_in_game(True)
            wa.set_is_temporarily_hidden_in_editor(True)
            wa.set_actor_enable_collision(False)
            for sc in wa.get_components_by_class(u.StaticMeshComponent):
                sc.modify()
                sc.set_visibility(False, True)
                sc.set_collision_profile_name("NoCollision")
            replaced_walls.append(wlbl)

    F_BR = "Chapter1/CentralHall/Disaster/Breaches"
    # Replace decorative inner wall cladding with exact 1:1 breached version (7 native UE materials intact!)
    add("Dis_HallGalleryWallLinings_Breached", "SM_CH_HallGalleryWallLinings_Breached", (0.0, -1400.0, 600.0), (0, 0, 0), (1, 1, 1), F_BR, "NoCollision", True)
    # FBX axis_forward='-Y' -> UE local +Y is the sculpted front face!
    # Upper-Right (-X = -1915, Y = -520.85, Z_min = 540.0): front (+Y) faces +X into hall -> yaw = -90
    add("Dis_WallBreach_UpperRight", "SM_CH_WallBreach_UpperRight", (-1915.0, -520.85, 540.0), (0, -90, 0), (1, 1, 1), F_BR, "BlockAll")
    # Upper-Left (+X = +1915, Y = -1084.95, Z_min = 540.0): front (+Y) faces -X into hall -> yaw = +90
    add("Dis_WallBreach_UpperLeft",  "SM_CH_WallBreach_UpperLeft",  ( 1915.0, -1084.95, 540.0),(0, 90, 0),  (1, 1, 1), F_BR, "BlockAll")

    # Catwalk debris spilled cleanly beneath the Upper-Right & Upper-Left wall breaches (tucked near wall!)
    add("Dis_Breach_UpperRightRub1", "SM_CH_RubblePile_A", (-1735.0, -420.0, 540.0),  (0, 32, 0),  (0.90, 0.72, 0.82), F_BR, "NoCollision")
    add("Dis_Breach_UpperRightRub2", "SM_CH_RubblePile_A", (-1755.0, -760.0, 540.0),  (0, -45, 0), (0.75, 0.62, 0.65), F_BR, "NoCollision")
    add("Dis_Breach_UpperRightBeam", "SM_CH_SteelBeamBent_A",(-1770.0, -470.0, 620.0),(16, 84, 22),(0.82, 0.82, 0.82), F_BR, "NoCollision")
    add("Dis_Breach_UpperLeftRub",   "SM_CH_RubblePile_A", ( 1720.0, -1520.0, 540.0), (0, 74, 0),  (0.78, 0.62, 0.65), F_BR, "NoCollision")

    # Upper-Left Ceiling Breach + Exposed Galvanized HVAC Air Duct + Hanging Slanted Ceiling Panel
    add("Dis_CeilingBreach_Main",    "SM_CH_CeilingBreach_A", (1280.0, -1040.0, 1399.0), (0, -14, 0), (1.14, 1.14, 1.10), F_BR, "NoCollision")

    # North Omen Clock Back Wall Right Flank Breach + subtle clock crack + catwalk rubble (front +Y -> South -Y via yaw=180)
    add("Dis_OmenFlankBreach",       "SM_CH_OmenFlankBreach_A", (-1185.0, 904.0, 955.0), (0, 180, 0), (1.10, 1.0, 1.10),  F_BR, "NoCollision")
    add("Dis_OmenClockCrack",        "SM_CH_ShatteredWindow_A", (-235.0, 880.0, 855.0),  (0, 180, 0), (0.22, 1.0, 0.28),  F_BR, "NoCollision", False)
    add("Dis_OmenCatwalkRubble",     "SM_CH_RubblePile_A",      (-1160.0, 805.0, 540.0), (0, 18, 0),  (0.95, 0.72, 0.78), F_BR, "NoCollision")

    # Shattered Lower-Right Observation Window H01 (exact 1:1 size on R17_Window_N-H01-VIEW!)
    h01_win = lookup.get("R17_Window_N-H01-VIEW")
    if h01_win:
        if mi_cracked_glass:
            h01_win.modify()
            for mc in h01_win.get_components_by_class(u.StaticMeshComponent):
                mc.modify()
                for i in range(mc.get_num_materials()):
                    mc.set_material(i, mi_cracked_glass)
        orig, ext = h01_win.get_actor_bounds(False)
        add("Dis_H01_ShatteredGlass", "SM_CH_ShatteredWindow_A", (orig.x + ext.x + 2.5, orig.y, orig.z), (0, -90, 0), (1.02, 1.0, 1.02), F_BR, "NoCollision", False)
    add("Dis_H01_SillRubble",        "SM_CH_RubblePile_A", (-1655.0, -1580.0, 0.0), (0, 38, 0), (0.72, 0.62, 0.55), F_BR, "NoCollision")

    # =========================================================================
    # STEP 2: LOWER-RIGHT (-X) COLLAPSED WALL RUBBLE BARRICADE
    # Seals the entire unbuilt corridor (Y in [-1070, -135], Z in [0, 495]) floor-to-soffit!
    # =========================================================================
    F_BAR = "Chapter1/CentralHall/Disaster/Barricade"
    # Solid matte-black light-blocker wall tucked behind the collapse so ZERO light leaks from unbuilt room
    add("Dis_Barricade_LightSeal", "SM_CH_CollapsedSlab_A", (-2035.0, -610.0, 0.0), (0, 90, 0), (3.5, 2.0, 2.45), F_BAR, "BlockAll", True, {0: mi_light_seal})
    # 8 Interlocking sculpted fractured wall slabs (A & B variants) wedged diagonally floor-to-soffit
    add("Dis_Barricade_Slab_01", "SM_CH_CollapsedSlab_A", (-1845.0, -880.0, 0.0),   (8,  76, -14),  (1.18, 1.15, 1.38), F_BAR, "BlockAll")
    add("Dis_Barricade_Slab_02", "SM_CH_CollapsedSlab_B", (-1830.0, -520.0, 185.0), (-12, 104, 18), (1.35, 1.25, 1.62), F_BAR, "BlockAll")
    add("Dis_Barricade_Slab_03", "SM_CH_CollapsedSlab_A", (-1715.0, -720.0, 195.0), (14, 84, -22),  (1.18, 1.15, 1.35), F_BAR, "BlockAll")
    add("Dis_Barricade_Slab_04", "SM_CH_CollapsedSlab_B", (-1650.0, -905.0, 0.0),   (-14, 62, 22),  (1.18, 1.15, 1.25), F_BAR, "BlockAll")
    add("Dis_Barricade_Slab_05", "SM_CH_CollapsedSlab_A", (-1655.0, -455.0, 0.0),   (18, 112, -16), (1.12, 1.12, 1.22), F_BAR, "BlockAll")
    add("Dis_Barricade_Slab_06", "SM_CH_CollapsedSlab_B", (-1535.0, -675.0, 0.0),   (6,  72, 48),   (1.10, 1.10, 1.12), F_BAR, "BlockAll")
    add("Dis_Barricade_Slab_07", "SM_CH_CollapsedSlab_A", (-1805.0, -235.0, 15.0),  (-8, 88, -16),  (1.16, 1.18, 2.18), F_BAR, "BlockAll")
    add("Dis_Barricade_Slab_08", "SM_CH_CollapsedSlab_B", (-1615.0, -255.0, 0.0),   (16, 120, 22),  (1.10, 1.12, 1.25), F_BAR, "BlockAll")
    add("Dis_Barricade_Slab_09", "SM_CH_CollapsedSlab_A", (-1785.0, -162.0, 20.0),  (6,  96, -12),  (1.12, 1.14, 2.10), F_BAR, "BlockAll")
    # 5 Heavy buckled structural H-beams jammed diagonally through the collapsed wall slabs
    add("Dis_Barricade_Beam_01", "SM_CH_SteelBeamBent_A", (-1635.0, -765.0, 240.0), (40, 62, 10),   (1.18, 1.15, 1.15), F_BAR, "BlockAll")
    add("Dis_Barricade_Beam_02", "SM_CH_SteelBeamBent_A", (-1670.0, -475.0, 285.0), (-42, 118, -12),(1.16, 1.15, 1.15), F_BAR, "BlockAll")
    add("Dis_Barricade_Beam_03", "SM_CH_SteelBeamBent_A", (-1525.0, -590.0, 150.0), (26, 82, 16),   (1.08, 1.08, 1.08), F_BAR, "BlockAll")
    add("Dis_Barricade_Beam_04", "SM_CH_SteelBeamBent_A", (-1735.0, -960.0, 195.0), (-32, 72, -8),  (1.06, 1.06, 1.06), F_BAR, "BlockAll")
    add("Dis_Barricade_Beam_05", "SM_CH_SteelBeamBent_A", (-1635.0, -290.0, 225.0), (34, 108, -10), (1.08, 1.08, 1.08), F_BAR, "BlockAll")
    # 5 Multi-scale concrete rubble piles spilling naturally onto the main hall floor
    add("Dis_Barricade_Rub_01",  "SM_CH_RubblePile_A", (-1485.0, -860.0, 0.0), (0, 18, 0),   (1.38, 1.38, 1.48), F_BAR, "BlockAll")
    add("Dis_Barricade_Rub_02",  "SM_CH_RubblePile_A", (-1435.0, -535.0, 0.0), (0, 112, 0),  (1.32, 1.32, 1.38), F_BAR, "BlockAll")
    add("Dis_Barricade_Rub_03",  "SM_CH_RubblePile_A", (-1305.0, -725.0, 0.0), (0, -45, 0),  (1.12, 1.12, 0.88), F_BAR, "NoCollision")
    add("Dis_Barricade_Rub_04",  "SM_CH_RubblePile_A", (-1155.0, -605.0, 0.0), (0, 64, 0),   (0.85, 0.85, 0.62), F_BAR, "NoCollision")
    add("Dis_Barricade_Rub_05",  "SM_CH_RubblePile_A", (-1505.0, -285.0, 0.0), (0, -24, 0),  (1.24, 1.24, 1.22), F_BAR, "BlockAll")

    # =========================================================================
    # STEP 3: CLOTH-SIMULATED DRAPED TRIPOD TARPS ON LEFT (+X) WALL (Upper & Lower)
    # =========================================================================
    F_TARP = "Chapter1/CentralHall/Disaster/Tarps"
    # Upper-Left catwalk: draped right in front of the real 3D wall breach B_EP01_wall_674 (keeping catwalk walkable!)
    add("Dis_Tarp_UpperLeft", "SM_CH_TripodTarp_A", (1815.0, -960.0, 540.0), (0, -90, 0), (1.06, 1.0, 1.26), F_TARP, "NoCollision")
    # Lower-Left ground floor: spans cleanly floor-to-soffit right beside intact H02 observation window
    add("Dis_Tarp_LowerLeft", "SM_CH_TripodTarp_A", (1792.0, -1085.0, 0.0),  (0, -90, 0), (1.04, 1.0, 1.46), F_TARP, "BlockAll")

    # =========================================================================
    # STEP 4: CONTINUOUS SCULPTED BURLAP SANDBAG REINFORCEMENTS
    # =========================================================================
    F_SB = "Chapter1/CentralHall/Disaster/Sandbags"
    # Left (+X) H02 window wall & tarp base (245 cm pitch for seamless heavy overlap)
    add("Dis_Sandbag_L_01",      "SM_CH_SandbagWall_A",   (1808.0, -2140.0, 0.0), (0, 90, 0),  (1.02, 1.02, 1.12), F_SB, "BlockAll")
    add("Dis_Sandbag_L_02",      "SM_CH_SandbagWall_A",   (1808.0, -1895.0, 0.0), (0, 92, 0),  (1.02, 1.02, 1.08), F_SB, "BlockAll")
    add("Dis_Sandbag_L_03",      "SM_CH_SandbagWall_A",   (1808.0, -1650.0, 0.0), (0, 89, 0),  (1.04, 1.02, 1.06), F_SB, "BlockAll")
    add("Dis_Sandbag_L_04",      "SM_CH_SandbagWall_A",   (1802.0, -1405.0, 0.0), (0, 91, 0),  (1.02, 1.02, 1.10), F_SB, "BlockAll")
    add("Dis_Sandbag_L_05",      "SM_CH_SandbagWall_A",   (1768.0, -1165.0, 0.0), (0, 82, 0),  (1.02, 1.02, 1.14), F_SB, "BlockAll")
    add("Dis_Sandbag_L_Tarp",    "SM_CH_SandbagWall_A",   (1715.0, -935.0, 0.0),  (0, 72, 0),  (0.96, 0.98, 1.05), F_SB, "BlockAll")
    add("Dis_Sandbag_L_Loose",   "SM_CH_SandbagSingle_A", (1665.0, -1960.0, 0.0), (0, 26, 0),  (1.05, 1.05, 1.05), F_SB, "NoCollision")
    # Left (+X) North staircase flank
    add("Dis_Sandbag_LStair_01", "SM_CH_SandbagWall_A",   (1320.0, -210.0, 0.0),  (0, 6, 0),   (1.02, 1.02, 1.08), F_SB, "BlockAll")
    add("Dis_Sandbag_LStair_02", "SM_CH_SandbagWall_A",   (1080.0, -195.0, 0.0),  (0, -3, 0),  (1.02, 1.02, 1.04), F_SB, "BlockAll")
    add("Dis_Sandbag_LStair_03", "SM_CH_SandbagWall_A",   (855.0,  -190.0, 0.0),  (0, 4, 0),   (0.96, 0.98, 1.00), F_SB, "BlockAll")
    # Right (-X) shattered H01 window wall connecting smoothly to collapsed rubble
    add("Dis_Sandbag_R_01",      "SM_CH_SandbagWall_A",   (-1808.0, -2120.0, 0.0),(0, -90, 0), (1.02, 1.02, 1.12), F_SB, "BlockAll")
    add("Dis_Sandbag_R_02",      "SM_CH_SandbagWall_A",   (-1808.0, -1875.0, 0.0),(0, -92, 0), (1.02, 1.02, 1.08), F_SB, "BlockAll")
    add("Dis_Sandbag_R_03",      "SM_CH_SandbagWall_A",   (-1808.0, -1630.0, 0.0),(0, -89, 0), (1.04, 1.02, 1.06), F_SB, "BlockAll")
    add("Dis_Sandbag_R_04",      "SM_CH_SandbagWall_A",   (-1798.0, -1385.0, 0.0),(0, -88, 0), (1.02, 1.02, 1.08), F_SB, "BlockAll")
    add("Dis_Sandbag_R_05",      "SM_CH_SandbagWall_A",   (-1755.0, -1150.0, 0.0),(0, -76, 0), (0.98, 1.00, 1.04), F_SB, "BlockAll")
    add("Dis_Sandbag_R_Loose1",  "SM_CH_SandbagSingle_A", (-1650.0, -1815.0, 0.0),(0, -34, 0), (1.05, 1.05, 1.05), F_SB, "NoCollision")
    add("Dis_Sandbag_R_Loose2",  "SM_CH_SandbagSingle_A", (-1618.0, -1680.0, 0.0),(0, 18, 0),  (1.05, 1.05, 1.05), F_SB, "NoCollision")
    # Right (-X) North staircase flank
    add("Dis_Sandbag_RStair_01", "SM_CH_SandbagWall_A",   (-855.0,  -190.0, 0.0), (0, -4, 0),  (0.96, 0.98, 1.00), F_SB, "BlockAll")
    add("Dis_Sandbag_RStair_02", "SM_CH_SandbagWall_A",   (-1080.0, -195.0, 0.0), (0, 3, 0),   (1.02, 1.02, 1.04), F_SB, "BlockAll")
    add("Dis_Sandbag_RStair_03", "SM_CH_SandbagWall_A",   (-1320.0, -210.0, 0.0), (0, -6, 0),  (1.02, 1.02, 1.08), F_SB, "BlockAll")

    # =========================================================================
    # STEP 5: TWO TACTICAL FLOOR SUPPLY CLUSTERS + PORTABLE GENERATOR (Clear Center Lane X in [-480, +480])
    # =========================================================================
    F_SUP = "Chapter1/CentralHall/Disaster/Supplies"
    # 5a. Foreground-Left (+X) Emergency Supply Cluster
    add("Dis_Sup_L_CrateOlive1", "SM_CH_SupplyCrate_A",     (765.0, -1310.0, 0.0),  (0, 18, 0),   (1.08, 1.08, 1.08), F_SUP, "BlockAll")
    add("Dis_Sup_L_CrateOlive2", "SM_CH_SupplyCrate_A",     (760.0, -1314.0, 49.5), (0, 25, 0),   (0.92, 0.92, 0.92), F_SUP, "BlockAll")
    add("Dis_Sup_L_CrateGrey",   "SM_CH_SupplyCrate_A",     (895.0, -1385.0, 0.0),  (0, -16, 0),  (1.02, 1.02, 1.02), F_SUP, "BlockAll", True, {0: mi_crate_grey})
    add("Dis_Sup_L_CrateOpen",   "SM_CH_SupplyCrateOpen_A", (715.0, -1465.0, 0.0),  (0, 156, 0),  (1.10, 1.10, 1.10), F_SUP, "BlockAll")
    add("Dis_Sup_L_CrateSmall",  "SM_CH_SupplyCrate_A",     (605.0, -1410.0, 0.0),  (0, 40, 0),   (0.64, 0.64, 0.62), F_SUP, "BlockAll", True, {0: mi_crate_orange})
    add("Dis_Sup_L_Can1",        "SM_CH_Jerrycan_A",        (595.0, -1295.0, 0.0),  (0, 14, 0),   (1.10, 1.10, 1.10), F_SUP, "BlockAll")
    add("Dis_Sup_L_Can2",        "SM_CH_Jerrycan_A",        (560.0, -1335.0, 0.0),  (0, 56, 0),   (1.10, 1.10, 1.10), F_SUP, "BlockAll")
    add("Dis_Sup_L_Can3",        "SM_CH_Jerrycan_A",        (975.0, -1468.0, 0.0),  (0, -32, 0),  (1.10, 1.10, 1.10), F_SUP, "BlockAll")

    # 5b. Foreground-Right (-X) Emergency Supply & Portable Generator Hub
    add("Dis_Sup_R_CrateOrange", "SM_CH_SupplyCrate_A",     (-805.0, -1360.0, 0.0), (0, -18, 0),  (1.08, 1.08, 1.08), F_SUP, "BlockAll", True, {0: mi_crate_orange})
    add("Dis_Sup_R_CrateGrey",   "SM_CH_SupplyCrate_A",     (-800.0, -1356.0, 49.5),(0, -10, 0),  (0.90, 0.90, 0.90), F_SUP, "BlockAll", True, {0: mi_crate_grey})
    add("Dis_Sup_R_CrateOlive",  "SM_CH_SupplyCrate_A",     (-670.0, -1300.0, 0.0), (0, 22, 0),   (1.04, 1.04, 1.04), F_SUP, "BlockAll")
    add("Dis_Sup_R_CrateOpen",   "SM_CH_SupplyCrateOpen_A", (-665.0, -1465.0, 0.0), (0, -152, 0), (1.12, 1.12, 1.12), F_SUP, "BlockAll")
    add("Dis_Sup_R_MedBox",      "SM_CH_SupplyCrate_A",     (-860.0, -1505.0, 0.0), (0, -30, 0),  (0.66, 0.64, 0.66), F_SUP, "BlockAll", True, {0: mi_crate_orange})
    add("Dis_Sup_R_Can1",        "SM_CH_Jerrycan_A",        (-555.0, -1390.0, 0.0), (0, -18, 0),  (1.10, 1.10, 1.10), F_SUP, "BlockAll")
    add("Dis_Sup_R_Can2",        "SM_CH_Jerrycan_A",        (-588.0, -1322.0, 0.0), (0, 34, 0),   (1.10, 1.10, 1.10), F_SUP, "BlockAll")
    add("Dis_Sup_R_Generator",   "SM_CH_Generator_A",       (-1020.0, -1535.0, 0.0),(0, 142, 0),  (1.18, 1.18, 1.18), F_SUP, "BlockAll")

    # =========================================================================
    # STEP 6: CINEMA-GRADE POST-ATTACK EMERGENCY LIGHTING + ONLY THE 2 HERO TRIPOD WORK LIGHTS
    # =========================================================================
    F_LGT = "Chapter1/CentralHall/Disaster/Lighting"
    cool_emergency = (0.76, 0.86, 1.0)

    # Knock out 3 damaged overhead beam strips (above upper-left ceiling breach, upper-right wall breach, south-mid)
    set_light_state(lookup, "CH_Light_Beam1_04", visible=False)
    set_light_state(lookup, "CH_Light_Beam1_01", visible=False)
    set_light_state(lookup, "CH_Light_Beam2_03", visible=False)
    # Dim remaining 5 beam strips to sculptural cool emergency power with rich Lumen bounce
    set_light_state(lookup, "CH_Light_Beam1_02", visible=True, intensity=96000.0, color=cool_emergency, indirect=2.70)
    set_light_state(lookup, "CH_Light_Beam1_03", visible=True, intensity=90000.0, color=cool_emergency, indirect=2.70)
    set_light_state(lookup, "CH_Light_Beam2_01", visible=True, intensity=74000.0, color=cool_emergency, indirect=2.50)
    set_light_state(lookup, "CH_Light_Beam2_02", visible=True, intensity=86000.0, color=cool_emergency, indirect=2.60)
    set_light_state(lookup, "CH_Light_Beam2_04", visible=True, intensity=70000.0, color=cool_emergency, indirect=2.50)

    # North Omen Beam: West (-X) fixture near Omen breach is tilted & dimmed!
    set_light_state(lookup, "CH_Light_OmenBeam_West",  visible=True, intensity=38000.0, color=(0.84, 0.88, 0.96), indirect=2.10)
    set_light_state(lookup, "CH_Light_OmenBeam_East",  visible=True, intensity=68000.0, color=(0.94, 0.90, 0.84), indirect=2.20)
    set_light_state(lookup, "CH_Light_StairBeam_West", visible=True, intensity=52000.0, color=(0.86, 0.88, 0.94), indirect=2.00)
    set_light_state(lookup, "CH_Light_StairBeam_East", visible=True, intensity=58000.0, color=(0.92, 0.89, 0.84), indirect=2.05)
    dmg_fix = lookup.get("Art_CH_OmenBeamFixture_OmenWest")
    if dmg_fix:
        dmg_fix.modify()
        dmg_fix.set_actor_rotation(u.Rotator(pitch=4.0, yaw=0.0, roll=11.0), True)
        dmg_fix.set_actor_location(u.Vector(-620.0, 405.0, 1329.0), False, True)

    # Under-catwalk strips: kill damaged zones (West_03 above rubble barricade, East_03 above lower tarp) & dim rest
    set_light_state(lookup, "CH_Light_LowerWalk_West_03", visible=False)
    set_light_state(lookup, "CH_Light_LowerWalk_East_03", visible=False)
    for side in ("West", "East"):
        for idx in (1, 2, 4):
            set_light_state(lookup, f"CH_Light_LowerWalk_{side}_{idx:02d}", visible=True, intensity=12000.0, color=(0.84, 0.86, 0.92), indirect=1.60)

    # Dim side corridors & create unmistakable H02 (intact cool clinical) vs H01 (dim shattered) window contrast!
    for lbl in (
        "LabV39_Light_LowerGallery_-24_-6", "LabV39_Light_LowerGallery_-24_9", "LabV39_Light_LowerGallery_-24_24",
        "LabV39_Light_LowerGallery_24_-6",  "LabV39_Light_LowerGallery_24_9",  "LabV39_Light_LowerGallery_24_24",
    ):
        set_light_state(lookup, lbl, visible=True, intensity=5000.0)
    set_light_state(lookup, "LabR17_Light_H01_0_0", visible=True, intensity=5200.0,  color=(0.74, 0.84, 1.0))
    set_light_state(lookup, "LabR17_Light_H02_0_0", visible=True, intensity=28000.0, color=(0.84, 0.92, 1.0))

    # Emphasize built-in crimson alarm light on upper-left (+X) door & warm C0 lintel
    set_light_state(lookup, "Art_CH1_HallLight_S4_Signal", visible=True, intensity=30000.0, color=(1.0, 0.08, 0.02), rad=880.0)
    set_light_state(lookup, "Art_CH1_HallLight_C0_Lintel", visible=True, intensity=26000.0)

    # Cool skylight/plenum spill emerging from the Upper-Left Ceiling Breach onto the HVAC duct & hanging slab
    breach_sp = actor_sub.spawn_actor_from_class(
        u.SpotLight,
        u.Vector(1320.0, -1040.0, 1365.0),
        u.MathLibrary.find_look_at_rotation(u.Vector(1320.0, -1040.0, 1365.0), u.Vector(1640.0, -1020.0, 720.0)),
    )
    breach_sp.set_actor_label("Dis_CeilingBreach_EmergencySpill")
    breach_sp.set_folder_path(F_LGT)
    breach_sp.tags = [u.Name(TAG)]
    bsc = breach_sp.spot_light_component
    bsc.modify()
    bsc.set_mobility(u.ComponentMobility.MOVABLE)
    bsc.set_lighting_channels(True, False, False)
    bsc.set_intensity_units(u.LightUnits.LUMENS)
    bsc.set_intensity(95000.0)
    bsc.set_light_color(u.LinearColor(0.66, 0.82, 1.0, 1.0), False)
    bsc.set_attenuation_radius(1750.0)
    bsc.set_inner_cone_angle(38.0)
    bsc.set_outer_cone_angle(78.0)
    bsc.set_source_radius(32.0)
    bsc.set_cast_shadows(True)
    bsc.set_editor_property("indirect_lighting_intensity", 2.4)

    # Gentle plenum rim fill grazing the exposed galvanized HVAC duct & hanging ceiling slab
    ceil_rim = actor_sub.spawn_actor_from_class(u.PointLight, u.Vector(1320.0, -1040.0, 1185.0), u.Rotator(0, 0, 0))
    ceil_rim.set_actor_label("Dis_CeilingBreach_RimFill")
    ceil_rim.set_folder_path(F_LGT)
    ceil_rim.tags = [u.Name(TAG)]
    crc = ceil_rim.point_light_component
    crc.modify()
    crc.set_mobility(u.ComponentMobility.MOVABLE)
    crc.set_lighting_channels(True, False, False)
    crc.set_intensity_units(u.LightUnits.LUMENS)
    crc.set_intensity(36000.0)
    crc.set_light_color(u.LinearColor(0.70, 0.84, 1.0, 1.0), False)
    crc.set_attenuation_radius(920.0)
    crc.set_source_radius(28.0)
    crc.set_cast_shadows(True)
    crc.set_editor_property("indirect_lighting_intensity", 1.8)

    # Subtle interior wall-cavity rim glow inside Upper-Right hollow breach so exposed H-studs & rebar pop cleanly
    ur_cav = actor_sub.spawn_actor_from_class(u.PointLight, u.Vector(-1945.0, -410.0, 975.0), u.Rotator(0, 0, 0))
    ur_cav.set_actor_label("Dis_UpperRightBreach_CavityGlow")
    ur_cav.set_folder_path(F_LGT)
    ur_cav.tags = [u.Name(TAG)]
    urc = ur_cav.point_light_component
    urc.modify()
    urc.set_mobility(u.ComponentMobility.MOVABLE)
    urc.set_lighting_channels(True, False, False)
    urc.set_intensity_units(u.LightUnits.LUMENS)
    urc.set_intensity(42000.0)
    urc.set_light_color(u.LinearColor(0.64, 0.80, 1.0, 1.0), False)
    urc.set_attenuation_radius(760.0)
    urc.set_source_radius(28.0)
    urc.set_cast_shadows(True)
    urc.set_editor_property("indirect_lighting_intensity", 1.8)

    # Place ONLY the 2 Hero Portable Tripod Work Lights (SM_CH_WorkLight_A + Shadow-Casting SpotLight + Head Glow)
    work_lights_cfg = [
        {
            "name": "LeftRepair",
            "pos": (1185.0, -495.0, 0.0),
            "target": (1060.0, -1300.0, 130.0),
            "spot_lumens": 140000.0,
            "fill_lumens": 44000.0,
            "outer_cone": 82.0,
        },
        {
            "name": "RightGenerator",
            "pos": (-1135.0, -1635.0, 0.0),
            "target": (-1360.0, -760.0, 210.0),
            "spot_lumens": 152000.0,
            "fill_lumens": 48000.0,
            "outer_cone": 82.0,
        },
    ]
    warm_work = (1.0, 0.76, 0.44)
    for cfg in work_lights_cfg:
        px, py, pz = cfg["pos"]
        tx, ty, tz = cfg["target"]
        aim_rot = u.MathLibrary.find_look_at_rotation(u.Vector(px, py, 178.0), u.Vector(tx, ty, tz))
        add(f"Dis_WorkLightMesh_{cfg['name']}", "SM_CH_WorkLight_A", (px, py, pz), (0.0, aim_rot.yaw, 0.0), (1.02, 1.02, 1.02), F_LGT, "BlockAll")

        rad_yaw = math.radians(aim_rot.yaw)
        lx = px + math.cos(rad_yaw) * 18.0
        ly = py + math.sin(rad_yaw) * 18.0
        lz = 182.0

        sp = actor_sub.spawn_actor_from_class(u.SpotLight, u.Vector(lx, ly, lz), aim_rot)
        sp.set_actor_label(f"Dis_WorkLightSpot_{cfg['name']}")
        sp.set_folder_path(F_LGT)
        sp.tags = [u.Name(TAG)]
        sc = sp.spot_light_component
        sc.modify()
        sc.set_mobility(u.ComponentMobility.MOVABLE)
        sc.set_lighting_channels(True, False, False)
        sc.set_intensity_units(u.LightUnits.LUMENS)
        sc.set_intensity(float(cfg["spot_lumens"]))
        sc.set_light_color(u.LinearColor(*warm_work, 1.0), False)
        sc.set_attenuation_radius(1950.0)
        sc.set_inner_cone_angle(30.0)
        sc.set_outer_cone_angle(float(cfg["outer_cone"]))
        sc.set_source_radius(14.0)
        sc.set_cast_shadows(True)
        sc.set_editor_property("indirect_lighting_intensity", 2.1)

        pt = actor_sub.spawn_actor_from_class(u.PointLight, u.Vector(lx, ly, lz - 6.0), u.Rotator(0, 0, 0))
        pt.set_actor_label(f"Dis_WorkLightGlow_{cfg['name']}")
        pt.set_folder_path(F_LGT)
        pt.tags = [u.Name(TAG)]
        pc = pt.point_light_component
        pc.modify()
        pc.set_mobility(u.ComponentMobility.MOVABLE)
        pc.set_lighting_channels(True, False, False)
        pc.set_intensity_units(u.LightUnits.LUMENS)
        pc.set_intensity(float(cfg["fill_lumens"]))
        pc.set_light_color(u.LinearColor(*warm_work, 1.0), False)
        pc.set_attenuation_radius(980.0)
        pc.set_source_radius(18.0)
        pc.set_cast_shadows(True)
        pc.set_editor_property("indirect_lighting_intensity", 1.6)

    saved = bool(u.EditorLoadingAndSavingUtils.save_current_level())
    report = {
        "removed_prev": removed_prev,
        "replaced_native_walls": replaced_walls,
        "placed_mesh_actors": len(placed),
        "saved_map": saved,
    }
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    u.log("HALL_DISASTER_V2_ASSEMBLED: " + json.dumps(report))


if __name__ == "__main__":
    main()
