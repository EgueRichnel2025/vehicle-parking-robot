#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Create a source-labelled underbody hazard-envelope and conservative clearance check.

The underbody component footprints are qualitative reference envelopes, not OEM CAD.
Only the 140 mm minimum ground-clearance lower bound is used for the vertical
collision clearance calculation. All robot/component geometry remains provisional.
"""
from pathlib import Path
import json
import vtk

ROOT = Path(__file__).resolve().parents[3]
VEHICLE = ROOT / "cad/exports/vehicle/elantra_se_2025_reference_envelope.gltf"
ROBOT = ROOT / "cad/exports/robot/parking_robot_retracted_v1.gltf"
OUT = ROOT / "cad/vehicle/specifications"
ROBOT_OUT = ROOT / "cad/reports/robot"
RENDERS = ROOT / "assets/renders"
ROBOT_OUT.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)
RENDERS.mkdir(parents=True, exist_ok=True)

# Coordinates are those used by the simplified Elantra reference model:
# X positive = front; X negative = rear; Y = transverse; Z = height from ground.
GROUND_CLEARANCE_LOWER_BOUND = 140.0
ROBOT_HEIGHT = 110.0
AXLES = {"front": 1360.0, "rear": -1360.0}
ROBOT_BASE = {"length_x": 900.0, "width_y": 460.0, "height_z": 110.0}

SOURCES = {
    "hyundai_usa_se_dimensions": {
        "url": "https://www.hyundaiusa.com/us/en/vehicles/2025-elantra/se",
        "supports": "Hyundai USA lists 5.5 in minimum ground clearance for 2025 Elantra SE (approximately 139.7 mm, rounded to 140 mm).",
        "limitation": "Published vehicle-level minimum only; does not provide local underbody heights or a free-corridor profile."
    },
    "exact_se_parts_catalog": {
        "url": "https://www.hyundaioempartsdirect.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/body--floor?assembly=5",
        "supports": "2025 Elantra SE listing includes front pipe, under cover, floor pan assembly; left/right under-cover entries 84217-AA000 and 84227-AA000.",
        "limitation": "Parts listing and exploded categories; does not give spatial dimensions or installed heights."
    },
    "engine_room_under_cover_service_reference": {
        "url": "https://www.helantra7.com/hyundai_elantra_cn7_engine_room_under_cover-3284.html",
        "image_url": "https://www.helantra7.com/images/engine_room_under_cover-3284/3259/scnem10001d.webp",
        "supports": "Visual extent and U-shaped front engine-room under-cover arrangement in the CN7 service reference.",
        "limitation": "2021-2026 CN7 service family, not a dimensioned 2025 SE CAD drawing."
    },
    "front_suspension_service_reference": {
        "url": "https://www.helantra7.com/hyundai_elantra_cn7_components_and_components_location-3478.html",
        "image_url": "https://www.helantra7.com/images/components_and_components_location-3478/3259/scnss10302d.webp",
        "supports": "Front subframe, front axle, stabilizer bar, steering gearbox and lower arms exist around the front axle.",
        "limitation": "Exploded/component-location illustration; no installed coordinates or height dimensions."
    },
    "rear_torsion_beam_service_reference": {
        "url": "https://www.helantra7.com/hyundai_elantra_cn7_rear_torsion_beam_axle-3487.html",
        "image_url": "https://www.helantra7.com/images/rear_torsion_beam_axle-3487/3259/scnss10304d.webp",
        "supports": "Rear suspension includes a transverse torsion beam axle and chassis brackets.",
        "limitation": "Component illustration; not a dimensioned underbody drawing."
    },
    "exhaust_heat_shield_service_reference": {
        "url": "https://www.helantra7.com/hyundai_elantra_cn7_engine_and_transaxle_assembly-3286.html",
        "supports": "Front muffler/pipe and heat protector are adjacent beneath the body.",
        "limitation": "Service procedure image identifies the shield but gives no installed height or full route."
    },
    "undercarriage_photo": {
        "url": "https://bidmotors.bg/en/hyundai-elantra-sel-sport-2025-kmhlm4dg8su868416",
        "image_url": "https://vis.iaai.com/resizer?height=633&imageKeys=42703025~SID~B151~S1~I154~RW2576~H1932~TH0&width=845",
        "supports": "Photographic qualitative view of a 2025 Elantra SEL Sport underside with powertrain, exhaust and shields.",
        "limitation": "Different trim from SE; auction photo not dimensioned and not a substitute for the exact SE underside."
    }
}

# The X/Y footprints below are visual/functional envelopes used for display and
# future review. Their bottom Z is anchored to the published minimum clearance
# lower bound solely to build a conservative clearance envelope; their local
# installed heights and detailed geometry are not measured.
ZONES = [
    {
        "id": "front_under_cover_left",
        "label": "Front engine-room under-cover — LH",
        "group": "under_cover",
        "bounds_mm": [650, 2300, 260, 850, 140, 205],
        "source": "exact_se_parts_catalog + engine_room_under_cover_service_reference",
        "status": "qualitative footprint; z_min is global ground-clearance lower bound"
    },
    {
        "id": "front_under_cover_right",
        "label": "Front engine-room under-cover — RH",
        "group": "under_cover",
        "bounds_mm": [650, 2300, -850, -260, 140, 205],
        "source": "exact_se_parts_catalog + engine_room_under_cover_service_reference",
        "status": "qualitative footprint; z_min is global ground-clearance lower bound"
    },
    {
        "id": "front_subframe",
        "label": "Front subframe and steering envelope",
        "group": "suspension",
        "bounds_mm": [900, 1750, -650, 650, 140, 360],
        "source": "front_suspension_service_reference",
        "status": "qualitative bounding envelope; not OEM dimensions"
    },
    {
        "id": "front_left_suspension",
        "label": "Front LH lower-arm / axle risk zone",
        "group": "suspension",
        "bounds_mm": [850, 1580, 360, 850, 140, 420],
        "source": "front_suspension_service_reference",
        "status": "qualitative bounding envelope; excludes wheel/tire itself"
    },
    {
        "id": "front_right_suspension",
        "label": "Front RH lower-arm / axle risk zone",
        "group": "suspension",
        "bounds_mm": [850, 1580, -850, -360, 140, 420],
        "source": "front_suspension_service_reference",
        "status": "qualitative bounding envelope; excludes wheel/tire itself"
    },
    {
        "id": "exhaust_front",
        "label": "Front pipe / catalytic converter envelope",
        "group": "exhaust",
        "bounds_mm": [520, 1450, -180, 180, 140, 360],
        "source": "exact_se_parts_catalog + exhaust_heat_shield_service_reference + undercarriage_photo",
        "status": "qualitative central envelope; z_min anchored to global clearance lower bound"
    },
    {
        "id": "exhaust_center",
        "label": "Central exhaust and heat-shield corridor",
        "group": "exhaust",
        "bounds_mm": [-1250, 520, -190, 190, 140, 300],
        "source": "exhaust_heat_shield_service_reference + undercarriage_photo",
        "status": "qualitative centerline envelope; no exact pipe route/diameter asserted"
    },
    {
        "id": "rear_muffler",
        "label": "Rear muffler / heat-shield envelope",
        "group": "exhaust",
        "bounds_mm": [-2200, -1580, -300, 300, 140, 330],
        "source": "exact_se_parts_catalog + exhaust_heat_shield_service_reference",
        "status": "qualitative rear volume; no exact muffler dimensions asserted"
    },
    {
        "id": "rear_torsion_beam",
        "label": "Rear torsion-beam axle",
        "group": "suspension",
        "bounds_mm": [-1640, -1180, -700, 700, 140, 330],
        "source": "rear_torsion_beam_service_reference",
        "status": "qualitative transverse envelope; not OEM dimensions"
    },
    {
        "id": "rear_left_spring_shock",
        "label": "Rear LH spring / shock risk zone",
        "group": "suspension",
        "bounds_mm": [-1550, -1170, 360, 850, 140, 510],
        "source": "rear_torsion_beam_service_reference",
        "status": "qualitative risk zone; detailed location/height not dimensioned"
    },
    {
        "id": "rear_right_spring_shock",
        "label": "Rear RH spring / shock risk zone",
        "group": "suspension",
        "bounds_mm": [-1550, -1170, -850, -360, 140, 510],
        "source": "rear_torsion_beam_service_reference",
        "status": "qualitative risk zone; detailed location/height not dimensioned"
    }
]

PARAMS = {
    "vehicle": "2025 Hyundai Elantra SE, US specification (provisional reference)",
    "coordinate_system": {"X": "front/rear; +X is front", "Y": "left/right", "Z": "height above ground"},
    "minimum_ground_clearance_mm": GROUND_CLEARANCE_LOWER_BOUND,
    "robot_retracted_height_mm": ROBOT_HEIGHT,
    "nominal_vertical_gap_mm": GROUND_CLEARANCE_LOWER_BOUND - ROBOT_HEIGHT,
    "robot_axle_positions_x_mm": AXLES,
    "robot_base_envelope_mm": ROBOT_BASE,
    "zones": ZONES,
    "sources": SOURCES,
    "important": "Footprints are qualitative. Vertical clearance calculation uses only the published minimum-ground-clearance lower bound; no exact installed underbody heights have been recovered."
}
(OUT / "underbody_hazard_envelopes_v0.json").write_text(json.dumps(PARAMS, indent=2) + "\n", encoding="utf-8")

COLORS = {
    "under_cover": (0.10, 0.58, 0.75),
    "suspension": (0.89, 0.32, 0.18),
    "exhaust": (0.93, 0.61, 0.12),
}
def add_box(renderer, name, bounds, color, opacity=0.48, wire=False):
    x0,x1,y0,y1,z0,z1 = bounds
    src=vtk.vtkCubeSource()
    src.SetBounds(x0,x1,y0,y1,z0,z1)
    mapper=vtk.vtkPolyDataMapper()
    mapper.SetInputConnection(src.GetOutputPort())
    actor=vtk.vtkActor()
    actor.SetMapper(mapper)
    actor.SetObjectName(name)
    prop=actor.GetProperty()
    prop.SetColor(*color)
    prop.SetOpacity(opacity)
    prop.SetAmbient(0.45)
    prop.SetDiffuse(0.6)
    prop.SetSpecular(0.08)
    if wire:
        prop.SetRepresentationToWireframe()
        prop.SetLineWidth(2.0)
    renderer.AddActor(actor)
    return actor

def add_text(renderer, text, x, y, color=(0.07,0.10,0.13), size=16):
    actor=vtk.vtkTextActor()
    actor.SetInput(text)
    actor.SetDisplayPosition(x,y)
    p=actor.GetTextProperty()
    p.SetFontSize(size); p.SetColor(*color); p.SetBold(True)
    renderer.AddActor2D(actor)

def add_reference_line(renderer, name, p1, p2, color, width=3.0):
    src=vtk.vtkLineSource()
    src.SetPoint1(*p1); src.SetPoint2(*p2)
    mapper=vtk.vtkPolyDataMapper(); mapper.SetInputConnection(src.GetOutputPort())
    actor=vtk.vtkActor(); actor.SetMapper(mapper); actor.SetObjectName(name)
    actor.GetProperty().SetColor(*color); actor.GetProperty().SetLineWidth(width)
    actor.GetProperty().SetOpacity(0.95)
    renderer.AddActor(actor)
    return actor

def make_camera(renderer, view):
    cam=renderer.GetActiveCamera()
    cam.ParallelProjectionOn()
    if view=="top":
        cam.SetFocalPoint(0,0,450); cam.SetPosition(0,0,16000); cam.SetViewUp(0,1,0)
        cam.SetParallelScale(2700)
    elif view=="side":
        cam.SetFocalPoint(0,0,500); cam.SetPosition(0,-16000,1200); cam.SetViewUp(0,0,1)
        cam.SetParallelScale(1050)
    else:
        cam.SetFocalPoint(0,0,520); cam.SetPosition(5200,-7000,6200); cam.SetViewUp(0,0,1)
        cam.SetParallelScale(3300)
    renderer.ResetCameraClippingRange()

def save_png(window, path):
    cap=vtk.vtkWindowToImageFilter()
    cap.SetInput(window); cap.SetInputBufferTypeToRGBA(); cap.ReadFrontBufferOff(); cap.Update()
    out=vtk.vtkPNGWriter()
    out.SetFileName(str(path)); out.SetInputConnection(cap.GetOutputPort()); out.Write()

def import_actors(gltf_path, window, renderer, translation_x=0.0, opacity=None):
    imp=vtk.vtkGLTFImporter()
    imp.SetFileName(str(gltf_path))
    imp.SetRenderWindow(window)
    imp.Update()
    actors=imp.GetImportedActors()
    actors.InitTraversal()
    result=[]
    for _ in range(actors.GetNumberOfItems()):
        a=actors.GetNextActor()
        a.SetPosition(translation_x,0,0)
        if opacity is not None:
            a.GetProperty().SetOpacity(opacity)
        renderer.AddActor(a)
        result.append(a)
    return result

def render_scene(view, path, full_vehicle=True):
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
    light.SetPosition(5000,-6500,7200)
    light.SetFocalPoint(0,0,200)
    light.SetIntensity(0.95)
    renderer.AddLight(light)

    if full_vehicle:
        import_actors(VEHICLE, window, renderer, opacity=0.16)

    # Underbody spatial envelopes: deliberately translucent and source-labelled.
    for z in ZONES:
        add_box(renderer, z["id"], z["bounds_mm"], COLORS[z["group"]], opacity=0.42)
        # Thin wireframe duplicate makes envelope edges readable through body.
        add_box(renderer, z["id"]+"_outline", z["bounds_mm"], COLORS[z["group"]], opacity=0.95, wire=True)

    # Two retracted robots, one at each axle.
    import_actors(ROBOT, window, renderer, translation_x=AXLES["front"])
    import_actors(ROBOT, window, renderer, translation_x=AXLES["rear"])

    # Side/iso references are lines, not a solid translucent plane.
    # Red line: published minimum-ground-clearance lower bound (Z=140 mm).
    # Blue segments: robot upper envelope (Z=110 mm) at each axle position.
    if view != "top":
        add_reference_line(renderer, "ground_clearance_lower_bound_140mm",
                           (-2350,0,140), (2350,0,140), (0.83,0.10,0.10), 3.5)
        for axle_name, axle_x in AXLES.items():
            add_reference_line(renderer, f"{axle_name}_robot_top_110mm",
                               (axle_x-450,0,110), (axle_x+450,0,110), (0.05,0.28,0.62), 5.0)

    make_camera(renderer, view)
    add_text(renderer, f"UNDERBODY ENVELOPE — {view.upper()} VIEW", 18, 954, size=18)
    add_text(renderer, "Blue: under-covers | Orange: exhaust / heat shields | Red: suspension envelopes", 18, 927, size=13)
    add_text(renderer, "Red line: 140 mm clearance lower bound | Blue line: robot top at 110 mm", 18, 902, color=(0.55,0.08,0.08), size=12)
    window.Render()
    save_png(window,path)
    return window

# Collision-envelope checks. Exact component volumes are not available;
# therefore this checks robot AABBs against the conservative z >= 140 mm
# lower-bound proxy, not against verified installed parts.
collisions=[]
for label, axle_x in AXLES.items():
    rb=[axle_x-450,axle_x+450,-230,230,0,110]
    for zone in ZONES:
        zb=zone["bounds_mm"]
        overlap_x = rb[0] <= zb[1] and zb[0] <= rb[1]
        overlap_y = rb[2] <= zb[3] and zb[2] <= rb[3]
        overlap_xy = overlap_x and overlap_y
        vertical_gap = zb[4] - rb[5]
        overlap_z = rb[4] <= zb[5] and zb[4] <= rb[5]
        collisions.append({
            "robot": label,
            "zone": zone["id"],
            "plan_overlap": overlap_xy,
            "robot_component_aabb_intersection": overlap_xy and overlap_z,
            "vertical_gap_to_global_lower_bound_mm": round(vertical_gap,3),
            "interpretation": "No AABB overlap under the 140 mm lower-bound proxy; not a verified component-clearance result."
        })

path_results=[]
for label, start_x, end_x in [
    ("front_robot_entry_from_front", 2800.0, AXLES["front"]),
    ("rear_robot_entry_from_rear", -2800.0, AXLES["rear"])
]:
    swept=[min(start_x,end_x)-450,max(start_x,end_x)+450,-230,230,0,ROBOT_HEIGHT]
    overlaps=[]
    for zone in ZONES:
        zb=zone["bounds_mm"]
        ox=swept[0]<=zb[1] and zb[0]<=swept[1]
        oy=swept[2]<=zb[3] and zb[2]<=swept[3]
        oz=swept[4]<=zb[5] and zb[4]<=swept[5]
        if ox and oy:
            overlaps.append(zone["id"])
    path_results.append({
        "path": label,
        "swept_robot_bounds_xy_mm": swept[:4],
        "plan_overlap_zones": overlaps,
        "minimum_vertical_gap_to_global_lower_bound_mm": GROUND_CLEARANCE_LOWER_BOUND-ROBOT_HEIGHT,
        "vertical_proxy_clear": GROUND_CLEARANCE_LOWER_BOUND>ROBOT_HEIGHT,
        "full_3d_path_clearance_verified": False,
        "reason": "Local heights and exact shapes of all underbody components are not dimensioned."
    })

report={
    "status":"preliminary_underbody_envelope_generated",
    "underbody_envelopes":str(OUT/"underbody_hazard_envelopes_v0.json"),
    "scene_gltf":str(ROBOT_OUT/"vehicle_underbody_clearance_scene_v0.gltf"),
    "renders":{
        "isometric":str(RENDERS/"vehicle_underbody_envelope_iso_v0.png"),
        "top":str(RENDERS/"vehicle_underbody_envelope_top_v0.png"),
        "side":str(RENDERS/"vehicle_underbody_envelope_side_v0.png")
    },
    "ground_clearance_lower_bound_mm":GROUND_CLEARANCE_LOWER_BOUND,
    "robot_max_height_mm":ROBOT_HEIGHT,
    "nominal_vertical_gap_mm":GROUND_CLEARANCE_LOWER_BOUND-ROBOT_HEIGHT,
    "zone_count":len(ZONES),
    "component_aabb_tests":collisions,
    "approach_path_tests":path_results,
    "test_summary":{
        "component_plan_overlaps":sum(1 for x in collisions if x["plan_overlap"]),
        "component_aabb_intersections_using_global_clearance_proxy":sum(1 for x in collisions if x["robot_component_aabb_intersection"]),
        "approach_paths":len(path_results),
        "approach_paths_vertical_proxy_clear":sum(1 for x in path_results if x["vertical_proxy_clear"]),
        "full_vehicle_collision_validation":False
    },
    "limitations":[
        "Engine-room under-cover, exhaust, heat shields, subframe, rear torsion beam and suspension footprints are qualitative envelopes based on service illustrations and a photograph.",
        "The 140 mm reference is a published minimum ground-clearance value; it is only used as a global vertical lower-bound proxy.",
        "No exact installed component heights, underbody CAD, scan, or dimensioned underbody plan is available.",
        "The simplified body model is not OEM geometry.",
        "Collision clearance with individual components and full entry trajectories is not proven."
    ]
}
(ROBOT_OUT/"underbody_collision_report_v0.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")

# Render three review views.
w1=render_scene("iso",RENDERS/"vehicle_underbody_envelope_iso_v0.png")
w1.Finalize()
w2=render_scene("top",RENDERS/"vehicle_underbody_envelope_top_v0.png")
w2.Finalize()
w3=render_scene("side",RENDERS/"vehicle_underbody_envelope_side_v0.png")
w3.Finalize()

# glTF export of the isometric assembly for the interactive viewer.
win=vtk.vtkRenderWindow()
win.SetOffScreenRendering(1); win.SetMultiSamples(0); win.SetSize(1440,1000)
renderer=vtk.vtkRenderer()
renderer.SetBackground(0.94,0.96,0.98); renderer.SetBackground2(0.79,0.85,0.90); renderer.GradientBackgroundOn()
win.AddRenderer(renderer)
light=vtk.vtkLight(); light.SetLightTypeToSceneLight(); light.SetPosition(5000,-6500,7200); light.SetFocalPoint(0,0,200); light.SetIntensity(0.95); renderer.AddLight(light)
import_actors(VEHICLE,win,renderer,opacity=0.16)
for z in ZONES:
    add_box(renderer,z["id"],z["bounds_mm"],COLORS[z["group"]],0.42)
import_actors(ROBOT,win,renderer,translation_x=AXLES["front"])
import_actors(ROBOT,win,renderer,translation_x=AXLES["rear"])
add_reference_line(renderer,"ground_clearance_lower_bound_140mm",(-2350,0,140),(2350,0,140),(0.83,0.10,0.10),3.5)
for axle_name, axle_x in AXLES.items():
    add_reference_line(renderer,f"{axle_name}_robot_top_110mm",(axle_x-450,0,110),(axle_x+450,0,110),(0.05,0.28,0.62),5.0)
make_camera(renderer,"iso")
gltf=vtk.vtkGLTFExporter()
gltf.SetRenderWindow(win)
gltf.SetFileName(str(ROBOT_OUT/"vehicle_underbody_clearance_scene_v0.gltf"))
gltf.SetInlineData(True); gltf.Write()
win.Finalize()

print(json.dumps(report["test_summary"],indent=2))
print("Scene:",ROBOT_OUT/"vehicle_underbody_clearance_scene_v0.gltf")
print("Underbody reference zones:",len(ZONES))
print("Nominal vertical clearance margin:",GROUND_CLEARANCE_LOWER_BOUND-ROBOT_HEIGHT,"mm (lower-bound proxy only)")
