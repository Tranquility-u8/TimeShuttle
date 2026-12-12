"""Read-only Map_LabV39 editor check. Run via Execute Python Script after the level finishes loading.
Compare the real LOD0 lens geometry to its light. A reimport that reorders triangles needs review.
"""
from pathlib import Path
import json
import math
import runpy
import unreal as ue

here = Path(__file__).resolve().parent
layout = runpy.run_path(str(here / "fixture_layout.py"))
dot, unit = layout["dot"], layout["unit"]


def degrees(a, b, axis=False):
    d = dot(unit(a), unit(b))
    return math.degrees(math.acos(max(-1, min(1, abs(d) if axis else d))))


def measure(actor, light, spec, face_ref, sections):
    material, triangles = face_ref
    key = (spec["model"], material)
    if key not in sections:
        matches = [(component, slot)
                   for component in actor.get_components_by_class(ue.StaticMeshComponent) if component.static_mesh
                   for slot, mat in enumerate(component.get_materials()) if mat and mat.get_name() == material]
        if len(matches) != 1:
            raise ValueError(f"{len(matches)} matching slots for {material}")
        component, slot = matches[0]
        data = ue.ProceduralMeshLibrary.get_section_from_static_mesh(component.static_mesh, 0, slot)
        sections[key] = (component.get_world_transform(), data)
    transform, (points, indices, normals, _, _) = sections[key]
    # Read the same diffuser triangles even if a lamp has rotated away from them.
    verts, normal_errors = [], []
    axis = light.get_forward_vector().to_tuple()
    right = light.get_right_vector().to_tuple()
    for tri in triangles:
        ids = [indices[3 * tri + k] for k in range(3)]
        verts.extend(ue.MathLibrary.transform_location(transform, points[i]).to_tuple() for i in ids)
        vectors = [ue.MathLibrary.transform_direction(transform, normals[i]).to_tuple() for i in ids]
        normal_errors.append(degrees(axis, [sum(col) for col in zip(*vectors)]))
    center = tuple((min(col) + max(col)) * .5 for col in zip(*verts))
    gap = math.dist(spec["position"], spec["lens"])
    expected = layout["add"](center, axis, gap)
    size_error = 0.0
    if spec["size"]:
        size_error = max(abs(light.get_editor_property(k) - dim)
                         for k, dim in zip(("source_width", "source_height"), spec["size"]))
    return dict(center_cm=math.dist(expected, light.get_world_location().to_tuple()),
                normal_deg=max(normal_errors), width_deg=degrees(right, spec["axis"], True),
                size_cm=size_error)


def verify():
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    if world.get_path_name() != "/Game/Maps/Map_LabV39.Map_LabV39" or ue.get_editor_subsystem(ue.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("Open Map_LabV39 outside PIE and wait for level loading to finish.")
    faces = json.loads((here / "fixture_faces.json").read_text(encoding="utf-8"))
    lookup = {}
    for actor in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
        lookup.setdefault(actor.get_actor_label(), []).append(actor)
    def only(label):
        if len(lookup.get(label, [])) != 1:
            raise ValueError(f"Missing or duplicated actor {label}")
        return lookup[label][0]

    rows, issues, sections = {}, {}, {}
    for label, spec in layout["layout"].items():
        try:
            light = only(label).get_component_by_class(ue.LocalLightComponent)
            row = rows[label] = measure(only(spec["model"]), light, spec, faces[label], sections)
            if row["normal_deg"] > 1 or row["width_deg"] > 1 or row["center_cm"] > 1 or row["size_cm"] > .1:
                issues[label] = {k: round(v, 3) for k, v in row.items()}
        except Exception as exc:
            issues[label] = str(exc)
    for label, issue in issues.items():
        ue.log_warning(f'{label} / {layout["layout"][label]["model"]}  {issue}')
    ue.log(f'Chapter 1 fixtures: {len(rows)} measured, {len(issues)} to review.')
    return dict(results=rows, issues=issues)


if __name__ == "__main__":
    verify()
