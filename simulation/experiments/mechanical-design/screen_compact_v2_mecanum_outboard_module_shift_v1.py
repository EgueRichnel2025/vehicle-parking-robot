"""Test a reversible, in-memory outboard shift of the eight Mecanum corner modules.

This is a diagnostic packaging experiment only. It opens the welded-base proxy
scene, translates each DRIVE_CORNER_ROOT outward in Y, then rechecks all 72
through-pins and all 144 rejected annular seat envelopes against their matched
closed base solids. No .blend file is saved or modified.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
from typing import Any

import bpy

ROOT = Path.cwd()
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_through_pin_carrier_welded_base_solids_candidate_v1.blend"
PIN_REPORT = ROOT / "simulation/results/compact_v2_mecanum_through_pin_carrier_screen_v1.json"
SEAT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_coaxial_retainer_seat_carrier_screen_v1.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_outboard_module_shift_screen_v1.json"
DOC = ROOT / "docs/mechanical/compact-v2-mecanum-outboard-module-shift-screen-v1.md"
SHIFT_MM = 6.5
THRESHOLD_MM3 = 1e-4


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def base_for_pin(pin: str) -> str:
    _kind, platform, wheel, _index = pin.split(" | ")
    suffix = "00" if wheel.endswith("left") else "03"
    return f"{platform}_Compact_v2_Base_{suffix}"


def mesh_object(name: str, vertices: list[tuple[float, float, float]], faces: list[tuple[int, ...]]) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name + "_MESH")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def main() -> None:
    for p in (SCENE, PIN_REPORT, SEAT_REPORT):
        if not p.is_file():
            raise FileNotFoundError(p)
    scene_hash_before = sha256(SCENE)
    pin_data = json.loads(PIN_REPORT.read_text())
    seat_data = json.loads(SEAT_REPORT.read_text())

    spec = importlib.util.spec_from_file_location(
        "closed_base_builder",
        ROOT / "simulation/experiments/mechanical-design/build_compact_v2_mecanum_closed_base_solids_candidate_v1.py",
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot load closed-base Boolean helper")
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)

    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    bpy.context.view_layer.update()

    root_names = sorted({row["root"] for row in pin_data["shaft_records"]})
    root_records = []
    for root_name in root_names:
        root = bpy.data.objects.get(root_name)
        if root is None or root.type != "EMPTY":
            raise RuntimeError(f"Missing corner root {root_name}")
        side = "left" if "Y+1" in next((c.name for c in root.users_collection), "") else None
        # Wheel naming is the robust side classifier (root index varies by platform).
        matching = [r for r in pin_data["shaft_records"] if r["root"] == root_name]
        wheels = {r["source_pin"].split(" | ")[2] for r in matching}
        if len(wheels) != 1:
            raise RuntimeError(f"Root maps to multiple wheel sides: {root_name}: {wheels}")
        wheel = next(iter(wheels))
        sign = 1.0 if wheel.endswith("left") else -1.0
        before = [round(x, 9) for x in root.matrix_world.translation]
        root.location.y += sign * SHIFT_MM * 0.001
        root_records.append({"root": root_name, "wheel": wheel, "outboard_y_direction": "positive" if sign > 0 else "negative",
                             "shift_mm": SHIFT_MM * sign, "world_translation_before_m": before,
                             "mesh_children": sum(1 for c in root.children_recursive if c.type == "MESH" and not c.hide_render)})
    bpy.context.view_layer.update()

    shaft_results = []
    for index, shaft in enumerate(pin_data["shaft_records"], 1):
        suffix = shaft["source_pin"].split(" | ", 1)[1]
        obj = bpy.data.objects.get("MECANUM_AXLE_THROUGH_PIN_SCREEN_V1 | " + suffix)
        base = bpy.data.objects.get(base_for_pin(shaft["source_pin"]))
        if obj is None or base is None:
            raise RuntimeError(f"Missing shaft/base for {shaft['source_pin']}")
        result = helper.boolean_intersection_volume_mm3(obj, base)
        shaft_results.append({"pin": shaft["source_pin"], "base": base.name, "result": result})
        if index % 18 == 0:
            print(f"SHIFT SHAFT PROGRESS {index}/72", flush=True)

    shaft_positive = [r for r in shaft_results if r["result"].get("intersection_volume_mm3", 0.0) > THRESHOLD_MM3]
    shaft_errors = [r for r in shaft_results if r["result"].get("classification") == "EXACT_BOOLEAN_ERROR"]

    shaft_by_pin = {r["source_pin"]: r for r in pin_data["shaft_records"]}
    seat_results = []
    for index, end in enumerate(seat_data["per_pin_end_seat_records"], 1):
        shaft = shaft_by_pin[end["pin"]]
        sign = 1.0 if end["pin"].split(" | ")[2].endswith("left") else -1.0
        vertices, faces = helper.build_seat_pad_world_mesh(end, shaft)
        vertices = [(x, y + sign * SHIFT_MM * 0.001, z) for x, y, z in vertices]
        pad = mesh_object(f"SHIFTED_SEAT_DIAGNOSTIC_{index:03d}", vertices, faces)
        base = bpy.data.objects.get(base_for_pin(end["pin"]))
        if base is None:
            raise RuntimeError(f"Missing base for seat {end['pin']}")
        pad_mesh = pad.data
        try:
            result = helper.boolean_intersection_volume_mm3(pad, base)
        finally:
            bpy.data.objects.remove(pad, do_unlink=True)
            if pad_mesh.users == 0:
                bpy.data.meshes.remove(pad_mesh)
        seat_results.append({"pin": end["pin"], "end": end["end"], "base": base.name, "result": result})
        if index % 36 == 0:
            print(f"SHIFT SEAT PROGRESS {index}/144", flush=True)

    seat_positive = [r for r in seat_results if r["result"].get("intersection_volume_mm3", 0.0) > THRESHOLD_MM3]
    seat_errors = [r for r in seat_results if r["result"].get("classification") == "EXACT_BOOLEAN_ERROR"]
    scene_hash_after = sha256(SCENE)

    summary = {
        "audit": "compact_v2_mecanum_outboard_module_shift_screen_v1", "date": "2026-12-30",
        "status": "OUTBOARD_SHIFT_EXACT_BASE_CHECK_COMPLETE_GLOBAL_MODULE_PACKAGING_NOT_YET_CLEARED",
        "source_scene": str(SCENE.relative_to(ROOT)), "source_scene_sha256_before": scene_hash_before,
        "source_scene_sha256_after": scene_hash_after, "source_scene_unchanged": scene_hash_before == scene_hash_after,
        "shift_definition": {"moved_objects": "eight DRIVE_CORNER_ROOT empties and all descendants in memory only",
                              "translation": "outboard along world Y; left modules +6.5 mm, right modules -6.5 mm",
                              "shift_mm_per_side": SHIFT_MM, "not_saved_to_blend": True},
        "root_records": root_records,
        "counts": {"shafts_audited": len(shaft_results), "shaft_base_positive_intersections_after_shift": len(shaft_positive),
                   "shaft_base_boolean_errors": len(shaft_errors),
                   "shaft_base_intersection_volume_after_shift_mm3": round(sum(r["result"].get("intersection_volume_mm3", 0.0) for r in shaft_positive), 9),
                   "seat_sites_audited": len(seat_results), "seat_base_positive_intersections_after_shift": len(seat_positive),
                   "seat_base_boolean_errors": len(seat_errors),
                   "seat_base_intersection_volume_after_shift_mm3": round(sum(r["result"].get("intersection_volume_mm3", 0.0) for r in seat_positive), 9)},
        "shaft_positive_intersections": shaft_positive, "seat_positive_intersections": seat_positive,
        "shaft_records": shaft_results, "seat_records": seat_results,
        "decision": {"all_72_shaft_base_intersections_removed": len(shaft_positive) == 0 and len(shaft_errors) == 0,
                     "all_144_seat_base_intersections_removed": len(seat_positive) == 0 and len(seat_errors) == 0,
                     "global_module_obstacle_screen_complete": False, "wheel_track_and_contact_targets_revalidated": False,
                     "load_path_or_retention_validated": False, "structural_or_manufacturing_release": False,
                     "next_gate": "Check the translated full module envelopes against all fixed vehicle geometry, then quantify track/contact-target changes. Keep the shift as an unapproved packaging hypothesis until those checks and load-path evidence pass."},
        "limitations": [
            "This is an in-memory translation of eight parent roots; the source .blend file was not saved or changed.",
            "The test only measures through-pin shafts and the rejected V1 annular pad envelopes against matching welded base proxies.",
            "It does not yet test every descendant of the shifted wheel modules against every fixed vehicle part.",
            "A 6.5 mm translation is a geometric test value derived from a conservative shaft AABB separation screen; it is not an approved tolerance or a final design dimension.",
            "No wheel track, contact patch, suspension/steering, roller kinematics, load, stress, FEA, fatigue, manufacturing or physical tests are validated.",
            "The annular seat pad remains rejected diagnostic geometry; no retainer standard, shaft groove or thread is selected.",
        ],
    }
    OUTPUT.write_text(json.dumps(summary, indent=2) + "\n")
    DOC.write_text(render_doc(summary))
    print("SHIFT STATUS", summary["status"])
    print("COUNTS", summary["counts"])
    print("ROOTS", [(r["root"], r["shift_mm"], r["mesh_children"]) for r in root_records])
    print("SCENE_UNCHANGED", summary["source_scene_unchanged"])


def render_doc(data: dict[str, Any]) -> str:
    c = data["counts"]
    lines = ["# Compact V2 Mecanum outboard module shift screen — v1", "", "## Diagnostic result", "",
             f"An in-memory **{data['shift_definition']['shift_mm_per_side']:.1f} mm outboard shift per side** was applied to all eight `DRIVE_CORNER_ROOT` hierarchies.", "",
             f"- Through-pin/base positive intersections remaining: **{c['shaft_base_positive_intersections_after_shift']} / 72** (Boolean errors: {c['shaft_base_boolean_errors']}).",
             f"- Rejected annular seat/base positive intersections remaining: **{c['seat_base_positive_intersections_after_shift']} / 144** (Boolean errors: {c['seat_base_boolean_errors']}).", "",
             "This is only a matched-base clearance experiment. It does not yet establish full vehicle packaging clearance or approve the shifted module locations.", "",
             "## Root translations", "", "| Corner root | Direction | Shift (mm) | Descendant mesh count |", "|---|---|---:|---:|"]
    for r in data["root_records"]:
        lines.append(f"| `{r['root']}` | {r['outboard_y_direction']} | {r['shift_mm']:+.1f} | {r['mesh_children']} |")
    lines += ["", "## Next gate", "", data["decision"]["next_gate"], "", "## Limitations", ""]
    lines.extend(f"- {x}" for x in data["limitations"])
    lines += ["", "## Machine-readable evidence", "", f"`{OUTPUT.relative_to(ROOT)}`", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    main()
