# SPDX-License-Identifier: Apache-2.0
"""Run nominal synchronized lift + fault-injection interlock checks."""
import csv, json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from src.control.lift_supervisor import LiftSupervisor, Sensors, WHEELS, State

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/"simulation"/"results"; OUT.mkdir(parents=True, exist_ok=True)
DT=0.1
s=Sensors(); ctl=LiftSupervisor()
rows=[]; t=0.0
# Actuator/sensor assumptions for this kinematic test only.
deploy_s=3.0; lift_speed=5.0; lock_s=0.8
contact_time=deploy_s+0.5
while t <= 20:
    # Simulated physical response (one cassette per wheel, two arms mechanically paired).
    if t >= deploy_s:
        s.deployed={w:True for w in WHEELS}
    if t >= contact_time:
        s.contact={w:True for w in WHEELS}
    if ctl.state == State.LIFT or ctl.state == State.VERIFY or ctl.state == State.LOCK or ctl.state == State.READY:
        for w in WHEELS:
            s.height_mm[w]=min(40.0, s.height_mm[w]+lift_speed*DT)
            s.load_n[w]={"FL":6900.0,"FR":6800.0,"RL":4700.0,"RR":4650.0}[w]
    if ctl.state == State.LOCK and t >= 12.0:
        s.lock_engaged={w:True for w in WHEELS}
    ctl.update(s, DT)
    rows.append({"time_s":round(t,2),"state":ctl.state.value,
       "FL_mm":round(s.height_mm["FL"],2),"FR_mm":round(s.height_mm["FR"],2),
       "RL_mm":round(s.height_mm["RL"],2),"RR_mm":round(s.height_mm["RR"],2),
       "height_spread_mm":round(max(s.height_mm.values())-min(s.height_mm.values()),3),
       "all_locks":all(s.lock_engaged.values()),"drive_permit":ctl.drive_permit})
    if ctl.state==State.READY: break
    t=round(t+DT,2)

with (OUT/"lift_sequence_nominal_v1.csv").open("w",newline="") as f:
    wr=csv.DictWriter(f,fieldnames=rows[0].keys()); wr.writeheader(); wr.writerows(rows)

# Interlock tests: motion must not be authorized before lock confirmation;
# a 2.5 mm cassette mismatch must fault and revoke motion.
faults=[]
test=LiftSupervisor(); test.state=State.READY
test_s=Sensors(); test_s.height_mm={w:40.0 for w in WHEELS}
test_s.load_n={"FL":6900,"FR":6800,"RL":4700,"RR":4650}
test_s.lock_engaged={w:False for w in WHEELS}
test.update(test_s); faults.append({"test":"no_lock_no_drive","passed":not test.drive_permit,"state":test.state.value})
test2=LiftSupervisor(); test2.state=State.VERIFY
test_s2=Sensors(); test_s2.height_mm={"FL":40.0,"FR":40.0,"RL":37.5,"RR":40.0}
test_s2.load_n={"FL":6900,"FR":6800,"RL":4700,"RR":4650}
test2.update(test_s2); faults.append({"test":"height_mismatch_fault","passed":test2.state==State.FAULT and not test2.drive_permit,"state":test2.state.value,"reason":test2.fault_reason})

summary={"model":"deterministic kinematic supervisory simulation",
 "assumptions":{"dt_s":DT,"deployment_time_s":deploy_s,"contact_confirmation_s":0.5,
 "lift_speed_mm_s":lift_speed,"target_lift_mm":40.0,"height_sync_tolerance_mm":1.0,
 "load_window_n":[500,9000],"lock_confirmation_after_s":12.0},
 "nominal":{"final_state":ctl.state.value,"duration_s":rows[-1]["time_s"],
 "samples":len(rows),"max_height_spread_mm":max(r["height_spread_mm"] for r in rows),
 "drive_permit":ctl.drive_permit,"events":ctl.events},
 "interlock_tests":faults,
 "limitations":["No multibody dynamics, tire deformation, friction/contact solver, structural stress, or hardware timing.",
 "Loads and actuator speeds are imposed test inputs, not measured properties.",
 "A READY state is a logical simulation result, not a real-world safety certification."]}
(OUT/"lift_sequence_summary_v1.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n")
print(json.dumps(summary,indent=2,ensure_ascii=False))
