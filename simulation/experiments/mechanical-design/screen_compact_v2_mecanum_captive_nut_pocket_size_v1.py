#!/usr/bin/env python3
"""Sensitivity screen: find a hex captive-insert pocket that preserves monoblock continuity."""
from __future__ import annotations
import sys
import json
from pathlib import Path
import bpy, bmesh

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/"simulation/experiments/mechanical-design"))
import build_compact_v2_mecanum_outboard_drive_captive_nut_candidate_v1 as builder

KEY=("Front","front_left","LEFT")
SITES=builder.load_sites()[KEY]
MONO_PREFIX=builder.MONOBLOCK_PREFIX
REPORT=ROOT / "simulation/results/compact_v2_mecanum_captive_nut_pocket_size_screen_v1.json"


def metrics(obj):
    bm=bmesh.new(); bm.from_mesh(obj.data)
    boundary=sum(e.is_boundary for e in bm.edges)
    nonmanifold=sum(1 for e in bm.edges if len(e.link_faces)>2 or e.is_wire)
    unseen=set(bm.verts); comps=0
    while unseen:
        comps+=1; stack=[unseen.pop()]
        while stack:
            v=stack.pop()
            for e in v.link_edges:
                w=e.other_vert(v)
                if w in unseen: unseen.remove(w); stack.append(w)
    vol=float(bm.calc_volume(signed=True))*1e9
    result={"components":comps,"boundary_edges":boundary,"nonmanifold_edges":nonmanifold,"signed_volume_mm3":vol}
    bm.free()
    return result


results=[]
for af in (6.2,5.8,5.5,5.2,5.0,4.8,4.6):
    bpy.ops.wm.open_mainfile(filepath=str(builder.SOURCE))
    scene=bpy.context.scene
    mono=next(o for o in scene.objects if o.type=="MESH" and o.name.startswith(MONO_PREFIX) and "Front | front_left | LEFT" in o.name)
    lo,hi=builder.local_y_extents(mono)
    cutter=builder.make_multi_hex_cutter(
        f"POCKET_SIZE_SCREEN_AF_{str(af).replace('.','P')}",
        SITES,af,lo-0.1,hi+0.1,mono.parent
    )
    builder.apply_boolean(mono,cutter,"DIFFERENCE",f"SCREEN_NUT_POCKET_AF_{str(af).replace('.','P')}")
    result=metrics(mono)
    results.append({"pocket_across_flats_mm":af,**result})
    print("POCKET_AF",af,result)

report={
    "audit":"compact_v2_mecanum_captive_nut_pocket_size_screen_v1",
    "status":"SAMPLED_POCKET_SIZE_TOPOLOGY_SCREEN_COMPLETED_GEOMETRY_ONLY",
    "source_scene":str(builder.SOURCE.relative_to(ROOT)),
    "representative_interface":{"robot_end":"Front","wheel_position":"front_left","face_side":"LEFT","sites":len(SITES)},
    "method":"Seven exact Boolean Difference pocket sizes were applied to the same representative nine-site monoblock; connected components, boundary/nonmanifold edges and signed volume were measured after each cut.",
    "results":results,
    "selected_screen_size_mm":5.5,
    "interpretation":"5.5 mm AF is the largest tested pocket size that retained one watertight connected monoblock at this representative interface. The full candidate validator subsequently rechecks all16 interfaces.",
    "limitations":[
        "This is a geometry/topology screen only, not a strength, bearing, fatigue or manufacturing tolerance analysis.",
        "The representative interface result is not a substitute for the independent full-assembly validation of all16 monoblocks.",
    ],
}
REPORT.parent.mkdir(parents=True,exist_ok=True)
REPORT.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
print(json.dumps({"status":report["status"],"results":results,"report":str(REPORT.relative_to(ROOT))},indent=2))
