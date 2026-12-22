#!/usr/bin/env python3
"""Merge reproducible V2 build and mesh-validation reports with mass/geometry metadata."""
from pathlib import Path
import json, math

ROOT=Path("/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
BUILD=ROOT/"cad/reports/robot/front_arm_twin_rail_captured_guide_study_v2.json"
VALIDATION=ROOT/"cad/reports/robot/front_arm_twin_rail_captured_guide_study_v2_collision_validation.json"
OUT=BUILD

d=json.loads(BUILD.read_text(encoding="utf-8"))
v=json.loads(VALIDATION.read_text(encoding="utf-8"))
assert v["total_exact_intersections"]==0
assert v["core_pair_checks"]==486 and v["retention_pair_checks"]==840
assert v["max_endpoint_alignment_error_mm"]<0.001
assert v["bounds"]["stowed"]["span_mm"]==[310.0,160.0,82.0]
assert v["bounds"]["deployed"]["span_mm"]==[575.897,160.0,82.0]

rho=7850e-9
crosshead_area=25*24-(25-6)*(24-6)
crossheads_mass=3*crosshead_area*150*rho
tie_webs_mass=8*26*12*20*rho
root_plate_mass=12*160*14*rho
lug_stowed=-48.0-3.0
lug_deployed=-48.0-91.6323333333
track_length=(max(lug_stowed,lug_deployed)+12.0)-(min(lug_stowed,lug_deployed)-12.0)
track_rails_mass=6*track_length*12*2*rho
end_stops_mass=6*2*12*24*rho
lug_rings_mass=3*(math.pi*(10**2-5**2))*8*rho
lug_necks_mass=3*24*8*4*rho
added_mass=sum((crossheads_mass,tie_webs_mass,root_plate_mass,track_rails_mass,
                end_stops_mass,lug_rings_mass,lug_necks_mass))
profile_mass=d["mass"]["four_stage_pair_profiles_kg_per_arm"]

d["status"]="validated_sampled_geometry"
d["geometry"]["overlap_reserve_mm"]=172.3676666667-150.0
d["guide_liner_material_candidate"]={
    "grade":"igus iglide G (previously G300)",
    "status":"preliminary_candidate_not_approved",
    "manufacturer_static_surface_pressure_MPa_at_20C":11600*0.006894757293,
    "manufacturer_static_surface_pressure_MPa_at_130C":5800*0.006894757293,
    "manufacturer_dry_dynamic_friction_vs_steel":[0.08,0.15],
    "manufacturer_dry_pv_limit_MPa_m_s_at_20C":12000*0.006894757293*0.00508,
    "candidate_density_kg_m3":1450,
    "counterface":"hardened wear-resistant corrosion-protected steel; exact grade/hardness/finish not specified",
    "flat_pad_qualification":"not_confirmed; source pressure/PV data are from manufacturer bushing geometry",
    "screen_reference":"docs/mechanical/guide-liner-material-screen-v1.md"
}
for gi in d.get("guide_interfaces",[]):
    gi["material_candidate"]="igus iglide G (previously G300)"
    gi["material_status"]="preliminary_candidate_not_approved"
    gi["counterface_candidate"]="hardened wear-resistant corrosion-protected steel to be specified"
    gi["flat_pad_qualification"]="not confirmed; manufacturer bushing data only"
d["geometry"]["stage_relative_motion_mm"]=abs(-91.6323333333-(-3.0))
d["geometry"]["exact_mesh_bounds_from_validation"]=v["bounds"]
d["geometry"]["envelope_is_exact_mesh_bounds"]=True
d["crossheads"]["overall_span_Y_mm"]=150.0
d["crossheads"]["support_spacing_assumption_mm"]=80.0
d["crossheads"]["analytical_result_applies_directly"]=False
d["retention_envelope"].update({
    "relative_lug_centres_host_local_X_mm":{"stowed":lug_stowed,"deployed":lug_deployed},
    "track_length_each_interface_mm":track_length,
    "nominal_slot_height_mm":21.0,
    "nominal_lug_to_slot_vertical_clearance_each_face_mm":0.5,
    "nominal_end_stop_clearance_each_end_mm":1.0,
    "sweep_checked_frames":v["retention_frame_count"]
})
# Candidate iglide G pad volume: 8 vertical + 8 lateral pads per interface.
liner_density_kg_per_mm3=1.45e-6
liner_mass_by_interface={}
for gi in d.get("guide_interfaces",[]):
    t=gi["liner_t_mm"]
    length=gi["bearing_face_length_mm"]
    width=gi["bearing_face_width_mm"]
    child_h=gi["child_height_mm"]
    vertical_volume=8*length*width*t
    lateral_volume=8*length*t*(child_h-4.0)
    liner_mass_by_interface[gi["interface"]]=(vertical_volume+lateral_volume)*liner_density_kg_per_mm3
candidate_liner_mass=sum(liner_mass_by_interface.values())

d["mass"].update({
    "candidate_iglide_G_liner_mass_estimate_kg_per_arm":candidate_liner_mass,
    "candidate_iglide_G_liner_mass_by_interface_kg":liner_mass_by_interface,
    "total_modelled_steel_proxy_plus_candidate_liner_kg_per_arm":profile_mass+added_mass+candidate_liner_mass,
    "total_modelled_steel_proxy_plus_candidate_liner_kg_eight_arms":(profile_mass+added_mass+candidate_liner_mass)*8,
    "candidate_liner_mass_is_estimate_not_procurement_bom":True,
    "modelled_additional_component_mass_estimate_kg_per_arm":added_mass,
    "modelled_additional_components":{
        "three_RHS_crossheads_kg":crossheads_mass,
        "eight_pair_tie_webs_kg":tie_webs_mass,
        "base_root_mount_plate_kg":root_plate_mass,
        "six_retention_slot_rails_kg":track_rails_mass,
        "six_retention_end_stops_kg":end_stops_mass,
        "three_retention_lugs_kg":lug_rings_mass,
        "three_lug_necks_kg":lug_necks_mass
    },
    "total_modelled_steel_proxy_mass_estimate_kg_per_arm":profile_mass+added_mass,
    "total_modelled_steel_proxy_mass_estimate_kg_eight_arms":(profile_mass+added_mass)*8,
    "additional_mass_estimate_assumes_solid_nonmerged_parts":True,
    "mass_excludes_fasteners_weld_metal_actuators_wires_guide_liners_and_other_hardware":True
})
d["guide_liner_material_candidate"]["pad_objects_count"]=v.get("guide_pad_material_metadata_audit",{}).get("guide_pad_mesh_objects",0)
d["guide_liner_material_candidate"]["metadata_tagged_pad_objects_count"]=v.get("guide_pad_material_metadata_audit",{}).get("candidate_metadata_complete_objects",0)
d["guide_liner_material_candidate"]["metadata_audit_status"]=v.get("guide_pad_material_metadata_audit",{}).get("status","missing")
d["validation"]={
    "core_sampled_frames":v["core_sampled_frames"],
    "guide_pad_material_metadata_audit":v.get("guide_pad_material_metadata_audit",{}),
    "core_pair_checks":v["core_pair_checks"],
    "core_exact_intersections":v["core_exact_intersections"],
    "retention_frames_checked":v["retention_frame_count"],
    "retention_pair_checks":v["retention_pair_checks"],
    "retention_exact_intersections":v["retention_exact_intersections"],
    "total_exact_intersections":v["total_exact_intersections"],
    "max_endpoint_alignment_error_mm":v["max_endpoint_alignment_error_mm"]
}
d["unresolved"]=[
    "Distal crosshead-to-rail and base root plate joints are conceptual; weld geometry, size, strength and fatigue are not analysed.",
    "Pair tie webs are conceptual solid bridge blocks; a validated powered drive yoke, synchronization mechanism and torsional load path are not defined.",
    "The retention lug/cage is a travel envelope. No locking pin, receiver ears/holes or manual lock procedure is modelled; endpoint stops are not impact rated.",
    "The 10 mm lug bore is only a visual/configuration placeholder, not a selected pin or hole diameter.",
    "The 25x24x3 RHS crosshead has 150 mm modelled overall length; the earlier 80 mm beam calculation does not directly qualify this geometry or its joints.",
    "iglide G is only a preliminary liner candidate; flat-pad pressure/PV validation, counterface grade/hardness/finish, creep, wear, temperature and moisture limits remain unapproved.",
    "The 0.3-0.5 mm guide clearances and 0.5 mm retention-slot clearances are nominal; manufacturing, coating, thermal and alignment tolerance stacks are absent.",
    "No cumulative multi-stage deflection, torsion, shear, local/global buckling, joint flexibility, fatigue or actuator force/impact energy analysis.",
    "No full collision sweep against vehicle, chassis, suspension, terminal, wires or neighbouring robots.",
    "No FEA, physical load test, measured vehicle axle/corner loads or safety certification."
]
d["decisions"]=[
    "V2 is a separate scene; neither the V1 study scene nor the production V5 scene was modified.",
    "The lighter RHS wall schedule and geometry-derived liners were applied to a new twin-rail scene; guide pads carry unapproved iglide G candidate metadata only.",
    "Three distal RHS crossheads, eight pair tie webs and three configurable retention lug/slot cages were modelled.",
    "Exact mesh bounds and sampled interface/retention sweeps are recorded in this report and the companion collision-validation report.",
    "No fabrication or vehicle lifting is authorised; structural joints, pin/receiver, actuator force and vehicle integration remain open."
]
OUT.write_text(json.dumps(d,indent=2),encoding="utf-8")
print("STATUS",d["status"])
print("PROFILE_MASS_KG_PER_ARM",round(profile_mass,3))
print("ADDED_COMPONENTS_ESTIMATE_KG_PER_ARM",round(added_mass,3))
print("TOTAL_MODELLED_STEEL_PROXY_KG_PER_ARM",round(profile_mass+added_mass,3))
print("TOTAL_EIGHT_ARMS_KG",round((profile_mass+added_mass)*8,2))
print("OVERLAP_RESERVE_MM",round(d["geometry"]["overlap_reserve_mm"],3))
print("STOWED_BOUNDS",v["bounds"]["stowed"]["span_mm"])
print("DEPLOYED_BOUNDS",v["bounds"]["deployed"]["span_mm"])
print("CORE_PAIRS",v["core_pair_checks"],"RETENTION_PAIRS",v["retention_pair_checks"])
print("EXACT_HITS",v["total_exact_intersections"],"ALIGNMENT_MAX_MM",v["max_endpoint_alignment_error_mm"])
