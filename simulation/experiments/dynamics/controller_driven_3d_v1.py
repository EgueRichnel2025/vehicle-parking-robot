#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Closed-loop coupling: simulated sensors -> LiftSupervisor -> per-wheel 3D pose."""
from pathlib import Path
import csv, json, sys
import vtk
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from src.control.lift_supervisor import LiftSupervisor, Sensors, WHEELS, State
import animate_tire_lift_v1 as geom

OUT=ROOT/"simulation/results"; FRAMES=OUT/"controller_driven_frames_v1"
ANIM=ROOT/"assets/animations"; RENDERS=ROOT/"assets/renders"
for d in (OUT,FRAMES,ANIM,RENDERS): d.mkdir(parents=True,exist_ok=True)
DT=0.1; TARGET=40.0
LOAD={"FL":6900.0,"FR":6800.0,"RL":4700.0,"RR":4650.0}
AX={"FL":("front",1360.0,-1),"FR":("front",1360.0,1),
    "RL":("rear",-1360.0,-1),"RR":("rear",-1360.0,1)}
SPECS=[
 {"name":"nominal","speeds":{w:5.0 for w in WHEELS}},
 {"name":"slow_FL","speeds":{"FL":2.0,"FR":5.0,"RL":5.0,"RR":5.0}},
 {"name":"blocked_FR","speeds":{w:5.0 for w in WHEELS},"blocked":"FR"},
 {"name":"blocked_FR_watchdog","speeds":{"FL":1.0,"FR":0.0,"RL":1.0,"RR":1.0},"blocked":"FR"},
 {"name":"sensor_invalid_FR","sensor_fault":"invalid"},
 {"name":"sensor_spike_FR","sensor_fault":"spike"},
 {"name":"lock_signal_drop_RR","lock_drop":"RR"}
]

def add_text(r,txt,pos,size,color=(0.06,0.1,0.14),bold=True):
    a=vtk.vtkTextActor(); a.SetInput(txt); a.SetDisplayPosition(*pos)
    p=a.GetTextProperty(); p.SetFontSize(size); p.SetBold(bold); p.SetColor(*color)
    r.AddViewProp(a)

def render_frame(scenario,t,state,dep,sensors,ctl,lock_fraction,index):
    win=vtk.vtkRenderWindow(); win.SetOffScreenRendering(1); win.SetMultiSamples(0); win.SetSize(1000,740)
    r=vtk.vtkRenderer(); r.SetBackground(0.94,0.96,0.98); r.SetBackground2(0.78,0.85,0.90); r.GradientBackgroundOn(); win.AddRenderer(r)
    light=vtk.vtkLight(); light.SetLightTypeToSceneLight(); light.SetPosition(5200,-6400,7600); light.SetFocalPoint(0,0,400); light.SetIntensity(0.95); r.AddLight(light)
    # Simplified transparent body shell: the detailed Elantra reference remains in the CAD assembly.
    geom.box(r,"vehicle_lower_body",(0,0,590),(4320,1710,250),(0.42,0.53,0.62),0.045,0.15)
    geom.box(r,"vehicle_cabin",(80,0,850),(2200,1450,340),(0.35,0.48,0.58),0.03,0.1)
    geom.box(r,"floor",(0,0,-12),(6200,3000,20),(0.78,0.81,0.84),1,0)
    for wheel in WHEELS:
        axle,ax,side=AX[wheel]
        h=max(0.0,float(sensors.height_mm[wheel]))
        locked=1.0 if sensors.lock_engaged[wheel] else 0.0
        geom.base(r,ax) if wheel in ("FL","RL") else None
        # base() is drawn once per axle below to avoid duplicate chassis shells.
        geom.wheel_module(r,ax,side,geom.TRACK[axle],dep,h,locked)
        # Small colored status marker over each cassette.
        src=vtk.vtkSphereSource(); src.SetRadius(27); src.SetCenter(ax,side*geom.TRACK[axle]/2,h+geom.TYRE_R+105); src.SetThetaResolution(16); src.SetPhiResolution(12)
        mp=vtk.vtkPolyDataMapper(); mp.SetInputConnection(src.GetOutputPort())
        actor=vtk.vtkActor(); actor.SetMapper(mp)
        if not sensors.height_valid[wheel]: actor.GetProperty().SetColor(0.9,0.05,0.08)
        elif ctl.state==State.FAULT: actor.GetProperty().SetColor(0.9,0.25,0.08)
        elif locked: actor.GetProperty().SetColor(0.05,0.62,0.25)
        else: actor.GetProperty().SetColor(0.95,0.62,0.08)
        r.AddActor(actor)
    cam=r.GetActiveCamera(); cam.ParallelProjectionOn()
    cam.SetFocalPoint(0,0,520); cam.SetPosition(5700,-7800,6100); cam.SetViewUp(0,0,1); cam.SetParallelScale(3000)
    r.ResetCameraClippingRange()
    status={"DEPLOY":"1 — Déploiement des bras","CONTACT":"2 — Attente du contact sous les pneus",
      "LIFT":"3 — Levage piloté par le contrôleur","VERIFY":"4 — Vérification des hauteurs et charges",
      "LOCK":"5 — Engagement des verrous","READY":"6 — Prêt : déplacement autorisé",
      "FAULT":"ARRÊT DE SÉCURITÉ — DÉFAUT DÉTECTÉ"}
    add_text(r,"SUPERVISION EN BOUCLE FERMÉE — 2 ROBOTS / 4 MODULES",(20,704),20)
    color=(0.82,0.02,0.04) if ctl.state==State.FAULT else (0.08,0.15,0.22)
    add_text(r,f"{scenario} | {status.get(state,state)} | t={t:.1f} s",(20,674),15,color)
    vals="   ".join(f"{w}:{sensors.height_mm[w]:.1f}mm" for w in WHEELS)
    add_text(r,vals,(20,646),14,(0.12,0.18,0.23),False)
    locks="VERROUS: "+" / ".join(f"{w}={'OK' if sensors.lock_engaged[w] else '--'}" for w in WHEELS)
    add_text(r,locks,(20,620),13,(0.05,0.42,0.2) if all(sensors.lock_engaged.values()) else (0.25,0.28,0.3),False)
    add_text(r,f"drive_permit={ctl.drive_permit} | freins maintien={all(ctl.commands[w]['hold_brake'] for w in WHEELS)} | stop={all(ctl.commands[w]['stop'] for w in WHEELS)}",(20,594),12,color,False)
    if ctl.state==State.FAULT:
        add_text(r,ctl.fault_reason,(20,566),14,(0.78,0.02,0.04),True)
    win.Render()
    capture=vtk.vtkWindowToImageFilter(); capture.SetInput(win); capture.SetInputBufferTypeToRGB(); capture.ReadFrontBufferOff(); capture.Update()
    p=FRAMES/f"{scenario}_{index:04d}.png"
    wr=vtk.vtkPNGWriter(); wr.SetFileName(str(p)); wr.SetInputConnection(capture.GetOutputPort()); wr.Write()
    win.Finalize()
    return p

def run_case(spec,global_index):
    name=spec["name"]; ctl=LiftSupervisor(); sensors=Sensors()
    speeds=spec.get("speeds",{w:5.0 for w in WHEELS})
    dep=0.0; contact_clock=0.0; lock_clock=0.0; ready_clock=0.0
    injected=False; rows=[]; frames=[]; t=0.0; step=0; seen_state=None
    while t<=22.0:
        # Deployment is a commanded actuator axis. Freeze extension on any fault.
        if ctl.state==State.DEPLOY and ctl.commands["FL"]["deploy"]:
            dep=min(1.0,dep+DT/3.0)
        sensors.deployed={w:dep>=1.0-1e-9 for w in WHEELS}
        if dep>=1.0-1e-9: contact_clock+=DT
        sensors.contact={w:contact_clock>=0.5 for w in WHEELS}

        # Simulated physical plant: each wheel cassette responds at its own rate.
        if ctl.state==State.LIFT:
            for w in WHEELS:
                if w!=spec.get("blocked"):
                    sensors.height_mm[w]=min(TARGET,sensors.height_mm[w]+speeds.get(w,5.0)*DT)
                sensors.load_n[w]=LOAD[w]
            if spec.get("sensor_fault")=="invalid" and not injected:
                sensors.height_valid["FR"]=False; injected=True
            elif spec.get("sensor_fault")=="spike" and not injected:
                sensors.height_mm["FR"]+=8.0; injected=True

        if ctl.state==State.LOCK:
            lock_clock+=DT
            if lock_clock>=0.8:
                sensors.lock_engaged={w:True for w in WHEELS}
        if ctl.state==State.READY:
            ready_clock+=DT
            if spec.get("lock_drop") and ready_clock>=0.2:
                sensors.lock_engaged[spec["lock_drop"]]=False

        ctl.update(sensors,DT)
        state=ctl.state.value
        spread=max(sensors.height_mm.values())-min(sensors.height_mm.values())
        row={"scenario":name,"time_s":round(t,2),"state":state,"deploy_fraction":round(dep,3),
          **{w+"_mm":round(sensors.height_mm[w],3) for w in WHEELS},
          "height_spread_mm":round(spread,3),"all_locks":all(sensors.lock_engaged.values()),
          "drive_permit":ctl.drive_permit,"all_axes_stopped":all(ctl.commands[w]["stop"] for w in WHEELS),
          "fault_reason":ctl.fault_reason}
        rows.append(row)
        # Draw only every 0.2 s, plus every state transition and final event.
        if step%2==0 or state!=seen_state or state in ("READY","FAULT"):
            lock_fraction={w:(1.0 if sensors.lock_engaged[w] else 0.0) for w in WHEELS}
            frames.append(render_frame(name,t,state,dep,sensors,ctl,lock_fraction,len(frames)))
        seen_state=state
        if state=="FAULT": break
        if state=="READY" and not spec.get("lock_drop"): break
        if state=="READY" and spec.get("lock_drop") and ready_clock>=0.2 and not all(sensors.lock_engaged.values()):
            # One more update has already been made; next update should latch the fault.
            pass
        t=round(t+DT,3); step+=1
    # Ensure the fault state itself is the last rendered frame (e.g. lock lost after READY).
    if ctl.state==State.FAULT and (not frames or rows[-1]["state"]!="FAULT"):
        lock_fraction={w:(1.0 if sensors.lock_engaged[w] else 0.0) for w in WHEELS}
        frames.append(render_frame(name,t,ctl.state.value,dep,sensors,ctl,lock_fraction,len(frames)))
    summary={"name":name,"final_state":ctl.state.value,"duration_s":rows[-1]["time_s"],
      "samples":len(rows),"frames":len(frames),"drive_permit":ctl.drive_permit,
      "fault_reason":ctl.fault_reason,"max_height_spread_mm":max(x["height_spread_mm"] for x in rows),
      "all_axes_stopped":all(ctl.commands[w]["stop"] for w in WHEELS) if ctl.state==State.FAULT else None,
      "hold_brakes_on":all(ctl.commands[w]["hold_brake"] for w in WHEELS),
      "passed":(ctl.state==State.READY and ctl.drive_permit) if name=="nominal" else
        (ctl.state==State.FAULT and not ctl.drive_permit and all(ctl.commands[w]["stop"] for w in WHEELS))}
    return summary,rows,frames

def main():
    results=[]; all_rows=[]; contact=[]
    for ix,spec in enumerate(SPECS):
        summary,rows,frames=run_case(spec,ix)
        results.append(summary); all_rows.extend(rows)
        imgs=[Image.open(p).convert("RGB") for p in frames]
        gif_path=ANIM/f"controller_driven_{spec['name']}_v1.gif"
        if imgs:
            imgs[0].save(gif_path,save_all=True,append_images=imgs[1:],duration=150,loop=0,optimize=True)
            contact.append((spec["name"],summary["final_state"],summary["fault_reason"],imgs[-1].copy()))
        print(f"{spec['name']}: {summary['final_state']} t={summary['duration_s']:.1f}s drive={summary['drive_permit']} frames={summary['frames']} {summary['fault_reason']}",flush=True)
    with (OUT/"controller_driven_3d_v1.csv").open("w",newline="",encoding="utf-8") as f:
        wr=csv.DictWriter(f,fieldnames=list(all_rows[0])); wr.writeheader(); wr.writerows(all_rows)
    # Chart: height spread for all controller-driven runs and the configured 1 mm limit.
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(10.5,5.7))
    for spec in SPECS:
        rr=[x for x in all_rows if x["scenario"]==spec["name"]]
        ax.plot([x["time_s"] for x in rr],[x["height_spread_mm"] for x in rr],label=spec["name"])
    ax.axhline(1.0,linestyle="--",linewidth=1,label="Seuil de synchronisation 1 mm")
    ax.set(xlabel="Temps simulé (s)",ylabel="Écart de hauteur entre les quatre modules (mm)",
      title="Simulation 3D pilotée par le superviseur — suivi de synchronisation")
    ax.grid(True); ax.legend(fontsize=8,ncol=2); fig.tight_layout()
    fig.savefig(RENDERS/"controller_driven_height_spread_v1.png",dpi=170); plt.close(fig)
    # Final-state gallery: one rendered view for nominal and every fault.
    board=Image.new("RGB",(1800,((len(contact)+1)//2)*590),(238,243,247)); draw=ImageDraw.Draw(board)
    try: font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",18)
    except OSError: font=ImageFont.load_default()
    for i,(name,state,reason,im) in enumerate(contact):
        im.thumbnail((880,510)); x=12+(i%2)*895; y=10+(i//2)*590
        board.paste(im,(x,y+40))
        draw.text((x,y),f"{name} — {state}"+(f" — {reason}" if reason else ""),font=font,fill=(25,40,55))
    board.save(RENDERS/"controller_driven_3d_fault_gallery_v1.jpg",quality=92)
    summary={"model":"closed-loop supervisory simulation with per-wheel 3D rendering",
      "controller_module":"src/control/lift_supervisor.py","internal_dt_s":DT,
      "render_sampling_s":0.2,"target_lift_mm":TARGET,"cases":results,
      "all_passed":all(x["passed"] for x in results),
      "integration":"LiftSupervisor.update() is called on each plant step; rendered per-wheel heights and locks are read from the same simulated Sensors object used by the controller.",
      "limitations":["The plant is a deterministic kinematic actuator model, not hardware-in-the-loop or multibody dynamics.",
        "No tyre deformation, vehicle suspension, physical contact forces, collision solver, floor irregularity or structural stress.",
        "The vehicle body is a transparent simplified envelope; the detailed Elantra reference model remains separate.",
        "This validates software/render coupling and supervisory logic only, not a real vehicle-lifting safety system."]}
    (OUT/"controller_driven_3d_summary_v1.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    assert summary["all_passed"], "one or more controller-driven scenarios failed"
    print("ALL_CLOSED_LOOP_3D_CASES_PASSED",flush=True)
    print(json.dumps(summary,indent=2,ensure_ascii=False))

if __name__=="__main__": main()
