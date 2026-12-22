#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Geometry-distance sweep for the reduced MuJoCo TR24x5 lift model.

Uses mj_geomDistance for intended tangencies (cylinder/cylinder pairs may not
produce a discrete contact manifold at exact tangency) and MuJoCo contacts for
contact-pair reporting. This is a static screening sweep, not a full CAD proof.
"""
from pathlib import Path
import csv, json, math
import mujoco
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
XML=ROOT/"simulation/models/tr24x5_wedge_lift_mujoco_v3.xml"
OUT=ROOT/"simulation/results"; OUT.mkdir(parents=True,exist_ok=True)
CSV=OUT/"tr24x5_clearance_sweep_v2.csv"
SUMMARY=OUT/"tr24x5_clearance_sweep_summary_v2.json"
LIFT_M=0.040; ANGLE=math.radians(8.0)
WEDGE_STROKE_M=LIFT_M/math.tan(ANGLE)
SCREW_RATIO=0.005/(2*math.pi)
SAMPLES_MM=list(range(41))
FUNCTIONAL_TOL_M=0.0001       # 0.10 mm interface/tangency tolerance
UNEXPECTED_PENETRATION_M=0.00001 # 0.01 mm; below this, numerical tolerances dominate
m=mujoco.MjModel.from_xml_path(str(XML)); d=mujoco.MjData(m)

def qadr(name):
    j=mujoco.mj_name2id(m,mujoco.mjtObj.mjOBJ_JOINT,name)
    if j<0: raise KeyError(name)
    return int(m.jnt_qposadr[j])
def gid(name):
    g=mujoco.mj_name2id(m,mujoco.mjtObj.mjOBJ_GEOM,name)
    if g<0: raise KeyError(name)
    return g
Q={n:qadr(n) for n in ("carriage_lift_z","wedge_left_x","wedge_right_x","screw_left_theta","screw_right_theta","vehicle_corner_lift_z","lock_pin_slide")}
G={mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,i):i for i in range(m.ngeom)}
rollers=[f"tire_roller_geom_{side}_{i}" for side in ("left","right") for i in range(3)]
roller_pairs=[]
for side in ("left","right"):
    roller_pairs.extend([(f"tire_roller_geom_{side}_0",f"tire_roller_geom_{side}_1"),
                         (f"tire_roller_geom_{side}_1",f"tire_roller_geom_{side}_2")])
expected_names=set()
for r in rollers: expected_names.add(tuple(sorted(("tire_geom",r))))
expected_names.update({("follower_geom_left","wedge_left_geom"),("follower_geom_right","wedge_right_geom"),("ground","tire_geom")})
for a,b in roller_pairs: expected_names.add(tuple(sorted((a,b))))
expected_ids={frozenset(G[n] for n in pair) for pair in expected_names}

def name_pair(i,j):
    return tuple(sorted((mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,i) or str(i),
                         mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,j) or str(j))))
def distance(a,b):
    segment=np.zeros(6)
    return float(mujoco.mj_geomDistance(m,d,G[a],G[b],1.0,segment))

rows=[]; unexpected_min={}; worst_tyre_roller=0.0; worst_follower=0.0; worst_adjacent=0.0
max_unexpected_contacts=0; contact_pairs_seen=set()
for lift_mm in SAMPLES_MM:
    h=lift_mm/1000.0; wedge=WEDGE_STROKE_M*(h/LIFT_M)
    mujoco.mj_resetData(m,d)
    for joint,value in (("carriage_lift_z",h),("wedge_left_x",wedge),("wedge_right_x",wedge),
                        ("screw_left_theta",wedge/SCREW_RATIO),("screw_right_theta",wedge/SCREW_RATIO),
                        ("vehicle_corner_lift_z",h),("lock_pin_slide",0.0)):
        d.qpos[Q[joint]]=value
    d.qvel[:]=0.0; mujoco.mj_forward(m,d)

    tyre_dist={r:distance("tire_geom",r) for r in rollers}
    follower_dist={"left":distance("wedge_left_geom","follower_geom_left"),
                   "right":distance("wedge_right_geom","follower_geom_right")}
    adjacent_dist={" <-> ".join(pair):distance(*pair) for pair in roller_pairs}
    floor_dist=distance("ground","tire_geom")

    # Check every collision-enabled geom pair not classified as a designed
    # interface; this includes any other unexpected contact or overlap.
    unexpected=[]
    for i in range(m.ngeom):
        for j in range(i+1,m.ngeom):
            if not ((int(m.geom_contype[i]) & int(m.geom_conaffinity[j])) or
                    (int(m.geom_contype[j]) & int(m.geom_conaffinity[i]))):
                continue
            if int(m.geom_bodyid[i])==int(m.geom_bodyid[j]):
                continue
            pair_ids=frozenset((i,j))
            if pair_ids in expected_ids:
                continue
            dist=float(mujoco.mj_geomDistance(m,d,i,j,1.0,np.zeros(6)))
            if dist < -UNEXPECTED_PENETRATION_M:
                pair=name_pair(i,j)
                unexpected.append((pair,dist))
                key=" <-> ".join(pair)
                unexpected_min[key]=min(unexpected_min.get(key,float("inf")),dist)

    # For actual MuJoCo manifolds, count unique pairs rather than contact points.
    manifold_pairs=set()
    unexpected_manifolds=[]
    for ci in range(d.ncon):
        c=d.contact[ci]; pair_ids=frozenset((int(c.geom1),int(c.geom2)))
        pair=name_pair(int(c.geom1),int(c.geom2))
        manifold_pairs.add(pair); contact_pairs_seen.add(" <-> ".join(pair))
        if pair_ids not in expected_ids:
            unexpected_manifolds.append(pair)
    max_unexpected_contacts=max(max_unexpected_contacts,len(unexpected_manifolds))

    wr=max(abs(v) for v in tyre_dist.values())
    wf=max(abs(v) for v in follower_dist.values())
    wa=max(abs(v) for v in adjacent_dist.values())
    worst_tyre_roller=max(worst_tyre_roller,wr)
    worst_follower=max(worst_follower,wf)
    worst_adjacent=max(worst_adjacent,wa)
    rows.append({
      "lift_mm":lift_mm,"wedge_travel_mm":wedge*1000.0,
      "screw_rotation_deg":math.degrees(wedge/SCREW_RATIO),
      "carriage_lift_mm":d.qpos[Q["carriage_lift_z"]]*1000.0,
      "tyre_lift_mm":d.qpos[Q["vehicle_corner_lift_z"]]*1000.0,
      "tyre_roller_distance_min_mm":min(tyre_dist.values())*1000.0,
      "tyre_roller_distance_max_mm":max(tyre_dist.values())*1000.0,
      "tyre_roller_max_abs_error_mm":wr*1000.0,
      "left_follower_wedge_distance_mm":follower_dist["left"]*1000.0,
      "right_follower_wedge_distance_mm":follower_dist["right"]*1000.0,
      "adjacent_roller_pair_max_abs_distance_mm":wa*1000.0,
      "tyre_ground_distance_mm":floor_dist*1000.0,
      "mujoco_contact_points":d.ncon,
      "mujoco_unique_contact_pairs":len(manifold_pairs),
      "unexpected_geometry_penetrations":len(unexpected),
      "unexpected_contact_manifolds":len(unexpected_manifolds),
      "unexpected_pairs":"; ".join(" <-> ".join(p) for p,_ in unexpected)
    })

checks={
 "all_41_lift_positions_sampled":len(rows)==41,
 "carriage_and_rigid_tyre_follow_same_lift":all(abs(r["carriage_lift_mm"]-r["tyre_lift_mm"])<1e-9 for r in rows),
 "all_six_tyre_rollers_remain_at_designated_contact_band":worst_tyre_roller<=FUNCTIONAL_TOL_M,
 "both_wedge_followers_remain_at_designated_contact_band":worst_follower<=FUNCTIONAL_TOL_M,
 "adjacent_roller_sections_remain_end_to_end":worst_adjacent<=FUNCTIONAL_TOL_M,
 "tyre_ground_clearance_increases_with_lift":abs(rows[0]["tyre_ground_distance_mm"])<=FUNCTIONAL_TOL_M and all(r["tyre_ground_distance_mm"]>=r["lift_mm"]-0.1 for r in rows[1:]),
 "no_unexpected_geometry_penetration_over_0_01mm":all(r["unexpected_geometry_penetrations"]==0 for r in rows),
 "no_unexpected_mujoco_contact_manifolds":max_unexpected_contacts==0
}
summary={
 "engine":"MuJoCo "+mujoco.__version__,"model":str(XML.relative_to(ROOT)),
 "sweep":{"lift_min_mm":0,"lift_max_mm":40,"step_mm":1,"samples":len(rows),
          "wedge_angle_deg":8.0,"full_wedge_travel_mm":WEDGE_STROKE_M*1000.0,
          "screw_lead_mm_per_rev":5.0,"pin_retracted":True},
 "functional_interface_tolerance_mm":FUNCTIONAL_TOL_M*1000.0,
 "unexpected_penetration_threshold_mm":UNEXPECTED_PENETRATION_M*1000.0,
 "results":{"worst_tyre_roller_abs_distance_mm":worst_tyre_roller*1000.0,
            "worst_follower_wedge_abs_distance_mm":worst_follower*1000.0,
            "worst_adjacent_roller_abs_distance_mm":worst_adjacent*1000.0,
            "unexpected_geometry_pairs_and_min_distance_mm":{k:v*1000.0 for k,v in unexpected_min.items()},
            "max_unexpected_geometry_penetrations_per_sample":max(r["unexpected_geometry_penetrations"] for r in rows),
            "max_unexpected_contact_manifolds_per_sample":max_unexpected_contacts,
            "observed_contact_pairs":sorted(contact_pairs_seen),
            "tyre_ground_clearance_at_40mm_lift":rows[-1]["tyre_ground_distance_mm"]},
 "checks":checks,"all_checks_passed":all(checks.values()),
 "scope_and_limitations":[
   "Static geometry-distance sweep with mj_geomDistance at 41 prescribed configurations; no dynamic time integration, motor transient, vibration, flexibility or stress.",
   "The MuJoCo XML tests the rigid tyre, six tread rollers, two wedge slabs, two wedge followers, floor and simplified screw/carriage bodies. CAD telescopic arms, clevises, linear guide rods/bushings, bearings, gearbox housings, synchronizing shafts, motor, full chassis envelope and physical lock pin-hole are not collision-meshed in this model.",
   "Designed interfaces are measured as distances: tyre-to-six-rollers, wedge-to-matching-follower, adjacent roller end faces and tyre-to-floor. Exact/near tangencies may not produce MuJoCo contact manifolds for cylinder-cylinder pairs; distance is the primary interface test.",
   "No unexpected collision means no collision-enabled geom pair outside the whitelist penetrated more than 0.01 mm at sampled positions. Features narrower than the 1 mm sampling interval could be missed.",
   "The two wedge positions are imposed from a common prescribed trajectory; the actual CAO bevel gears, common shaft and drive compliance are not simulated. Tyre is rigid and follows carriage position by prescription."
 ],
 "outputs":{"csv":str(CSV.relative_to(ROOT)),"summary":str(SUMMARY.relative_to(ROOT))}
}
with CSV.open('w',newline='',encoding='utf-8') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
SUMMARY.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print(json.dumps(summary,indent=2,ensure_ascii=False))
print('CSV',CSV,'bytes',CSV.stat().st_size)
print('SUMMARY',SUMMARY,'bytes',SUMMARY.stat().st_size)
if not summary['all_checks_passed']:
 raise SystemExit('CLEARANCE_SWEEP_CHECKS_FAILED')
