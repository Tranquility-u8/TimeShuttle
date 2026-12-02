# AssetBridge (Blender 5.3 -> UE 5.6 Game-Ready Asset Pipeline)

Editor-only Python plugin for *Time Shuttler* focused on **reusable Game-Ready StaticMesh + PBR Texture + MaterialInstance** assets (complementing `SceneBridge`, which remains reserved for whole-level whitebox sync).

## Features
- Maintains shared PBR Master Materials:
  - `/Game/Environment/Shared/Materials/M_TS_PropMaster` (Opaque)
  - `/Game/Environment/Shared/Materials/M_TS_PropMaster_TwoSided` (Cloth / Tarps)
- Imports `BaseColor` (sRGB), `Normal` (Tangent DirectX `-Y`, `TC_NORMALMAP`), `ORM` (`R=AO, G=Roughness, B=Metallic`, `TC_MASKS` non-sRGB), and optional `Emissive`.
- Supports reusing existing project materials (`"ue_material": "/Game/..."`) per slot.
- Imports FBX via legacy FBX importer with imported normals/tangents, Lightmap UV2, and authored `UCX_` convex collision hulls under human-readable `/Game/Environment/.../Meshes/SM_*` paths.
- Supports idempotent tagged placement manifests (`place_manifest`).
