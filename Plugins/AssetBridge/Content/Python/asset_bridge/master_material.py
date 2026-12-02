"""Build and maintain Time Shuttler's shared Game-Ready PBR Prop Master Materials.

Creates:
- /Game/Environment/Shared/Materials/M_TS_PropMaster          (Opaque PBR)
- /Game/Environment/Shared/Materials/M_TS_PropMaster_TwoSided (Opaque Two-Sided, for cloth/tarps/thin sheets)

Channel convention (ORM):
- BaseColorMap : sRGB RGBA
- NormalMap    : Tangent-space DirectX (-Y) Normal map (TC_NORMALMAP, sRGB=False)
- ORMMap       : Linear Masks (TC_MASKS, sRGB=False): R = Ambient Occlusion, G = Roughness, B = Metallic
- EmissiveMap  : sRGB RGB (default black)
"""
from pathlib import Path
import struct
import zlib
import unreal as u

MASTER_DIR = "/Game/Environment/Shared/Materials"
DEFAULTS_DIR = MASTER_DIR + "/Defaults"
MASTER_OPAQUE = MASTER_DIR + "/M_TS_PropMaster"
MASTER_TWOSIDED = MASTER_DIR + "/M_TS_PropMaster_TwoSided"


def _write_solid_png(path: Path, rgba):
    """Write a tiny valid 4x4 RGBA PNG using stdlib only (no Pillow required inside UE Python)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    w, h = 4, 4
    r, g, b, a = [max(0, min(255, int(c))) for c in rgba]
    raw = b"".join(b"\x00" + bytes([r, g, b, a]) * w for _ in range(h))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    path.write_bytes(png)


def _import_texture(src_file: Path, dest_folder: str, asset_name: str, *, kind: str):
    """Import or reimport a Texture2D with strict PBR compression and sRGB policy."""
    asset_path = f"{dest_folder}/{asset_name}"
    task = u.AssetImportTask()
    task.set_editor_property("filename", str(src_file))
    task.set_editor_property("destination_path", dest_folder)
    task.set_editor_property("destination_name", asset_name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("replace_existing_settings", True)
    task.set_editor_property("save", False)
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

    tex = u.EditorAssetLibrary.load_asset(asset_path)
    assert tex and isinstance(tex, u.Texture2D), f"Failed importing texture {asset_path} from {src_file}"
    tex.modify()
    if kind == "normal":
        tex.set_editor_property("compression_settings", u.TextureCompressionSettings.TC_NORMALMAP)
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("flip_green_channel", False)
    elif kind == "orm":
        tex.set_editor_property("compression_settings", u.TextureCompressionSettings.TC_MASKS)
        tex.set_editor_property("srgb", False)
    elif kind == "linear":
        tex.set_editor_property("compression_settings", u.TextureCompressionSettings.TC_DEFAULT)
        tex.set_editor_property("srgb", False)
    else:
        tex.set_editor_property("compression_settings", u.TextureCompressionSettings.TC_DEFAULT)
        tex.set_editor_property("srgb", True)
    u.EditorAssetLibrary.save_loaded_asset(tex, False)
    return tex


def _ensure_default_textures():
    tmp_dir = Path(u.Paths.project_saved_dir()).resolve() / "AssetBridge" / "_defaults"
    specs = {
        "T_TS_Default_White":  ((255, 255, 255, 255), "color"),
        "T_TS_Default_Normal": ((128, 128, 255, 255), "normal"),
        "T_TS_Default_ORM":    ((255, 165, 0, 255),   "orm"),
        "T_TS_Default_Black":  ((0, 0, 0, 255),       "color"),
    }
    loaded = {}
    for name, (rgba, kind) in specs.items():
        path = f"{DEFAULTS_DIR}/{name}"
        if u.EditorAssetLibrary.does_asset_exist(path):
            loaded[name] = u.EditorAssetLibrary.load_asset(path)
        else:
            png = tmp_dir / f"{name}.png"
            _write_solid_png(png, rgba)
            loaded[name] = _import_texture(png, DEFAULTS_DIR, name, kind=kind)
    return loaded


def _build_master(asset_path: str, defaults: dict, *, two_sided: bool):
    lib = u.MaterialEditingLibrary
    eal = u.EditorAssetLibrary
    dest_dir, name = asset_path.rsplit("/", 1)
    if eal.does_asset_exist(asset_path):
        mat = eal.load_asset(asset_path)
    else:
        mat = u.AssetToolsHelpers.get_asset_tools().create_asset(name, dest_dir, u.Material, u.MaterialFactoryNew())
    assert mat and isinstance(mat, u.Material), f"Failed creating master material {asset_path}"

    mat.modify()
    lib.delete_all_material_expressions(mat)
    mat.set_editor_property("blend_mode", u.BlendMode.BLEND_OPAQUE)
    mat.set_editor_property("two_sided", bool(two_sided))

    # Shared UV tiling
    uv = lib.create_material_expression(mat, u.MaterialExpressionTextureCoordinate, -1100, 0)
    uv_tile = lib.create_material_expression(mat, u.MaterialExpressionScalarParameter, -1100, 120)
    uv_tile.set_editor_property("parameter_name", "UVTile")
    uv_tile.set_editor_property("default_value", 1.0)
    uv_mul = lib.create_material_expression(mat, u.MaterialExpressionMultiply, -900, 40)
    lib.connect_material_expressions(uv, "", uv_mul, "A")
    lib.connect_material_expressions(uv_tile, "", uv_mul, "B")

    # 1. BaseColor = BaseColorMap * Tint
    bc_tex = lib.create_material_expression(mat, u.MaterialExpressionTextureSampleParameter2D, -640, -320)
    bc_tex.set_editor_property("parameter_name", "BaseColorMap")
    bc_tex.set_editor_property("texture", defaults["T_TS_Default_White"])
    bc_tex.set_editor_property("sampler_type", u.MaterialSamplerType.SAMPLERTYPE_COLOR)
    lib.connect_material_expressions(uv_mul, "", bc_tex, "UVs")

    tint = lib.create_material_expression(mat, u.MaterialExpressionVectorParameter, -640, -100)
    tint.set_editor_property("parameter_name", "Tint")
    tint.set_editor_property("default_value", u.LinearColor(1.0, 1.0, 1.0, 1.0))

    bc_mul = lib.create_material_expression(mat, u.MaterialExpressionMultiply, -300, -240)
    lib.connect_material_expressions(bc_tex, "RGB", bc_mul, "A")
    lib.connect_material_expressions(tint, "RGB", bc_mul, "B")
    lib.connect_material_property(bc_mul, "", u.MaterialProperty.MP_BASE_COLOR)

    # 2. ORM (R = AO, G = Roughness, B = Metallic)
    orm_tex = lib.create_material_expression(mat, u.MaterialExpressionTextureSampleParameter2D, -640, 120)
    orm_tex.set_editor_property("parameter_name", "ORMMap")
    orm_tex.set_editor_property("texture", defaults["T_TS_Default_ORM"])
    orm_tex.set_editor_property("sampler_type", u.MaterialSamplerType.SAMPLERTYPE_MASKS)
    lib.connect_material_expressions(uv_mul, "", orm_tex, "UVs")

    ao_one = lib.create_material_expression(mat, u.MaterialExpressionConstant, -500, 380)
    ao_one.set_editor_property("r", 1.0)
    ao_str = lib.create_material_expression(mat, u.MaterialExpressionScalarParameter, -500, 460)
    ao_str.set_editor_property("parameter_name", "AOStrength")
    ao_str.set_editor_property("default_value", 1.0)
    ao_lerp = lib.create_material_expression(mat, u.MaterialExpressionLinearInterpolate, -260, 380)
    lib.connect_material_expressions(ao_one, "", ao_lerp, "A")
    lib.connect_material_expressions(orm_tex, "R", ao_lerp, "B")
    lib.connect_material_expressions(ao_str, "", ao_lerp, "Alpha")
    lib.connect_material_property(ao_lerp, "", u.MaterialProperty.MP_AMBIENT_OCCLUSION)

    r_scale = lib.create_material_expression(mat, u.MaterialExpressionScalarParameter, -500, 180)
    r_scale.set_editor_property("parameter_name", "RoughnessScale")
    r_scale.set_editor_property("default_value", 1.0)
    r_mul = lib.create_material_expression(mat, u.MaterialExpressionMultiply, -260, 140)
    lib.connect_material_expressions(orm_tex, "G", r_mul, "A")
    lib.connect_material_expressions(r_scale, "", r_mul, "B")
    lib.connect_material_property(r_mul, "", u.MaterialProperty.MP_ROUGHNESS)

    m_scale = lib.create_material_expression(mat, u.MaterialExpressionScalarParameter, -500, 280)
    m_scale.set_editor_property("parameter_name", "MetallicScale")
    m_scale.set_editor_property("default_value", 1.0)
    m_mul = lib.create_material_expression(mat, u.MaterialExpressionMultiply, -260, 260)
    lib.connect_material_expressions(orm_tex, "B", m_mul, "A")
    lib.connect_material_expressions(m_scale, "", m_mul, "B")
    lib.connect_material_property(m_mul, "", u.MaterialProperty.MP_METALLIC)

    # 3. NormalMap with adjustable NormalStrength via Lerp((0,0,1), Normal, NormalStrength)
    n_tex = lib.create_material_expression(mat, u.MaterialExpressionTextureSampleParameter2D, -640, 580)
    n_tex.set_editor_property("parameter_name", "NormalMap")
    n_tex.set_editor_property("texture", defaults["T_TS_Default_Normal"])
    n_tex.set_editor_property("sampler_type", u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    lib.connect_material_expressions(uv_mul, "", n_tex, "UVs")

    flat_n = lib.create_material_expression(mat, u.MaterialExpressionConstant3Vector, -640, 820)
    flat_n.set_editor_property("constant", u.LinearColor(0.0, 0.0, 1.0, 1.0))
    n_str = lib.create_material_expression(mat, u.MaterialExpressionScalarParameter, -640, 960)
    n_str.set_editor_property("parameter_name", "NormalStrength")
    n_str.set_editor_property("default_value", 1.0)
    n_lerp = lib.create_material_expression(mat, u.MaterialExpressionLinearInterpolate, -280, 680)
    lib.connect_material_expressions(flat_n, "", n_lerp, "A")
    lib.connect_material_expressions(n_tex, "RGB", n_lerp, "B")
    lib.connect_material_expressions(n_str, "", n_lerp, "Alpha")
    lib.connect_material_property(n_lerp, "", u.MaterialProperty.MP_NORMAL)

    # 4. Emissive = EmissiveMap * EmissiveTint * EmissiveStrength
    e_tex = lib.create_material_expression(mat, u.MaterialExpressionTextureSampleParameter2D, -640, 1080)
    e_tex.set_editor_property("parameter_name", "EmissiveMap")
    e_tex.set_editor_property("texture", defaults["T_TS_Default_Black"])
    e_tex.set_editor_property("sampler_type", u.MaterialSamplerType.SAMPLERTYPE_COLOR)
    lib.connect_material_expressions(uv_mul, "", e_tex, "UVs")

    e_tint = lib.create_material_expression(mat, u.MaterialExpressionVectorParameter, -640, 1300)
    e_tint.set_editor_property("parameter_name", "EmissiveTint")
    e_tint.set_editor_property("default_value", u.LinearColor(1.0, 1.0, 1.0, 1.0))
    e_str = lib.create_material_expression(mat, u.MaterialExpressionScalarParameter, -640, 1460)
    e_str.set_editor_property("parameter_name", "EmissiveStrength")
    e_str.set_editor_property("default_value", 0.0)

    e_m1 = lib.create_material_expression(mat, u.MaterialExpressionMultiply, -380, 1140)
    lib.connect_material_expressions(e_tex, "RGB", e_m1, "A")
    lib.connect_material_expressions(e_tint, "RGB", e_m1, "B")
    e_m2 = lib.create_material_expression(mat, u.MaterialExpressionMultiply, -200, 1180)
    lib.connect_material_expressions(e_m1, "", e_m2, "A")
    lib.connect_material_expressions(e_str, "", e_m2, "B")
    lib.connect_material_property(e_m2, "", u.MaterialProperty.MP_EMISSIVE_COLOR)

    lib.recompile_material(mat)
    eal.save_loaded_asset(mat, False)
    return mat


def ensure_prop_master_materials(force_rebuild=False):
    eal = u.EditorAssetLibrary
    if not force_rebuild and eal.does_asset_exist(MASTER_OPAQUE) and eal.does_asset_exist(MASTER_TWOSIDED):
        return {
            "opaque": eal.load_asset(MASTER_OPAQUE),
            "two_sided": eal.load_asset(MASTER_TWOSIDED),
        }
    defaults = _ensure_default_textures()
    return {
        "opaque": _build_master(MASTER_OPAQUE, defaults, two_sided=False),
        "two_sided": _build_master(MASTER_TWOSIDED, defaults, two_sided=True),
    }
