# Compact V2 — V3 M6 axial tubular-tool access screen

**Status:** parametric cylindrical-envelope screening only. It does not verify installation access or select a fastener/tool.

## Geometry inputs

The V3 cap report records four vertical M6 headwell positions at X = 112/130 mm and Y = ±36 mm. Each doubler headwell is Ø12.0 mm and continues from Z = 9.5 to 13.1 mm. The cap outer top is Z = 13.0 mm. The saved head proxy extends from Z = 9.5 to 11.0 mm, leaving its top approximately **2.0 mm below the cap surface**.

Two competing head envelopes are preserved rather than silently choosing one:

- saved simplified cylindrical head mesh: Ø11.0 mm;
- inherited source hardware metadata: 11.54 mm across corners. Its applicability to the four vertical through-bolts is not yet verified.

## Method

The screen models a hypothetical straight cylindrical tubular tool surrounding the selected head envelope. For each head case, it sweeps four radial inner clearances (0, 0.05, 0.10 and 0.20 mm) and ten radial wall thicknesses (0.10 to 1.00 mm).

The tool outer diameter is calculated as:

`D_tool = D_head_envelope + 2 × inner_radial_clearance + 2 × tool_wall_thickness`

The nominal radial pass clearance is `(12.0 − D_tool) / 2`. A non-negative result only means the idealized cylinder fits the nominal bore; no tolerance or handling margin is included.

## Results

The sweep contains **80 cases**. The nominal head-to-headwell radial clearance is:

| Head envelope | Head-to-bore radial clearance | Maximum tool wall at 0.05 mm inner clearance | Maximum tool wall at 0.10 mm inner clearance |
|---|---:|---:|---:|
| Saved Ø11.0 mm proxy | 0.50 mm | 0.45 mm | 0.40 mm |
| 11.54 mm across-corners metadata | 0.23 mm | 0.18 mm | 0.13 mm |

For the inherited 11.54 mm envelope with 0.05 mm radial clearance inside the tool, a 0.20 mm wall produces a Ø12.04 mm tool envelope, i.e. **0.02 mm nominal radial interference** with the Ø12 mm headwell. At this same inner clearance, wall thickness cannot exceed 0.18 mm even before adding manufacturing allowance.

The two head cases give materially different results. The current CAD cylinder is not a substitute for a selected fastener drawing, so the tighter metadata case should remain visible until the exact through-bolt head is identified.

## Interpretation and limitations

This is not proof that a standard socket cannot be used, nor proof that one can be used. It only exposes the very small theoretical wall budget when a tubular tool must pass around the larger inherited head envelope. The study does not model a real socket profile, hex engagement length, drive size, handle, torque, angular approach, wrench swing, side access or vehicle/chassis obstructions. It also does not establish a minimum viable socket wall thickness or include manufacturing tolerance, coaxiality or insertion allowance.

The next design decision is to identify the exact M6 fastener head form and drawing, then test the intended installation tool against that envelope. The Ø12 mm counterbore must not be treated as tool-access validated in the meantime.

No fastener installation sequence, structural release, loaded motion, vehicle lifting or manufacturing release is authorized.

## Evidence

- Screen: `simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_v3_m6_axial_tool_access_v1.py`
- JSON: `simulation/results/compact_v2_external_axial_key_v3_m6_axial_tool_access_v1.json`
- CSV: `simulation/results/compact_v2_external_axial_key_v3_m6_axial_tool_access_v1.csv`
- Tests: `tests/test_compact_v2_external_axial_key_v3_m6_axial_tool_access_v1.py`
- V3 geometry: `cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v3.json`
- Head proxy: `cad/reports/robot/compact_v2_external_axial_key_m6_head_seat_clearance_v1.json`
- Inherited head metadata: `cad/reports/robot/compact_v2_distal_reeving_positive_axial_stop_study_v1.json`
