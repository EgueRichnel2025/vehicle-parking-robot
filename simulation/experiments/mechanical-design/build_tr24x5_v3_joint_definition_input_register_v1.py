#!/usr/bin/env python3
"""Build fill-in joint-definition register from the corrected V3 geometry audits."""
from __future__ import annotations
import argparse,json,math
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
GEOM=ROOT/"simulation/results/tr24x5_v3_mounting_foot_geometry_audit_v2/tr24x5_v3_mounting_foot_geometry_audit_v2.json"
INTERFACES=ROOT/"simulation/results/tr24x5_v3_module_plate_interface_register_v2/tr24x5_v3_module_plate_interface_register_v2.json"
FEA=ROOT/"simulation/inputs/mechanical-design/tr24x5_v3_module_foundation_plate_fea_input_template_v1.json"
MANIFEST=ROOT/"cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v3/tr24x5_dual_screw_bench_portal_concept_v3.json"
DEFAULT=ROOT/"simulation/inputs/mechanical-design/tr24x5_v3_joint_definition_input_register_v1.json"

def empty_joint():
    return {
      "connection_method":None,
      "drawing_or_specification_reference":None,
      "hole_geometry_and_centres_module_xy_mm":None,
      "fastener_specification":None,
      "fastener_engagement_and_grip_length_mm":None,
      "washer_nut_or_insert_details":None,
      "preload_or_tightening_torque_and_source":None,
      "weld_geometry_process_and_inspection":None,
      "contact_surface_and_friction_definition":None,
      "connected_component_material_grade":None,
      "local_plate_material_and_grade":None,
      "six_component_wrench_file_and_case_ids":None,
      "installation_access_and_tolerance_notes":None
    }

def bounds_from_centre(centre, dimensions):
    return [
        [round(centre[i] - dimensions[i] / 2.0, 3) for i in range(3)],
        [round(centre[i] + dimensions[i] / 2.0, 3) for i in range(3)],
    ]

def empty_frame_joint():
    return {
      "connection_method":None,
      "drawing_or_specification_reference":None,
      "fastener_specification_and_coordinates_portal_xyz_mm":None,
      "weld_geometry_process_and_inspection":None,
      "fit_up_joint_gap_and_tolerance_reference":None,
      "connected_member_material_grades_and_certificates":None,
      "six_component_wrench_file_and_case_ids":None,
      "joint_stiffness_or_release_model":None,
      "installation_access_and_inspection_notes":None
    }

def build_portal_base_frame_register(manifest):
    """Register support-path geometry from the CAD manifest's canonical proxy definitions."""
    g=manifest["geometry"]
    member_specs=g["base_frame_proxy_members"]
    longitudinal=[dict(x) for x in member_specs if x["member_group"]=="longitudinal_base"]
    transverse=[dict(x) for x in member_specs if x["member_group"]=="transverse_base"]
    uprights=[dict(x) for x in member_specs if x["member_group"]=="upright"]
    crossheads=[dict(x) for x in member_specs if x["member_group"]=="upper_crosshead"]
    base_feet=[dict(x) for x in g["base_foot_envelope_proxies"]]
    markers=g.get("base_anchor_marker_references")
    floor_spec=g.get("studio_floor_reference")
    if (len(longitudinal),len(transverse),len(uprights),len(crossheads),len(base_feet)) != (2,2,2,1,2):
        raise ValueError("CAD manifest must define 2 longitudinal rails, 2 transverse members, 2 uprights, 1 upper crosshead and 2 base-foot envelopes")
    if not isinstance(markers,list) or len(markers)!=4:
        raise ValueError("CAD manifest must define exactly four visual anchor-marker references")
    if not isinstance(floor_spec,dict):
        raise ValueError("CAD manifest must define a separate studio-floor scene reference")
    proxy_specs=longitudinal+transverse+uprights+crossheads+base_feet
    ids=[x.get("member_id") for x in proxy_specs]
    if len(set(ids))!=len(ids) or any(not isinstance(x,str) or not x for x in ids):
        raise ValueError("CAD manifest proxy member IDs must be unique and non-empty")
    for spec in proxy_specs:
        centre=spec.get("centre_portal_xyz_mm")
        dims=spec.get("envelope_dimensions_xyz_mm")
        if (not isinstance(centre,list) or len(centre)!=3 or
            not isinstance(dims,list) or len(dims)!=3 or
            any(not isinstance(v,(int,float)) or not math.isfinite(v) for v in centre+dims) or
            any(v<=0 for v in dims)):
            raise ValueError(f"Invalid proxy geometry in CAD manifest: {spec.get('member_id')}")
    for marker in markers:
        centre=marker.get("centre_portal_xyz_mm") if isinstance(marker,dict) else None
        radius=marker.get("radius_mm") if isinstance(marker,dict) else None
        depth=marker.get("depth_mm") if isinstance(marker,dict) else None
        if (not marker.get("marker_id") or not marker.get("builder_node") or
            not isinstance(centre,list) or len(centre)!=3 or
            any(not isinstance(v,(int,float)) or not math.isfinite(v) for v in centre) or
            not isinstance(radius,(int,float)) or not math.isfinite(radius) or radius<=0 or
            not isinstance(depth,(int,float)) or not math.isfinite(depth) or depth<=0):
            raise ValueError("CAD manifest contains an invalid visual anchor-marker reference")
    floor_centre=floor_spec.get("centre_portal_xyz_mm")
    floor_dims=floor_spec.get("envelope_dimensions_xyz_mm")
    if (not floor_spec.get("builder_node") or not isinstance(floor_centre,list) or len(floor_centre)!=3 or
        not isinstance(floor_dims,list) or len(floor_dims)!=3 or
        any(not isinstance(v,(int,float)) or not math.isfinite(v) for v in floor_centre+floor_dims) or
        any(v<=0 for v in floor_dims)):
        raise ValueError("CAD manifest studio-floor scene geometry is invalid")
    members = []
    for member in longitudinal + transverse + uprights + crossheads + base_feet:
        members.append({**member,
          "bounds_xyz_mm":bounds_from_centre(member["centre_portal_xyz_mm"], member["envelope_dimensions_xyz_mm"]),
          "geometry_status":"VISUAL_PROXY_ENVELOPE_ONLY_NOT_A_SELECTED_STRUCTURAL_SECTION"})
    joints = []
    for rail in longitudinal:
        rail_bounds=bounds_from_centre(rail["centre_portal_xyz_mm"], rail["envelope_dimensions_xyz_mm"])
        for cross in transverse:
            cross_bounds=bounds_from_centre(cross["centre_portal_xyz_mm"], cross["envelope_dimensions_xyz_mm"])
            lo=[max(rail_bounds[0][i],cross_bounds[0][i]) for i in range(3)]
            hi=[min(rail_bounds[1][i],cross_bounds[1][i]) for i in range(3)]
            if any(hi[i] <= lo[i] for i in range(3)):
                raise ValueError(f"Expected proxy-envelope intersection: {rail['member_id']} / {cross['member_id']}")
            dims=[round(hi[i]-lo[i],3) for i in range(3)]
            centre=[round((hi[i]+lo[i])/2.0,3) for i in range(3)]
            joints.append({
              "interface_id":f"{rail['member_id']}__{cross['member_id']}",
              "longitudinal_member_id":rail["member_id"],
              "transverse_member_id":cross["member_id"],
              "proxy_envelope_intersection_bounds_xyz_mm":[lo,hi],
              "proxy_envelope_intersection_centre_xyz_mm":centre,
              "proxy_envelope_intersection_dimensions_xyz_mm":dims,
              "joint_definition":empty_frame_joint(),
              "status":"GEOMETRIC_PROXY_OVERLAP_ONLY_STRUCTURAL_JOINT_UNDEFINED"
            })
    upright_joints=[]
    upright_by_side={"left":next(x for x in uprights if x["centre_portal_xyz_mm"][0] < 0),
                     "right":next(x for x in uprights if x["centre_portal_xyz_mm"][0] > 0)}
    transverse_by_side={"left":next(x for x in transverse if x["centre_portal_xyz_mm"][0] < 0),
                        "right":next(x for x in transverse if x["centre_portal_xyz_mm"][0] > 0)}
    for side in ("left","right"):
        base_member=transverse_by_side[side]
        upright=upright_by_side[side]
        base_bounds=bounds_from_centre(base_member["centre_portal_xyz_mm"],base_member["envelope_dimensions_xyz_mm"])
        upright_bounds=bounds_from_centre(upright["centre_portal_xyz_mm"],upright["envelope_dimensions_xyz_mm"])
        contact_z=base_bounds[1][2]
        if abs(contact_z-upright_bounds[0][2]) > 1e-9:
            raise ValueError(f"Expected base-face contact for {side} upright")
        lo=[max(base_bounds[0][i],upright_bounds[0][i]) for i in range(2)]
        hi=[min(base_bounds[1][i],upright_bounds[1][i]) for i in range(2)]
        dims=[round(hi[i]-lo[i],3) for i in range(2)]
        if any(v <= 0 for v in dims):
            raise ValueError(f"Expected positive face-contact patch for {side} upright")
        upright_joints.append({
          "interface_id":f"{base_member['member_id']}__{upright['member_id']}",
          "base_transverse_member_id":base_member["member_id"],
          "portal_upright_member_id":upright["member_id"],
          "contact_plane_z_portal_mm":contact_z,
          "face_contact_bounds_xy_portal_mm":[lo,hi],
          "face_contact_dimensions_xy_mm":dims,
          "nominal_geometric_contact_area_mm2":round(dims[0]*dims[1],3),
          "nominal_vertical_gap_mm":round(upright_bounds[0][2]-contact_z,3),
          "joint_definition":empty_frame_joint(),
          "status":"GEOMETRIC_FACE_CONTACT_ONLY_STRUCTURAL_JOINT_UNDEFINED"
        })
    upper_joints=[]
    upper_crosshead=crossheads[0]
    crosshead_bounds=bounds_from_centre(upper_crosshead["centre_portal_xyz_mm"],upper_crosshead["envelope_dimensions_xyz_mm"])
    for side in ("left","right"):
        upright=upright_by_side[side]
        upright_bounds=bounds_from_centre(upright["centre_portal_xyz_mm"],upright["envelope_dimensions_xyz_mm"])
        lo=[max(crosshead_bounds[0][i],upright_bounds[0][i]) for i in range(3)]
        hi=[min(crosshead_bounds[1][i],upright_bounds[1][i]) for i in range(3)]
        dims=[round(hi[i]-lo[i],3) for i in range(3)]
        if any(v <= 0 for v in dims):
            raise ValueError(f"Expected proxy overlap at upper crosshead / {side} upright")
        upper_joints.append({
          "interface_id":f"{upper_crosshead['member_id']}__{upright['member_id']}",
          "upper_crosshead_member_id":upper_crosshead["member_id"],
          "portal_upright_member_id":upright["member_id"],
          "proxy_overlap_bounds_xyz_mm":[lo,hi],
          "proxy_overlap_dimensions_xyz_mm":dims,
          "proxy_overlap_volume_mm3":round(dims[0]*dims[1]*dims[2],3),
          "joint_definition":empty_frame_joint(),
          "interpretation":"VISUAL_PROXY_SOLID_INTERPENETRATION_NOT_A_REAL_END_PLATE_GUSSET_DIAPHRAGM_OR_WELDED_JOINT",
          "status":"UPPER_FRAME_PROXY_OVERLAP_STRUCTURAL_JOINT_UNDEFINED"
        })
    base_foot_interactions=[]
    base_support_members=longitudinal+transverse
    for foot in base_feet:
        foot_bounds=bounds_from_centre(foot["centre_portal_xyz_mm"],foot["envelope_dimensions_xyz_mm"])
        for base_member in base_support_members:
            member_bounds=bounds_from_centre(base_member["centre_portal_xyz_mm"],base_member["envelope_dimensions_xyz_mm"])
            lo=[max(foot_bounds[0][i],member_bounds[0][i]) for i in range(3)]
            hi=[min(foot_bounds[1][i],member_bounds[1][i]) for i in range(3)]
            dims=[round(hi[i]-lo[i],3) for i in range(3)]
            if any(v <= 0 for v in dims):
                continue
            base_foot_interactions.append({
              "interface_id":f"{base_member['member_id']}__{foot['member_id']}",
              "base_member_id":base_member["member_id"],
              "base_member_group":base_member["member_group"],
              "foot_envelope_member_id":foot["member_id"],
              "base_member_bounds_xyz_mm":member_bounds,
              "foot_envelope_bounds_xyz_mm":foot_bounds,
              "proxy_overlap_bounds_xyz_mm":[lo,hi],
              "proxy_overlap_dimensions_xyz_mm":dims,
              "proxy_overlap_volume_mm3":round(dims[0]*dims[1]*dims[2],3),
              "minimum_clearance_or_interference_mm":-min(dims),
              "interpretation":"VISUAL_SOLID_PROXY_INTERPENETRATION_NOT_A_SEATED_PLATE_OR_WELDED_CONNECTION",
              "joint_definition":empty_frame_joint(),
              "status":"GEOMETRIC_PROXY_INTERFERENCE_STRUCTURAL_FOOT_INTERFACE_UNDEFINED"
            })
    if len(base_foot_interactions)!=6:
        raise ValueError(f"Expected six AABB intersections between two base-foot envelopes and four base members; got {len(base_foot_interactions)}")
    # Keep the two physical foot-to-frame definition slots distinct from the six
    # visual AABB overlap records above. Each foot envelope currently intersects
    # one transverse proxy and both longitudinal proxies; none is a designed joint.
    base_foot_interfaces=[]
    for foot in base_feet:
        foot_id=foot["member_id"]
        side="left" if foot["centre_portal_xyz_mm"][0] < 0 else "right"
        expected_member_ids={transverse_by_side[side]["member_id"], *(x["member_id"] for x in longitudinal)}
        interactions=[x for x in base_foot_interactions if x["foot_envelope_member_id"]==foot_id]
        actual_member_ids={x["base_member_id"] for x in interactions}
        if len(interactions)!=3 or actual_member_ids!=expected_member_ids:
            raise ValueError(f"Expected {foot_id} to overlap its side transverse proxy and both longitudinal proxies")
        foot_bounds=bounds_from_centre(foot["centre_portal_xyz_mm"],foot["envelope_dimensions_xyz_mm"])
        base_foot_interfaces.append({
          "interface_id":f"{foot_id}__portal_base_frame",
          "base_foot_member_id":foot_id,
          "base_foot_builder_node":foot["builder_node"],
          "base_foot_centre_portal_xyz_mm":foot["centre_portal_xyz_mm"],
          "base_foot_envelope_dimensions_xyz_mm":foot["envelope_dimensions_xyz_mm"],
          "base_foot_bounds_xyz_mm":foot_bounds,
          "associated_base_frame_member_ids":sorted(actual_member_ids),
          "proxy_interaction_interface_ids":sorted(x["interface_id"] for x in interactions),
          "proxy_interaction_count":len(interactions),
          "joint_definition":empty_frame_joint(),
          "interpretation":"ONE_BASE_FOOT_TO_FRAME_DEFINITION_SLOT_LINKED_TO_THREE_VISUAL_AABB_INTERACTIONS_NOT_THREE_STRUCTURAL_JOINTS",
          "status":"BASE_FOOT_ENVELOPE_REGISTERED_STRUCTURAL_INTERFACE_UNDEFINED"
        })
    if len(base_foot_interfaces)!=2:
        raise ValueError(f"Expected two base-foot-to-frame definition slots, found {len(base_foot_interfaces)}")
    floor_centre=floor_spec["centre_portal_xyz_mm"]
    floor_dimensions=floor_spec["envelope_dimensions_xyz_mm"]
    floor_bounds=bounds_from_centre(floor_centre,floor_dimensions)
    base_foot_bottom=min(bounds_from_centre(f["centre_portal_xyz_mm"],f["envelope_dimensions_xyz_mm"])[0][2] for f in base_feet)
    studio_floor_top=floor_bounds[1][2]
    studio_floor_reference={
      "builder_node":floor_spec["builder_node"],
      "centre_portal_xyz_mm":floor_centre,
      "envelope_dimensions_xyz_mm":floor_dimensions,
      "bounds_xyz_mm":floor_bounds,
      "top_z_portal_mm":studio_floor_top,
      "geometry_status":"DECORATIVE_SCENE_FLOOR_NOT_A_SURVEYED_WORKSHOP_SLAB",
      "minimum_base_foot_underside_z_portal_mm":base_foot_bottom,
      "minimum_gap_to_base_foot_envelopes_mm":round(base_foot_bottom-studio_floor_top,3),
      "interpretation":"SCENE_BACKGROUND_ONLY_NO_PHYSICAL_FLOOR_CONTACT_OR_FOUNDATION_BOUNDARY_CONDITION"
    }
    anchors=[]
    for marker in markers:
        x,y,_=marker["centre_portal_xyz_mm"]
        side="left" if x < 0 else "right"
        member=transverse_by_side[side]
        member_bounds=bounds_from_centre(member["centre_portal_xyz_mm"],member["envelope_dimensions_xyz_mm"])
        marker_centre=marker["centre_portal_xyz_mm"]
        marker_dimensions=[2*marker["radius_mm"],2*marker["radius_mm"],marker["depth_mm"]]
        marker_bounds=bounds_from_centre(marker_centre,marker_dimensions)
        contained=all(marker_bounds[0][i] >= member_bounds[0][i] and marker_bounds[1][i] <= member_bounds[1][i] for i in range(3))
        if not contained:
            raise ValueError(f"Anchor marker proxy is unexpectedly outside {member['member_id']}")
        anchors.append({
          "interface_id":marker["marker_id"],
          "builder_node":marker["builder_node"],
          "visual_marker_centre_portal_xyz_mm":marker_centre,
          "visual_marker_diameter_height_mm":[marker_dimensions[0],marker_dimensions[2]],
          "visual_marker_bounds_dimensions_xyz_mm":marker_dimensions,
          "marker_to_member_geometry":{
            "transverse_member_id":member["member_id"],
            "transverse_member_bounds_xyz_mm":member_bounds,
            "visual_marker_bounds_xyz_mm":marker_bounds,
            "marker_aabb_contained_by_transverse_proxy":contained,
            "clearance_from_proxy_bottom_face_mm":round(marker_bounds[0][2]-member_bounds[0][2],3),
            "clearance_from_proxy_top_face_mm":round(member_bounds[1][2]-marker_bounds[1][2],3),
            "interpretation":"VISUAL_DOT_EMBEDDED_INSIDE_TRANSVERSE_PROXY_NOT_A_PLATE_OR_FLOOR_ANCHOR_SURFACE"
          },
          "anchor_definition":{
            "anchor_type_and_specification":None,
            "fastener_or_rod_grade_and_diameter":None,
            "embedment_and_substrate_definition":None,
            "base_member_hole_and_contact_geometry":None,
            "preload_and_installation_procedure":None,
            "six_component_reaction_wrench_file_and_case_ids":None,
            "edge_distance_and_spacing_verification":None,
            "inspection_and_certificate_reference":None
          },
          "status":"VISUAL_MARKER_EMBEDDED_IN_PROXY_FOUNDATION_INTERFACE_UNDEFINED"
        })
    return {
      "status":"VISUAL_FRAME_ENVELOPES_REGISTERED_STRUCTURAL_SECTIONS_AND_JOINTS_UNDEFINED",
      "coordinate_system":"PORTAL_XYZ_MM",
      "member_geometry_classification":"PROXY_AABB_ONLY_NOT_A_STRUCTURAL_SECTION_OR_FABRICATION_MODEL",
      "members":members,
      "rail_to_transverse_member_interfaces":joints,
      "transverse_member_to_upright_interfaces":upright_joints,
      "upper_crosshead_to_upright_interfaces":upper_joints,
      "base_foot_to_frame_interfaces":base_foot_interfaces,
      "base_member_to_foot_envelope_interactions":base_foot_interactions,
      "studio_floor_reference":studio_floor_reference,
      "base_frame_anchor_marker_references":anchors,
      "required_structural_inputs":[
        "selected_standard_or_built_up_section_and_grade_for_each_member",
        "member_end_preparation_and_connection_geometry_at_all_four_rail_intersections",
        "base_transverse_to_upright_connection_geometry_and_inspection",
        "upper_crosshead_to_upright_connection_geometry_and_inspection",
        "weld_or_fastener_specification_and_inspection",
        "physical_base_foot_plate_geometry_and_connection_to_transverse_members",
        "surveyed_floor_slab_contact_datum_substrate_and_anchor_design",
        "concurrent_six_component_reaction_wrenches_and_support_stiffness"
      ]
    }

def build():
    geom=json.loads(GEOM.read_text())
    interfaces=json.loads(INTERFACES.read_text())
    fea=json.loads(FEA.read_text())
    manifest=json.loads(MANIFEST.read_text())
    if not geom["plate_crosscheck"]["passed"]:
        raise ValueError("Corrected GLB axis map must pass plate cross-check first")
    if interfaces["registered_bearing_mounting_foot_count"]!=9:
        raise ValueError("Expected nine bearing feet in the corrected interface register")
    feet=[]
    for item in interfaces["interfaces"]:
        g=item.get("cad_mounting_foot_geometry")
        if not g: continue
        fasteners=[]
        foot_c=g["module_centre_xyz_mm"]
        for visual in g["visual_fastener_objects"]:
            vc=visual["module_centre_mm"]
            fasteners.append({
              "visual_node_name":visual["node_name"],
              "visual_centre_module_xyz_mm":vc,
              "visual_centre_portal_xyz_mm":visual["portal_centre_mm"],
              "visual_mesh_envelope_dimensions_mm":visual["module_mesh_envelope_dimensions_mm"],
              "centre_offset_from_foot_module_xyz_mm":[round(vc[i]-foot_c[i],3) for i in range(3)],
              "role":"REFERENCE_ONLY_NOT_A_HOLE_OR_FASTENER_REQUIREMENT"
            })
        portal_c=g["portal_centre_xyz_mm"]
        module_dims=g["module_envelope_dimensions_xyz_mm"]
        portal_dims=[module_dims[1],module_dims[0],module_dims[2]]
        portal_bounds=bounds_from_centre(portal_c,portal_dims)
        plate_top=fea["geometry"]["plate_bounds_xyz_mm"]["z"][1]
        contact_z=portal_bounds[0][2]
        contact_bounds_xy=[[portal_bounds[0][0],portal_bounds[0][1]],
                           [portal_bounds[1][0],portal_bounds[1][1]]]
        plate_bounds=fea["geometry"]["plate_bounds_xyz_mm"]
        edge_clearance={
          "x_negative":round(portal_bounds[0][0]-plate_bounds["x"][0],3),
          "x_positive":round(plate_bounds["x"][1]-portal_bounds[1][0],3),
          "y_negative":round(portal_bounds[0][1]-plate_bounds["y"][0],3),
          "y_positive":round(plate_bounds["y"][1]-portal_bounds[1][1],3)
        }
        relief=fea["geometry"]["reducer_relief_bounds_xyz_mm"]
        relief_dx=max(relief[0][0]-portal_bounds[1][0],portal_bounds[0][0]-relief[1][0],0.0)
        relief_dy=max(relief[0][1]-portal_bounds[1][1],portal_bounds[0][1]-relief[1][1],0.0)
        relief_overlap=(relief_dx==0.0 and relief_dy==0.0)
        feet.append({
          "interface_id":item["id"],
          "component":item["component"],
          "bearing_reference":item["bearing_reference"],
          "source_glb_foot_node":g["source_glb_node_name"],
          "foot_centre_module_xyz_mm":g["module_centre_xyz_mm"],
          "foot_centre_portal_xyz_mm":portal_c,
          "foot_module_aabb_xyz_mm":g["module_aabb_xyz_mm"],
          "foot_envelope_dimensions_xyz_mm":module_dims,
          "foot_portal_aabb_xyz_mm":portal_bounds,
          "foot_portal_envelope_dimensions_xyz_mm":portal_dims,
          "foot_bottom_and_top_z_module_mm":[g["bottom_z_module_mm"],g["top_z_module_mm"]],
          "plate_contact_geometry_reference":{
            "plate_top_z_portal_mm":plate_top,
            "foot_lower_face_z_portal_mm":contact_z,
            "nominal_vertical_gap_mm":round(contact_z-plate_top,3),
            "contact_face_bounds_xy_portal_mm":contact_bounds_xy,
            "contact_face_dimensions_xy_portal_mm":[portal_dims[0],portal_dims[1]],
            "nominal_geometric_contact_area_mm2":round(portal_dims[0]*portal_dims[1],3),
            "plate_planform_inclusion_check":{
              "footprint_within_plate_outer_bounds":all(v>=0 for v in edge_clearance.values()),
              "outer_edge_clearance_xy_mm":edge_clearance,
              "reducer_relief_planar_overlap":relief_overlap,
              "reducer_relief_planar_clearance_mm":round(math.hypot(relief_dx,relief_dy),3),
              "calculation":"AABB_PLAN_VIEW_ONLY_NO_TOLERANCE_OR_STRESS_CHECK"
            },
            "interpretation":"GEOMETRIC_FOOTPRINT_ONLY_NO_FASTENER_TOPOLOGY_CONTACT_PRESSURE_OR_LOAD_SHARE"
          },
          "visual_fastener_references":fasteners,
          "joint_definition":empty_joint(),
          "status":"GEOMETRY_REFERENCE_ONLY_JOINT_UNDEFINED"
        })
    if len(feet)!=9:
        raise ValueError(f"Expected nine independent bearing foot interfaces; got {len(feet)}")
    portal_base_frame=build_portal_base_frame_register(manifest)
    base_members={m["member_id"]:m for m in portal_base_frame["members"]}
    standoff_interface=next(x for x in interfaces["interfaces"] if x["id"]=="four_module_foundation_standoffs")
    standoffs=[]
    for i,p in enumerate(standoff_interface["station_points"],1):
        portal_c=p["portal_xyz_mm"]
        rail_id="front_base_longitudinal_proxy" if portal_c[1] < 0 else "rear_base_longitudinal_proxy"
        rail=base_members[rail_id]
        rail_bounds=rail["bounds_xyz_mm"]
        half=[v/2.0 for v in fea["geometry"]["standoff_envelope_mm"]]
        foot_xy=[[round(portal_c[0]-half[0],3),round(portal_c[1]-half[1],3)],
                 [round(portal_c[0]+half[0],3),round(portal_c[1]+half[1],3)]]
        standoff_bottom=round(portal_c[2]-half[2],3)
        rail_top=rail_bounds[1][2]
        rail_footprint_clearance={
          "x_negative":round(foot_xy[0][0]-rail_bounds[0][0],3),
          "x_positive":round(rail_bounds[1][0]-foot_xy[1][0],3),
          "y_negative":round(foot_xy[0][1]-rail_bounds[0][1],3),
          "y_positive":round(rail_bounds[1][1]-foot_xy[1][1],3)
        }
        standoffs.append({
          "id":f"module_standoff_{i}",
          "module_centre_xyz_mm":p["module_xyz_mm"],
          "portal_centre_xyz_mm":portal_c,
          "envelope_dimensions_xyz_mm":fea["geometry"]["standoff_envelope_mm"],
          "plate_outer_edge_envelope_margin_mm":{"x":19.0,"y":19.0},
          "supporting_base_member_reference":{
            "member_id":rail_id,
            "builder_node":rail["builder_node"],
            "member_bounds_xyz_mm":rail_bounds,
            "member_geometry_status":rail["geometry_status"]
          },
          "support_contact_geometry_reference":{
            "standoff_underside_z_portal_mm":standoff_bottom,
            "base_member_top_z_portal_mm":rail_top,
            "nominal_vertical_gap_mm":round(standoff_bottom-rail_top,3),
            "standoff_footprint_bounds_xy_portal_mm":foot_xy,
            "base_member_bounds_xy_portal_mm":[rail_bounds[0][:2],rail_bounds[1][:2]],
            "footprint_within_base_member_planform":all(v>=0 for v in rail_footprint_clearance.values()),
            "base_member_edge_clearance_xy_mm":rail_footprint_clearance,
            "minimum_base_member_edge_clearance_mm":min(rail_footprint_clearance.values()),
            "nominal_footprint_area_mm2":round(fea["geometry"]["standoff_envelope_mm"][0]*fea["geometry"]["standoff_envelope_mm"][1],3),
            "calculation":"AABB_PLAN_VIEW_ONLY_NO_TOLERANCE_OR_STRESS_CHECK",
            "interpretation":"GEOMETRIC_ENVELOPE_CONTACT_ONLY_NOT_A_BOLTED_OR_WELDED_JOINT"
          },
          "plate_to_standoff_joint":empty_joint(),
          "standoff_to_portal_frame_joint":empty_joint(),
          "status":"GEOMETRY_REFERENCE_ONLY_BOTH_JOINTS_UNDEFINED"
        })
    return {
      "study":"tr24x5_v3_joint_definition_input_register_v1",
      "status":"INPUT_TEMPLATE_GEOMETRY_POPULATED_PLATE_AND_FRAME_JOINTS_AND_WRENCHES_MISSING",
      "purpose":"Collect real attachment, base-frame continuity and foundation data for the nine bearing feet, four module standoffs and portal base frame before local plate FEA.",
      "units":{"length":"mm","force":"N","moment":"N.mm","torque":"N.m"},
      "source_files":[str(GEOM.relative_to(ROOT)),str(INTERFACES.relative_to(ROOT)),str(FEA.relative_to(ROOT)),
                      "cad/robot/builders/build_tr24x5_dual_screw_bench_portal_concept_v3.py",
                      str(MANIFEST.relative_to(ROOT))],
      "coordinate_system":geom["coordinate_frames"],
      "plate_geometry":{
        "bounds_xyz_mm":fea["geometry"]["plate_bounds_xyz_mm"],
        "nominal_thickness_mm":fea["geometry"]["plate_nominal_thickness_mm"],
        "relief_bounds_xyz_mm":fea["geometry"]["reducer_relief_bounds_xyz_mm"],
        "relief_open_edge":fea["geometry"]["reducer_relief_open_edge"],
        "minimum_local_thickness_mm":fea["geometry"]["remaining_local_thickness_mm"]
      },
      "bearing_foot_joints":feet,
      "module_standoff_joints":standoffs,
      "portal_base_frame_interfaces":portal_base_frame,
      "global_inputs":{
        "plate_material_grade_and_certificate":None,
        "bearing_housing_material_grade_and_certificate":None,
        "standoff_material_grade_and_certificate":None,
        "portal_frame_material_grade_and_certificate":None,
        "governing_concurrent_load_case_register":None,
        "solver_and_analysis_method_approval":None
      },
      "visual_geometry_warning":[
        "The foot blocks are solid visual boxes. The source builder does not cut bolt holes in them.",
        "The 6 mm diameter x 6 mm long cylinders are separate visual primitives overlapping the solid foot. They are not inserted fasteners and are not hole geometry.",
        "Visual cylinder centres are recorded only to help locate the presentation detail; do not copy them into hole_geometry_and_centres_module_xy_mm without an actual engineering decision.",
        "The visual cylinders are not M6 specifications and must not be treated as actual bolts.",
        "The 1000x80x50 longitudinal, 80x680x50 transverse base members and 60x60x1080 uprights are visual proxy envelopes, not selected steel sections or fabrication details.",
        "The two 60x60 upright bottoms meet the transverse base proxy top faces at Z=60 mm over 60x60 mm patches; this is geometric face contact, not a welded or bolted joint.",
        "The upper crosshead proxy and each upright proxy overlap over a 60x60x80 mm volume; this is an intentional-looking visual solid overlap only, not a defined end plate, gusset, diaphragm, weld or bolted connection.",
        "Each 160x680x20 base foot envelope overlaps its 80x680x50 transverse member proxy by 80x680x15 mm; this is visual solid interpenetration, not a defined foot plate, seat, weld or bolted connection.",
        "The Blender STUDIO FLOOR top face is at Z=-6 mm while the base-foot proxy undersides are at Z=+5 mm, leaving an 11 mm visual gap; it is a scene background, not a surveyed slab or support boundary condition.",
        "The four calculated rail-to-transverse intersections are AABB overlaps between visual proxies; they do not establish a weld, bolt, cut, fit-up or structural load path.",
        "The four anchor-marker cylinders are visual location markers only; no anchor, foundation substrate, embedment or base-member hole is defined.",
        "Each standoff is geometrically located above a longitudinal base-member proxy with zero nominal vertical gap; this is not proof of fastening, contact pressure or support stiffness."
      ],
      "completion_gate":{
        "all_nine_bearing_foot_joint_definitions_complete":False,
        "all_eight_standoff_connection_definitions_complete":False,
        "all_four_base_rail_to_transverse_joints_defined":False,
        "all_two_base_transverse_to_upright_joints_defined":False,
        "all_two_upper_crosshead_to_upright_joints_defined":False,
        "both_base_foot_interfaces_defined":False,
        "physical_floor_slab_contact_and_anchor_design_defined":False,
        "foundation_slab_and_anchor_design_defined":False,
        "base_frame_structural_sections_and_materials_defined":False,
        "continuous_plate_to_foundation_support_path_defined":False,
        "material_certificates_available":False,
        "concurrent_six_component_wrenches_available":False,
        "local_plate_fea_authorized":False
      },
      "decision":"This is an input collection template, not a joint or frame design. No holes, fasteners, welds, anchors, section grades, loads, support stiffness or material properties have been invented. Local plate FEA remains blocked."
    }

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output",type=Path,default=DEFAULT)
    a=p.parse_args()
    result=build()
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n")
    print("bearing_feet=",len(result["bearing_foot_joints"]),
          "standoffs=",len(result["module_standoff_joints"]),
          "rail_cross_joints=",len(result["portal_base_frame_interfaces"]["rail_to_transverse_member_interfaces"]),
          "upright_base_joints=",len(result["portal_base_frame_interfaces"]["transverse_member_to_upright_interfaces"]),
          "upper_crosshead_joints=",len(result["portal_base_frame_interfaces"]["upper_crosshead_to_upright_interfaces"]),
          "base_foot_interfaces=",len(result["portal_base_frame_interfaces"]["base_foot_to_frame_interfaces"]),
          "base_foot_proxy_interactions=",len(result["portal_base_frame_interfaces"]["base_member_to_foot_envelope_interactions"]),
          "floor_gap_mm=",result["portal_base_frame_interfaces"]["studio_floor_reference"]["minimum_gap_to_base_foot_envelopes_mm"],
          "anchor_markers=",len(result["portal_base_frame_interfaces"]["base_frame_anchor_marker_references"]),
          "fea_authorized=",result["completion_gate"]["local_plate_fea_authorized"])
if __name__=="__main__":main()
