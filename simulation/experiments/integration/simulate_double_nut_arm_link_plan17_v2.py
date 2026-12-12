#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Plan17 V2: revised rail-clear double-nut linkage with kinematic and video QA."""
from __future__ import annotations
import csv, json, math
from pathlib import Path
import xml.etree.ElementTree as ET
import cv2
import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
MD, RES, RENDERS, ANIM = (ROOT / p for p in (
    "simulation/models", "simulation/results", "assets/renders", "assets/animations"))
MODEL = MD / "double_nut_arm_link_plan17_v2.xml"
CSV = RES / "double_nut_arm_link_plan17_v2.csv"
SUMMARY = RES / "double_nut_arm_link_plan17_v2_summary.json"
STATES = RES / "double_nut_arm_link_plan17_v2_states.npz"
VIDEO = ANIM / "double_nut_arm_link_plan17_v2.mp4"
BOARD = RENDERS / "double_nut_arm_link_plan17_board_v2.png"
DT, FPS, SETTLE, MOVE, HOLD = 0.001, 30, 0.5, 5.0, 1.0
TOTAL = SETTLE + MOVE + HOLD

# V2 packaging proposal: pivot is moved to the outer face of the side rail.
PIVOT_X, PIVOT_Y, PIVOT_Z = 0.220, 0.168, 0.025
NUT_X, NUT_Y, NUT_Z = 0.090, 0.165, 0.090
ARM_PIN_R = 0.045
ARM_PIN_RISE = 0.065
LINK_LENGTH = math.hypot(PIVOT_X - NUT_X, PIVOT_Y + ARM_PIN_R - NUT_Y)
LINK_PLANE_Z = PIVOT_Z + ARM_PIN_RISE
SCREW_LEAD = 0.010  # provisional test value, not a selected production screw
LEFT_STOWED_X = -PIVOT_X + ARM_PIN_R
NUT_X_STOWED = abs(LEFT_STOWED_X + math.sqrt(
    LINK_LENGTH**2 - (PIVOT_Y - NUT_Y)**2))
NUT_TRAVEL = NUT_X - NUT_X_STOWED
TARGET_SCREW_ANGLE = NUT_TRAVEL * 2 * math.pi / SCREW_LEAD

def qz(a):
    return f"{math.cos(a/2):.12f} 0 0 {math.sin(a/2):.12f}"

def add_box(parent, name, pos, size, rgba):
    ET.SubElement(parent, "geom", {"name": name, "type": "box",
        "pos": " ".join(f"{x:.9f}" for x in pos),
        "size": " ".join(f"{x:.9f}" for x in size), "rgba": rgba,
        "contype": "0", "conaffinity": "0"})

def build_xml():
    root = ET.Element("mujoco", {"model": "double_nut_arm_link_plan17_v2"})
    ET.SubElement(root, "compiler", {"angle": "radian", "autolimits": "true"})
    ET.SubElement(root, "option", {"timestep": str(DT), "gravity": "0 0 -9.81",
        "integrator": "implicitfast", "cone": "elliptic"})
    vis = ET.SubElement(root, "visual")
    ET.SubElement(vis, "global", {"offwidth": "1280", "offheight": "720"})
    world = ET.SubElement(root, "worldbody")
    ET.SubElement(world, "geom", {"name": "ground", "type": "plane",
        "pos": "0 0 -0.045", "size": "2 2 .1", "rgba": ".82 .85 .88 1"})
    base = ET.SubElement(world, "body", {"name": "base"})
    add_box(base, "base_plate", (0, 0, .022), (.31, .192, .022), ".22 .31 .40 1")
    for s in (-1, 1):
        add_box(base, f"side_rail_{s}", (0, s*.128, .047),
                (.28, .020, .023), ".38 .48 .57 1")
    # Pivot brackets terminate at the outer rail face (y=148 mm); pivots sit outside.
    for s, x in (("left", -PIVOT_X), ("right", PIVOT_X)):
        add_box(base, f"pivot_mount_bracket_{s}", (x, .158, PIVOT_Z),
                (.064, .010, .023), ".32 .41 .49 1")

    # Common screw rotates around X; its axis is above and outboard of the rail.
    screw = ET.SubElement(base, "body", {"name": "deployment_screw",
        "pos": f"0 {NUT_Y} {NUT_Z}"})
    ET.SubElement(screw, "joint", {"name": "screw_hinge", "type": "hinge",
        "axis": "1 0 0", "damping": ".08", "armature": ".01"})
    ET.SubElement(screw, "inertial", {"pos": "0 0 0", "mass": ".45",
        "diaginertia": ".002 .002 .002"})
    ET.SubElement(screw, "geom", {"name": "double_nut_screw_visual",
        "type": "cylinder", "size": ".008 .18",
        "quat": "0.707106781 0 0.707106781 0", "rgba": ".70 .74 .78 1",
        "contype": "0", "conaffinity": "0"})

    # Slider nuts are mirrored and coupled to the common screw with opposite lead.
    for side, x0, direction in (("left", -NUT_X, 1), ("right", NUT_X, -1)):
        nut = ET.SubElement(base, "body", {"name": f"nut_{side}",
            "pos": f"{x0} {NUT_Y} {NUT_Z}"})
        rng = (f"0 {NUT_TRAVEL*1.01:.9f}" if direction == 1
               else f"{-NUT_TRAVEL*1.01:.9f} 0")
        ET.SubElement(nut, "joint", {"name": f"nut_{side}_slide", "type": "slide",
            "axis": "1 0 0", "range": rng, "limited": "true",
            "damping": ".2", "armature": ".01"})
        ET.SubElement(nut, "inertial", {"pos": "0 0 0", "mass": ".35",
            "diaginertia": ".0005 .0005 .0005"})
        ET.SubElement(nut, "geom", {"name": f"nut_{side}_visual", "type": "box",
            "size": ".022 .015 .014", "rgba": ".95 .70 .18 1",
            "contype": "0", "conaffinity": "0"})
        link = ET.SubElement(nut, "body", {"name": f"link_{side}",
            "pos": "0 0 0", "quat": qz(math.atan2(
                PIVOT_Y + ARM_PIN_R - NUT_Y,
                (-PIVOT_X + NUT_X) if side == "left" else (PIVOT_X - NUT_X)))})
        ET.SubElement(link, "joint", {"name": f"link_{side}_hinge",
            "type": "hinge", "axis": "0 0 1", "damping": ".03", "armature": ".005"})
        ET.SubElement(link, "inertial", {"pos": f"{LINK_LENGTH/2:.9f} 0 0",
            "mass": ".22", "diaginertia": ".0005 .0005 .0005"})
        ET.SubElement(link, "geom", {"name": f"arm_link_{side}_visual",
            "type": "box", "pos": f"{LINK_LENGTH/2:.9f} 0 0",
            "size": f"{LINK_LENGTH/2:.9f} .007 .006", "rgba": ".95 .42 .14 1",
            "contype": "0", "conaffinity": "0"})

    # Arms and their 65 mm raised link-pin risers.
    for side, x0, angle_range in (
        ("left", -PIVOT_X, "-1.57079632679 0"),
        ("right", PIVOT_X, "0 1.57079632679")):
        arm = ET.SubElement(base, "body", {"name": f"arm_{side}",
            "pos": f"{x0} {PIVOT_Y} {PIVOT_Z}"})
        ET.SubElement(arm, "joint", {"name": f"arm_{side}_hinge",
            "type": "hinge", "axis": "0 0 1", "range": angle_range,
            "limited": "true", "damping": ".15", "armature": ".02"})
        ET.SubElement(arm, "inertial", {"pos": "0 .31 .018", "mass": "2.0",
            "diaginertia": ".12 .08 .06"})
        add_box(arm, f"support_arm_main_{side}", (0, .150, 0),
                (.035, .150, .016), ".25 .45 .64 1")
        add_box(arm, f"support_arm_telescopic_{side}", (0, .414, .004),
                (.031, .214, .0135), ".68 .73 .77 1")
        add_box(arm, f"arm_pin_riser_{side}", (0, ARM_PIN_R, ARM_PIN_RISE/2),
                (.012, .016, ARM_PIN_RISE/2), ".49 .55 .61 1")
        ET.SubElement(arm, "geom", {"name": f"arm_pin_{side}", "type": "cylinder",
            "pos": f"0 {ARM_PIN_R} {ARM_PIN_RISE}",
            "size": ".008 .010", "rgba": ".94 .69 .12 1",
            "contype": "0", "conaffinity": "0"})

    eq = ET.SubElement(root, "equality")
    pitch = SCREW_LEAD / (2*math.pi)
    ET.SubElement(eq, "joint", {"name": "left_nut_screw_coupling",
        "joint1": "nut_left_slide", "joint2": "screw_hinge",
        "polycoef": f"0 {pitch:.12f} 0 0 0", "solref": ".001 1",
        "solimp": ".999 .9999 .0001"})
    ET.SubElement(eq, "joint", {"name": "right_nut_screw_coupling",
        "joint1": "nut_right_slide", "joint2": "screw_hinge",
        "polycoef": f"0 {-pitch:.12f} 0 0 0", "solref": ".001 1",
        "solimp": ".999 .9999 .0001"})
    for side in ("left", "right"):
        ET.SubElement(eq, "connect", {"name": f"{side}_link_arm_pin",
            "body1": f"link_{side}", "body2": f"arm_{side}",
            "anchor": f"{LINK_LENGTH:.12f} 0 0",
            "solref": ".001 1", "solimp": ".999 .9999 .0001"})
    actuator = ET.SubElement(root, "actuator")
    ET.SubElement(actuator, "position", {"name": "deployment_motor_position",
        "joint": "screw_hinge", "kp": "120", "kv": "18",
        "ctrllimited": "true", "ctrlrange": f"0 {TARGET_SCREW_ANGLE*1.02:.8f}",
        "forcelimited": "true", "forcerange": "-60 60"})
    ET.indent(root, space="  ")
    ET.ElementTree(root).write(MODEL, encoding="unicode", xml_declaration=True)

def main():
    for d in (RES, RENDERS, ANIM):
        d.mkdir(parents=True, exist_ok=True)
    build_xml()
    model = mujoco.MjModel.from_xml_path(str(MODEL))
    data = mujoco.MjData(model)
    jnames = ("screw_hinge", "nut_left_slide", "nut_right_slide",
              "arm_left_hinge", "arm_right_hinge")
    jid = {n: mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n) for n in jnames}
    qadr = {n: int(model.jnt_qposadr[i]) for n, i in jid.items()}
    aid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR,
                            "deployment_motor_position")
    bid = {n: mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, n)
           for n in ("arm_left", "arm_right", "link_left", "link_right")}
    mujoco.mj_forward(model, data)
    rows, frames, times = [], [], []
    max_link_error = max_screw_error = max_symmetry = max_torque = 0.0
    frame_step = int(round(1/(FPS*DT)))
    for step in range(int(round(TOTAL/DT))):
        t = step*DT
        p = max(0.0, min(1.0, (t-SETTLE)/MOVE))
        data.ctrl[aid] = TARGET_SCREW_ANGLE*p
        mujoco.mj_step(model, data)
        screw = float(data.qpos[qadr["screw_hinge"]])
        nl = float(data.qpos[qadr["nut_left_slide"]])
        nr = float(data.qpos[qadr["nut_right_slide"]])
        al = float(data.qpos[qadr["arm_left_hinge"]])
        ar = float(data.qpos[qadr["arm_right_hinge"]])
        el = abs(nl - SCREW_LEAD/(2*math.pi)*screw)
        er = abs(nr + SCREW_LEAD/(2*math.pi)*screw)
        max_screw_error = max(max_screw_error, el, er)
        max_symmetry = max(max_symmetry, abs(al+ar))
        link_errs = []
        for side in ("left", "right"):
            bl, ba = bid[f"link_{side}"], bid[f"arm_{side}"]
            link_end = (np.asarray(data.xpos[bl]) +
                np.asarray(data.xmat[bl]).reshape(3,3) @ np.array([LINK_LENGTH,0,0]))
            arm_pin = (np.asarray(data.xpos[ba]) +
                np.asarray(data.xmat[ba]).reshape(3,3) @
                np.array([0, ARM_PIN_R, ARM_PIN_RISE]))
            link_errs.append(float(np.linalg.norm(link_end-arm_pin)))
        max_link_error = max(max_link_error, *link_errs)
        torque = abs(float(data.actuator_force[aid]))
        max_torque = max(max_torque, torque)
        xleft, xright = -NUT_X+nl, NUT_X+nr
        rows.append({"time_s": t, "screw_angle_rad": screw,
            "nut_left_x_mm": xleft*1000, "nut_right_x_mm": xright*1000,
            "nut_separation_mm": (xright-xleft)*1000,
            "arm_left_angle_deg": math.degrees(al),
            "arm_right_angle_deg": math.degrees(ar),
            "helical_error_mm": max(el,er)*1000,
            "link_closure_error_mm": max(link_errs)*1000,
            "symmetry_error_deg": math.degrees(abs(al+ar)),
            "actuator_torque_Nm": float(data.actuator_force[aid])})
        if step % frame_step == 0:
            frames.append(data.qpos.copy())
            times.append(t)
    with CSV.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    np.savez_compressed(STATES, qpos=np.asarray(frames),
                        times=np.asarray(times), frame_rate=np.asarray([FPS]))

    final_l = float(data.qpos[qadr["arm_left_hinge"]])
    final_r = float(data.qpos[qadr["arm_right_hinge"]])
    final_nl = -NUT_X + float(data.qpos[qadr["nut_left_slide"]])
    final_nr = NUT_X + float(data.qpos[qadr["nut_right_slide"]])
    final_sep = final_nr-final_nl

    # Rail envelope: x +/-280, y 108..148, z 24..70 mm.
    rail_y_outer, rail_z_top = 148.0, 70.0
    clearances = {
        "screw_to_rail_y_mm": NUT_Y*1000 - 8.0 - rail_y_outer,
        "nut_to_rail_y_mm": NUT_Y*1000 - 15.0 - rail_y_outer,
        "nut_to_rail_z_mm": (NUT_Z-.014)*1000 - rail_z_top,
        "link_to_rail_top_mm": (LINK_PLANE_Z-.006)*1000 - rail_z_top,
        "pivot_to_rail_y_mm": (PIVOT_Y-.018)*1000 - rail_y_outer,
        "arm_to_rail_y_mm": PIVOT_Y*1000 - rail_y_outer,
        "bracket_attachment_overlap_mm": 0.0,
        "stowed_nut_face_gap_mm": final_sep*1000 - 44.0,
    }
    checks = {
        "both_arms_reach_90deg_stow_within_3deg":
            abs(final_l+math.pi/2)<math.radians(3) and abs(final_r-math.pi/2)<math.radians(3),
        "both_nuts_move_inward": final_sep < .18-.05,
        "screw_coupling_error_below_0_1mm": max_screw_error < .0001,
        "link_closure_below_1mm": max_link_error < .001,
        "arm_symmetry_below_1deg": max_symmetry < math.radians(1),
        "final_nut_spacing_within_5mm": abs(final_sep-2*NUT_X_STOWED)<.005,
        "screw_clears_rail_by_5mm": clearances["screw_to_rail_y_mm"]>=5,
        "nut_clears_rail_by_1mm": clearances["nut_to_rail_y_mm"]>=1,
        "nut_clears_rail_top_by_5mm": clearances["nut_to_rail_z_mm"]>=5,
        "link_clears_rail_top_by_10mm": clearances["link_to_rail_top_mm"]>=10,
        "pivot_clears_rail_by_1mm": clearances["pivot_to_rail_y_mm"]>=1,
        "arm_starts_outboard_of_rail": clearances["arm_to_rail_y_mm"]>0,
        "stowed_nuts_do_not_overlap": clearances["stowed_nut_face_gap_mm"]>0,
    }

    # Render every saved kinematic state from this same simulation.
    renderer = mujoco.Renderer(model, height=720, width=1280)
    cam = mujoco.MjvCamera()
    mujoco.mjv_defaultCamera(cam)
    cam.type = mujoco.mjtCamera.mjCAMERA_FREE
    cam.lookat[:] = [0.0, 0.25, 0.045]
    cam.distance, cam.azimuth, cam.elevation = 1.35, 135, -22
    writer = cv2.VideoWriter(str(VIDEO), cv2.VideoWriter_fourcc(*"mp4v"),
                             FPS, (1280,720))
    if not writer.isOpened():
        raise RuntimeError("OpenCV could not open the MP4 writer")
    board_frames = []
    for i, qpos in enumerate(frames):
        data.qpos[:] = qpos
        mujoco.mj_forward(model, data)
        renderer.update_scene(data, camera=cam)
        rgb = renderer.render()
        bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        writer.write(bgr)
        if i in {0, 45, 75, 105, 135, len(frames)-1}:
            board_frames.append((times[i], Image.fromarray(rgb.copy())))
    writer.release()
    renderer.close()

    cap = cv2.VideoCapture(str(VIDEO))
    decoded = 0
    while True:
        ok, _ = cap.read()
        if not ok: break
        decoded += 1
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps_read = cap.get(cv2.CAP_PROP_FPS)
    cap.release()
    render_ok = decoded == len(frames) and width == 1280 and height == 720 and abs(fps_read-FPS)<.1
    checks["render_decodes_all_frames"] = render_ok

    board = Image.new("RGB", (1920, 1160), (238,242,246))
    draw = ImageDraw.Draw(board)
    try: font = ImageFont.truetype("DejaVuSans.ttf", 22)
    except OSError: font = ImageFont.load_default()
    draw.text((34,20), "PLAN 17 V2 — DOUBLE-NUT LINKAGE / RAIL-CLEAR PACKAGING", fill=(28,43,58), font=font)
    for i, (tm, im) in enumerate(board_frames):
        x, y = 30+(i%3)*635, 70+(i//3)*515
        im.thumbnail((600,450))
        board.paste(im,(x,y+30))
        draw.text((x+8,y+4),f"t = {tm:.2f} s",fill=(28,43,58),font=font)
    board.save(BOARD)
    summary = {
        "model": "double_nut_arm_link_plan17_v2",
        "status": "single-module kinematic and packaging proof; not a loaded structural validation",
        "geometry_mm": {
            "pivot_x": PIVOT_X*1000, "pivot_y": PIVOT_Y*1000,
            "pivot_z": PIVOT_Z*1000, "nut_axis_y": NUT_Y*1000,
            "nut_axis_z": NUT_Z*1000, "common_link_plane_z": LINK_PLANE_Z*1000,
            "arm_link_pin_radius": ARM_PIN_R*1000,
            "arm_pin_riser": ARM_PIN_RISE*1000,
            "link_length": LINK_LENGTH*1000,
            "screw_lead_test_value": SCREW_LEAD*1000,
            "stowed_nut_x_abs": NUT_X_STOWED*1000,
            "nut_travel_each": NUT_TRAVEL*1000,
            "stowed_nut_separation": final_sep*1000,
        },
        "results": {
            "final_arm_angles_deg": {"left": math.degrees(final_l), "right": math.degrees(final_r)},
            "max_link_closure_error_mm": max_link_error*1000,
            "max_helical_coupling_error_mm": max_screw_error*1000,
            "max_arm_symmetry_error_deg": math.degrees(max_symmetry),
            "peak_actuator_torque_Nm": max_torque,
            "clearances_mm": clearances,
        },
        "render": {"video": str(VIDEO.relative_to(ROOT)), "board": str(BOARD.relative_to(ROOT)),
            "frames": decoded, "fps": fps_read, "width": width, "height": height,
            "duration_s": decoded/fps_read if fps_read else None, "qa_passed": render_ok},
        "checks": checks, "all_checks_passed": all(checks.values()),
        "limitations": [
            "Single arm pair only; not yet integrated under the complete vehicle.",
            "The pivot mounting bracket is a conceptual bolted/welded interface; sizing, fasteners and local rail reinforcement are not checked.",
            "The 10 mm/rev screw lead remains a provisional test value.",
            "Screw/nut kinematics are imposed with ideal constraints; no thread contact, friction, backlash, motor or gearbox model.",
            "Clearances are static axis-aligned envelope checks, not tolerance-stack or full continuous collision validation.",
            "No load-bearing, stress, buckling, fatigue, wear, manufacturability or physical prototype validation."
        ],
        "files": {"mjcf": str(MODEL.relative_to(ROOT)), "csv": str(CSV.relative_to(ROOT)),
            "summary": str(SUMMARY.relative_to(ROOT)), "states": str(STATES.relative_to(ROOT))}
    }
    SUMMARY.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n")
    print(json.dumps(summary,indent=2,ensure_ascii=False))
    print("CHECKS")
    for name, ok in checks.items(): print(("PASS" if ok else "FAIL"), name)
    print("ALL_CHECKS_PASSED=",summary["all_checks_passed"])
    if not summary["all_checks_passed"]: raise SystemExit(2)

if __name__ == "__main__":
    main()
