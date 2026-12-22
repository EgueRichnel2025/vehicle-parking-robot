# SPDX-License-Identifier: Apache-2.0
"""Fault-injection scenarios against LiftSupervisor plus fail-safe checks."""
import csv, json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from src.control.lift_supervisor import LiftSupervisor, Sensors, WHEELS, State

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/"simulation/results"; OUT.mkdir(parents=True,exist_ok=True)
DT=0.1
LOAD={"FL":6900.0,"FR":6800.0,"RL":4700.0,"RR":4650.0}

def run_scenario(name, speeds=None, blocked=None, sensor_fault=None):
    speeds=speeds or {w:5.0 for w in WHEELS}
    ctl=LiftSupervisor(); s=Sensors()
    rows=[]; t=0.0; lock_elapsed=0.0; injected=False
    while t <= 22.0:
        if t>=3.0: s.deployed={w:True for w in WHEELS}
        if t>=3.5: s.contact={w:True for w in WHEELS}
        if ctl.state==State.LIFT:
            for w in WHEELS:
                if w!=blocked:
                    s.height_mm[w]=min(40.0,s.height_mm[w]+speeds.get(w,5.0)*DT)
                s.load_n=dict(LOAD)
            if sensor_fault=="invalid" and not injected:
                s.height_valid["FR"]=False; injected=True
            elif sensor_fault=="spike" and not injected:
                s.height_mm["FR"]+=8.0; injected=True
        if ctl.state==State.LOCK:
            lock_elapsed+=DT
            if lock_elapsed>=0.8: s.lock_engaged={w:True for w in WHEELS}
        ctl.update(s,DT)
        spread=max(s.height_mm.values())-min(s.height_mm.values())
        rows.append({"scenario":name,"time_s":round(t,2),"state":ctl.state.value,
          "FL_mm":round(s.height_mm["FL"],2),"FR_mm":round(s.height_mm["FR"],2),
          "RL_mm":round(s.height_mm["RL"],2),"RR_mm":round(s.height_mm["RR"],2),
          "height_spread_mm":round(spread,3),"fault_reason":ctl.fault_reason,
          "drive_permit":ctl.drive_permit,"all_locks":all(s.lock_engaged.values()),
          "all_hold_brakes":all(ctl.commands[w]["hold_brake"] for w in WHEELS),
          "all_axes_stopped":all(ctl.commands[w]["stop"] for w in WHEELS)})
        if ctl.state in (State.READY,State.FAULT): break
        t=round(t+DT,2)
    is_nominal=name=="nominal"
    safe_fault=ctl.state==State.FAULT and not ctl.drive_permit and all(
      ctl.commands[w]["hold_brake"] and ctl.commands[w]["stop"] for w in WHEELS)
    return {"name":name,"final_state":ctl.state.value,"time_s":rows[-1]["time_s"],
      "fault_reason":ctl.fault_reason,"drive_permit":ctl.drive_permit,
      "max_height_spread_mm":max(r["height_spread_mm"] for r in rows),
      "samples":len(rows),"hold_brakes_on_fault":(all(ctl.commands[w]["hold_brake"] for w in WHEELS) if ctl.state==State.FAULT else None),
      "all_axes_stopped_on_fault":(all(ctl.commands[w]["stop"] for w in WHEELS) if ctl.state==State.FAULT else None),
      "passed":(ctl.state==State.READY and ctl.drive_permit) if is_nominal else safe_fault,
      "events":ctl.events},rows

cases=[
 ("nominal",{},None,None),
 ("slow_FL",{"FL":2.0,"FR":5.0,"RL":5.0,"RR":5.0},None,None),
 # Other axes are deliberately slow too, so the no-progress watchdog identifies FR
 # before the global height-spread threshold is exceeded.
 ("blocked_FR",{w:5.0 for w in WHEELS},"FR",None),
 ("blocked_FR_watchdog",{"FL":1.0,"FR":0.0,"RL":1.0,"RR":1.0},"FR",None),
 ("sensor_invalid_FR",None,None,"invalid"),
 ("sensor_spike_FR",None,None,"spike")
]
summaries=[]; all_rows=[]
for name,speed,blocked,fault in cases:
    summary,rows=run_scenario(name,speed,blocked,fault)
    summaries.append(summary); all_rows.extend(rows)
    print(f"{name}: {summary['final_state']} @ {summary['time_s']:.2f}s | drive={summary['drive_permit']} | {summary['fault_reason'] or 'nominal'}",flush=True)

# A lock sensor that drops after READY must revoke the drive permit and stop every axis.
lock_ctl=LiftSupervisor(); lock_ctl.state=State.READY
lock_s=Sensors()
lock_s.height_mm={w:40.0 for w in WHEELS}
lock_s.load_n=dict(LOAD); lock_s.lock_engaged={w:True for w in WHEELS}
lock_ctl.update(lock_s,DT)
lock_s.lock_engaged["RR"]=False
lock_ctl.update(lock_s,DT)
lock_drop={"test":"lock_sensor_drop_after_READY","final_state":lock_ctl.state.value,
 "drive_permit":lock_ctl.drive_permit,"reason":lock_ctl.fault_reason,
 "hold_brakes_on":all(lock_ctl.commands[w]["hold_brake"] for w in WHEELS),
 "axes_stopped":all(lock_ctl.commands[w]["stop"] for w in WHEELS)}
lock_drop["passed"]=(lock_ctl.state==State.FAULT and not lock_ctl.drive_permit and
 lock_drop["hold_brakes_on"] and lock_drop["axes_stopped"])

with (OUT/"lift_fault_injection_v1.csv").open("w",newline="",encoding="utf-8") as f:
    wr=csv.DictWriter(f,fieldnames=list(all_rows[0])); wr.writeheader(); wr.writerows(all_rows)
result={"model":"supervisory fault-injection simulation",
 "time_step_s":DT,"target_lift_mm":40.0,"nominal_lift_speed_mm_s":5.0,
 "allowed_height_skew_mm":1.0,"stall_timeout_s":0.6,"min_progress_mm_per_sample":0.05,
 "max_plausible_height_rate_mm_s":8.0,
 "scenarios":summaries,"post_lift_interlocks":[lock_drop],
 "all_passed":all(x["passed"] for x in summaries) and lock_drop["passed"],
 "interpretation":{
  "nominal":"Four axes reach 40 mm, all four lock sensors confirm, then drive is permitted.",
  "slow_FL":"FL lifts at 2 mm/s while other modules lift at 5 mm/s; the supervisor stops on height skew.",
  "blocked_FR":"FR produces no travel while the other axes continue; the supervisor stops on height skew.",
  "blocked_FR_watchdog":"FR produces no travel while peer axes move slowly; the no-progress watchdog diagnoses the blocked cassette.",
  "sensor_invalid_FR":"FR height sensor explicitly reports invalid; lifting is inhibited immediately.",
  "sensor_spike_FR":"An 8 mm height jump in one 0.1 s sample exceeds the plausibility bound and faults.",
  "lock_sensor_drop_after_READY":"A lock confirmation disappears after READY; drive authorization is revoked and axes stop."
 },
 "limitations":["Deterministic actuator/sensor model, not hardware-in-the-loop.",
  "Loads, speeds, sensor failures and the 1 mm synchronization tolerance are simulation assumptions.",
  "No vehicle dynamics, tyre deformation, suspension, floor unevenness, mechanical lock strength or braking-distance model.",
  "A software FAULT/READY result is not a certified safety function."]}
(OUT/"lift_fault_injection_summary_v1.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
if not result["all_passed"]:
    raise SystemExit("One or more fault-injection assertions failed")
# Plot the spread in height for each run. One plot, with allowed-skew threshold.
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(10,5.6))
    for name in [x[0] for x in cases]:
        rr=[r for r in all_rows if r["scenario"]==name]
        ax.plot([r["time_s"] for r in rr],[r["height_spread_mm"] for r in rr],label=name)
    ax.axhline(1.0,linestyle="--",linewidth=1,label="Seuil 1 mm")
    ax.set(xlabel="Temps simulé (s)",ylabel="Écart de hauteur entre modules (mm)",
      title="Injection de défauts — synchronisation du levage")
    ax.grid(True); ax.legend(); fig.tight_layout()
    fig.savefig(ROOT/"assets/renders/lift_fault_injection_v1.png",dpi=170); plt.close(fig)
    print("FAULT_PLOT_OK",flush=True)
except Exception as e:
    result["plot_warning"]=repr(e)
    (OUT/"lift_fault_injection_summary_v1.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
print("ALL_SCENARIOS_PASSED")
