#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Summarize measured screw and guide losses from bench-test CSV files."""
from pathlib import Path
import argparse, csv, json, math, statistics
ROOT=Path(__file__).resolve().parents[3]
RESULTS=ROOT/"simulation/results"
SCREW_CSV=RESULTS/"screw_friction_measurements_template_v1.csv"
GUIDE_CSV=RESULTS/"guide_friction_measurements_template_v1.csv"
OUTPUT=RESULTS/"mechanical_loss_test_analysis_v1.json"

def number(row,key,required=True):
    raw=(row.get(key) or "").strip()
    if not raw:
        if required: raise ValueError(f"Missing value in column {key!r}")
        return None
    try: return float(raw.replace(",","."))
    except ValueError as exc: raise ValueError(f"Invalid number {raw!r} in {key}") from exc

def load_rows(path, required):
    if not path.exists(): return []
    rows=[]
    with path.open(newline="",encoding="utf-8-sig") as f:
        for line,row in enumerate(csv.DictReader(f),start=2):
            if not any((v or "").strip() for v in row.values()): continue
            missing=[k for k in required if k not in row]
            if missing: raise ValueError(f"{path.name}:{line}: missing columns {missing}")
            row["_line"]=line
            rows.append(row)
    return rows

def avg(values):
    vals=[v for v in values if v is not None]
    return statistics.mean(vals) if vals else None

def std(values):
    vals=[v for v in values if v is not None]
    return statistics.stdev(vals) if len(vals)>1 else (0.0 if vals else None)

def grouped(rows, keys, fields):
    groups={}
    for row in rows:
        key=tuple(row[k] for k in keys)
        groups.setdefault(key,[]).append(row)
    out=[]
    for key,items in sorted(groups.items(),key=lambda x:tuple(str(v) for v in x[0])):
        entry={k:v for k,v in zip(keys,key)}
        entry["n"]=len(items)
        for field in fields:
            vals=[number(r,field,False) for r in items]
            entry[field+"_mean"]=round(avg(vals),5) if avg(vals) is not None else None
            entry[field+"_std"]=round(std(vals),5) if std(vals) is not None else None
            entry[field+"_max"]=round(max(v for v in vals if v is not None),5) if any(v is not None for v in vals) else None
        out.append(entry)
    return out

def run(args):
    screw_required=["configuration_id","test_type","axial_load_N","speed_rpm","direction","repetition",
                    "breakaway_torque_Nm","steady_torque_mean_Nm","steady_torque_peak_Nm"]
    guide_required=["configuration_id","normal_load_N","linear_speed_mm_s","direction","repetition",
                    "breakaway_force_N","running_force_mean_N","running_force_peak_N"]
    screws=load_rows(SCREW_CSV,screw_required)
    guides=load_rows(GUIDE_CSV,guide_required)
    for r in screws:
        for f in ("axial_load_N","speed_rpm","repetition","breakaway_torque_Nm","steady_torque_mean_Nm","steady_torque_peak_Nm"):
            number(r,f, f not in ("breakaway_torque_Nm","steady_torque_mean_Nm","steady_torque_peak_Nm"))
    for r in guides:
        for f in ("normal_load_N","linear_speed_mm_s","repetition","breakaway_force_N","running_force_mean_N","running_force_peak_N"):
            number(r,f, f not in ("breakaway_force_N","running_force_mean_N","running_force_peak_N"))
    screw_groups=grouped(screws,["configuration_id","test_type","axial_load_N","speed_rpm","direction"],
                         ["breakaway_torque_Nm","steady_torque_mean_Nm","steady_torque_peak_Nm","temperature_C"])
    guide_groups=grouped(guides,["configuration_id","normal_load_N","linear_speed_mm_s","direction"],
                         ["breakaway_force_N","running_force_mean_N","running_force_peak_N","temperature_C"])
    baseline={}
    for g in screw_groups:
        if g["test_type"]=="bearing_only":
            k=(g["configuration_id"],float(g["speed_rpm"]),g["direction"])
            baseline[k]=g
    loaded=[]
    mu_inputs={"mean_diameter_mm":args.mean_diameter_mm,"lead_mm":args.lead_mm,
               "half_flank_angle_deg":args.half_flank_angle_deg}
    lam=math.atan((args.lead_mm/1000)/(math.pi*(args.mean_diameter_mm/1000))) if args.mean_diameter_mm else None
    alpha=math.radians(args.half_flank_angle_deg)
    for g in screw_groups:
        if g["test_type"]!="screw_nut_loaded": continue
        k=(g["configuration_id"],float(g["speed_rpm"]),g["direction"])
        ref=baseline.get(k)
        item={"configuration_id":g["configuration_id"],"axial_load_N":float(g["axial_load_N"]),
              "speed_rpm":float(g["speed_rpm"]),"direction":g["direction"],
              "loaded_steady_torque_mean_Nm":g["steady_torque_mean_Nm_mean"],
              "matching_bearing_baseline_found":ref is not None}
        if ref and g["steady_torque_mean_Nm_mean"] is not None and ref["steady_torque_mean_Nm_mean"] is not None:
            net=g["steady_torque_mean_Nm_mean"]-ref["steady_torque_mean_Nm_mean"]
            item["bearing_baseline_torque_Nm"]=ref["steady_torque_mean_Nm_mean"]
            item["net_thread_and_loaded_assembly_torque_Nm"]=round(net,5)
            if args.mean_diameter_mm and float(g["axial_load_N"])>0 and net>0:
                f=float(g["axial_load_N"]); dm=args.mean_diameter_mm/1000
                theta=math.atan(2*net/(f*dm))
                direction=g["direction"].strip().lower()
                if direction in ("lower","lowering","descend","down"):
                    friction_angle=theta+lam
                elif direction in ("raise","raising","montee","montée","up"):
                    friction_angle=theta-lam
                else:
                    friction_angle=None
                if friction_angle is not None:
                    mu=math.cos(alpha)*math.tan(friction_angle)
                    item["apparent_thread_friction_coefficient_mu"]=round(mu,5)
                else:
                    item["mu_not_computed_reason"]="Use direction raise/raising/up or lower/lowering/down."
        else:
            item["warning"]="No exact matching bearing_only point at same configuration, speed and direction; do not subtract/interpolate."
        loaded.append(item)
    report={
      "status":"awaiting_measurements" if not screws and not guides else "measurements_summarized",
      "source_files":[SCREW_CSV.name,GUIDE_CSV.name],
      "screw_measurement_rows":len(screws),"guide_measurement_rows":len(guides),
      "screw_group_summary":screw_groups,"guide_group_summary":guide_groups,
      "loaded_screw_baseline_correction":loaded,
      "thread_geometry_inputs_for_mu_estimate":mu_inputs,
      "warnings":[
        "The CSV templates are empty until bench measurements are entered; this script does not fabricate test data.",
        "Bearing correction is performed only for an exact configuration, speed and direction match; no interpolation is applied.",
        "The apparent friction coefficient is emitted only when --mean-diameter-mm is supplied from measured/manufacturer geometry.",
        "This tool does not certify strength, motor thermal capacity, duty cycle or machine safety."
      ]
    }
    OUTPUT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps({"status":report["status"],"screw_rows":len(screws),"guide_rows":len(guides),
                      "screw_groups":len(screw_groups),"guide_groups":len(guide_groups),
                      "loaded_points_with_baseline":sum(bool(x["matching_bearing_baseline_found"]) for x in loaded),
                      "output":str(OUTPUT)},indent=2))

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mean-diameter-mm",type=float,default=None,
                        help="Measured mean thread diameter; omit to skip inferred thread mu.")
    parser.add_argument("--lead-mm",type=float,default=5.0)
    parser.add_argument("--half-flank-angle-deg",type=float,default=15.0)
    run(parser.parse_args())
