# Compact V2 — Mecanum M3 captive-nut torque-only bolt-group sensitivity V1

**Status:** conditional fastener-force sensitivity completed. This is not a qualified joint load case, strength calculation, or release.

## Purpose

The V4 captive-nut geometry defines 144 M3 × 0.5 threaded fastener proxies across 16 wheel-side interfaces, with nine sites per interface. The previous studies validated fit, topology, tool access and dimensional tolerance envelopes, but did not quantify even a conditional torsional force distribution through the nine-site pattern.

This screen reuses the existing nominal closed-loop traction-demand torque only as a traceable scenario. It deliberately does not convert vertical wheel reactions into M3 loads because the carrier-to-side-plate physical load path, contact reactions and fastener-group stiffness are not defined.

## Traceable input data

| Input | Value | Source / status |
|---|---:|---|
| Maximum nominal-mission wheel output torque | 3.854965 N·m | Existing closed-loop simulation output; conditional demand, not rated motor/reducer torque |
| Configured wheel torque limit | None | No wheel-side torque limiter configured |
| Vehicle mass used by the upstream model | 1,268.5 kg | Midpoint of 1,236–1,301 kg provisional range; not confirmed |
| Front static share | 60% | Assumption, not measured axle weight |
| CG height | 0.55 m | Assumption |
| Front floor-wheel support reaction | 1,865.96 N | Four-wheel equal split of modelled front axle reaction; not measured |
| Rear floor-wheel support reaction | 1,243.97 N | Four-wheel equal split of modelled rear axle reaction; not measured |
| Mecanum contact geometry | Blocked | Side-plate rim protrudes beyond roller tread envelope; effective rolling radius not confirmed |

The 3.855 N·m input is the maximum of the eight nominal-mission `peak_wheel_output_torque_nm` values. It is not a motor stall torque, reducer limit, configured torque ceiling or verified upper bound. It is applied to every interface for a comparable envelope; this avoids assuming a wheel-name-to-interface mapping in this screen.

The upstream traction model sets yaw-moment demand to zero because a confirmed vehicle yaw inertia and angular-acceleration case are unavailable. Its 44.2 mm wheel radius and friction values are also conditional screening inputs.

## Geometry and method

The screen reads the 144 candidate attachment centres from the existing CSV and groups them by robot end, wheel position and face side. It confirms 16 interfaces with exactly nine fasteners each.

For each group, the coordinates are reduced to their centroid in the wheel-side X/Z plane. A rigid-plate, equal-in-plane-stiffness bolt-group approximation distributes a pure couple:

```
x_bar = sum(x_i) / n
z_bar = sum(z_i) / n
J_g = sum((x_i - x_bar)^2 + (z_i - z_bar)^2)
F_xi = -M (z_i - z_bar) / J_g
F_zi =  M (x_i - x_bar) / J_g
F_i = sqrt(F_xi^2 + F_zi^2)
```

The calculation is in N and mm, so the applied wheel moment is converted to N·mm. The generated report also reconstructs the total force and moment for each group as a numerical equilibrium check.

Two face-sharing assumptions are shown:
- **Single face takes 100% of wheel torque:** no credit for the opposite face.
- **Two faces share 50/50:** an illustrative symmetric split only; the physical load path does not prove this sharing.

Each is scaled by 1.0, 1.5 and 2.0. Those multipliers are sensitivity axes, not validated dynamic factors or safety factors.

## Result

For the most demanding simulated nominal wheel torque (3.854965 N·m), the largest idealized bolt shear in a single nine-fastener face group is approximately **17.65 N per fastener**. Under the assumed equal 50/50 split between both faces, the corresponding maximum is approximately **8.83 N per fastener**. A 2.0× torque sensitivity doubles those values to approximately **35.31 N** and **17.65 N**, respectively.

These figures represent only the in-plane shear distribution created by a pure applied couple under the stated rigid-plate/equal-stiffness assumption. They are not a complete load envelope and must not be compared directly with fastener capacity.

## Critical omissions

The study does not model:
- direct in-plane force in addition to the pure torque couple;
- vertical wheel reaction transfer through roller, pin, side plate, spider carrier and support structure;
- axial separation, bolt tension, prying or local cap/plate bending;
- frictional transfer from preload, interface slip or preload loss;
- bolt-hole bearing, edge tear-out, net-section failure or local monoblock stress;
- thread stripping, proof strength, fatigue, vibration loosening or corrosion;
- unequal stiffness, hole clearance, contact nonlinearity, manufacturing tolerances or impact;
- actual motor/reducer stall torque, current limiting or transient wheel torque.

The separately modelled vertical wheel reactions (1,865.96 N front and 1,243.97 N rear) are preserved as context only. They are **not** divided by nine and assigned to the screws. Doing so would silently assume that the M3 group carries the whole vertical wheel reaction equally, which the current geometry and load-path definition do not establish.

## Engineering decision

This is the first quantitative torsional demand trace for the current 9-site pattern. It provides a baseline for the later joint model, but does **not** qualify V4. The next structural gate is to define the physical interface and load path first: whether the carrier and side plate are positively keyed, friction-clamped, bearing-supported, or connected through another structure; then obtain the motor torque ceiling, vertical/lateral wheel reactions and actual contact-force distribution. Only then should direct shear, tension/prying, bearing, tear-out and thread checks be combined.

## Artefacts and reproduction

- Script: `simulation/experiments/mechanical-design/screen_compact_v2_mecanum_captive_nut_torque_only_fastener_group_v1.py`
- Report: `simulation/results/compact_v2_mecanum_captive_nut_torque_only_fastener_group_screen_v1.json`
- Tests: `tests/test_mecanum_captive_nut_torque_only_fastener_group_v1.py`
- Input torque report: `simulation/results/hardware_runtime_closed_loop_v1.json`
- Input coordinates: `simulation/results/compact_v2_mecanum_monoblock_attachment_zone_reference_centres_v1.csv`
- Vertical-load context: `simulation/results/compact_v2_mecanum_roller_pin_bending_v1.json`

Run from the repository root:

```bash
python3 simulation/experiments/mechanical-design/screen_compact_v2_mecanum_captive_nut_torque_only_fastener_group_v1.py
python3 -m pytest -q tests/test_mecanum_captive_nut_torque_only_fastener_group_v1.py
```

## Authorization

No fastener material, strength grade, tightening torque, preload, thread stripping capacity, anti-rotation capacity, joint strength, loaded operation, structural release or manufacturing release is selected or authorized.
