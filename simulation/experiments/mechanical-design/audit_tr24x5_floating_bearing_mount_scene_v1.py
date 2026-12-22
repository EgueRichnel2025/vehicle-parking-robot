#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Extract the actual cross-shaft bearing-seat envelope from the V3 Blender scene.

Run with Blender in background mode. This is read-only: it does not save or
modify the source .blend file.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
BLEND = ROOT / "cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v3/tr24x5_dual_support_module_v3.blend"
OUT = ROOT / "simulation/results/tr24x5_floating_bearing_mount_v1"
OUTPUT = OUT / "v3_crossshaft_scene_geometry_v1.json"

if bpy.data.filepath != str(BLEND):
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))


def bounds(obj):
    bpy.context.view_layer.update()
    corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    lo = [min(v[i] for v in corners) for i in range(3)]
    hi = [max(v[i] for v in corners) for i in range(3)]
    return {
        "minimum_mm": lo,
        "maximum_mm": hi,
        "dimensions_mm": [hi[i] - lo[i] for i in range(3)],
        "centre_mm": [(hi[i] + lo[i]) / 2.0 for i in range(3)],
    }


names = [
    "Cross shaft | main bar Ø18 x 516.5 V3 extended for bevel pinions",
    "Cross shaft | journal Ø20 at X-420",
    "Cross shaft | journal Ø20 at X-250",
    "Cross shaft | journal Ø20 at X-236",
    "Cross shaft | journal Ø20 at X-20",
    "Cross shaft | NU204 shaft shoulder Ø28 X-430",
    "Cross shaft | NU204 shaft shoulder Ø28 X-10",
    "Cross shaft | NU204 spacer sleeve OD25 X-410",
    "Cross shaft | NU204 spacer sleeve OD25 X+0",
    "Cross shaft | left bevel pinion end retainer X-476.75",
    "Cross shaft | right bevel pinion end retainer X+36.75",
    "Cross shaft | left SKF NU 204 ECP floating bearing | inner ring/race F26.5",
    "Cross shaft | left SKF NU 204 ECP floating bearing | outer ring/race",
    "Cross shaft | right SKF NU 204 ECP floating bearing | inner ring/race F26.5",
    "Cross shaft | right SKF NU 204 ECP floating bearing | outer ring/race",
    "Cross shaft | left SKF NU 204 ECP floating bearing | split housing envelope",
    "Cross shaft | right SKF NU 204 ECP floating bearing | split housing envelope",
]

objects = {}
missing = []
for name in names:
    obj = bpy.data.objects.get(name)
    if obj is None:
        missing.append(name)
        continue
    objects[name] = {
        "object_type": obj.type,
        "mesh_is_separate_object": obj.type == "MESH",
        "bounds": bounds(obj),
        "modifier_names": [m.name for m in obj.modifiers],
    }

def x_interval(name):
    b = objects[name]["bounds"]
    return [b["minimum_mm"][0], b["maximum_mm"][0]]

journal_left = "Cross shaft | journal Ø20 at X-420"
journal_right = "Cross shaft | journal Ø20 at X-20"
shoulder_left = "Cross shaft | NU204 shaft shoulder Ø28 X-430"
shoulder_right = "Cross shaft | NU204 shaft shoulder Ø28 X-10"
spacer_left = "Cross shaft | NU204 spacer sleeve OD25 X-410"
spacer_right = "Cross shaft | NU204 spacer sleeve OD25 X+0"

gaps = {}
if not missing:
    jl, jr = x_interval(journal_left), x_interval(journal_right)
    sl, sr = x_interval(shoulder_left), x_interval(shoulder_right)
    pl, pr = x_interval(spacer_left), x_interval(spacer_right)
    gaps = {
        "left_shoulder_to_journal_gap_mm": jl[0] - sl[1],
        "left_journal_to_spacer_gap_mm": pl[0] - jl[1],
        "right_journal_to_shoulder_gap_mm": sr[0] - jr[1],
        "right_shoulder_to_spacer_gap_mm": pr[0] - sr[1],
    }

payload = {
    "study": "tr24x5_floating_bearing_mount_scene_geometry_v1",
    "source_blend": str(BLEND.relative_to(ROOT)),
    "source_scene_not_modified": True,
    "objects": objects,
    "missing_objects": missing,
    "axial_gaps_mm": gaps,
    "interpretation": [
        "The Ø20 journal cylinders are separate Blender mesh objects concentric with the Ø18 through-bar; the model does not specify whether the physical shaft is one-piece stepped stock or a joined sleeve construction.",
        "The Ø20 journal nominal diameter and 14 mm modelled width match the nominal bore and width of the candidate bearings, but the journal fit tolerance, form, finish and material are not specified.",
        "The Ø28 shoulder objects and OD25 spacer objects are separate geometry. Positive axial gaps must not be treated as a clamped bearing-ring retention detail.",
        "The split housing objects are envelopes, not released machined housings with a defined axial sliding seat, split-line stiffness, cover clearances or fit.",
    ],
}
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print("scene audit:", OUTPUT)
print("missing objects:", len(missing))
print("axial gaps:", json.dumps(gaps))
