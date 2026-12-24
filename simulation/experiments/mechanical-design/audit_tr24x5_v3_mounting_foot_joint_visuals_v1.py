#!/usr/bin/env python3
"""Audit whether V3 bearing-foot and fastener visuals encode actual joint geometry."""
from __future__ import annotations
import argparse, ast, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
SOURCE=ROOT/"cad/robot/builders/build_tr24x5_shaft_bearing_detail_v1.py"
DEFAULT=ROOT/"simulation/results/tr24x5_v3_mounting_foot_joint_visual_audit_v1/tr24x5_v3_mounting_foot_joint_visual_audit_v1.json"

def function_node(tree,name):
    for node in tree.body:
        if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)) and node.name==name:
            return node
    raise ValueError("Missing source function: "+name)

def call_names(node):
    out=[]
    for x in ast.walk(node):
        if isinstance(x,ast.Call):
            f=x.func
            if isinstance(f,ast.Attribute): out.append(f.attr)
            elif isinstance(f,ast.Name): out.append(f.id)
    return out

def build():
    source=SOURCE.read_text()
    lines=source.splitlines()
    tree=ast.parse(source)
    box=function_node(tree,"box")
    cylinder=function_node(tree,"cylinder")
    bearing=function_node(tree,"bearing")
    paired=function_node(tree,"paired_bearing_housing")
    box_src="\n".join(lines[box.lineno-1:box.end_lineno])
    cylinder_src="\n".join(lines[cylinder.lineno-1:cylinder.end_lineno])
    bearing_src="\n".join(lines[bearing.lineno-1:bearing.end_lineno])
    paired_src="\n".join(lines[paired.lineno-1:paired.end_lineno])
    required={
      "box_builder_uses_primitive_cube":"primitive_cube_add" in box_src,
      "box_builder_assigns_full_solid_dimensions":"o.dimensions=dims" in box_src,
      "box_builder_adds_bevel_modifier":'"BEVEL"' in box_src,
      "cylinder_builder_uses_solid_primitive":"primitive_cylinder_add" in cylinder_src,
      "bearing_mount_foot_uses_solid_box":"mounting foot" in bearing_src and "box(" in bearing_src,
      "bearing_foot_fasteners_are_separate_cylinders":"foot bolt" in bearing_src and "cylinder(" in bearing_src,
      "paired_foot_uses_solid_box":"common mounting foot" in paired_src and "box(" in paired_src,
      "paired_foot_fasteners_are_separate_cylinders":"common foot bolt" in paired_src and "cylinder(" in paired_src,
      "no_boolean_difference_operation_in_foot_functions":not any(x.lower() in {"boolean","difference","bmesh","bisect_plane"} for x in call_names(box)+call_names(bearing)+call_names(paired))
    }
    if not all(required.values()):
        raise ValueError("Source geometry has changed; review the mounting foot implementation before regenerating this audit.")
    return {
      "study":"tr24x5_v3_mounting_foot_joint_visual_audit_v1",
      "status":"VISUAL_SOLID_FOOT_BLOCKS_AND_SEPARATE_CYLINDERS_ONLY_NO_HOLE_OR_FASTENER_JOINT_DEFINED",
      "source_builder":str(SOURCE.relative_to(ROOT)),
      "source_line_ranges":{
        "box_builder":[box.lineno,box.end_lineno],
        "cylinder_builder":[cylinder.lineno,cylinder.end_lineno],
        "bearing_foot_builder":[bearing.lineno,bearing.end_lineno],
        "paired_bearing_foot_builder":[paired.lineno,paired.end_lineno]
      },
      "source_checks":required,
      "foot_geometry_generation":{
        "single_bearing_axis_Y":"A solid box is generated with dimensions 78 x 26 x 14 mm.",
        "single_bearing_axis_other":"A solid box is generated with dimensions 26 x 78 x 14 mm.",
        "paired_housing_axis_Y":"A solid box is generated with dimensions 78 x (housing_width+8) x 14 mm.",
        "paired_housing_axis_other":"A solid box is generated with dimensions (housing_width+8) x 78 x 14 mm.",
        "box_creation":"primitive cube with assigned dimensions and a bevel modifier; no subtractive hole operation in these foot-generation functions."
      },
      "fastener_visual_generation":{
        "primitive":"separate solid cylinder mesh",
        "radius_mm":3.0,
        "depth_mm":6.0,
        "vertex_count":24,
        "axis":"module vertical Z",
        "pattern":"two visuals spaced 56 mm centre-to-centre along the foot's long direction",
        "position_axis_Y_shaft":"X offsets -28 and +28 mm from the foot centre",
        "position_axis_X_shaft":"Y offsets -28 and +28 mm from the foot centre",
        "vertical_centre":"6 mm above the foot centre; cylinder extends through the visual top surface and overlaps the solid foot mesh. It is not a modeled bolt inserted into a bore."
      },
      "not_modelled":[
        "Through-holes, counterbores, countersinks, tapped holes or threaded inserts.",
        "Bolt shanks, threads, heads, nuts, washers or clamping grip length.",
        "Actual fastener size/class, material, preload and tightening torque.",
        "Welds, weld preparation, procedure, throat size or inspection.",
        "Friction/contact, support stiffness and a six-component interface wrench."
      ],
      "decision":"Do not treat the current 6 mm cylinders as M6 fasteners or the feet as a bolted joint. The mechanical connection must be designed from actual interface loads, material and manufacturing constraints before local plate FEA."
    }

def main():
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,default=DEFAULT);a=p.parse_args()
    r=build();a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(r,indent=2,ensure_ascii=False)+"\n")
    print("status=",r["status"])
    print("checks=",sum(r["source_checks"].values()),"/",len(r["source_checks"]))
if __name__=="__main__":main()
