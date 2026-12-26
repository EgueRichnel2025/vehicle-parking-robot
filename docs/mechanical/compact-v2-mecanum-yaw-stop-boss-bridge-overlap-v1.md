# Compact V2 — positive yaw-stop boss/bridge Boolean overlap audit V1

**Status:** `EXACT_BOOLEAN_STOP_BOSS_BRIDGE_OVERLAP_AUDITED_GEOMETRY_ONLY`  
**Scope:** exact source-mesh intersection of every fixed stop boss block with the original support bridge before Boolean UNION, followed by final bridge-volume accounting.

## Purpose

The load-path audit identified that the fixed stop boss is Boolean-integrated into the support bridge using a nominal 0.1 mm overlap. This check measures the actual common volume rather than assuming that the builder setting produces the intended geometric overlap. It then verifies that the saved bridge mesh volume agrees with `source bridge + boss block volumes − source intersection volumes`.

Three candidate scenes are considered: 4×2 mm baseline, 6×3 mm dog and 8×4 mm dog. The fixed boss geometry remains 6×8×4.1 mm in all candidates; its centre moves with dog width to preserve the nominal tangential stop gap.

## Exact Boolean result

Each candidate has eight yaw modules and two fixed bosses per module. The script therefore measures **16 boss intersections per candidate, 48 intersections total**.

| Candidate | Bosses measured | Exact source-bridge overlap range per boss | Mean overlap fraction of gross boss volume | Maximum final bridge volume residual |
|---|---:|---:|---:|---:|
| 4×2 mm | 16 | 4.8000033–4.8000038 mm³ | 2.439026 % | 0.0000544 mm³ |
| 6×3 mm | 16 | 4.8000033–4.8000040 mm³ | 2.439026 % | 0.0000658 mm³ |
| 8×4 mm | 16 | 4.8000027–4.8000035 mm³ | 2.439026 % | 0.0000200 mm³ |

The boss gross block volume is `6 × 8 × 4.1 = 196.8 mm³`. The measured common volume is approximately:

`6 × 8 × 0.1 = 4.8 mm³`

This is consistent with about **0.1 mm geometric penetration over the 48 mm² rectangular footprint**. The expected net increase in bridge volume is approximately `196.8 − 4.8 = 192.0 mm³` per boss. Across all eight bridges per candidate, exact volume accounting closes with residual below 0.00007 mm³.

## What this result means — and does not mean

The result confirms that each idealized stop block penetrates the source bridge enough for the exact Boolean UNION to create a connected saved mesh. It validates the geometric modelling operation and the saved solid-volume accounting.

It does **not** define a weld throat, adhesive bond, bolted joint, press fit, interference allowance, material interface or structural attachment. The 0.1 mm is a CAD overlap used to avoid coincident-face Boolean failure. It is not a physical engagement depth or a design dimension for manufacturing.

Likewise, the 48 mm² projected footprint must not be treated as a qualified boss-root section area or used to calculate a structural safety factor. The real contact-face normal, force centroid, local net ligament, blend/fillet and manufacturing route remain unresolved. The exact overlap audit does not calculate local stress, deflection, fatigue or impact capacity.

If the intended part is monolithic, its real production geometry needs a defined transition/fillet and material specification, rather than treating the Boolean overlap as the physical root. If the boss is a separate component, a physical joint and its dimensions must be designed explicitly.

## Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_yaw_stop_boss_bridge_union_overlap_v1.py
python3 -m pytest -q tests/test_compact_v2_mecanum_yaw_stop_boss_bridge_overlap_v1.py
```

## Evidence

- Audit: `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_yaw_stop_boss_bridge_union_overlap_v1.py`
- Report: `cad/reports/robot/compact_v2_mecanum_yaw_stop_boss_bridge_union_overlap_v1.json`
- Tests: `tests/test_compact_v2_mecanum_yaw_stop_boss_bridge_overlap_v1.py`
- Downstream interface-demand ledger: `docs/mechanical/compact-v2-mecanum-yaw-stop-load-path-demands-v1.md`

**Authorization:** geometry audit only. No boss-root capacity, bridge capacity, impact capacity, structural release, loaded motion, vehicle lifting or manufacturing release is authorized.
