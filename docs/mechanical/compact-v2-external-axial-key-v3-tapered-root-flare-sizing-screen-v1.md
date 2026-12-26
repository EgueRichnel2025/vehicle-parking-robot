# Compact V2 — V3 tapered tongue-root flare sizing screen

**Status:** geometric sizing concept and fixed-load section sensitivity only. No modified CAD geometry has yet been Boolean-verified by this screen.

## Design concept

The current 4 × 2 mm tongue footprint gives a small nominal section at the cheek's top/bottom face. A four-sided 45-degree tapered root flare is examined as a way to increase the section gradually from the cheek face to the existing 4 × 2 mm tongue body. The flare height `h` expands each side of the root footprint by `h`; its base section becomes `(4 + 2h) × (2 + 2h)`.

A matching lower mortise-entry relief is required. Its plan dimensions are increased from 4.4 × 2.4 mm to `(4.4 + 2h) × (2.4 + 2h)` over the lower mortise mouth only. The upper mortise remains unchanged, preserving the existing V3 upper mortise/headwell land.

## Sweep and half-millimetre concept

The screen evaluates 16 flare heights from 0 to 0.75 mm in 0.05 mm increments. For an illustrative `h = 0.5 mm`:

- root footprint: **5.0 × 3.0 mm**, area 15 mm²;
- lower mortise-entry relief: **5.4 × 3.4 mm**;
- nominal web between the two X-station reliefs: **0.60 mm**;
- vertical separation from relief top to the Ø12 mm M6 headwell start: **0.90 mm**.

Holding the existing V3 reaction vectors fixed, the simple rectangular-section corner-normal proxy falls from 444.5 to **172.7 MPa** in the worst full-contact case, and from 1,519.5 to **685.5 MPa** in the worst partial-contact case. These are arithmetic section changes with unchanged forces; the larger flare would alter support stiffness and load redistribution in a real assembly.

The X-station web remains positive through `h = 0.75 mm`, but at that point it is only 0.10 mm. This is a geometric observation, not a strength or manufacturing criterion. The `h = 0.5 mm` concept is only an intermediate geometry candidate for exact CAD review.

## Limitations

The flare is a tapered/chamfered concept, not a circular root fillet, and it has sharp transitions unless a later revision rounds them. The lower relief removes additional cap material; its topology, local wall thickness, exact collision state and headwell separation have not yet been independently Boolean-verified by this sizing calculation. The analysis holds loads constant and does not recalculate the support stiffness matrix. It does not include stress concentration, local 3D stress, material allowables, fatigue or manufacturing tolerances.

This screen does not authorize a geometry replacement, structural release, loaded motion, vehicle lifting or manufacturing.

## Evidence

- Screen: `simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_v3_tapered_root_flare_sizing_v1.py`
- JSON: `simulation/results/compact_v2_external_axial_key_v3_tapered_root_flare_sizing_v1.json`
- CSV: `simulation/results/compact_v2_external_axial_key_v3_tapered_root_flare_sizing_v1.csv`
- Tests: `tests/test_compact_v2_external_axial_key_v3_tapered_root_flare_sizing_v1.py`
- Load source: `simulation/results/compact_v2_external_axial_key_v3_tongue_root_section_demand_v1.json`
- V3 geometry source: `cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v3_base.json`
