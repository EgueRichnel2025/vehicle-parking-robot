# Compact V2 — root M5 fastener and crush-sleeve telescope interference (V1)

**Decision:** the present vertical M5 root bolt group and both internal crush-sleeve variants are blocked by exact geometric interference with the telescoping stages. Do not use these placements in a loaded or moving assembly.

## 1. Original M5 through-bolt conflict

The positive axial-stop candidate reuses four M5 root holes at root-local X = 7/31 mm and Y = ±15 mm. Their shafts run vertically through the beam-local Z direction. These rows lie within the 40 × 12 mm root guide-channel proxy used by Stage 1.

The exact Boolean audit compares every shaft, head and nut against both moving members at frames 1, 61, 121, 181 and 241:

| Measure | Result |
|---|---:|
| Fastener shafts | 4 |
| Heads / nuts | 4 / 4 |
| Exact Boolean pairs | 120 |
| Intersections | 12 |
| Frame 1 | 4 shafts hit Stage 1; 2 shafts hit Stage 2 |
| Frame 241 | 4 shafts hit Stage 1; 2 shafts hit Stage 2 |
| Heads or nuts causing interference | 0 |

The problem is the shank path through the sliding guide, not the fastener head envelope. The current bolt group is not compatible with the telescope's stowed end positions.

## 2. Crush-sleeve V1 and V2 conflicts

Both sleeve scenes place four annular spacers inside the channel, surrounding those same vertical M5 shafts. Each variant was reopened and checked against Stage 1 and Stage 2 at the same five key frames:

| Variant | OD / ID | Exact pairs | Intersections | Max intersection |
|---|---:|---:|---:|---:|
| V1 | 8 / 5.5 mm | 40 | 12 | 71.388 mm³ |
| V2 | 8 / 5.8 mm | 40 | 12 | 63.046 mm³ |

At frames 1 and 241, all four sleeves intersect Stage 1 and the two sleeves at X = 7 mm also intersect Stage 2. The frames 61, 121 and 181 pass. Changing the sleeve bore does not change its outside envelope or remove this collision.

V1 and V2 are retained as historical packaging studies, but their current placement is blocked. Neither is a valid moving assembly.

## 3. External root-clamp direction

A separate exact Boolean audit tested the existing external clamp candidate against both moving telescopic members. The candidate contains 20 clamp meshes, including the two caps, side cheeks, bridge rails, bridge links and M6 fastener envelopes.

- 200 exact Boolean pairs across five key frames.
- Zero intersections with Stage 1 or Stage 2.
- All five key states (1, 61, 121, 181, 241) clear.

This makes the external clamp a useful **packaging direction** for the next iteration. It does not yet solve positive axial retention: the existing clamp relies on friction, and no stop/key or qualified joint transfers the cable-support reaction into the root beam.

## 4. Next design rule

The next root attachment must stay outside the 40 × 12 mm sliding guide channel. The external clamp envelope is the current baseline for a new positive-stop concept. A revised load path must be developed around its outside side cheeks/caps/bridges, without vertical through-shanks or sleeves in the telescoping passage. Any side-wall anchorage must be screened for real wall thickness, thread engagement, edge distances, local wall failure and continuous Stage 1 clearance before it is adopted.

## 5. Evidence

- M5 shaft audit: `simulation/experiments/mechanical-design/audit_compact_v2_root_m5_fastener_telescope_interference_v1.py`
- M5 shaft report: `cad/reports/robot/compact_v2_root_m5_fastener_telescope_interference_v1.json`
- Sleeve V1 audit/report: `simulation/experiments/mechanical-design/audit_compact_v2_m5_crush_sleeve_telescope_interference_v1.py`, `cad/reports/robot/compact_v2_distal_reeving_m5_crush_sleeve_telescope_interference_v1.json`
- Sleeve V2 audit/report: `simulation/experiments/mechanical-design/audit_compact_v2_m5_crush_sleeve_telescope_interference_v2.py`, `cad/reports/robot/compact_v2_distal_reeving_m5_crush_sleeve_telescope_interference_v2.json`
- External-clamp audit/report: `simulation/experiments/mechanical-design/audit_compact_v2_external_root_clamp_telescope_clearance_v1.py`, `cad/reports/robot/compact_v2_external_root_clamp_telescope_clearance_v1.json`
- Regression tests: `tests/test_compact_v2_m5_crush_sleeve_telescope_interference_v1.py`, `tests/test_compact_v2_m5_crush_sleeve_telescope_interference_v2.py`, `tests/test_compact_v2_root_m5_fastener_telescope_interference_v1.py`, `tests/test_compact_v2_external_root_clamp_telescope_clearance_v1.py`

## 6. Authorization boundary

The collision checks are exact Boolean mesh-intersection screens at five discrete states, not continuous-motion clearance guarantees. The source meshes are packaging proxies. No load-rated positive stop, structural release, loaded operation, vehicle lifting or manufacturing release is authorized.
