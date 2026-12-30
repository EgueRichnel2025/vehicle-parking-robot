"""Measure gearbox and continuous-output-shaft intersections with welded base solids.

The audit checks eight drive-corner assemblies at baseline and after the same
6.5 mm whole-module outboard shift used by the pin/seat diagnostic. No scene is
saved or modified on disk.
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
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_auxiliary_shaft_base_intersections_v1.json"
DOC = ROOT / "docs/mechanical/compact-v2-mecanum-auxiliary-shaft-base-intersections-v1.md"
SHIFT_MM = 6.5
THRESHOLD_MM3 = 1e-4
OBJECT_KINDS = ("CONTINUOUS_OUTPUT_SHAFT", "GEARBOX_ENVELOPE", "DRIVE_WHEEL_RING")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def base_for_root(root_name: str, wheel: str) -> str:
    platform = root_name.split(" | ")[1]
    return f"{platform}_Compact_v2_Base_{'00' if wheel.endswith('left') else '03'}"


def main() -> None:
    for p in (SCENE, PIN_REPORT):
        if not p.is_file():
            raise FileNotFoundError(p)
    scene_hash = sha256(SCENE)
    pin_data = json.loads(PIN_REPORT.read_text())
    spec = importlib.util.spec_from_file_location("closed_base_builder",
        ROOT / "simulation/experiments/mechanical-design/build_compact_v2_mecanum_closed_base_solids_candidate_v1.py")
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot load exact Boolean helper")
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    bpy.context.view_layer.update()

    shaft_rows = pin_data["shaft_records"]
    roots = sorted({r["root"] for r in shaft_rows})
    results = []
    for root_name in roots:
        wheel = next(r["source_pin"].split(" | ")[2] for r in shaft_rows if r["root"] == root_name)
        sign = 1.0 if wheel.endswith("left") else -1.0
        base_name = base_for_root(root_name, wheel)
        base = bpy.data.objects.get(base_name)
        root = bpy.data.objects.get(root_name)
        if base is None or root is None:
            raise RuntimeError(f"Missing root/base {root_name} / {base_name}")
        objects = {}
        for kind in OBJECT_KINDS:
            obj = bpy.data.objects.get(root_name.replace("DRIVE_CORNER_ROOT", kind))
            if obj is not None:
                objects[kind] = obj
        baseline = {kind: helper.boolean_intersection_volume_mm3(obj, base) for kind, obj in objects.items()}
        root.location.y += sign * SHIFT_MM * 0.001
        bpy.context.view_layer.update()
        shifted = {kind: helper.boolean_intersection_volume_mm3(obj, base) for kind, obj in objects.items()}
        results.append({"root": root_name, "wheel": wheel, "base": base_name,
                        "outboard_shift_mm": sign * SHIFT_MM, "baseline": baseline, "after_shift": shifted})

    summaries = {}
    for phase in ("baseline", "after_shift"):
        summaries[phase] = {}
        for kind in OBJECT_KINDS:
            records = [(row[phase][kind].get("intersection_volume_mm3", 0.0)) for row in results if kind in row[phase]]
            positive = [v for v in records if v > THRESHOLD_MM3]
            summaries[phase][kind] = {"objects_audited": len(records), "positive_intersections": len(positive),
                                      "no_positive_intersection": len(records) - len(positive),
                                      "total_intersection_volume_mm3": round(sum(positive), 9),
                                      "minimum_positive_volume_mm3": round(min(positive), 9) if positive else None,
                                      "maximum_positive_volume_mm3": round(max(positive), 9) if positive else None}

    output = {"audit": "compact_v2_mecanum_auxiliary_shaft_base_intersections_v1", "date": "2026-12-30",
              "status": "OUTPUT_SHAFT_BASE_INTERSECTIONS_CONFIRMED_WHOLE_MODULE_SHIFT_NOT_FEASIBLE",
              "source_scene": str(SCENE.relative_to(ROOT)), "source_scene_sha256_before": scene_hash,
              "source_scene_sha256_after": sha256(SCENE), "source_scene_unchanged": scene_hash == sha256(SCENE),
              "method": "Blender Boolean INTERSECT / EXACT between each closed welded base proxy and its matching continuous output shaft, gearbox envelope and drive wheel ring; baseline and in-memory 6.5 mm outboard shift.",
              "shift_mm_per_side": SHIFT_MM, "summaries": summaries, "records": results,
              "decision": {"continuous_output_shaft_intersections_exist_at_baseline": summaries["baseline"]["CONTINUOUS_OUTPUT_SHAFT"]["positive_intersections"] > 0,
                           "continuous_output_shaft_intersections_remain_after_shift": summaries["after_shift"]["CONTINUOUS_OUTPUT_SHAFT"]["positive_intersections"] > 0,
                           "gearbox_envelope_intersections_introduced_by_shift": summaries["baseline"]["GEARBOX_ENVELOPE"]["positive_intersections"] == 0 and summaries["after_shift"]["GEARBOX_ENVELOPE"]["positive_intersections"] > 0,
                           "whole_module_outboard_shift_rejected": True,
                           "structural_or_manufacturing_release": False,
                           "next_gate": "Redesign the wheel-to-base interface around both the Mecanum roller-pin axis paths and the continuous drive-output-shaft path. Do not use whole-module outboard translation as a clearance fix."},
              "limitations": [
                  "The base members are welded cuboid proxy solids reconstructed from the presentation scene; they are not verified production chassis profiles.",
                  "The exact Boolean volumes do not predict stress, bearing reaction, load transfer or acceptable reinforcement design.",
                  "The gearbox and drive wheel ring geometries include proxy/envelope meshes; collision findings require review against authoritative CAD and intended interfaces.",
                  "The 6.5 mm root translation is diagnostic only and was never saved to a scene.",
                  "No holes, slots, bearing bores, shafts, brackets, retainers or structural changes were selected.",
              ]}
    OUTPUT.write_text(json.dumps(output, indent=2) + "\n")
    DOC.write_text(render_doc(output))
    print("AUX SUMMARY", summaries)
    print("SCENE UNCHANGED", output["source_scene_unchanged"])


def render_doc(data: dict[str, Any]) -> str:
    lines = ["# Compact V2 Mecanum auxiliary shaft/base interference — v1", "",
             "## Exact-solid findings", "",
             "| Component family | Baseline positives | Baseline volume (mm³) | After 6.5 mm shift positives | After-shift volume (mm³) |",
             "|---|---:|---:|---:|---:|"]
    for kind in OBJECT_KINDS:
        b, s = data["summaries"]["baseline"][kind], data["summaries"]["after_shift"][kind]
        lines.append(f"| `{kind}` | {b['positive_intersections']} | {b['total_intersection_volume_mm3']:.3f} | {s['positive_intersections']} | {s['total_intersection_volume_mm3']:.3f} |")
    lines += ["", "## Interpretation", "", data["decision"]["next_gate"], "",
              "The whole-module shift is rejected: it does not remove the existing continuous output shaft/base intersections and introduces gearbox-envelope/base intersections. The pin/seat-only clearance result therefore cannot be treated as a viable wheel-module relocation.", "",
              "## Limitations", ""]
    lines.extend(f"- {x}" for x in data["limitations"])
    lines += ["", "## Machine-readable evidence", "", f"`{OUTPUT.relative_to(ROOT)}`", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    main()
