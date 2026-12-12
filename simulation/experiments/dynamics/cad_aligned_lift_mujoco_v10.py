#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""CAD-aligned dynamic lift model built from the 104-primitive CAD proxy.

One wheel module, in the native CAD frame: wedges at X=+/-220 mm slide on Y;
the roller carriage and reference tyre lift vertically by 40 mm. The shafts,
bevel gearboxes and thread constraints are ideal kinematic couplings, not a
manufactured gear/thread contact model.
"""
from __future__ import annotations
import csv, json, math, xml.etree.ElementTree as ET
from pathlib import Path
import mujoco
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
MODEL_DIR = ROOT / 'simulation/models'
RESULT_DIR = ROOT / 'simulation/results'
PROXY_XML = MODEL_DIR / 'wheel_lift_cad_collision_proxy_v1.xml'
XML_OUT = MODEL_DIR / 'cad_aligned_lift_mujoco_v10.xml'
SUMMARY_OUT = RESULT_DIR / 'cad_aligned_lift_mujoco_summary_v10.json'
CSV_OUT = RESULT_DIR / 'cad_aligned_lift_mujoco_v10.csv'
RESULT_DIR.mkdir(parents=True, exist_ok=True)

LIFT = 0.040
WEDGE_ANGLE = math.radians(8.0)
WEDGE_STROKE = LIFT / math.tan(WEDGE_ANGLE)
SCREW_LEAD = 0.005
THREAD_RATIO = SCREW_LEAD / (2.0 * math.pi)
SCREW_END = WEDGE_STROKE / THREAD_RATIO
TIRE_RADIUS = 0.31725
TIRE_WIDTH = 0.195
TIRE_Y = 0.7965
TIRE_MASS = 420.0  # provisional quarter-car corner load, reused for comparison
SIM_DT = 0.001

CARRIAGE_PREFIXES = (
    'roller_carriage_crossbar_', 'wedge_follower_pad_', 'guide_bushing_', 'roller_bearing_bridge_',
    'roller_carriage_stanchion_', 'roller_bearing_ear_',
    'stopper_end_cross_tie_', 'stopper_support_post_', 'stopper_hinge_',
    'tyre_retention_stopper_',
)
ROLLER_PREFIX = 'tread_support_roller_'
WEDGE_PREFIX = 'lift_wedge_'
NUT_PREFIX = 'screw_nut_block_'
SCREW_NAMES = ('TR24x5_lift_screw_1_0', 'TR24x5_lift_screw_1_1')
SHAFT_NAMES = ('lift_center_drive_line_shaft_1', 'lift_pair_sync_shaft_1')


def f(v: float) -> str:
    return f'{v:.12g}'


def parse_vec(el: ET.Element, key: str) -> list[float]:
    return [float(v) for v in el.get(key, '').split()]


def geom_xml(g: ET.Element, *, contype: int = 0, conaffinity: int = 0,
             local_pos: str | None = None) -> str:
    g.set('contype', str(contype))
    g.set('conaffinity', str(conaffinity))
    if local_pos is not None:
        g.set('pos', local_pos)
    return ET.tostring(g, encoding='unicode')


def build_model() -> dict:
    if not PROXY_XML.exists():
        raise FileNotFoundError(f'Missing CAD proxy: {PROXY_XML}')
    root = ET.parse(PROXY_XML).getroot()
    source_body = root.find(".//body[@name='cad_wheel_lift_module']")
    asset = root.find('asset')
    if source_body is None or asset is None:
        raise RuntimeError('CAD collision proxy is missing its body or mesh assets')
    geoms = source_body.findall('geom')
    if len(geoms) != 108:
        raise AssertionError(f'Expected 108 CAD primitives; found {len(geoms)}')

    static, carriage, wedges, rollers, screws, shafts = [], [], {0: [], 1: []}, [], {}, {}
    for g in geoms:
        name = g.get('name', '')
        if name.startswith(ROLLER_PREFIX):
            rollers.append(g)
        elif name.startswith(WEDGE_PREFIX):
            idx = int(name.rsplit('_', 1)[1])
            wedges[idx].append(g)
        elif name.startswith(NUT_PREFIX):
            # The final index in screw_nut_block_1_{arm}_{y} is not the arm.
            idx = int(name.split('_')[4])
            wedges[idx].append(g)
        elif name in SCREW_NAMES:
            screws[name] = g
        elif name in SHAFT_NAMES:
            shafts[name] = g
        elif name.startswith(CARRIAGE_PREFIXES):
            carriage.append(g)
        else:
            static.append(g)

    if len(rollers) != 6 or len(wedges[0]) != 3 or len(wedges[1]) != 3:
        raise AssertionError(f'Unexpected moving-part inventory: rollers={len(rollers)}, wedges={[len(wedges[0]),len(wedges[1])]}')
    if len(carriage) != 36 or len(static) != 56 or len(screws) != 2 or len(shafts) != 2:
        raise AssertionError(
            f'Unexpected CAD grouping counts: static={len(static)}, carriage={len(carriage)}, '
            f'rollers={len(rollers)}, screws={len(screws)}, shafts={len(shafts)}'
        )

    static_xml = ''.join(geom_xml(g) for g in static)
    carriage_xml = []
    for g in carriage:
        name = g.get('name', '')
        if name.startswith('wedge_follower_pad_'):
            carriage_xml.append(geom_xml(g, contype=16, conaffinity=8))
        else:
            carriage_xml.append(geom_xml(g))
    roller_xml = []
    roller_inventory = []
    for i, g in enumerate(sorted(rollers, key=lambda x: x.get('name', ''))):
        pos = parse_vec(g, 'pos')
        name = g.get('name', f'roller_{i}')
        body_name = name.replace('tread_support_', '')
        local = ET.fromstring(ET.tostring(g, encoding='unicode'))
        local.set('pos', '0 0 0')
        local.set('contype', '4'); local.set('conaffinity', '2'); local.set('margin', '0.0005')
        roller_xml.append(
            f'<body name="{body_name}" pos="{" ".join(map(f,pos))}">'
            f'<joint name="spin_{body_name}" type="hinge" axis="0 1 0" damping="0.015" armature="0.0001"/>'
            '<inertial pos="0 0 0" mass="0.25" diaginertia="0.00009 0.00002 0.00009"/>'
            f'{ET.tostring(local, encoding="unicode")}</body>'
        )
        roller_inventory.append(name)

    wedge_xml = []
    for idx in (0, 1):
        name = 'wedge_left_y' if idx == 0 else 'wedge_right_y'
        arm_geom_xml = []
        for g in wedges[idx]:
            arm_geom_xml.append(geom_xml(g, contype=8 if g.get('name','').startswith(WEDGE_PREFIX) else 0,
                                          conaffinity=16 if g.get('name','').startswith(WEDGE_PREFIX) else 0))
        wedge_xml.append(
            f'<body name="wedge_{idx}" pos="0 {f(WEDGE_STROKE)} 0">'
            f'<joint name="{name}" type="slide" axis="0 -1 0" range="0 {f(WEDGE_STROKE)}" damping="8" armature="0.02"/>'
            '<inertial pos="0 0 0" mass="4.0" diaginertia="0.004 0.032 0.032"/>'
            + ''.join(arm_geom_xml) + '</body>'
        )

    def shaft_body(g: ET.Element, body_name: str, joint_name: str, axis: str,
                   mass: float, inertia: str) -> str:
        pos = parse_vec(g, 'pos')
        local = ET.fromstring(ET.tostring(g, encoding='unicode'))
        local.set('pos', '0 0 0'); local.set('contype', '0'); local.set('conaffinity', '0')
        return (
            f'<body name="{body_name}" pos="{" ".join(map(f,pos))}">'
            f'<joint name="{joint_name}" type="hinge" axis="{axis}" damping="0.02" armature="0.004"/>'
            f'<inertial pos="0 0 0" mass="{mass}" diaginertia="{inertia}"/>'
            f'{ET.tostring(local, encoding="unicode")}</body>'
        )

    screw_xml = []
    for idx, name in enumerate(SCREW_NAMES):
        g = screws[name]
        screw_xml.append(shaft_body(g, f'screw_{idx}', f'screw_{idx}_theta', '0 1 0', 0.65, '0.006 0.006 0.006'))
    line_xml = shaft_body(shafts[SHAFT_NAMES[0]], 'line_shaft', 'line_shaft_theta', '0 1 0', 0.45, '0.003 0.003 0.003')
    cross_xml = shaft_body(shafts[SHAFT_NAMES[1]], 'sync_shaft', 'sync_shaft_theta', '1 0 0', 0.35, '0.002 0.002 0.002')

    asset_xml = ET.tostring(asset, encoding='unicode')
    xml = f'''<mujoco model="cad_aligned_one_wheel_lift_v10">
  <compiler angle="radian" autolimits="true" meshdir="assets/wheel_lift_cad_collision_proxy_v1"/>
  <option timestep="{SIM_DT}" gravity="0 0 -9.81" integrator="implicitfast" solver="Newton" iterations="160" cone="elliptic"/>
  <visual><global offwidth="1200" offheight="900"/></visual>
  <default>
    <joint damping="2" armature="0.001"/>
    <geom friction="0.12 0.005 0.0001" condim="4" solref="0.003 1" solimp="0.97 0.995 0.001"/>
  </default>
  {asset_xml}
  <worldbody>
    <light pos="1 -2 3" dir="-0.2 0.3 -1" diffuse="0.8 0.8 0.8"/>
    <geom name="ground" type="plane" size="3 3 0.1" rgba="0.82 0.85 0.88 1" contype="1" conaffinity="2" friction="1.2 0.01 0.001"/>
    <body name="robot_fixed_structure">{static_xml}</body>
    <body name="lift_carriage" pos="0 0 -{f(LIFT)}">
      <joint name="carriage_lift_z" type="slide" axis="0 0 1" range="0 {f(LIFT)}" damping="80" armature="0.08" solreflimit="0.001 1" solimplimit="0.999 0.9999 0.0001"/>
      <inertial pos="0 0 0.08" mass="28" diaginertia="0.15 0.15 0.08"/>
      {''.join(carriage_xml)}
      {''.join(roller_xml)}
    </body>
    {''.join(wedge_xml)}
    {''.join(screw_xml)}
    {line_xml}
    {cross_xml}
    <body name="tire_wheel" pos="0 {f(TIRE_Y)} {f(TIRE_RADIUS)}">
      <joint name="vehicle_corner_lift_z" type="slide" axis="0 0 1" range="-0.005 0.10" damping="120" armature="0.08"/>
      <inertial pos="0 0 0" mass="{TIRE_MASS}" diaginertia="90 90 30"/>
      <geom name="tire_geom" type="cylinder" size="{f(TIRE_RADIUS)} {f(TIRE_WIDTH/2)}"
            quat="0.707106781 -0.707106781 0 0" rgba="0.06 0.08 0.10 1"
            contype="2" conaffinity="5" margin="0.0005" friction="1.2 0.01 0.001" condim="4" solref="0.006 1" solimp="0.95 0.99 0.001"/>
    </body>
  </worldbody>
  <equality>
    <joint name="line_to_sync_gear" joint1="sync_shaft_theta" joint2="line_shaft_theta" polycoef="0 1 0 0 0" solref="0.001 1" solimp="0.999 0.9999 0.0001"/>
    <joint name="sync_to_screw_left" joint1="screw_0_theta" joint2="sync_shaft_theta" polycoef="0 1 0 0 0" solref="0.001 1" solimp="0.999 0.9999 0.0001"/>
    <joint name="sync_to_screw_right" joint1="screw_1_theta" joint2="sync_shaft_theta" polycoef="0 1 0 0 0" solref="0.001 1" solimp="0.999 0.9999 0.0001"/>
    <joint name="thread_left_tr24x5" joint1="wedge_left_y" joint2="screw_0_theta" polycoef="0 {f(THREAD_RATIO)} 0 0 0" solref="0.001 1" solimp="0.999 0.9999 0.0001"/>
    <joint name="thread_right_tr24x5" joint1="wedge_right_y" joint2="screw_1_theta" polycoef="0 {f(THREAD_RATIO)} 0 0 0" solref="0.001 1" solimp="0.999 0.9999 0.0001"/>
    <joint name="lock_carriage_raised" joint1="carriage_lift_z" polycoef="{f(LIFT)} 0 0 0 0" active="false" solref="0.0001 1" solimp="0.99999 0.999999 0.00001"/>
    <joint name="lock_wedge_left" joint1="wedge_left_y" polycoef="{f(WEDGE_STROKE)} 0 0 0 0" active="false" solref="0.0001 1" solimp="0.99999 0.999999 0.00001"/>
    <joint name="lock_wedge_right" joint1="wedge_right_y" polycoef="{f(WEDGE_STROKE)} 0 0 0 0" active="false" solref="0.0001 1" solimp="0.99999 0.999999 0.00001"/>
  </equality>
  <actuator>
    <position name="lift_pair_drive" joint="line_shaft_theta" kp="18" kv="3" ctrlrange="0 {f(SCREW_END)}" forcerange="-160 160"/>
  </actuator>
</mujoco>'''
    XML_OUT.write_text(xml, encoding='utf-8')
    return {
        'static_geom_count': len(static), 'carriage_geom_count': len(carriage),
        'roller_count': len(rollers), 'wedge_mesh_and_nut_count': [len(wedges[0]),len(wedges[1])],
        'screw_count': len(screws), 'rotating_shaft_count': len(shafts),
        'roller_names': roller_inventory, 'xml_path': str(XML_OUT.relative_to(ROOT)),
    }


def geom_id(m: mujoco.MjModel, name: str) -> int:
    i = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, name)
    if i < 0: raise KeyError(f'Missing geom {name}')
    return i


def joint_addr(m: mujoco.MjModel, name: str) -> int:
    i = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, name)
    if i < 0: raise KeyError(f'Missing joint {name}')
    return int(m.jnt_qposadr[i])


def distance_mm(m: mujoco.MjModel, d: mujoco.MjData, a: str, b: str) -> float:
    return float(mujoco.mj_geomDistance(m,d,geom_id(m,a),geom_id(m,b),2.0,np.zeros(6))*1000.0)


def inspect_static_config(m: mujoco.MjModel, d: mujoco.MjData, lift: float) -> dict:
    # Prescribe the geometrically corresponding wedge, carriage and wheel state.
    d.qpos[joint_addr(m,'carriage_lift_z')] = lift
    d.qpos[joint_addr(m,'vehicle_corner_lift_z')] = lift
    travel = WEDGE_STROKE * lift / LIFT
    d.qpos[joint_addr(m,'wedge_left_y')] = travel
    d.qpos[joint_addr(m,'wedge_right_y')] = travel
    d.qpos[joint_addr(m,'line_shaft_theta')] = travel / THREAD_RATIO
    mujoco.mj_forward(m,d)
    tire_pairs = [distance_mm(m,d,'tire_geom',f'tread_support_roller_1_{arm}_{i}')
                  for arm in (0,1) for i in range(3)]
    rail_pairs = [distance_mm(m,d,f'lift_wedge_1_{arm}',f'wedge_follower_pad_1_{arm}{dx}')
                  for arm in (0,1) for dx in ('__40','_40')]
    floor = distance_mm(m,d,'tire_geom','ground')
    return {'lift_mm':lift*1000,'tire_roller_distances_mm':tire_pairs,
            'wedge_follower_pad_distances_mm':rail_pairs,'tire_ground_distance_mm':floor}


def smooth(u: float) -> float:
    u = min(1.0,max(0.0,u))
    return u*u*(3.0-2.0*u)


def run_simulation(m: mujoco.MjModel, metadata: dict) -> dict:
    d = mujoco.MjData(m)
    mujoco.mj_resetData(m,d)
    actuator = mujoco.mj_name2id(m,mujoco.mjtObj.mjOBJ_ACTUATOR,'lift_pair_drive')
    q_line = joint_addr(m,'line_shaft_theta')
    q_wl = joint_addr(m,'wedge_left_y'); q_wr = joint_addr(m,'wedge_right_y')
    q_car = joint_addr(m,'carriage_lift_z'); q_tire = joint_addr(m,'vehicle_corner_lift_z')
    dof_wl = int(m.jnt_dofadr[mujoco.mj_name2id(m,mujoco.mjtObj.mjOBJ_JOINT,'wedge_left_y')])
    dof_wr = int(m.jnt_dofadr[mujoco.mj_name2id(m,mujoco.mjtObj.mjOBJ_JOINT,'wedge_right_y')])
    eq_ids = [mujoco.mj_name2id(m,mujoco.mjtObj.mjOBJ_EQUALITY,n)
              for n in ('lock_carriage_raised','lock_wedge_left','lock_wedge_right')]
    saved_gain = m.actuator_gainprm[actuator].copy()
    saved_bias = m.actuator_biasprm[actuator].copy()
    settle, lift_s, hold, lower_s, final = 1.0, 8.0, 2.0, 8.0, 3.0
    lift_start, lift_end = settle, settle+lift_s
    hold_end, lower_end = lift_end+hold, lift_end+hold+lower_s
    total = settle+lift_s+hold+lower_s+final
    rows=[]; snapshots=[]
    peak_contacts=0; max_motor=0.0; max_lift=0.0; lock_reference=None; lock_drift=0.0
    motors_off=False; locks_on=False
    for step in range(int(total/SIM_DT)):
        t = step*SIM_DT
        if t < lift_start:
            cmd=0.0
        elif t < lift_end:
            cmd=SCREW_END*smooth((t-lift_start)/lift_s)
        elif t < hold_end:
            cmd=SCREW_END
        elif t < lower_end:
            cmd=SCREW_END*(1.0-smooth((t-hold_end)/lower_s))
        else:
            cmd=0.0
        if t >= lift_end and not locks_on:
            # Engage the idealized lock only after the carriage has actually
            # reached the raised state through wedge/rail contact. Never use
            # the lock constraints to manufacture the lifting motion.
            if (float(d.qpos[q_car]) >= 0.0398 and float(d.qpos[q_tire]) >= 0.0398
                    and float(d.qpos[q_wl]) >= WEDGE_STROKE*0.999
                    and float(d.qpos[q_wr]) >= WEDGE_STROKE*0.999
                    and abs(float(d.qvel[dof_wl])) < 0.05
                    and abs(float(d.qvel[dof_wr])) < 0.05):
                # Capture the actually reached, settled position instead of
                # forcing the nominal endpoint while the drive is still converging.
                m.eq_data[eq_ids[0],0] = float(d.qpos[q_car])
                m.eq_data[eq_ids[1],0] = float(d.qpos[q_wl])
                m.eq_data[eq_ids[2],0] = float(d.qpos[q_wr])
                d.eq_active[eq_ids] = True
                locks_on=True
                lock_reference=(float(d.qpos[q_wl]),float(d.qpos[q_wr]))
        if locks_on and t < hold_end and not motors_off:
            m.actuator_gainprm[actuator]=0.0
            m.actuator_biasprm[actuator]=0.0
            motors_off=True
        if t >= hold_end and motors_off:
            d.eq_active[eq_ids] = False
            m.actuator_gainprm[actuator]=saved_gain
            m.actuator_biasprm[actuator]=saved_bias
            motors_off=False
        d.ctrl[actuator]=cmd
        # No artificial wedge holding force: the idealized lock equalities
        # must retain the raised state on their own during the hold interval.
        mujoco.mj_step(m,d)
        max_motor=max(max_motor,abs(float(d.actuator_force[actuator])))
        max_lift=max(max_lift,float(d.qpos[q_car]))
        if lock_reference is not None and lift_end <= t < hold_end:
            lock_drift=max(lock_drift,abs(float(d.qpos[q_wl])-lock_reference[0]),
                           abs(float(d.qpos[q_wr])-lock_reference[1]))
        if step % 50 == 0 or step == int(total/SIM_DT)-1:
            wheel_contacts=set(); floor_contacts=0; wedge_rail_contacts=set(); forbidden=0
            roller_ids={geom_id(m,f'tread_support_roller_1_{a}_{i}') for a in (0,1) for i in range(3)}
            tire_id=geom_id(m,'tire_geom'); floor_id=geom_id(m,'ground')
            wedge_ids={geom_id(m,f'lift_wedge_1_{a}') for a in (0,1)}
            rail_ids={geom_id(m,f'wedge_follower_pad_1_{a}{dx}') for a in (0,1) for dx in ('__40','_40')}
            for ci in range(d.ncon):
                c=d.contact[ci]; a,b=int(c.geom1),int(c.geom2); pair={a,b}
                if tire_id in pair and pair.intersection(roller_ids): wheel_contacts.add(tuple(sorted(pair)))
                elif tire_id in pair and floor_id in pair: floor_contacts+=1
                elif pair.intersection(wedge_ids) and pair.intersection(rail_ids): wedge_rail_contacts.add(tuple(sorted(pair)))
                else: forbidden+=1
            peak_contacts=max(peak_contacts,len(wheel_contacts))
            row={'time_s':t,'line_shaft_rad':float(d.qpos[q_line]),
                 'left_wedge_mm':float(d.qpos[q_wl])*1000,'right_wedge_mm':float(d.qpos[q_wr])*1000,
                 'carriage_lift_mm':float(d.qpos[q_car])*1000,
                 'tire_lift_mm':float(d.qpos[q_tire])*1000,
                 'tire_roller_contact_pairs':len(wheel_contacts),'tire_ground_contact_points':floor_contacts,
                 'wedge_rail_contact_pairs':len(wedge_rail_contacts),'unexpected_contact_pairs':forbidden,
                 'motor_torque_Nm':float(d.actuator_force[actuator])}
            rows.append(row)
            if step % 250 == 0: snapshots.append(row.copy())
    with CSV_OUT.open('w',newline='',encoding='utf-8') as fcsv:
        writer=csv.DictWriter(fcsv,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    final_row=rows[-1]
    baseline_row=min(rows,key=lambda r:abs(r['time_s']-settle))
    at_lock=min(rows,key=lambda r:abs(r['time_s']-(lift_end+0.05)))
    max_forbidden=max(r['unexpected_contact_pairs'] for r in rows)
    checks={
        'CAD_108_primitives_retained':metadata['static_geom_count']+metadata['carriage_geom_count']+metadata['roller_count']+sum(metadata['wedge_mesh_and_nut_count'])+metadata['screw_count']+metadata['rotating_shaft_count']==108,
        'six_roller_contacts_appear_during_lift':peak_contacts==6,
        'carriage_reaches_at_least_38mm_before_lock':max_lift>=0.038 and locks_on,
        'wheel_is_lifted_from_ground':any(r['tire_ground_contact_points']==0 and r['tire_lift_mm']>=38.0 for r in rows),
        'lock_hold_wedge_drift_below_0_1mm':lock_drift<0.0001,
        'wedge_follower_pad_contacts_exist_during_lift':any(r['wedge_rail_contact_pairs']>=2 for r in rows),
        'mechanism_returns_within_1mm_of_settled_baseline':abs(final_row['tire_lift_mm']-baseline_row['tire_lift_mm'])<1.0 and abs(final_row['carriage_lift_mm'])<1.0,
        'no_unexpected_collision_pairs':max_forbidden==0,
    }
    summary={
        'model':'cad_aligned_lift_mujoco_v10','source':'wheel_lift_cad_collision_proxy_v1.xml',
        'frame':'native CAD frame; X wedge axes +/-220 mm, wedge travel along -Y, wheel center Y=796.5 mm; four follower pads carry wedge force',
        'design_inputs':{'lift_mm':40.0,'wedge_angle_deg':8.0,'wedge_stroke_mm':WEDGE_STROKE*1000,
                         'screw':'TR24x5','screw_revolutions':SCREW_END/(2*math.pi),
                         'reference_corner_mass_kg':TIRE_MASS},
        'cad_geometry':metadata,
        'static_configurations':static_configs,
        'dynamic_results':{'simulation_duration_s':total,'timestep_s':SIM_DT,
                           'max_carriage_lift_mm':max_lift*1000,'final_carriage_lift_mm':final_row['carriage_lift_mm'],
                           'final_tire_lift_mm':final_row['tire_lift_mm'],'settled_baseline_tire_lift_mm':baseline_row['tire_lift_mm'],'final_tire_return_error_mm':final_row['tire_lift_mm']-baseline_row['tire_lift_mm'],
                           'peak_tire_roller_contact_pairs':peak_contacts,
                           'lock_wedge_drift_mm':lock_drift*1000,'max_line_shaft_torque_Nm':max_motor,
                           'max_unexpected_contact_pairs':max_forbidden,
                           'lock_sample':at_lock,'final_sample':final_row,
                           'csv':str(CSV_OUT.relative_to(ROOT))},
        'checks':checks,'all_checks_passed':all(checks.values()),
        'limitations':[
            'Single wheel-lift module only; not yet duplicated into the complete two-robot/four-wheel vehicle scene.',
            'Frame and arm geometry are retained as static collision-disabled CAD visuals; carriage, four dedicated wedge follower pads, rollers, wedges, screws and shafts are articulated. The long carriage rails are visual/structural proxies and are not used as wedge contact bodies.',
            'Masses and inertias are lumped assumptions; the 420 kg wheel-corner load is a provisional comparison input.',
            'Lead-screw constraints, 1:1 right-angle gearboxes and common-shaft synchronization are ideal equality constraints, not meshed physical contacts.',
            'The hold lock is an ideal positional equality, not a shear/bearing analysis of the CAD lock pin.',
            'No tyre deformation, tread pressure, stress, fatigue, floor irregularity, tolerances or manufacturing verification.',
            'A single rigid wheel vertical degree of freedom is used; suspension and full vehicle body dynamics are not included.'
        ],
        'files':{'mjcf':str(XML_OUT.relative_to(ROOT)),'summary':str(SUMMARY_OUT.relative_to(ROOT)),
                 'csv':str(CSV_OUT.relative_to(ROOT))}
    }
    SUMMARY_OUT.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    return summary


def main():
    metadata=build_model()
    model=mujoco.MjModel.from_xml_path(str(XML_OUT))
    data=mujoco.MjData(model)
    mujoco.mj_forward(model,data)
    global static_configs
    static_configs={
        'deployed':inspect_static_config(model,data,0.0),
        'raised':inspect_static_config(model,data,LIFT),
    }
    # Reset the data before the time-domain test.
    mujoco.mj_resetData(model,data)
    print('CAD geometry groups:',json.dumps(metadata,ensure_ascii=False))
    print('MuJoCo model:',f'{model.nbody} bodies, {model.ngeom} geoms, {model.njnt} joints, {model.neq} equalities')
    for state,vals in static_configs.items():
        print(state, json.dumps(vals))
    summary=run_simulation(model,metadata)
    print('\nDYNAMIC RESULTS')
    print(json.dumps(summary['dynamic_results'],indent=2))
    print('\nCHECKS')
    for name,passed in summary['checks'].items(): print(('PASS' if passed else 'FAIL'),name)
    print('ALL_CHECKS_PASSED=',summary['all_checks_passed'])
    if not summary['all_checks_passed']:
        raise SystemExit(2)

if __name__=='__main__':
    main()
