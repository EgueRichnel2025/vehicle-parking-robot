#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Create a 3x3 topology atlas; all connector surfaces are schematic only."""
from __future__ import annotations
import json
import math
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
CASE = "tr24x5_connection_architecture_study_v1"
OUT = ROOT / "cad/assemblies/test-benches" / CASE
RENDER_DIR = OUT / "renders"
BLEND = OUT / f"{CASE}.blend"
GLB = OUT / f"{CASE}.glb"
PNG = RENDER_DIR / f"{CASE}_overview.png"
MANIFEST = OUT / f"{CASE}.json"
OUT.mkdir(parents=True, exist_ok=True)
RENDER_DIR.mkdir(parents=True, exist_ok=True)
STATUS = "TOPOLOGY_ALTERNATIVES_ONLY_UNSELECTED_NOT_FOR_FABRICATION"
MATS = {}


def mat(name, color, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = 0.48
    return m


def tag(obj, role, metadata=None):
    obj["study_status"] = STATUS
    obj["topology_role"] = role
    obj["physical_component"] = False
    obj["dimensioned_for_fabrication"] = False
    if metadata:
        for k, v in metadata.items(): obj[k] = v


def segment(name, a, b, radius, material, role):
    a, b = Vector(a), Vector(b)
    d = b-a
    if d.length < 1e-7: raise ValueError(f"zero-length segment {name}")
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=radius, depth=d.length, location=(a+b)/2)
    o=bpy.context.object; o.name=name
    o.rotation_mode="QUATERNION"; o.rotation_quaternion=Vector((0,0,1)).rotation_difference(d.normalized())
    o.data.materials.append(material); tag(o,role)
    return o


def polyline(name, points, radius, material, role):
    for i,(a,b) in enumerate(zip(points,points[1:])):
        segment(f"{name} | {i+1}",a,b,radius,material,role)


def surface(name, points, material, role):
    mesh=bpy.data.meshes.new(name); mesh.from_pydata([tuple(p) for p in points],[],[tuple(range(len(points)))])
    mesh.update(); o=bpy.data.objects.new(name,mesh); bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(material); tag(o,role,{"thickness_mm":"UNDEFINED_ZERO_THICKNESS_SURFACE"})
    return o


def wire_box(name, center, dims, material, role="MEMBER_ENVELOPE_REFERENCE"):
    cx,cy,cz=center; dx,dy,dz=[v/2 for v in dims]
    pts=[(cx+sx*dx,cy+sy*dy,cz+sz*dz) for sx,sy,sz in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
    edges=[(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]
    for i,j in edges: segment(f"{name} | edge {i}-{j}",pts[i],pts[j],2.4,material,role)


def label(body, loc, size=24, material=None):
    c=bpy.data.curves.new(f"Label | {body}","FONT"); c.body=body; c.size=size; c.extrude=0
    o=bpy.data.objects.new(f"LABEL | {body}",c); bpy.context.scene.collection.objects.link(o); o.location=loc
    o.rotation_euler=(math.pi/2,0,0); o.data.materials.append(material or MATS['text']); tag(o,"ANNOTATION_ONLY")


def draw_members(kind, x, z):
    if kind in ("top","base"):
        wire_box(f"{kind.upper()} | horizontal member envelope",(x,0,z+70),(440,60,60),MATS['member'])
        wire_box(f"{kind.upper()} | vertical member envelope",(x,0,z-60),(60,60,300),MATS['column'])
        segment(f"{kind.upper()} | node reference",(x,-72,z+5),(x,-72,z+5+0.01),4,MATS['node'],"FEM_REFERENCE_MARKER")
    else:
        # Foot: crossing base members over a schematic floor/foot envelope.
        wire_box("FOOT | longitudinal rail envelope",(x-0, -105,z+35),(440,60,60),MATS['member'])
        wire_box("FOOT | transverse base envelope",(x,0,z+35),(60,300,60),MATS['column'])
        wire_box("FOOT | existing plate envelope",(x,0,z-10),(300,390,20),MATS['plate'])
        polyline("FOOT | ground reference",[(x-240,-55,z-24),(x+240,-55,z-24)],2,MATS['ground'],"FLOOR_REFERENCE_ONLY")


def draw_topology(kind, option, x, z):
    # Every polygon is deliberately a zero-thickness topology marker.
    if kind=="top":
        if option=="A":  # External side plates
            for y in (-34,34): surface(f"TOP A | external side plate concept y={y}",[(x-130,y,z+100),(x+130,y,z+100),(x+130,y,z-35),(x-130,y,z-35)],MATS['connector'],"EXTERNAL_SIDE_PLATE_TOPOLOGY_MARKER")
        elif option=="B": # paired gussets
            for y in (-34,34):
                surface(f"TOP B | left triangular gusset y={y}",[(x-150,y,z+100),(x-30,y,z+100),(x-30,y,z-15)],MATS['gusset'],"GUSSET_TOPOLOGY_MARKER")
                surface(f"TOP B | right triangular gusset y={y}",[(x+30,y,z+100),(x+150,y,z+100),(x+30,y,z-15)],MATS['gusset'],"GUSSET_TOPOLOGY_MARKER")
        else: # internal diaphragms
            for zz in (z+40,z+95):
                surface(f"TOP C | internal diaphragm plane {zz}",[(x-29,-28,zz),(x+29,-28,zz),(x+29,28,zz),(x-29,28,zz)],MATS['diaphragm'],"INTERNAL_DIAPHRAGM_TOPOLOGY_MARKER")
            surface("TOP C | column internal diaphragm plane",[(x-28,-28,z-25),(x+28,-28,z-25),(x+28,28,z-25),(x-28,28,z-25)],MATS['diaphragm'],"INTERNAL_DIAPHRAGM_TOPOLOGY_MARKER")
    elif kind=="base":
        if option=="A":
            for y in (-34,34):
                surface(f"BASE A | paired gusset left y={y}",[(x-150,y,z+100),(x-28,y,z+100),(x-28,y,z+5)],MATS['gusset'],"GUSSET_TOPOLOGY_MARKER")
                surface(f"BASE A | paired gusset right y={y}",[(x+28,y,z+100),(x+150,y,z+100),(x+28,y,z+5)],MATS['gusset'],"GUSSET_TOPOLOGY_MARKER")
        elif option=="B":
            surface("BASE B | cap/saddle seat topology",[(x-105,-35,z+5),(x+105,-35,z+5),(x+105,35,z+5),(x-105,35,z+5)],MATS['connector'],"SEAT_PLATE_TOPOLOGY_MARKER")
            for y in (-34,34): surface(f"BASE B | seat cheek y={y}",[(x-105,y,z+6),(x+105,y,z+6),(x+105,y,z+95),(x-105,y,z+95)],MATS['connector'],"SEAT_CHEEK_TOPOLOGY_MARKER")
        else:
            for yy in (-18,18):
                surface(f"BASE C | internal diaphragm Y={yy}",[(x-27,yy,z+8),(x+27,yy,z+8),(x+27,yy,z+58),(x-27,yy,z+58)],MATS['diaphragm'],"INTERNAL_DIAPHRAGM_TOPOLOGY_MARKER")
    else:
        if option=="A":
            for xx in (-100,100):
                surface(f"FOOT A | outboard anchor wing x={xx}",[(x+xx-55,-175,z+2),(x+xx+55,-175,z+2),(x+xx+55,175,z+2),(x+xx-55,175,z+2)],MATS['connector'],"OUTBOARD_WING_TOPOLOGY_MARKER")
                segment(f"FOOT A | fixation axis marker x={xx}",(x+xx,-210,z-20),(x+xx,-210,z+35),3,MATS['warning'],"FIXATION_AXIS_NOT_A_HOLE_OR_ANCHOR")
        elif option=="B":
            surface("FOOT B | enlarged baseplate perimeter",[(x-220,-240,z-1),(x+220,-240,z-1),(x+220,240,z-1),(x-220,240,z-1)],MATS['connector'],"ENLARGED_BASEPLATE_TOPOLOGY_MARKER")
            for xx in (-170,170):
                for yy in (-190,190): segment(f"FOOT B | generic fixation axis {xx},{yy}",(x+xx,yy,z-22),(x+xx,yy,z+22),2.5,MATS['warning'],"FIXATION_AXIS_NOT_A_HOLE_OR_ANCHOR")
        else:
            surface("FOOT C | under-plate shear key plane",[(x-25,-90,z-62),(x+25,-90,z-62),(x+25,90,z-62),(x-25,90,z-62)],MATS['gusset'],"SHEAR_KEY_TOPOLOGY_MARKER")
            surface("FOOT C | key root reference surface",[(x-80,-80,z-4),(x+80,-80,z-4),(x+80,80,z-4),(x-80,80,z-4)],MATS['connector'],"BASE_CONTACT_TOPOLOGY_MARKER")


OPTIONS = [
 {"interface":"TOP_FRAME_JOINT","code":"A","name":"External side-plate topology","principle":"Paired side plates spanning the beam/column overlap; joining process deliberately unselected.","potential_benefits":["Can provide a visible load-transfer path on both sides","Can be inspected from the exterior depending on access"],"risks_and_checks":["Local wall bending and prying","Plate force transfer and end effects","Access for welding or bolting","Interference with carriage envelope"]},
 {"interface":"TOP_FRAME_JOINT","code":"B","name":"Paired external gusset topology","principle":"Triangular gusset surfaces on both sides of the beam/column corner.","potential_benefits":["Makes the corner load path visually explicit","May reduce local panel flexibility when properly designed"],"risks_and_checks":["Gusset buckling and weld termination","Local RHS/SHS wall yielding or crippling","Fatigue-sensitive weld toes and access","Eccentric load transfer"]},
 {"interface":"TOP_FRAME_JOINT","code":"C","name":"Internal diaphragm topology","principle":"Internal diaphragm planes inside the hollow members; not represented as fitted parts.","potential_benefits":["Potentially distributes concentrated forces into multiple walls","Can reduce local face distortion when properly detailed"],"risks_and_checks":["Fit-up and internal welding access","Sealed cavities/corrosion and inspection","Diaphragm continuity and local stress concentration","Actual hollow-section corner/radius geometry"]},
 {"interface":"BASE_COLUMN_JOINT","code":"A","name":"Paired base gusset topology","principle":"External paired gusset surfaces between the column and transverse base member.","potential_benefits":["Visible transfer path for base shear and bending","Geometry can be inspected externally"],"risks_and_checks":["Local wall crippling of the 50 mm visual envelope","Gusset buckling and weld details","Clearance to adjacent longitudinal rails","Actual base-section choice"]},
 {"interface":"BASE_COLUMN_JOINT","code":"B","name":"Seat / saddle topology","principle":"A seat or saddle surface supporting the column over the transverse base member.","potential_benefits":["Can provide a defined bearing/contact area","May simplify assembly positioning"],"risks_and_checks":["Bearing, local indentation and plate bending","Load reversal and uplift transfer","Weld/bolt access and fit-up","Contact and tolerance effects"]},
 {"interface":"BASE_COLUMN_JOINT","code":"C","name":"Internal base diaphragm topology","principle":"Internal diaphragm planes in the transverse hollow member near the column intersection.","potential_benefits":["Can distribute column forces to member walls","Keeps external envelope comparatively clear"],"risks_and_checks":["Internal installation and weld accessibility","Local panel and diaphragm stability","Inspectability and corrosion protection","Dimensioned section and wall thickness required"]},
 {"interface":"FLOOR_SUPPORT","code":"A","name":"Outboard anchor-wing topology","principle":"Outboard attachment wings extending from a foot plate; fixation axes are diagrammatic only.","potential_benefits":["Moves candidate fixings outside the obstructed base-member envelope","Can expose anchor heads for inspection"],"risks_and_checks":["Plate cantilever bending and prying","Anchor tension/shear interaction and edge distance","Concrete breakout and slab reinforcement","Actual available floor footprint"]},
 {"interface":"FLOOR_SUPPORT","code":"B","name":"Enlarged baseplate topology","principle":"A larger perimeter plate around the base intersection with a generic fixation-axis grid.","potential_benefits":["Provides more freedom to separate members from fixation locations","Can distribute bearing over a larger footprint"],"risks_and_checks":["Plate bending, grout/contact and flatness","Anchor-group action and slab edge distances","Interference with frame members and access","Concrete thickness/reinforcement unknown"]},
 {"interface":"FLOOR_SUPPORT","code":"C","name":"Shear-key-assisted topology","principle":"A shear-key reference surface under the plate; key shape and welds not defined.","potential_benefits":["Could provide a deliberate shear-transfer path separate from anchor tension","May reduce dependence on friction where detailed for it"],"risks_and_checks":["Concrete bearing/crushing and breakout","Key weld and plate root stresses","Installation pocket and grout","Slab reinforcement and edge distances"]},
]


def main():
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    MATS.update({
      'member':mat('Member envelopes | blue-grey',(0.12,0.28,0.42),0.08),
      'column':mat('Column envelopes | graphite',(0.27,0.32,0.38),0.08),
      'plate':mat('Existing foot envelope | bronze',(0.48,0.36,0.18),0.05),
      'connector':mat('Connector topology marker | cyan',(0.05,0.58,0.78),0.05),
      'gusset':mat('Gusset / key topology marker | amber',(0.92,0.48,0.06),0),
      'diaphragm':mat('Internal diaphragm topology marker | violet',(0.48,0.22,0.76),0),
      'node':mat('Reference node | blue',(0.03,0.38,0.95),0),
      'warning':mat('Unspecified fixation axis | red',(0.85,0.035,0.025),0),
      'ground':mat('Floor reference | grey',(0.52,0.56,0.60),0),
      'text':mat('Text | dark',(0.015,0.02,0.03),0),
      'frame':mat('Card frame',(0.35,0.40,0.46),0),
    })
    col_x=(-930,0,930); row_z=(800,0,-800); row_types=('top','base','foot')
    for ri,kind in enumerate(row_types):
      for ci,opt in enumerate(('A','B','C')):
        x,z=col_x[ci],row_z[ri]
        draw_members(kind,x,z); draw_topology(kind,opt,x,z)
        name=next(o['name'] for o in OPTIONS if o['interface']==({'top':'TOP_FRAME_JOINT','base':'BASE_COLUMN_JOINT','foot':'FLOOR_SUPPORT'}[kind]) and o['code']==opt)
        label(f"{kind.upper()} | OPTION {opt}",(x-320,-100,z+310),28)
        label(name,(x-320,-100,z+270),18)
        label("SCHEMATIC / ZERO THICKNESS / NOT SELECTED",(x-320,-100,z-260),16,MATS['warning'])
    label('TR24x5 | CONNECTION ARCHITECTURE STUDY',( -1450,-110,1260),44)
    label('9 topology candidates — no plate thickness, bolt, weld, anchor or material grade is selected',(-1450,-110,1208),23,MATS['warning'])
    label('A = external plates / B = gusset or seat / C = internal diaphragm or shear key',(-1450,-110,1158),20)
    scene=bpy.context.scene
    bpy.ops.object.camera_add(location=(0,-4300,250))
    camera=bpy.context.object; camera.name='CAMERA | topology atlas overview'
    camera.rotation_euler=(Vector((0,0,0))-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.type='ORTHO'; camera.data.ortho_scale=3150; camera.data.clip_start=1; camera.data.clip_end=10000; scene.camera=camera
    scene.render.engine='BLENDER_WORKBENCH'; scene.display.shading.light='STUDIO'; scene.display.shading.color_type='MATERIAL'; scene.display.shading.show_shadows=False; scene.display.shading.show_cavity=True
    scene.display.shading.background_type='WORLD'; scene.world.color=(0.90,0.92,0.95)
    scene.render.resolution_x=3000; scene.render.resolution_y=2000; scene.render.resolution_percentage=100; scene.render.image_settings.file_format='PNG'; scene.render.filepath=str(PNG)
    scene['study_status']=STATUS; scene['structural_release']=False; scene['selected_topology']=False
    demand_path = ROOT / "simulation/results/tr24x5_bench_joint_interfaces_v2/tr24x5_bench_joint_interface_register_v2.json"
    demand_data = json.loads(demand_path.read_text(encoding="utf-8"))["joint_demands"]
    demand_sources = {
      "TOP_FRAME_JOINT": demand_data["internal_joint_demand_envelopes"]["TOP_LEFT"],
      "BASE_COLUMN_JOINT": demand_data["internal_joint_demand_envelopes"]["BASE_COLUMN_LEFT"],
      "FLOOR_SUPPORT": demand_data["floor_support_demand_envelopes"]["front_left"],
    }
    screening_demands = {key: {
      "max_resultant_force_N": value["max_resultant_force_N"],
      "max_resultant_moment_Nm": value["max_resultant_moment_Nm"],
      "max_force_and_moment_may_be_from_different_cases": True,
      "source_register": str(demand_path.relative_to(ROOT)),
    } for key, value in demand_sources.items()}
    meta={"case":CASE,"status":STATUS,"units":"mm for inherited member envelope display only; topology markers are not dimensioned","alternatives":OPTIONS,
      "screening_demands_at_reference_nodes_not_connector_capacities":screening_demands,
      "screening_demand_note":"V2 rigid-offset beam-model envelopes only; force and moment maxima may be non-concurrent. Included load sensitivity multiplier reaches 2.0 and is not a code factor.",
      "selection_status":"ALL_UNSELECTED","scoring":"NOT SCORED: fabrication capability, material, joining process, access, environment and cost are not yet known",
      "not_included":["physical connector parts","plate thicknesses","gusset dimensions","weld beads or weld sizes","bolt holes or bolt patterns","anchor holes or anchor groups","materials and grades","local shell/solid analysis"],
      "required_next_inputs":["selected actual hollow sections and wall thicknesses","preferred joining process and shop capabilities","weld/bolt specifications and inspection requirements","available tools and access constraints","footprint and concrete slab drawings/properties","manufacturing and budget constraints"],
      "decision":"DO_NOT_SELECT_OR_FABRICATE_FROM_THIS_ATLAS",
      "exports":{"blend":str(BLEND.relative_to(ROOT)),"glb":str(GLB.relative_to(ROOT)),"render":str(PNG.relative_to(ROOT))}}
    MANIFEST.write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND)); bpy.ops.export_scene.gltf(filepath=str(GLB),export_format='GLB',export_apply=True); bpy.ops.render.render(write_still=True)
    for p in (BLEND,GLB,PNG,MANIFEST):
      if not p.is_file() or p.stat().st_size<1000: raise RuntimeError(f'Invalid export: {p}')
    print(json.dumps({"status":STATUS,"objects":len(scene.objects),"blend":str(BLEND),"glb":str(GLB),"render":str(PNG),"manifest":str(MANIFEST)},indent=2))

if __name__=='__main__': main()
