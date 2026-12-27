# Compact V2 — positive yaw-stop boss/bridge Boolean overlap audit V1

**Status:** `EXACT_BOOLEAN_STOP_BOSS_BRIDGE_OVERLAP_AUDITED_GEOMETRY_ONLY`  
**Scope:** exact source-mesh intersection of every fixed stop boss block with the original support bridge before Boolean UNION, followed by final bridge-volume accounting.

## Purpose

The load-path audit identified that the fixed stop boss is Boolean-integrated into the support bridge using a nominal 0.1 mm overlap. This check measures the actual common volume rather than assuming that the builder setting produces the intended geometric overlap. It then verifies that the saved bridge mesh volume agrees with `source bridge + boss block volumes − source intersection volumes`.

Four candidate scenes are considered: 4×2 mm baseline, 6×3 mm dog, 8×4 mm dog and a separate 6×3 mm deep-root candidate. The first three use a 6×8×4.1 mm fixed boss with a 0.1 mm embed; the deep-root variant uses a 6×8×5.5 mm boss with a 1.5 mm embed. Their lower stop datum and 6×8 mm contact footprint stay fixed.

## Exact Boolean result

Each candidate has eight yaw modules and two fixed bosses per module. The script therefore measures **16 boss intersections per candidate, 48 intersections total**.

| Candidate | Bosses measured | Exact source-bridge overlap range per boss | Mean overlap fraction of gross boss volume | Maximum final bridge volume residual |
|---|---:|---:|---:|---:|
| 4×2 mm | 16 | 4.8000033–4.8000038 mm³ | 2.439026 % | 0.0000544 mm³ |
| 6×3 mm | 16 | 4.8000033–4.8000040 mm³ | 2.439026 % | 0.0000658 mm³ |
| 8×4 mm | 16 | 4.8000027–4.8000035 mm³ | 2.439026 % | 0.0000200 mm³ |
| 6×3 mm deep-root 1.5 | 16 | 71.9999935–72.0000047 mm³ | 27.272727 % | 0.0000566 mm³ |

For the 4×2, 6×3 and 8×4 baseline candidates, the boss gross block volume is `6 × 8 × 4.1 = 196.8 mm³`. Their measured common volume is approximately:

`6 × 8 × 0.1 = 4.8 mm³`

This is consistent with **0.1 mm geometric penetration over the 48 mm² rectangular footprint**. The expected net increase in bridge volume is approximately `196.8 − 4.8 = 192.0 mm³` per boss.

## Deeper 6×3 boss-root embed candidate

A separate 6×3 mm candidate keeps the boss lower contact datum at −1.0 mm, but increases block height from 4.1 to 5.5 mm so that the top penetrates **1.5 mm** into the bridge rather than 0.1 mm. The exact intersection volume becomes approximately:

`6 × 8 × 1.5 = 72 mm³`

That is a **15× increase in geometric overlap**. The portion of the boss below the bridge remains 4.0 mm high, so the external stop face and contact-height envelope stay the same. The gross block volume increases to `6 × 8 × 5.5 = 264 mm³`, but the volume inside the bridge rises by the same 67.2 mm³; the net new volume added outside the bridge remains `264 − 72 = 192 mm³` per boss — the same as the baseline. This is a redistribution of the same external boss volume into a deeper bridge embed, not a mass increase from a larger external block.

For this candidate, eight bridge-volume balances also close; the maximum residual is below 0.000057 mm³. Its saved-scene topology, motion, stop engagement and selected proxy-clearance checks pass independently. The full per-boss result is in the JSON report listed below.

This deeper geometric embed remains only a Boolean-integrated solid study. It does not create a physical weld throat, a qualified boss-root ligament or a material-specific joint. The root corners remain sharp in this study and require a separate fillet/radius design before any local stress analysis.

Across all eight bridges per candidate, exact volume accounting closes with residual below 0.00007 mm³.

## What this result means — and does not mean

The result confirms that each idealized stop block penetrates the source bridge enough for the exact Boolean UNION to create a connected saved mesh. It validates the geometric modelling operation and the saved solid-volume accounting.

It does **not** define a weld throat, adhesive bond, bolted joint, press fit, interference allowance, material interface or structural attachment. The 0.1 mm and 1.5 mm values are CAD embed depths used for the geometric candidates. Neither is a qualified physical engagement depth, root ligament or manufacturing dimension.

Likewise, the 48 mm² projected footprint must not be treated as a qualified boss-root section area or used to calculate a structural safety factor. The real contact-face normal, force centroid, local net ligament, blend/fillet and manufacturing route remain unresolved. The exact overlap audit does not calculate local stress, deflection, fatigue or impact capacity.

If the intended part is monolithic, its real production geometry needs a defined transition/fillet and material specification, rather than treating the Boolean overlap as the physical root. If the boss is a separate component, a physical joint and its dimensions must be designed explicitly.

## Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_stop_deep_root_variant_v1.py
blender -b -t 2 --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_yaw_stop_deep_root_variant_v1.py
blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_yaw_stop_boss_bridge_union_overlap_v1.py
python3 -m pytest -q tests/test_compact_v2_mecanum_yaw_stop_boss_bridge_overlap_v1.py tests/test_compact_v2_mecanum_yaw_stop_deep_root_variant_v1.py
```

## Evidence

- Audit: `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_yaw_stop_boss_bridge_union_overlap_v1.py`
- Report: `cad/reports/robot/compact_v2_mecanum_yaw_stop_boss_bridge_union_overlap_v1.json`
- Tests: `tests/test_compact_v2_mecanum_yaw_stop_boss_bridge_overlap_v1.py` and `tests/test_compact_v2_mecanum_yaw_stop_deep_root_variant_v1.py`
- Deep-root candidate builder/validator: `simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_stop_deep_root_variant_v1.py` / `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_yaw_stop_deep_root_variant_v1.py`
- Deep-root saved scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_bearing_cartridge_positive_stops_variant_6x3_deep_root_1p5_study_v1.blend`
- Downstream interface-demand ledger: `docs/mechanical/compact-v2-mecanum-yaw-stop-load-path-demands-v1.md`

**Authorization:** geometry audit only. No boss-root capacity, bridge capacity, impact capacity, structural release, loaded motion, vehicle lifting or manufacturing release is authorized.
