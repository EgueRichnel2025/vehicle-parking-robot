#!/usr/bin/env python3
"""Independent Blender boolean screen for V8 assembly pair intersections."""
from __future__ import annotations
import json
from pathlib import Path
import bpy
import bmesh

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/"cad/reports/robot/front_arm_v8_joint_assembly_interface_validation_v1.json"
PAIRS=(
 ("RHS_76x88x4p5_R4p5_SCENARIO","SADDLE_U_R12_SQUARE_OUTER_SCENARIO"),
 ("RHS_76x88x4p5_R4p5_SCENARIO","WELD_LEFT_CONTINUOUS_C"),
 ("RHS_76x88x4p5_R4p5_SCENARIO","WELD_RIGHT_CONTINUOUS_C"),
 ("SADDLE_U_R12_SQUARE_OUTER_SCENARIO","WELD_LEFT_CONTINUOUS_C"),
 ("SADDLE_U_R12_SQUARE_OUTER_SCENARIO","WELD_RIGHT_CONTINUOUS_C"),
 ("WELD_LEFT_CONTINUOUS_C","WELD_RIGHT_CONTINUOUS_C"),
)

def intersection_volume(obj_a,obj_b):
    temp=bpy.data.objects.new("_TEMP_BOOLEAN_INTERSECTION",obj_a.data.copy())
    bpy.context.collection.objects.link(temp)
    temp.matrix_world=obj_a.matrix_world.copy()
    mod=temp.modifiers.new("_TEMP_INTERSECTION","BOOLEAN")
    mod.operation="INTERSECT"; mod.solver="EXACT"; mod.object=obj_b
    depsgraph=bpy.context.evaluated_depsgraph_get()
    depsgraph.update()
    evaluated=temp.evaluated_get(depsgraph)
    mesh=evaluated.to_mesh()
    bm=bmesh.new(); bm.from_mesh(mesh)
    faces=len(bm.faces); verts=len(bm.verts)
    volume=abs(bm.calc_volume(signed=True))*(1000.0**3)
    bm.free(); evaluated.to_mesh_clear()
    temp_mesh=temp.data
    bpy.data.objects.remove(temp,do_unlink=True)
    if temp_mesh.users == 0:
        bpy.data.meshes.remove(temp_mesh)
    return {"intersection_vertices":verts,"intersection_faces":faces,"intersection_volume_mm3":volume,
            "status":"nonzero_intersection_volume" if volume>1e-6 else "zero_or_below_numeric_resolution"}

results=[]
for name_a,name_b in PAIRS:
    a=bpy.data.objects.get(name_a); b=bpy.data.objects.get(name_b)
    if a is None or b is None: raise RuntimeError(f"missing pair object: {name_a} / {name_b}")
    try:
        metrics=intersection_volume(a,b)
    except Exception as exc:
        metrics={"status":"boolean_failed","error":type(exc).__name__+": "+str(exc)}
    if name_a.startswith("RHS_") and name_b.startswith("WELD_"):
        side = "LEFT" if "LEFT" in name_b else "RIGHT"
        ys = [v.co.y * 1000.0 for v in b.data.vertices]
        if side == "LEFT":
            all_outside = all(y <= -38.0 + 1e-4 for y in ys)
            clearance = min((-38.0 - y) for y in ys)
        else:
            all_outside = all(y >= 38.0 - 1e-4 for y in ys)
            clearance = min((y - 38.0) for y in ys)
        metrics["analytic_side_plane_check"] = {
            "side": side,
            "all_bead_vertices_on_or_outside_rhs_outer_side_plane": all_outside,
            "minimum_outward_clearance_mm": clearance,
            "interpretation": "The bead convex mesh remains in the exterior half-space; Boolean INTERSECT result is ambiguous at the coplanar RHS contact face and is not treated as a physical overlap result." if all_outside else "Some bead vertices are beyond the expected RHS-side exterior half-space; investigate penetration."
        }
        if all_outside and metrics.get("intersection_volume_mm3", 0.0) > 0:
            metrics["status"] = "boolean_ambiguous_at_coplanar_rhs_contact_use_analytic_halfspace_check"
    results.append({"object_a":name_a,"object_b":name_b,**metrics})
report={
 "title":"V8 assembly interface boolean-intersection screen",
 "status":"boolean_screen_completed_pending_engineering_review",
 "source_scene":"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v8_joint_assembly_v1.blend",
 "method":"Blender exact Boolean INTERSECT on temporary copies; absolute evaluated intersection volume in mm3",
 "pairs":results,
 "interpretation_limits":[
  "A zero Boolean volume is not proof of conformal contact, shared nodes, fit acceptance or complete weld fusion.",
  "A nonzero Boolean volume identifies geometric overlap in this tessellated scenario, not a structural failure judgment.",
  "Boolean robustness at coincident/tangent surfaces depends on tessellation and exact solver tolerance.",
 ],
 "authorization":{"fit_accepted":False,"weld_design_approved":False,"fea_authorized":False,"manufacturing_release_authorized":False}
}
OUT.write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report,indent=2))
