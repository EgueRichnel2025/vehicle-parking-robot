# Compact V2 — top mortise / M6 headwell separation screen (V1)

**Status:** planar geometry trade study. The proposed shift and headwell are not yet integrated or validated as a physical design.

## Issue measured in V2

The top cap has blind tongue mortises at X = 118/124 mm, |Y| = 30.5 mm. The four M6 headwells are at X = 112/130 mm, |Y| = 36 mm. Their vertical ranges overlap by 1.25 mm (mortise top section Z = 9.5…10.75 mm; headwell Z = 9.5…13.1 mm), so the projected 2D land between the openings determines whether a continuous cap wall remains.

Using the rectangular mortise footprint 4.4 × 2.4 mm and a circular Ø11.5 mm headwell, the closest mortise corner is 5.7385 mm from the nearest headwell centre, while the headwell radius is 5.75 mm. The nominal projected land is therefore **−0.0115 mm**: the cutouts slightly overlap in plan.

There is a second mismatch: the saved head mesh is a simplified Ø11.0 mm cylinder, whereas the source clamp report stores 11.54 mm across-corners. With a Ø11.5 mm headwell, the saved proxy has 0.25 mm radial clearance, but the 11.54 mm metadata envelope would have −0.02 mm radial clearance (0.04 mm diametral interference).

## Position/diameter sweep

The sweep varies the mortise centre |Y| from 29.0 to 30.5 mm and the headwell diameter from 11.5 to 13.0 mm. It checks three nominal geometric filters:

1. at least 0.5 mm projected land between the headwell and mortise;
2. at least 0.5 mm cheek material from the inboard edge to the tongue footprint;
3. positive radial clearance to the stored 11.54 mm across-corners envelope.

Only two combinations pass all three filters: |Y| = 29.5 mm with Ø11.75 or Ø12.0 mm headwell.

The Ø12.0 / |Y|29.5 candidate provides:

| Feature | Result |
|---|---:|
| Minimum projected land between headwell and mortise | 0.5215 mm |
| Inboard cheek ligament at tongue | 0.500 mm |
| Outboard cheek ligament at tongue | 5.500 mm |
| Radial clearance to 11.54 mm head envelope | 0.230 mm |
| Vertical overlap between headwell and mortise | 1.250 mm |

The proposed shift moves the tongue/mortise centre 1 mm inboard from |Y| = 30.5 to 29.5 mm. The tongue remains inside the current cheek Y-envelope (|Y| = 28…36 mm), leaving a 0.5 mm inboard cheek ligament.

## Interpretation

V2's existing Ø11.5 headwell and |Y|30.5 mortises have a small projected overlap. Moving the mortise inward and increasing the headwell to Ø12 creates a nominal 0.52 mm land. Ø12 also gives 0.23 mm radial clearance to the stored 11.54 mm across-corners value, if that value is confirmed as the true head envelope.

This is a useful next CAO variant to build, but several things still need confirmation: the physical head type, actual counterbore geometry, socket/tool access, the real three-dimensional remaining wall and the strength of the 0.5 mm inboard cheek ligament.

## Limitations

- This is a planar rectangle-to-circle distance calculation. Rounded slot corners, fillets, edge breaks, cap topology and local three-dimensional material are not represented.
- No positional tolerances are included. The 0.52 mm nominal land must be checked against the tongue/cap/headwell location tolerance stack.
- No cap bending, mortise wall bearing, edge tear-out, fatigue or local stress concentration is calculated.
- The 11.54 mm across-corners metadata has not been reconciled with the saved Ø11 mm cylindrical head proxy or a physical fastener drawing.
- The proposed |Y|29.5 / Ø12.0 dimensions are candidates only; no loaded motion or manufacturing release is authorized.

## Evidence

- Screen: `simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_mortise_counterbore_separation_v1.py`
- JSON: `simulation/results/compact_v2_external_axial_key_mortise_counterbore_separation_v1.json`
- CSV: `simulation/results/compact_v2_external_axial_key_mortise_counterbore_separation_v1.csv`
- Head audit: `cad/reports/robot/compact_v2_external_axial_key_m6_head_seat_clearance_v1.json`
- Tests: `tests/test_compact_v2_external_axial_key_mortise_counterbore_separation_v1.py`
