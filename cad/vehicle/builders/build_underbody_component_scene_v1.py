#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Detailed, source-labelled underbody component scene v1.

The service illustrations support component topology and separation, not installed
dimensions. Every position/section size below is an explicit modelling assumption.
The model is for spatial reasoning and future measurement replacement, not OEM CAD.
"""
from pathlib import Path
import json
import math
import vtk

ROOT = Path(__file__).resolve().parents[3]
VEHICLE = ROOT / "cad/exports/vehicle/elantra_se_2025_reference_envelope.gltf"
ROBOT = ROOT / "cad/exports/robot/parking_robot_retracted_v1.gltf"
OUT = ROOT / "cad/reports/robot"
RENDERS = ROOT / "assets/renders"
FITMENT_PATH = ROOT / "cad/vehicle/specifications/oem_fitment_2025_elantra_se_2.0_na.json"
PHOTO_EVIDENCE_PATH = ROOT / "cad/vehicle/references/underbody_photo_component_evidence_v1.json"
OUT.mkdir(parents=True, exist_ok=True)
RENDERS.mkdir(parents=True, exist_ok=True)

FITMENT_DATA = json.loads(FITMENT_PATH.read_text(encoding="utf-8"))
FITMENT = FITMENT_DATA["components"]
PHOTO_EVIDENCE = json.loads(PHOTO_EVIDENCE_PATH.read_text(encoding="utf-8"))["component_evidence"]

FITMENT_STYLE = {
    "variant_fitment_confirmed": {"opacity": 0.96, "label": "Variante 2.0L confirmée"},
    "plant_restriction_unresolved": {"opacity": 0.55, "label": "Usine de fabrication à confirmer"},
    "emissions_option_unresolved": {"opacity": 0.55, "label": "Option d'émissions à confirmer"},
    "service_topology_only": {"opacity": 0.63, "label": "Topologie service uniquement"},
    "component_family_confirmed_no_exact_sku": {"opacity": 0.63, "label": "Famille confirmée, SKU non isolé"},
    "visual_assumption_only": {"opacity": 0.22, "label": "Hypothèse visuelle uniquement"},
    "not_separately_confirmed": {"opacity": 0.22, "label": "Pas de pièce séparée confirmée"},
    "not_supported_for_target_variant": {"opacity": 0.14, "label": "Non confirmé pour 2.0L atmosphérique"},
    "assembly_context_only": {"opacity": 0.42, "label": "Contexte d'assemblage uniquement"},
}

AXLES = {"front": 1360.0, "rear": -1360.0}
ROBOT_BOUNDS_LOCAL = [-450.0, 450.0, -230.0, 230.0, 0.0, 110.0]
GLOBAL_MIN_CLEARANCE = 139.7
ROBOT_HEIGHT = 110.0
Z_GAP = GLOBAL_MIN_CLEARANCE - ROBOT_HEIGHT

# Source evidence: service manual confirms named parts and their connections.
# Coordinates and section sizes in COMPONENTS are modelling assumptions only.
SOURCES = {
    "front_suspension_topology": {
        "url": "https://www.helantra7.com/hyundai_elantra_cn7_components_and_components_location-3478.html",
        "image": "https://www.helantra7.com/images/components_and_components_location-3478/3259/scnss10302d.webp",
        "supports": "Front subframe, front axle, stabilizer bar, steering gearbox, lower arms and stabilizer links are separate components.",
        "limitation": "Perspective component-location drawing; no installed coordinates or dimensions."
    },
    "front_subframe_service_procedure": {
        "url": "https://www.helantra7.com/hyundai_elantra_cn7_sub_frame-3482.html",
        "image": "https://www.helantra7.com/images/sub_frame-3482/3259/scnss10019d.webp",
        "supports": "Shows the front underside and subframe removal context; also distinguishes heat protector, steering gear and stabilizer bar.",
        "limitation": "Photographs are not dimensioned and are for the CN7 service family."
    },
    "exhaust_components": {
        "url": "https://www.helantra7.com/hyundai_elantra_cn7_muffler-3332.html",
        "image": "https://www.helantra7.com/images/muffler-3332/3259/scnem13506l.webp",
        "supports": "Separates front muffler, catalytic converter and center muffler, rear muffler, hangers and gaskets.",
        "limitation": "Exploded diagram; not an installed underbody drawing or scaled routing plan."
    },
    "vehicle_ground_clearance": {
        "url": "https://www.hyundaiusa.com/us/en/vehicles/2025-elantra/se",
        "supports": "2025 Elantra SE minimum ground clearance 5.5 in = 139.7 mm.",
        "limitation": "Global vehicle specification; doesn't identify the point, load state or local clearance distribution."
    }
}

COMPONENTS = [
    {"id":"front_subframe_front_crossmember","kind":"subframe","shape":"tube","centerline":[[1740,-520,210],[1740,520,210]],"radius_mm":42,"status":"assumed section and position; topology source-backed"},
    {"id":"front_subframe_rear_crossmember","kind":"subframe","shape":"tube","centerline":[[990,-520,185],[990,520,185]],"radius_mm":38,"status":"assumed section and position; topology source-backed"},
    {"id":"front_subframe_left_rail","kind":"subframe","shape":"tube","centerline":[[990,520,185],[1120,420,190],[1600,420,205],[1740,520,210]],"radius_mm":36,"status":"assumed section and position; topology source-backed"},
    {"id":"front_subframe_right_rail","kind":"subframe","shape":"tube","centerline":[[990,-520,185],[1120,-420,190],[1600,-420,205],[1740,-520,210]],"radius_mm":36,"status":"assumed section and position; topology source-backed"},
    {"id":"front_subframe_center_brace","kind":"subframe","shape":"tube","centerline":[[1160,-260,190],[1360,0,205],[1160,260,190]],"radius_mm":28,"status":"assumed section and position; topology source-backed"},
    {"id":"front_steering_rack","kind":"steering","shape":"tube","centerline":[[1280,-520,225],[1280,520,225]],"radius_mm":48,"status":"assumed housing envelope; named component source-backed"},
    {"id":"front_stabilizer_bar","kind":"suspension","shape":"tube","centerline":[[1510,-650,230],[1510,-390,230],[1510,0,230],[1510,390,230],[1510,650,230]],"radius_mm":22,"status":"assumed bar diameter/route; named component source-backed"},
    {"id":"front_left_lower_arm_outer","kind":"suspension","shape":"tube","centerline":[[1110,310,190],[1200,510,185],[1350,750,180]],"radius_mm":34,"status":"assumed position/section; topology source-backed"},
    {"id":"front_left_lower_arm_inner","kind":"suspension","shape":"tube","centerline":[[1110,310,190],[1420,330,190],[1350,750,180]],"radius_mm":32,"status":"assumed position/section; topology source-backed"},
    {"id":"front_right_lower_arm_outer","kind":"suspension","shape":"tube","centerline":[[1110,-310,190],[1200,-510,185],[1350,-750,180]],"radius_mm":34,"status":"assumed position/section; topology source-backed"},
    {"id":"front_right_lower_arm_inner","kind":"suspension","shape":"tube","centerline":[[1110,-310,190],[1420,-330,190],[1350,-750,180]],"radius_mm":32,"status":"assumed position/section; topology source-backed"},
    {"id":"front_under_cover_left","kind":"under_cover","shape":"box","bounds":[1450,2250,260,760,175,192],"status":"approximate panel footprint and height; exact SE parts catalog confirms left under-cover category"},
    {"id":"front_under_cover_right","kind":"under_cover","shape":"box","bounds":[1450,2250,-760,-260,175,192],"status":"approximate panel footprint and height; exact SE parts catalog confirms right under-cover category"},
    {"id":"front_engine_sump_guard","kind":"under_cover","shape":"box","bounds":[1500,2050,-250,250,155,220],"status":"illustrative envelope; component geometry not documented"},
    {"id":"exhaust_front_pipe","kind":"exhaust_pipe","shape":"tube","centerline":[[1650,0,195],[1480,0,185],[1280,35,180],[1080,55,178],[930,20,180]],"radius_mm":30,"status":"schematic centerline and diameter; exhaust service diagram confirms the connected component family"},
    {"id":"catalytic_converter","kind":"exhaust_canister","shape":"ellipsoid","center":[880,0,225],"radii":[185,105,65],"status":"schematic placement and envelope; service diagram identifies catalytic converter"},
    {"id":"front_muffler","kind":"exhaust_canister","shape":"ellipsoid","center":[480,0,220],"radii":[190,90,55],"status":"schematic placement and envelope; service diagram identifies front muffler"},
    {"id":"center_exhaust_pipe_front","kind":"exhaust_pipe","shape":"tube","centerline":[[300,0,180],[100,0,178],[-130,40,176],[-380,60,176]],"radius_mm":26,"status":"schematic centerline and diameter"},
    {"id":"center_muffler","kind":"exhaust_canister","shape":"ellipsoid","center":[-540,65,220],"radii":[245,100,60],"status":"schematic placement and envelope; service diagram identifies center muffler"},
    {"id":"center_exhaust_pipe_rear","kind":"exhaust_pipe","shape":"tube","centerline":[[-790,65,176],[-1000,45,174],[-1210,0,174],[-1430,-25,174]],"radius_mm":26,"status":"schematic centerline and diameter"},
    {"id":"rear_muffler","kind":"exhaust_canister","shape":"ellipsoid","center":[-1840,-30,260],"radii":[275,155,95],"status":"schematic placement and envelope; service diagram identifies rear muffler"},
    {"id":"front_heat_shield","kind":"heat_shield","shape":"box","bounds":[760,1350,-260,260,220,228],"status":"illustrative shield panel; service procedure confirms heat protector"},
    {"id":"center_heat_shield","kind":"heat_shield","shape":"box","bounds":[-1120,720,-220,260,205,213],"status":"illustrative shield corridor; exact contours and stand-off unknown"},
    {"id":"rear_heat_shield","kind":"heat_shield","shape":"box","bounds":[-2130,-1500,-300,250,245,253],"status":"illustrative shield panel; exact contours and stand-off unknown"},
    {"id":"rear_torsion_beam","kind":"suspension","shape":"tube","centerline":[[-1360,-660,245],[-1360,-360,220],[-1360,0,205],[-1360,360,220],[-1360,660,245]],"radius_mm":44,"status":"assumed section and location; CN7 rear torsion beam topology source-backed"}
]

COLORS = {
    "subframe":(0.77,0.23,0.16),
    "steering":(0.24,0.33,0.42),
    "suspension":(0.89,0.31,0.18),
    "under_cover":(0.10,0.56,0.76),
    "exhaust_pipe":(0.72,0.72,0.74),
    "exhaust_canister":(0.82,0.49,0.13),
    "heat_shield":(0.88,0.67,0.27)
}

def add_tube(renderer, component, meshes=None):
    pts=vtk.vtkPoints()
    for p in component["centerline"]:
        pts.InsertNextPoint(*p)
    polyline=vtk.vtkPolyLine()
    polyline.GetPointIds().SetNumberOfIds(len(component["centerline"]))
    for i in range(len(component["centerline"])):
        polyline.GetPointIds().SetId(i,i)
    cells=vtk.vtkCellArray()
    cells.InsertNextCell(polyline)
    pd=vtk.vtkPolyData()
    pd.SetPoints(pts)
    pd.SetLines(cells)
    tube=vtk.vtkTubeFilter()
    tube.SetInputData(pd)
    tube.SetRadius(component["radius_mm"])
    tube.SetNumberOfSides(20)
    tube.CappingOn()
    tube.Update()
    mapper=vtk.vtkPolyDataMapper()
    mapper.SetInputConnection(tube.GetOutputPort())
    actor=vtk.vtkActor()
    actor.SetMapper(mapper)
    actor.SetObjectName(component["id"])
    actor.GetProperty().SetColor(*COLORS[component["kind"]])
    actor.GetProperty().SetOpacity(0.78 if component["kind"] in ("under_cover","heat_shield") else 0.96)
    actor.GetProperty().SetAmbient(0.32)
    actor.GetProperty().SetDiffuse(0.82)
    actor.GetProperty().SetMetallic(0.18 if component["kind"] in ("subframe","steering","exhaust_pipe") else 0.0)
    renderer.AddActor(actor)
    if meshes is not None:
        output=vtk.vtkPolyData()
        output.DeepCopy(tube.GetOutput())
        meshes.append(output)
    return actor

def add_box(renderer, component, meshes=None):
    x0,x1,y0,y1,z0,z1=component["bounds"]
    src=vtk.vtkCubeSource()
    src.SetBounds(x0,x1,y0,y1,z0,z1)
    mapper=vtk.vtkPolyDataMapper()
    mapper.SetInputConnection(src.GetOutputPort())
    actor=vtk.vtkActor()
    actor.SetMapper(mapper)
    actor.SetObjectName(component["id"])
    actor.GetProperty().SetColor(*COLORS[component["kind"]])
    actor.GetProperty().SetOpacity(0.38 if component["kind"] in ("under_cover","heat_shield") else 0.82)
    actor.GetProperty().SetAmbient(0.38)
    actor.GetProperty().SetDiffuse(0.68)
    actor.GetProperty().EdgeVisibilityOn()
    actor.GetProperty().SetEdgeColor(*COLORS[component["kind"]])
    renderer.AddActor(actor)
    if meshes is not None:
        src.Update()
        pd=vtk.vtkPolyData()
        pd.DeepCopy(src.GetOutput())
        meshes.append(pd)
    return actor

def add_ellipsoid(renderer, component, meshes=None):
    src=vtk.vtkSphereSource()
    src.SetThetaResolution(36)
    src.SetPhiResolution(24)
    src.SetRadius(1.0)
    transform=vtk.vtkTransform()
    transform.PostMultiply()
    transform.Scale(*component["radii"])
    transform.Translate(*component["center"])
    filt=vtk.vtkTransformPolyDataFilter()
    filt.SetTransform(transform)
    filt.SetInputConnection(src.GetOutputPort())
    mapper=vtk.vtkPolyDataMapper()
    mapper.SetInputConnection(filt.GetOutputPort())
    actor=vtk.vtkActor()
    actor.SetMapper(mapper)
    actor.SetObjectName(component["id"])
    actor.GetProperty().SetColor(*COLORS[component["kind"]])
    actor.GetProperty().SetOpacity(0.92)
    actor.GetProperty().SetAmbient(0.32)
    actor.GetProperty().SetDiffuse(0.8)
    actor.GetProperty().SetMetallic(0.22)
    renderer.AddActor(actor)
    if meshes is not None:
        filt.Update()
        pd=vtk.vtkPolyData()
        pd.DeepCopy(filt.GetOutput())
        meshes.append(pd)
    return actor

def add_component(renderer, c, meshes=None):
    if c["shape"]=="tube":
        actor=add_tube(renderer,c,meshes)
    elif c["shape"]=="box":
        actor=add_box(renderer,c,meshes)
    elif c["shape"]=="ellipsoid":
        actor=add_ellipsoid(renderer,c,meshes)
    else:
        raise ValueError(f"Unknown component shape: {c['shape']}")

    # Visual confidence layer: preserve component family colour, adjust only
    # opacity according to exact 2025 SE 2.0L catalog fitment evidence.
    fit=FITMENT[c["id"]]
    status=fit["fitment_status"]
    style=FITMENT_STYLE.get(status, {"opacity":0.35,"label":"Statut à examiner"})
    actor.GetProperty().SetOpacity(style["opacity"])
    if status in ("visual_assumption_only","not_separately_confirmed","not_supported_for_target_variant"):
        actor.GetProperty().SetRepresentationToWireframe()
        actor.GetProperty().SetLineWidth(2.0)
    c["oem_assembly"]=fit["assembly"]
    c["oem_parts"]=fit["parts"]
    c["oem_fitment_status"]=status
    c["oem_fitment_label"]=style["label"]
    c["oem_geometry_status"]=fit["geometry_status"]
    photo=PHOTO_EVIDENCE.get(c["id"],{})
    c["photo_zone_reference"]=photo.get("photo_zone_reference",[])
    c["component_identity_evidence"]=photo.get("component_identity_evidence",[])
    c["evidence_confidence_class"]=photo.get("confidence","not_mapped")
    c["geometry_recalibrated_from_photos"]=False
    return actor

def import_gltf(path, window, renderer, translation_x=0.0, opacity=None):
    importer=vtk.vtkGLTFImporter()
    importer.SetFileName(str(path))
    importer.SetRenderWindow(window)
    importer.Update()
    collection=importer.GetImportedActors()
    collection.InitTraversal()
    actors=[]
    for _ in range(collection.GetNumberOfItems()):
        actor=collection.GetNextActor()
        actor.SetPosition(translation_x,0,0)
        if opacity is not None:
            actor.GetProperty().SetOpacity(opacity)
        renderer.AddActor(actor)
        actors.append(actor)
    return actors

def make_scene(view, output_png, output_gltf=None):
    window=vtk.vtkRenderWindow()
    window.SetOffScreenRendering(1)
    window.SetMultiSamples(0)
    window.SetSize(1440,1000)
    renderer=vtk.vtkRenderer()
    renderer.SetBackground(0.94,0.96,0.98)
    renderer.SetBackground2(0.79,0.85,0.90)
    renderer.GradientBackgroundOn()
    window.AddRenderer(renderer)
    light=vtk.vtkLight()
    light.SetLightTypeToSceneLight()
    light.SetPosition(5200,-6400,7400)
    light.SetFocalPoint(0,0,200)
    light.SetIntensity(0.95)
    renderer.AddLight(light)

    import_gltf(VEHICLE,window,renderer,opacity=0.12)
    for c in COMPONENTS:
        add_component(renderer,c)
    import_gltf(ROBOT,window,renderer,translation_x=AXLES["front"])
    import_gltf(ROBOT,window,renderer,translation_x=AXLES["rear"])

    camera=renderer.GetActiveCamera()
    camera.ParallelProjectionOn()
    if view=="top":
        camera.SetFocalPoint(0,0,500)
        camera.SetPosition(0,0,14000)
        camera.SetViewUp(0,1,0)
        camera.SetParallelScale(2700)
    elif view=="side":
        camera.SetFocalPoint(0,0,430)
        camera.SetPosition(0,-15000,1000)
        camera.SetViewUp(0,0,1)
        camera.SetParallelScale(1050)
    else:
        camera.SetFocalPoint(0,0,560)
        camera.SetPosition(5200,-6900,6200)
        camera.SetViewUp(0,0,1)
        camera.SetParallelScale(3300)
    renderer.ResetCameraClippingRange()

    title=vtk.vtkTextActor()
    title.SetInput(f"UNDERBODY COMPONENT MODEL v1.1 — {view.upper()}")
    title.SetDisplayPosition(18,954)
    title.GetTextProperty().SetFontSize(18)
    title.GetTextProperty().SetBold(True)
    title.GetTextProperty().SetColor(0.07,0.10,0.14)
    renderer.AddViewProp(title)
    subtitle=vtk.vtkTextActor()
    subtitle.SetInput("Opacity = OEM fitment confidence | Solid: 2.0L fitment | Translucent: plant/emissions conditional | Wireframe: not confirmed as separate part")
    subtitle.SetDisplayPosition(18,927)
    subtitle.GetTextProperty().SetFontSize(12)
    subtitle.GetTextProperty().SetColor(0.18,0.23,0.28)
    renderer.AddViewProp(subtitle)

    window.Render()
    cap=vtk.vtkWindowToImageFilter()
    cap.SetInput(window)
    cap.SetInputBufferTypeToRGBA()
    cap.ReadFrontBufferOff()
    cap.Update()
    writer=vtk.vtkPNGWriter()
    writer.SetFileName(str(output_png))
    writer.SetInputConnection(cap.GetOutputPort())
    writer.Write()

    if output_gltf:
        exporter=vtk.vtkGLTFExporter()
        exporter.SetRenderWindow(window)
        exporter.SetFileName(str(output_gltf))
        exporter.SetInlineData(True)
        exporter.Write()
    window.Finalize()

def box_from_component(c):
    if c["shape"]=="box":
        return list(map(float,c["bounds"]))
    if c["shape"]=="ellipsoid":
        x,y,z=c["center"]; rx,ry,rz=c["radii"]
        return [x-rx,x+rx,y-ry,y+ry,z-rz,z+rz]
    pts=c["centerline"]
    r=c["radius_mm"]
    return [min(p[0] for p in pts)-r,max(p[0] for p in pts)+r,
            min(p[1] for p in pts)-r,max(p[1] for p in pts)+r,
            min(p[2] for p in pts)-r,max(p[2] for p in pts)+r]

def overlaps_xy(a,b):
    return a[0]<=b[1] and b[0]<=a[1] and a[2]<=b[3] and b[2]<=a[3]

# Attach fitment/photo metadata before creating the report or the scene.
for component in COMPONENTS:
    fit=FITMENT[component["id"]]
    style=FITMENT_STYLE.get(fit["fitment_status"], {"opacity":0.35,"label":"Statut à examiner"})
    photo=PHOTO_EVIDENCE.get(component["id"],{})
    component["oem_assembly"]=fit["assembly"]
    component["oem_parts"]=fit["parts"]
    component["oem_fitment_status"]=fit["fitment_status"]
    component["oem_fitment_label"]=style["label"]
    component["oem_geometry_status"]=fit["geometry_status"]
    component["photo_zone_reference"]=photo.get("photo_zone_reference",[])
    component["component_identity_evidence"]=photo.get("component_identity_evidence",[])
    component["evidence_confidence_class"]=photo.get("confidence","not_mapped")
    component["geometry_recalibrated_from_photos"]=False

# Collision and uncertainty report.
tests=[]
for axle,ax in AXLES.items():
    rb=[ax-450,ax+450,-230,230,0,ROBOT_HEIGHT]
    for c in COMPONENTS:
        cb=box_from_component(c)
        plan=overlaps_xy(rb,cb)
        vertical_gap=cb[4]-rb[5]
        vertical_intersection=rb[4]<=cb[5] and cb[4]<=rb[5]
        tests.append({
            "robot":axle,
            "component":c["id"],
            "plan_overlap":plan,
            "component_z_min_assumed_mm":round(cb[4],2),
            "robot_z_max_mm":ROBOT_HEIGHT,
            "vertical_gap_under_assumed_component_position_mm":round(vertical_gap,2),
            "aabb_intersection_using_assumed_geometry":bool(plan and vertical_intersection),
            "status":"assumption-based geometry check, not a validated vehicle collision result"
        })

height_sweep=[]
for h in [90,100,110,120,130,139.7,150]:
    height_sweep.append({
        "robot_height_mm":h,
        "gap_to_global_min_clearance_mm":round(GLOBAL_MIN_CLEARANCE-h,2),
        "positive_static_gap":GLOBAL_MIN_CLEARANCE>h
    })

report={
    "status":"detailed_component_scene_v1_1_generated",
    "vehicle":"2025 Hyundai Elantra SE (US) provisional reference",
    "coordinate_system":"X+ front, X- rear, Y transverse, Z upward from road",
    "source_evidence":SOURCES,
    "component_count":len(COMPONENTS),
    "component_models":COMPONENTS,
    "oem_variant_reference":{
        "file":"cad/vehicle/specifications/oem_fitment_2025_elantra_se_2.0_na.json",
        "configuration":FITMENT_DATA["configuration"],
        "geometry_changed_by_oem_mapping":False
    },
    "photo_traceability":{
        "file":"cad/vehicle/references/underbody_photo_component_evidence_v1.json",
        "mapped_component_count":len(PHOTO_EVIDENCE),
        "geometry_changed_by_photo_mapping":False
    },
    "oem_fitment_status_counts":{key:sum(1 for item in COMPONENTS if item["oem_fitment_status"]==key) for key in FITMENT_STYLE},
    "fitment_visual_legend":FITMENT_STYLE,
    "assumptions":"Every component footprint and cross-section is provisional; the lowest point of the assumed geometry is constrained to stay at or above the published vehicle minimum clearance. Service diagrams confirm the component topology, not the numeric dimensions used here.",
    "nominal_vehicle_minimum_ground_clearance_mm":GLOBAL_MIN_CLEARANCE,
    "robot_height_mm":ROBOT_HEIGHT,
    "nominal_static_height_margin_mm":Z_GAP,
    "robot_component_plan_overlaps":sum(1 for x in tests if x["plan_overlap"]),
    "robot_component_aabb_intersections_under_assumptions":sum(1 for x in tests if x["aabb_intersection_using_assumed_geometry"]),
    "plan_overlap_details":[x for x in tests if x["plan_overlap"]],
    "height_sensitivity":height_sweep,
    "collision_validation_status":"not validated; actual installed component coordinates and vehicle load conditions are unavailable",
    "limitations":[
        "CN7 service illustrations are topology references, not dimensioned CAD.",
        "Component positions, tube radii, panel thicknesses and heights are modelling assumptions.",
        "Published minimum ground clearance is not a local component-height survey.",
        "Vehicle model is simplified and no exact 2025 SE underbody CAD was obtained.",
        "The 110 mm robot has 29.7 mm nominal vertical gap to the published 139.7 mm minimum clearance; this does not include floor unevenness, suspension/load changes or tolerances."
    ],
    "render_outputs":{
        "iso":"assets/renders/vehicle_underbody_components_v1_1_iso.png",
        "top":"assets/renders/vehicle_underbody_components_v1_1_top.png",
        "side":"assets/renders/vehicle_underbody_components_v1_1_side.png",
        "gltf":"cad/exports/vehicle/vehicle_underbody_components_v1_1.gltf"
    }
}
(OUT/"underbody_component_collision_report_v1_1.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")

make_scene("iso",RENDERS/"vehicle_underbody_components_v1_1_iso.png",OUT/"vehicle_underbody_components_v1_1.gltf")
make_scene("top",RENDERS/"vehicle_underbody_components_v1_1_top.png")
make_scene("side",RENDERS/"vehicle_underbody_components_v1_1_side.png")

print("Components:",len(COMPONENTS))
print("Plan overlaps:",report["robot_component_plan_overlaps"])
print("AABB intersections with assumed geometry:",report["robot_component_aabb_intersections_under_assumptions"])
print("Static height gap to 139.7 mm published minimum:",round(Z_GAP,2),"mm")
print("Scene:",OUT/"vehicle_underbody_components_v1_1.gltf")
print("OEM fitment states:",report["oem_fitment_status_counts"])
