#!/usr/bin/env python3
"""First-order line-weld group comparison for V8 attachment alternatives.

Compares a short-toe plus end-return weld group and external mounting ears.
No code allowables, no weld/fastener selection, no structural release.
All dimensions and forces are scenario assumptions, not measured parts.
"""
from __future__ import annotations
import csv, json, math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ACT = ROOT / "simulation/results/twin_rail_v2_actuator_force_screen_v1.json"
OUT = ROOT / "simulation/results/front_arm_v8_attachment_alternative_transfer_screen_v1.json"
CSV = ROOT / "simulation/results/front_arm_v8_attachment_alternative_transfer_screen_v1.csv"
act = json.loads(ACT.read_text(encoding="utf-8"))
F_BASE = 1228.831542077611
F_HIGH = float(act["scenarios"]["interface_summary"]["I1"]["conservative_screen"]["candidate_rated_thrust_with_service_factor_2_N"])
LOADS = [
    ("legacy_base_1p229kN", F_BASE, "Historical V2/V6 comparison load; not recalibrated for the final assembly."),
    ("legacy_high_2p176kN", F_HIGH, "Historical I1 sensitivity: mu=0.30, 5 deg, hypothetical 500 N lateral tip load, 2 s travel and service factor 2; not measured rated/stall/stop force."),
]
LEGS = (2.5, 3.0, 3.5)
RETURNS = (4.0, 6.0, 8.0)
EY_SADDLE = (12.0, 16.75)
X0, X1 = 3.0, 25.0
TOE_Z = 30.0
SADDLE_LOAD_Z = 44.5
EAR_X0, EAR_X1 = 3.0, 25.0
EAR_Z0, EAR_Z1 = 13.0, 37.0
EAR_CENTER_Z = 25.0
EAR_LOAD_ZS = (25.0, 44.5)
EAR_EY = 12.0  # 12 mm ear from RHS Y=38 to outer face Y=50, allowing 9.5 mm nominal M5 engagement.


def line_segments_total(segs):
    return sum(math.hypot(x2-x1, z2-z1) for x1,z1,x2,z2 in segs)


def weld_group(segs, load_N: float, load_x_mm: float, load_z_mm: float, e_y_mm: float, leg_mm: float, samples_per_segment: int = 500):
    """Elastic planar line group plus out-of-plane normal line load.

    x-z is the weld-group plane. F is applied along +X. M_y comes from
    vertical offset to the group centroid; M_z comes from Y eccentricity.
    """
    samples=[]
    for x1,z1,x2,z2 in segs:
        length=math.hypot(x2-x1,z2-z1)
        if length <= 0: raise ValueError("zero-length weld segment")
        dl=length/samples_per_segment
        for i in range(samples_per_segment):
            t=(i+0.5)/samples_per_segment
            samples.append((x1+t*(x2-x1), z1+t*(z2-z1), dl))
    L=sum(p[2] for p in samples)
    xb=sum(x*dl for x,z,dl in samples)/L
    zb=sum(z*dl for x,z,dl in samples)/L
    J=sum(((x-xb)**2+(z-zb)**2)*dl for x,z,dl in samples)
    Ix=sum((x-xb)**2*dl for x,z,dl in samples)
    if J <= 0 or Ix <= 0: raise ValueError("degenerate weld group")
    My=load_N*(load_z_mm-zb)
    Mz=load_N*e_y_mm
    qd=load_N/L
    throat=leg_mm/math.sqrt(2.0)
    worst=None
    for x,z,dl in samples:
        dx=x-xb; dz=z-zb
        qx=qd-My*dz/J
        qz=My*dx/J
        qn=Mz*dx/Ix
        qshear=math.hypot(qx,qz)
        tau=qshear/throat
        sigma=abs(qn)/throat
        vm=math.sqrt(sigma*sigma+3.0*tau*tau)
        item={"von_mises_indicator_MPa":vm,"shear_indicator_MPa":tau,"normal_indicator_MPa":sigma,
              "x_mm":x,"z_mm":z,"shear_line_force_N_per_mm":qshear,
              "normal_line_force_N_per_mm":abs(qn)}
        if worst is None or vm>worst["von_mises_indicator_MPa"]: worst=item
    return {
        "weld_length_per_side_mm":L,
        "group_centroid_xz_mm":[xb,zb],
        "line_group_J_mm3":J,
        "line_group_Ix_mm3":Ix,
        "load_line_xz_mm":[load_x_mm,load_z_mm],
        "load_to_group_vertical_eccentricity_mm":load_z_mm-zb,
        "out_of_plane_eccentricity_mm":e_y_mm,
        "load_N_per_side":load_N,
        "assumed_weld_leg_mm_not_selected":leg_mm,
        "geometric_throat_mm":throat,
        "peak_indicator":worst,
        "allowable_MPa":None,
        "screen_pass":None,
        "method_note":"Elastic line-weld-group sensitivity only; no base-metal/weld-metal allowable, no code factors, no HAZ, local RHS wall flexibility, weld termination concentration, fatigue, plasticity, distortion or contact-sharing model.",
    }


def toe_return_segments(return_height: float):
    if return_height < 0 or TOE_Z + return_height > 39.5 + 1e-9:
        raise ValueError("return must remain within the nominal RHS flat-sidewall band")
    return [(X0,TOE_Z,X1,TOE_Z),(X0,TOE_Z,X0,TOE_Z+return_height),(X1,TOE_Z,X1,TOE_Z+return_height)]


def legacy_c_segments():
    return [(3.0,18.0,25.0,18.0),(3.0,18.0,3.0,39.5),(25.0,18.0,25.0,39.5)]


def ear_perimeter_segments():
    return [(EAR_X0,EAR_Z0,EAR_X1,EAR_Z0),(EAR_X1,EAR_Z0,EAR_X1,EAR_Z1),
            (EAR_X1,EAR_Z1,EAR_X0,EAR_Z1),(EAR_X0,EAR_Z1,EAR_X0,EAR_Z0)]


def main():
    rows=[]
    for load_id,F,basis in LOADS:
        for side_share_name,side_share in (("one_side_full",1.0),("symmetric_half_each",0.5)):
            P=F*side_share
            for h in RETURNS:
                for leg in LEGS:
                    for ey in EY_SADDLE:
                        segs=toe_return_segments(h)
                        g=weld_group(segs,P,18.0,SADDLE_LOAD_Z,ey,leg)
                        g.update({"architecture":"short_toe_plus_end_returns","variant_id":f"toe22_return{int(h)}",
                                  "return_height_mm":h,"path_length_both_sides_mm":2*line_segments_total(segs),
                                  "load_case":load_id,"distribution":side_share_name,"total_load_N":F,
                                  "side_load_share":side_share,"basis":basis,"ear_mount_shift_mm":0.0})
                        rows.append(g)
            for load_z in EAR_LOAD_ZS:
                for leg in LEGS:
                    segs=ear_perimeter_segments()
                    g=weld_group(segs,P,18.0,load_z,EAR_EY,leg)
                    shift=load_z-EAR_CENTER_Z
                    g.update({"architecture":"external_ears_12mm","variant_id":"ear22x12x24",
                              "ear_dimensions_mm":[22.0,12.0,24.0],"ear_center_z_mm":EAR_CENTER_Z,
                              "ear_perimeter_mm_per_side":line_segments_total(segs),
                              "path_length_both_sides_mm":2*line_segments_total(segs),
                              "load_case":load_id,"distribution":side_share_name,"total_load_N":F,
                              "side_load_share":side_share,"basis":basis,"load_z_mm":load_z,
                              "required_mount_shift_mm":shift,"out_of_plane_eccentricity_mm":EAR_EY})
                    rows.append(g)
        # Uniform legacy C comparator, same method and side-load basis.
        segs=legacy_c_segments()
        for leg in LEGS:
            g=weld_group(segs,F,18.0,SADDLE_LOAD_Z,EY_SADDLE[0],leg)
            g.update({"architecture":"legacy_C_uniform_line_group_comparator","variant_id":"legacy_C_65mm_each",
                      "path_length_both_sides_mm":2*line_segments_total(segs),"load_case":load_id,
                      "distribution":"one_side_full","total_load_N":F,"side_load_share":1.0,"basis":basis})
            rows.append(g)

    # Pull the high-load representative values with a consistent unweighted line-group implementation.
    def find(arch, variant, load, distribution, leg, ey=None, load_z=None):
        candidates=[r for r in rows if r["architecture"]==arch and r["variant_id"]==variant and r["load_case"]==load and r["distribution"]==distribution and r["assumed_weld_leg_mm_not_selected"]==leg]
        if ey is not None: candidates=[r for r in candidates if abs(r["out_of_plane_eccentricity_mm"]-ey)<1e-9]
        if load_z is not None: candidates=[r for r in candidates if abs(r["load_z_mm"]-load_z)<1e-9]
        return candidates[0]
    base=find("legacy_C_uniform_line_group_comparator","legacy_C_65mm_each","legacy_high_2p176kN","one_side_full",3.0,ey=12.0)
    toe0=weld_group([(X0,TOE_Z,X1,TOE_Z)],F_HIGH,18.0,SADDLE_LOAD_Z,12.0,3.0)
    ret6=find("short_toe_plus_end_returns","toe22_return6","legacy_high_2p176kN","one_side_full",3.0,ey=12.0)
    ret8=find("short_toe_plus_end_returns","toe22_return8","legacy_high_2p176kN","one_side_full",3.0,ey=12.0)
    ear_new=find("external_ears_12mm","ear22x12x24","legacy_high_2p176kN","one_side_full",3.0,load_z=25.0)
    ear_old=find("external_ears_12mm","ear22x12x24","legacy_high_2p176kN","one_side_full",3.0,load_z=44.5)
    comparison={
        "load_case":"legacy_high_2p176kN_one_side_full_leg3mm",
        "uniform_method_toe_only_indicator_MPa":toe0["peak_indicator"]["von_mises_indicator_MPa"],
        "legacy_C_uniform_indicator_MPa":base["peak_indicator"]["von_mises_indicator_MPa"],
        "short_toe_plus_6mm_returns_indicator_MPa":ret6["peak_indicator"]["von_mises_indicator_MPa"],
        "short_toe_plus_8mm_returns_indicator_MPa":ret8["peak_indicator"]["von_mises_indicator_MPa"],
        "short_toe_plus_6mm_returns_path_both_sides_mm":68.0,
        "short_toe_plus_8mm_returns_path_both_sides_mm":76.0,
        "ear_12mm_mount_shift_to_Z25_indicator_MPa":ear_new["peak_indicator"]["von_mises_indicator_MPa"],
        "ear_12mm_keep_legacy_Z44p5_load_indicator_MPa":ear_old["peak_indicator"]["von_mises_indicator_MPa"],
        "toe_only_path_both_sides_mm":44.0,
        "toe_plus_8mm_returns_path_both_sides_mm":76.0,
        "legacy_C_path_both_sides_mm":130.0,
        "external_ear_perimeter_path_both_sides_mm":184.0,
        "interpretation":"The external ear has the lowest line-group indicator only when the mating load point is moved down to the ear centre Z=25 mm; keeping the legacy load point at Z=44.5 mm raises its indicator. The 6 mm short returns give 137.09 MPa and retain 3.5 mm nominal margin to the flat-sidewall tangent; 8 mm returns reduce the indicator to 111.88 MPa but leave only 1.5 mm margin. Both remain weld-only elastic proxies. None of these values is a design allowable or pass/fail result.",
    }
    report={
        "schema_version":"1.0","study":"front_arm_v8_attachment_alternative_transfer_screen_v1",
        "status":"comparative_first_order_weld_group_screen_no_code_pass_fail",
        "geometry_assumptions":{"rhs_outer_mm":[76.0,88.0],"rhs_wall_mm":4.5,"rhs_outer_radius_mm":4.5,
            "rhs_flat_sidewall_z_range_mm":[-39.5,39.5],"saddle_toe_z_mm":30.0,"saddle_x_range_mm":[3.0,25.0],
            "legacy_mount_z_mm":44.5,"saddle_outer_y_mm":50.0,"rhs_sidewall_y_mm":38.0,
            "external_ear_dimensions_mm":[22.0,12.0,24.0],"external_ear_center_z_mm":25.0,
            "external_ear_outer_y_mm":50.0,"external_ear_m5_engagement_mm_assumed":9.5,
            "external_ear_residual_wall_mm_nominal":2.5,"physical_measurement":False},
        "load_cases":[{"id":i,"load_N":f,"basis":b} for i,f,b in LOADS],
        "method":{"plane":"X-Z weld group","force_direction":"+X",
            "equations":"q_direct=F/L; q_My components=(-My*dz/J, My*dx/J); q_normal=Mz*dx/Ix; tau=|q_shear|/(leg/sqrt(2)); sigma=|q_normal|/(leg/sqrt(2)); VM=sqrt(sigma^2+3*tau^2).",
            "contact_credit":"0 N credited to friction/bearing at parallel saddle/RHS or ear/RHS interfaces. The axial X load is tangential to sidewall (normal Y) and crown (normal Z) contact surfaces. Friction requires a defined clamp preload and coefficient; neither is established. This is zero design credit, not a claim that physical friction is zero.",
            "termination":"Straight idealized centerlines; no tapered run-outs, toe radii or weld-start/stop effects in this comparison.",
            "allowables":"None; no AWS/EN code calculation; all screen_pass fields are null."},
        "comparison":comparison,
        "rows":rows,
        "short_return_variants":[{"return_height_mm":h,"path_per_side_mm":22+2*h,"path_both_sides_mm":2*(22+2*h),
            "flat_wall_top_z_mm":TOE_Z+h,"remaining_margin_to_flat_tangent_mm":39.5-(TOE_Z+h)} for h in RETURNS],
        "ear_geometry_checks":{"ear_thickness_mm":12.0,"M5_engagement_mm_assumed":9.5,"bottom_residual_wall_mm":2.5,
            "mount_center_shift_from_legacy_mm":-19.5,"M5_lower_and_upper_edge_distance_to_hole_surface_mm":9.9,
            "minimum_x_edge_distance_to_hole_surface_mm":4.9,
            "reason_for_12mm_ear":"The prior 8 mm ear concept cannot provide the inherited 9.5 mm nominal M5 engagement. A 12 mm conceptual ear preserves 2.5 mm nominal blind-hole bottom wall, but thread edge distance, tear-out, local bending and manufacturing tolerance remain unverified."},
        "contact_surfaces":{"short_saddle":{"sidewall_nominal_contact_area_each_mm2":22.0*9.5,
            "crown_nominal_contact_area_mm2":22.0*76.0,"sidewall_normal":"Y","crown_normal":"Z",
            "axial_X_load_transfer":"No bearing capacity is credited; axial load is tangent to these nominal contact faces. Any friction contribution needs a defined clamp/preload and tested interface."},
            "external_ear":{"nominal_pad_contact_area_each_mm2":22.0*24.0,"interface_normal":"Y",
            "axial_X_load_transfer":"No bearing capacity is credited at the pad/RHS contact face; the perimeter weld group is assumed to carry the full side load."}},
        "limitations":["Historical force scenarios only; actual actuator rated/stall/stop/impact forces are unknown.",
            "Line-weld group is elastic and first-order; no weld or base-metal allowable, code factors, HAZ, fatigue or residual stress.",
            "All axial side load is assigned to the weld group; no unverified friction or contact load share is credited.",
            "No local RHS sidewall panel bending, yielding, crippling, burn-through, tear-out or distortion model.",
            "External ears require the mating load point to move 19.5 mm if centered at Z25; system-level fit, kinematics and service envelope are not checked.",
            "12 mm ear is a geometry proposal to retain 9.5 mm nominal M5 engagement; M5 thread/edge/fastener is not verified.",
            "Short return beads lie at the saddle end interfaces; their end access and sequence need full tool envelope and CAD fit validation.",
            "No WPS/PQR, qualified material, weld size selection, 6-DOF access, proof test or independent solver validation."],
        "authorization":{"architecture_selected":False,"weld_leg_selected":False,"weld_code_check_completed":False,
            "contact_friction_credited":False,"M5_fastener_selected_and_certified":False,"fit_accepted":False,
            "structural_design_approved":False,"FEA_authorized":False,"manufacturing_release_authorized":False,
            "vehicle_lifting_authorized":False},
        "decision":"Keep both alternatives alive for geometry review. Short end returns improve the toe-only weld-group sensitivity but may create end-access and assembly constraints. External 12 mm ears provide a longer perimeter group and preserve M5 engagement, but only by moving the mating load interface down to Z25; if the old Z44.5 line is retained the group indicator increases. Next inspect end-access of return welds, external ear torch approach and mating-frame displacement before selecting an architecture or launching FEA."}
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    fields=["architecture","variant_id","load_case","distribution","total_load_N","load_N_per_side","assumed_weld_leg_mm_not_selected","weld_length_per_side_mm","path_length_both_sides_mm","group_centroid_xz_mm","load_to_group_vertical_eccentricity_mm","out_of_plane_eccentricity_mm","peak_indicator"]
    with CSV.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for r in rows:w.writerow({k:r.get(k) for k in fields})
    print("STATUS",report["status"],"ROWS",len(rows))
    print("COMPARISON",json.dumps(comparison,sort_keys=True))
    print("SHORT_RETURNS",json.dumps(report["short_return_variants"],sort_keys=True))
    print("EAR_CHECKS",json.dumps(report["ear_geometry_checks"],sort_keys=True))
    print("CONTACT",json.dumps(report["contact_surfaces"],sort_keys=True))
    print("REPORT",OUT);print("CSV",CSV)

if __name__=="__main__":main()
