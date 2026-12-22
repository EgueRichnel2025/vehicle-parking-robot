#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare both exhaust scenarios against both parking robots.

This is an assumption-based AABB study driven by the current concept geometry.
It is deliberately explicit that a plan overlap is not necessarily a collision
and that an AABB gap based on assumed Z is not a measured vehicle clearance.
It also builds a union 'design keep-out envelope' from mutually exclusive
exhaust components for conservative robot sizing.
"""
from pathlib import Path
import runpy, json, csv, math
from collections import Counter
from PIL import Image, ImageDraw, ImageFont
import vtk

ROOT=Path(__file__).resolve().parents[3]
MODEL_SCRIPT=ROOT/"cad/vehicle/builders/build_exhaust_option_variants.py"
DATA=runpy.run_path(str(MODEL_SCRIPT))
COMPONENTS=DATA["COMPONENTS"]
VARIANTS=DATA["VARIANTS"]
AXLES=DATA["AXLES"]
bbox=DATA["bbox"]
COLORS=DATA["COLORS"]
FITMENT_STYLE=DATA["FITMENT_STYLE"]
add_component=DATA["add_component"]
import_gltf=DATA["import_gltf"]
camera_setup=DATA["camera_setup"]

OUT=ROOT/"cad/reports/robot"
EXPORT_DIR=ROOT/"cad/exports/vehicle"
RENDERS=ROOT/"assets/renders"
BOARD=ROOT/"assets/references/exhaust_variants"
OUT.mkdir(exist_ok=True,parents=True)
EXPORT_DIR.mkdir(exist_ok=True,parents=True)
RENDERS.mkdir(exist_ok=True,parents=True)
BOARD.mkdir(exist_ok=True,parents=True)

VEHICLE=ROOT/"cad/exports/vehicle/elantra_se_2025_reference_envelope.gltf"
ROBOT=ROOT/"cad/exports/robot/parking_robot_retracted_v1.gltf"
ROBOT_LENGTH=900.0
ROBOT_WIDTH=460.0
ROBOT_HEIGHT=110.0
VEHICLE_LENGTH=4676.0
VEHICLE_WIDTH=1826.0
VEHICLE_MIN_CLEARANCE=139.7
ENTRY_START_FRONT=2800.0
ENTRY_START_REAR=-2800.0

COMP_BY_ID={c["id"]:c for c in COMPONENTS}

def overlaps_xy(a,b):
    return a[0] <= b[1] and b[0] <= a[1] and a[2] <= b[3] and b[2] <= a[3]

def overlaps_3d(a,b):
    return overlaps_xy(a,b) and a[4] <= b[5] and b[4] <= a[5]

def robot_bounds(center_x):
    return [center_x-ROBOT_LENGTH/2, center_x+ROBOT_LENGTH/2,
            -ROBOT_WIDTH/2, ROBOT_WIDTH/2, 0.0, ROBOT_HEIGHT]

def compare_station(variant_key, components):
    result={}
    for axle,x in AXLES.items():
        rb=robot_bounds(x)
        entries=[]
        for c in components:
            cb=bbox(c)
            if overlaps_xy(rb,cb):
                entries.append({
                    "component_id":c["id"],
                    "component_kind":c["kind"],
                    "component_bounds_mm":[round(v,2) for v in cb],
                    "component_z_min_mm":round(cb[4],2),
                    "robot_z_max_mm":ROBOT_HEIGHT,
                    "vertical_aabb_gap_mm":round(cb[4]-ROBOT_HEIGHT,2),
                    "aabb_intersection_3d":bool(overlaps_3d(rb,cb)),
                    "variant_specific":c["id"] in {
                        "rear_catalytic_converter_option",
                        "center_pipe_to_rear_cat_option",
                        "rear_cat_to_rear_muffler_pipe_option",
                    }
                })
        entries.sort(key=lambda e:(e["vertical_aabb_gap_mm"],e["component_id"]))
        result[axle]={
            "robot_center_x_mm":x,
            "robot_bounds_mm":rb,
            "plan_overlap_count":len(entries),
            "aabb_intersection_count":sum(e["aabb_intersection_3d"] for e in entries),
            "minimum_vertical_aabb_gap_mm":min([e["vertical_aabb_gap_mm"] for e in entries],default=None),
            "critical_components":entries[:5],
            "plan_overlaps":entries
        }
    return result

def swept_path(axle, components):
    if axle=="front":
        start,target=ENTRY_START_FRONT,AXLES["front"]
    else:
        start,target=ENTRY_START_REAR,AXLES["rear"]
    swept=[
        min(start,target)-ROBOT_LENGTH/2,
        max(start,target)+ROBOT_LENGTH/2,
        -ROBOT_WIDTH/2,ROBOT_WIDTH/2,
        0.0,ROBOT_HEIGHT
    ]
    hits=[]
    for c in components:
        cb=bbox(c)
        if overlaps_xy(swept,cb):
            hits.append({
                "component_id":c["id"],
                "z_min_assumed_mm":round(cb[4],2),
                "vertical_aabb_gap_mm":round(cb[4]-ROBOT_HEIGHT,2),
                "aabb_intersection_3d":bool(overlaps_3d(swept,cb))
            })
    hits.sort(key=lambda x:(x["vertical_aabb_gap_mm"],x["component_id"]))
    return {
        "path_assumption":f"{'front' if axle=='front' else 'rear'} entry along vehicle X axis",
        "start_center_x_mm":start,
        "target_center_x_mm":target,
        "swept_robot_bounds_mm":swept,
        "plan_overlap_count":len(hits),
        "aabb_intersection_count":sum(x["aabb_intersection_3d"] for x in hits),
        "minimum_vertical_aabb_gap_mm":min([x["vertical_aabb_gap_mm"] for x in hits],default=None),
        "plan_overlaps":hits
    }

# Build the exact two scenario component sets from the exhaust-generation script.
scenario_components={}
for key,v in VARIANTS.items():
    chosen=[c for c in COMPONENTS if c["id"] not in v["excluded_ids"]]
    chosen += list(v["optional_components"])
    scenario_components[key]=chosen

# A conservative design union keeps all mutually exclusive elements present.
union_by_id={}
for variant in scenario_components.values():
    for c in variant:
        union_by_id[c["id"]]=c
union_components=list(union_by_id.values())

scenario_results={}
for key,comps in scenario_components.items():
    scenario_results[key]={
        "component_count":len(comps),
        "stations":compare_station(key,comps),
        "entry_paths":{axle:swept_path(axle,comps) for axle in AXLES}
    }
union_result={
    "component_count":len(union_components),
    "stations":compare_station("conservative_union",union_components),
    "entry_paths":{axle:swept_path(axle,union_components) for axle in AXLES}
}

# CSV contains every final-position overlap for each scenario and union.
csv_path=OUT/"exhaust_robot_clearance_comparison_v1.csv"
with csv_path.open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(["scenario","robot_station","component_id","kind","component_z_min_mm","robot_z_max_mm","vertical_aabb_gap_mm","aabb_intersection_3d","variant_specific"])
    for scenario,result in [*scenario_results.items(),("conservative_union",union_result)]:
        for axle,st in result["stations"].items():
            for e in st["plan_overlaps"]:
                w.writerow([scenario,axle,e["component_id"],e["component_kind"],e["component_z_min_mm"],ROBOT_HEIGHT,e["vertical_aabb_gap_mm"],e["aabb_intersection_3d"],e["variant_specific"]])

summary={
    "schema_version":"1.0",
    "vehicle":"2025 Hyundai Elantra SE 2.0L reference; exact exhaust variant unresolved",
    "robot":{
        "length_mm":ROBOT_LENGTH,"width_mm":ROBOT_WIDTH,"height_mm":ROBOT_HEIGHT,
        "front_station_x_mm":AXLES["front"],"rear_station_x_mm":AXLES["rear"]
    },
    "known_vehicle_global_min_clearance_reference_mm":VEHICLE_MIN_CLEARANCE,
    "global_reference_height_gap_mm":round(VEHICLE_MIN_CLEARANCE-ROBOT_HEIGHT,2),
    "method":"Axis-aligned bounding boxes from current concept component geometry. XY overlap is a potential spatial interaction, not proof of collision. Z gap is based on assumed component placement; no local underbody heights are measured.",
    "scenarios":scenario_results,
    "conservative_union_design_envelope":union_result,
    "decision":{
        "most_restrictive_by_minimum_assumed_vertical_gap":"front robot station: 37 mm AABB gap in both scenarios; rear robot station: 38 mm AABB gap in both scenarios",
        "more_complex_by_plan_overlap":"with_rear_cat (front station 9 overlaps unchanged; rear station 7 vs 5 for without_rear_cat)",
        "design_basis":"Use the union of both exhaust scenarios as a keep-out envelope until VIN/emissions option is resolved.",
        "robot_height_constraint":"Do not increase the current 110 mm robot height based on this study; the globally published minimum-clearance reference gives only 29.7 mm nominal raw headroom.",
        "actual_clearance_status":"not validated"
    },
    "caveats":[
        "The 38 mm local AABB gap is generated from assumed component Z coordinates. It is not a measured physical gap.",
        "The published 139.7 mm minimum ground clearance is global and is not a local free-tunnel height map.",
        "AABB overlap may overestimate occupied volume; a no-overlap AABB result under assumed geometry still does not prove dynamic clearance.",
        "No suspension travel, vehicle loading, tyre deformation, floor unevenness, robot deflection or installation tolerance is modelled.",
        "Entry-path results assume the robot translates along the vehicle X axis from outside the front or rear; actual operating choreography may differ.",
        "The catalogue distinction between 28600-AA600 and 28650-AA600 must be resolved with VIN/build/emissions data."
    ],
    "csv":str(csv_path.relative_to(ROOT))
}
json_path=OUT/"exhaust_robot_clearance_comparison_v1.json"
json_path.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")

# Generate a schematic plan-view comparison board from component AABBs.
def font(size,bold=False):
    names=[
      "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
      "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"
    ]
    for name in names:
        try:return ImageFont.truetype(name,size)
        except OSError:pass
    return ImageFont.load_default()

W,H=2100,1320
board=Image.new("RGB",(W,H),(241,244,248))
d=ImageDraw.Draw(board)
d.text((38,22),"EXHAUST / ROBOT CLEARANCE — TWO VARIANTS + CONSERVATIVE UNION",font=font(30,True),fill=(23,38,53))
d.text((38,66),"Projection XY des boîtes englobantes • composant en couleur = emprise sous caisse • rectangles bleus = robots",font=font(17),fill=(74,87,100))

panels=[
    ("WITH REAR CATALYST",scenario_components["with_rear_cat"],scenario_results["with_rear_cat"],(25,115,675,825)),
    ("WITHOUT REAR CATALYST",scenario_components["without_rear_cat"],scenario_results["without_rear_cat"],(715,115,1365,825)),
    ("CONSERVATIVE UNION",union_components,union_result,(1405,115,2055,825))
]
kind_col={
 "subframe":(181,62,50),"steering":(83,95,111),"suspension":(214,102,58),
 "under_cover":(42,139,182),"exhaust_pipe":(125,132,139),
 "exhaust_canister":(206,142,37),"heat_shield":(220,174,75)
}
def map_point(x,y,rect):
    x0,y0,x1,y1=rect
    # world x -2600..2600 (front to right); y -1050..1050 (vehicle left to top)
    sx=(x+2600)/5200
    sy=(1050-y)/2100
    px=x0+sx*(x1-x0)
    py=y0+sy*(y1-y0)
    return px,py
for title,comps,res,rect in panels:
    x0,y0,x1,y1=rect
    d.rounded_rectangle(rect,radius=16,fill=(255,255,255),outline=(185,196,207),width=2)
    d.text((x0+18,y0+14),title,font=font(20,True),fill=(28,45,61))
    plot=(x0+20,y0+58,x1-20,y0+425)
    # Vehicle body envelope.
    carx0,cary0=map_point(-VEHICLE_LENGTH/2,-VEHICLE_WIDTH/2,plot)
    carx1,cary1=map_point(VEHICLE_LENGTH/2,VEHICLE_WIDTH/2,plot)
    d.rounded_rectangle((min(carx0,carx1),min(cary0,cary1),max(carx0,carx1),max(cary0,cary1)),radius=20,outline=(145,155,165),width=3)
    # front label is +X (right)
    d.text((x1-102,y0+72),"FRONT  +X",font=font(12,True),fill=(90,100,110))
    # Draw projected component AABBs.
    for c in comps:
        b=bbox(c)
        p0=map_point(b[0],b[2],plot); p1=map_point(b[1],b[3],plot)
        box=(min(p0[0],p1[0]),min(p0[1],p1[1]),max(p0[0],p1[0]),max(p0[1],p1[1]))
        col=kind_col[c["kind"]]
        fill=tuple(int(0.22*v+0.78*255) for v in col)
        if c["id"] in ("rear_catalytic_converter_option","center_pipe_to_rear_cat_option","rear_cat_to_rear_muffler_pipe_option"):
            col=(193,35,125); fill=(248,217,235)
        d.rectangle(box,outline=col,width=2,fill=fill)
    # Robot rectangles at front/rear axle positions.
    for axle,center in AXLES.items():
        b=robot_bounds(center)
        p0=map_point(b[0],b[2],plot); p1=map_point(b[1],b[3],plot)
        box=(min(p0[0],p1[0]),min(p0[1],p1[1]),max(p0[0],p1[0]),max(p0[1],p1[1]))
        d.rectangle(box,outline=(23,91,181),width=4)
        d.text((box[0]+3,box[1]+3),"R-"+("F" if axle=="front" else "R"),font=font(12,True),fill=(17,65,137))
    # Results in the lower section.
    yy=y0+455
    for axle,label in [("front","Robot avant"),("rear","Robot arrière")]:
        st=res["stations"][axle]
        path=res["entry_paths"][axle]
        text=f"{label}: {st['plan_overlap_count']} recouvrements XY | jeu AABB min. {st['minimum_vertical_aabb_gap_mm']:.1f} mm"
        d.text((x0+18,yy),text,font=font(14,True),fill=(35,51,67)); yy+=26
        d.text((x0+36,yy),f"Trajectoire entrée: {path['plan_overlap_count']} recouvrements XY | jeu AABB min. {path['minimum_vertical_aabb_gap_mm']:.1f} mm",
               font=font(12),fill=(77,89,102)); yy+=34
    # top critical details compact
    critical=[]
    for axle in ["front","rear"]:
        for e in res["stations"][axle]["critical_components"][:2]:
            critical.append(f"{axle}: {e['component_id']} ({e['vertical_aabb_gap_mm']:.1f} mm)")
    for line in critical[:4]:
        d.text((x0+24,yy),line,font=font(11),fill=(94,105,116)); yy+=19

# Footer
fy=875
d.rounded_rectangle((35,fy,2065,1290),radius=15,fill=(25,39,53))
notes=[
 "RÉSULTAT : dans les deux scénarios, le jeu AABB minimal est de 37 mm au robot avant (cross-member arrière) et 38 mm au robot arrière (géométries supposées).",
 "Avec catalyseur : 9 recouvrements XY à l’avant et 7 à l’arrière. Sans catalyseur : 9 à l’avant et 5 à l’arrière. Le jeu AABB minimal reste identique par station.",
 "BASE DE CONCEPTION PRUDENTE : union des deux tracés d'échappement comme enveloppe interdite autour de laquelle concevoir le robot.",
 "ATTENTION : 38 mm est une sortie du modèle hypothétique. La garde au sol globale Hyundai (139,7 mm) donne seulement 29,7 mm de marge brute par rapport au robot de 110 mm ; aucune validation réelle n'est acquise."
]
yy=fy+24
for line in notes:
    d.text((60,yy),line,font=font(16,True),fill=(241,246,250)); yy+=78
board_path=BOARD/"exhaust_robot_clearance_comparison_v1.jpg"
board.save(board_path,quality=94)

# Create a 3D worst-case union glTF scene and iso/top/side render set.
def render_union(view,path,export_gltf=False):
    win=vtk.vtkRenderWindow(); win.SetOffScreenRendering(1); win.SetMultiSamples(0); win.SetSize(1440,1000)
    renderer=vtk.vtkRenderer()
    renderer.SetBackground(0.94,0.96,0.98); renderer.SetBackground2(0.79,0.85,0.90); renderer.GradientBackgroundOn()
    win.AddRenderer(renderer)
    light=vtk.vtkLight(); light.SetLightTypeToSceneLight(); light.SetPosition(5200,-6400,7400); light.SetFocalPoint(0,0,200); light.SetIntensity(0.95); renderer.AddLight(light)
    import_gltf(VEHICLE,win,renderer,opacity=0.11)
    for c in COMPONENTS:
        add_component(renderer,c)
    for c in VARIANTS["with_rear_cat"]["optional_components"]:
        actor=add_component(renderer,c)
        if c["id"]=="rear_catalytic_converter_option":
            actor.GetProperty().SetColor(0.82,0.10,0.48)
            actor.GetProperty().SetOpacity(0.42)
        else:
            actor.GetProperty().SetColor(0.82,0.22,0.55)
            actor.GetProperty().SetOpacity(0.32)
    # Two translucent robots mark the design stations.
    import_gltf(ROBOT,win,renderer,dx=AXLES["front"],opacity=0.62)
    import_gltf(ROBOT,win,renderer,dx=AXLES["rear"],opacity=0.62)
    camera_setup(renderer,view)
    title=vtk.vtkTextActor(); title.SetInput(f"WORST-CASE EXHAUST ENVELOPE — {view.upper()}")
    title.SetDisplayPosition(18,954); title.GetTextProperty().SetFontSize(18); title.GetTextProperty().SetBold(True); title.GetTextProperty().SetColor(0.07,0.10,0.14); renderer.AddViewProp(title)
    subtitle=vtk.vtkTextActor(); subtitle.SetInput("Both mutually exclusive exhaust paths shown together; magenta = optional rear-catalyst branch; robot footprints translucent")
    subtitle.SetDisplayPosition(18,927); subtitle.GetTextProperty().SetFontSize(12); subtitle.GetTextProperty().SetColor(0.18,0.23,0.28); renderer.AddViewProp(subtitle)
    win.Render()
    cap=vtk.vtkWindowToImageFilter(); cap.SetInput(win); cap.SetInputBufferTypeToRGBA(); cap.ReadFrontBufferOff(); cap.Update()
    writer=vtk.vtkPNGWriter(); writer.SetFileName(str(path)); writer.SetInputConnection(cap.GetOutputPort()); writer.Write()
    if export_gltf:
        exp=vtk.vtkGLTFExporter(); exp.SetRenderWindow(win); exp.SetFileName(str(EXPORT_DIR/"vehicle_exhaust_conservative_union_v1.gltf")); exp.SetInlineData(True); exp.Write()
    win.Finalize()

union_renders={}
for view in ["iso","top","side"]:
    p=RENDERS/f"vehicle_exhaust_conservative_union_{view}_v1.png"
    render_union(view,p,export_gltf=(view=="iso"))
    union_renders[view]=str(p)

summary["conservative_union_design_envelope"]["gltf"]="cad/exports/vehicle/vehicle_exhaust_conservative_union_v1.gltf"
summary["conservative_union_design_envelope"]["renders"]=union_renders
summary["comparison_board"]=str(board_path.relative_to(ROOT))
json_path.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")

print("COMPARISON REPORT:",json_path)
print("CSV:",csv_path)
print("BOARD:",board_path)
print("UNION GLTF:",EXPORT_DIR/"vehicle_exhaust_conservative_union_v1.gltf")
for key,result in scenario_results.items():
    print(key, "front/rear plan overlaps",
          result["stations"]["front"]["plan_overlap_count"],
          result["stations"]["rear"]["plan_overlap_count"],
          "min gaps",
          result["stations"]["front"]["minimum_vertical_aabb_gap_mm"],
          result["stations"]["rear"]["minimum_vertical_aabb_gap_mm"])
print("UNION",union_result["component_count"],
      union_result["stations"]["front"]["plan_overlap_count"],
      union_result["stations"]["rear"]["plan_overlap_count"])
