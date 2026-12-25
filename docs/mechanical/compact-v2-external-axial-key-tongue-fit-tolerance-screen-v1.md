# Compact V2 — four-tongue cheek/cap fit tolerance screen (V1)

**Status:** dimensional fit and gap-spread sensitivity only. No manufacturing tolerance, selective-fit method, shim size or equal load-sharing condition is released.

## Nominal fit

The four tongue/mortise pairs per cheek use the following nominal clearances:

| Axis | Tongue size | Mortise size | Total diametral/width clearance | One-sided nominal gap |
|---|---:|---:|---:|---:|
| X | 4.0 mm | 4.4 mm | 0.40 mm | 0.20 mm |
| Y | 2.0 mm | 2.4 mm | 0.40 mm | 0.20 mm |
| Z | 2.55 mm | 2.80 mm | 0.25 mm | 0.125 mm |

The vertical Z clearance is the tightest and controls the no-interference tolerance budget.

## Tolerance model

The screen assumes the tongue location and mortise location are independently bounded by ±t on each axis. The relative one-sided clearance at any tongue can therefore vary by ±2t. Across four tongues, a worst-case spread occurs when one interface is at the minimum gap and another is at the maximum gap:

`gap_spread_max = 4t`

A negative minimum gap means the tolerance stack can produce interference before assembly. A positive but large gap does not interfere, but may delay engagement and concentrate the load on the first tongue(s) that touch.

## Limits from the proxy geometry

| Axis | Maximum per-feature location tolerance before interference becomes possible |
|---|---:|
| X | ±0.100 mm |
| Y | ±0.100 mm |
| Z | ±0.0625 mm |

For all three axes, the common limit is therefore **±0.0625 mm per feature**. This only avoids geometric interference in the simplified independent-location model; it does not guarantee simultaneous engagement.

For tighter engagement spread:

| Target maximum gap spread across four tongues | Maximum per-feature location tolerance |
|---|---:|
| 0.10 mm | ±0.025 mm |
| 0.05 mm | ±0.0125 mm |

These are demanding location tolerances for a large cap/cheek assembly and should not be assumed without a specified machining, inspection and datum strategy.

## Example: ±0.05 mm per feature

A ±0.05 mm independent location band does not cause interference in the nominal geometry, but the predicted one-sided gap ranges become:

| Axis | Minimum gap | Maximum gap | Spread across four tongues |
|---|---:|---:|---:|
| X | 0.100 mm | 0.300 mm | 0.200 mm |
| Y | 0.100 mm | 0.300 mm | 0.200 mm |
| Z | 0.025 mm | 0.225 mm | 0.200 mm |

That 0.20 mm engagement spread is far larger than the 0.05 mm comparison target. The contact-sequence screen showed that two-tongue engagement can theoretically raise nominal face-bearing demand to more than 672 MPa for one compatible subset under the inherited high hypothetical case. This reinforces the need for controlled fit-up rather than assuming four equal reactions.

## Selective assembly / shimming implication

At a ±0.05 mm feature-location band, the maximum one-sided gap to be taken up is approximately:

- X: 0.300 mm;
- Y: 0.300 mm;
- Z: 0.225 mm.

These are maximum geometric take-up amounts, not selected shim thicknesses. Actual selective fit would measure each assembled tongue/mortise gap, then assign an individual matched shim or adjustable bearing feature. A uniform shim stack would not remove the variation between all four interfaces.

The next study should compare discrete shim increments, e.g. 0.025 mm and 0.05 mm, against the tolerance spread. It must also check shim retention, full-face contact, assembly access, fretting and whether the resulting stiffness truly equalizes load share.

## Limitations

- Only independent location tolerances are varied. Feature size, profile, flatness, angularity, perpendicularity, burrs, coatings and thermal effects are omitted.
- Datum correlation and cap/cheek deformation are not modeled.
- A small geometric gap spread does not guarantee equal reaction without known stiffness and contact preload.
- Shim thickness is a fit-up allowance only; no shim material, retention, contact pressure, fatigue or manufacturing process is selected.
- All nominal dimensions come from the Blender packaging proxy, not measured hardware or released drawings.

No structural release, loaded operation, vehicle lifting or manufacturing release is authorized.

## Evidence

- Script: `simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_tongue_fit_tolerance_v1.py`
- JSON: `simulation/results/compact_v2_external_axial_key_tongue_fit_tolerance_v1.json`
- CSV: `simulation/results/compact_v2_external_axial_key_tongue_fit_tolerance_v1.csv`
- Tests: `tests/test_compact_v2_external_axial_key_tongue_fit_tolerance_v1.py`
- Contact sequence sensitivity: `simulation/results/compact_v2_external_axial_key_tongue_contact_sequence_v1.json`
