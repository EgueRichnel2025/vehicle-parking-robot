# Compact V2 — threaded captive-nut tolerance design screen V1

**Status:** provisional dimensional design targets and geometry-only sensitivity. The tolerances below are not selected manufacturing limits, and no supplier capability has been confirmed.

## Purpose

This screen compares the 5.5 mm AF captive-nut pocket used by V3 with the 5.4 mm AF pocket used by V4. It also combines the captive-nut thickness with the two pocket-depth features and checks that the proposed axial clearance remains positive. The thread engagement envelope is compared with the normal engagement-length group in ISO 965-1:2026.

The source scenes remain separate. No manufacturing drawing, material, thread gauge acceptance or structural release is created by this screen.

## Candidate sources

- V3 scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_outboard_drive_threaded_captive_nut_candidate_v3.blend`
- V3 validation: `simulation/results/compact_v2_mecanum_outboard_drive_threaded_captive_nut_candidate_v3_validation.json`
- V4 scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_outboard_drive_threaded_captive_nut_candidate_v4.blend`
- V4 validation: `simulation/results/compact_v2_mecanum_outboard_drive_threaded_captive_nut_candidate_v4_validation.json`
- Sensitivity script: `simulation/experiments/mechanical-design/screen_compact_v2_mecanum_threaded_captive_nut_tolerance_envelope_v1.py`
- Sensitivity report: `simulation/results/compact_v2_mecanum_threaded_captive_nut_tolerance_envelope_v1.json`
- Regression tests: `tests/test_mecanum_threaded_captive_nut_tolerance_envelope_v1.py` and `tests/test_mecanum_outboard_drive_threaded_captive_nut_candidate_v4.py`

## Provisional tolerance targets used for this screen

| Feature | Nominal | Provisional symmetric variation | Status |
|---|---:|---:|---|
| Monoblock hex-pocket AF (V4) | 5.40 mm | ±0.02 mm | Target only |
| Custom captive-nut AF | 5.30 mm | ±0.02 mm | Target only |
| Monoblock pocket depth | 2.00 mm | ±0.01 mm | Target only |
| Cap continuation seat depth | 0.50 mm | ±0.01 mm | Target only |
| Custom captive-nut thickness | 2.40 mm | ±0.02 mm | Target only |

These values were selected to construct a transparent worst-case sensitivity box. They are **not** based on a confirmed machine, tool, material, supplier, inspection system or process-capability study. Do not put them on a released manufacturing drawing until the chosen workshop confirms that the limits are achievable and economically inspectable.

## Across-flats fit: V3 versus V4

The across-flats clearance is the pocket AF minus the nut AF. The idealized clearance per flat is half that difference. The calculation treats the pocket and nut dimensions as independent worst-case variables.

| Metric | V3: 5.50 mm AF pocket | V4: 5.40 mm AF pocket |
|---|---:|---:|
| Nut AF nominal | 5.30 mm | 5.30 mm |
| Nominal total AF clearance | 0.20 mm | 0.10 mm |
| Nominal clearance per flat | 0.10 mm | 0.05 mm |
| Worst-case total AF clearance range | 0.16–0.24 mm | 0.06–0.14 mm |
| Worst-case clearance per flat | 0.08–0.12 mm | 0.03–0.07 mm |
| Ideal rigid-hex total angular backlash range | 6.269–9.752° | 2.278–5.493° |
| Guaranteed non-interfering in the assumed AF box | Yes | Yes |

For a pair of aligned, sharp, rigid regular hexagons, the nut circumradius is `R = AF_nut / sqrt(3)`. First contact after a rotation `theta` occurs when the nut support distance along a pocket-flat normal equals the pocket apothem:

`AF_pocket / 2 = R * cos(30 degrees - theta)`

This gives a nominal V3 total bidirectional first-contact backlash of **7.977°**, and a nominal V4 value of **3.858°**. V4 reduces this idealized nominal backlash by approximately **51.6%**.

The model excludes corner radii, chamfers, burrs, coating, misalignment, surface roughness, elastic deformation and actual local contact patches. The angular values are kinematic clearance estimates, not anti-rotation torque capacity.

V4 still has only 0.03 mm minimum clearance per flat in the proposed worst-case box. This is a much smaller clearance than V3 and will require careful manufacturing and inspection. It should not be treated as a tolerance-ready production fit without a real process review.

## Axial stack and threaded engagement

V4 uses a 2.50 mm total pocket depth made from a 2.00 mm monoblock pocket and a 0.50 mm cap continuation. The custom captive nut is nominally 2.40 mm thick, leaving 0.10 mm nominal axial free clearance at the monoblock-side end while maintaining the intended cap-seat datum.

With the provisional depth variations above:

- Combined pocket depth: **2.48–2.52 mm**.
- Nut thickness: **2.38–2.42 mm**.
- Worst-case axial free clearance: **0.06–0.14 mm**.
- The clearance remains positive throughout this assumed independent tolerance box.

The nominal M3 × 0.5 thread engagement envelope is the nut thickness, 2.40 mm. Its provisional dimensional range is **2.38–2.42 mm**, equivalent to **4.76–4.84 pitches**.

ISO 965-1:2026 Table 6 identifies the normal (N) engagement group for the relevant diameter/pitch range as greater than 1.5 mm up to and including 4.5 mm. The V4 engagement envelope remains within that dimensional group. Group N is a thread-engagement-length classification; it is **not** a rating of stripping strength, preload capacity or fatigue life.

The proposed thread drawing callout is **M3 × 0.5 – 6H/6g**. ISO 965-2:2024 applies the 6H and 6g tolerance classes to metric fastening threads from M1.6 to M100. The CAD does not contain helical flanks, a gauge model or actual limit-of-size calculations. The callout remains a design candidate until the purchased standard, exact tolerances and gauge requirements have been checked.

## Inspection concept

The tolerance proposal is only useful if each critical feature can be measured:

| Feature | Proposed inspection approach | Release condition |
|---|---|---|
| Pocket and nut AF | Calibrated micrometer or CMM at multiple orientations; inspect edge break and burrs | Supplier confirms the proposed ±0.02 mm limits |
| Monoblock and cap seat depths | Measure each component from the mating datums, then verify the total stack | Combined pocket depth remains within 2.48–2.52 mm |
| Nut thickness | Calibrated micrometer, recording minimum/maximum | 2.40 ±0.02 mm target confirmed by process capability |
| Internal M3 ×0.5 – 6H | Calibrated GO/NO-GO plug gauges | Gauge sizes and acceptance method derived from the purchased ISO standard and released drawing |
| External M3 ×0.5 – 6g | Calibrated GO/NO-GO ring gauges | Gauge sizes and acceptance method derived from the purchased ISO standard and released drawing |

No numerical GO/NO-GO gauge limits are invented in this study. They must be derived from the applicable thread standard and the selected gauge system.

## Engineering decision

V4 is currently the better geometric candidate than V3 for limiting free angular movement of the captive nut. In the assumed tolerance box it maintains positive AF and axial clearance, and its thread engagement envelope stays in group N. **Keep V4 as the preferred geometry candidate for the next manufacturing review**, but do not promote it to the released design.

The decisive next check is a manufacturability review with a real machine shop: confirm whether the AF5.30 × 2.40 mm custom insert can be produced, tapped M3 ×0.5 – 6H, deburred and inspected repeatably; confirm the AF5.40 pocket and the 0.03 mm worst-case per-flat minimum clearance; and identify a way to gauge the internal/external thread pair. If the process cannot reliably maintain the V4 minimum clearance, retain V3 or redesign the pocket topology rather than silently relaxing the tolerance.

## Explicit limitations

- No material or strength grade is selected for the custom insert, monoblock, cap or screw.
- No machining process, coating, surface finish, edge break, inspection capability, scrap rate or supplier cost is confirmed.
- No thread-flank geometry or physical thread gauge acceptance has been checked.
- No thread stripping, bolt tensile, preload, anti-rotation wall bearing, local bending, contact pressure, fatigue, wear or corrosion capacity is calculated.
- The axial free-clearance model does not simulate tightening, elastic closure, preload distribution, nut rocking or vibration.
- The V4 independent reopen validator proves geometry/topology and sampled access only; it is not structural validation.
- No loaded movement, vehicle lifting, structural release or manufacturing release is authorized.

## Standards and reference data

- ISO, **ISO 965-2:2024**, tolerance classes 6H and 6g for M1.6 to M100: https://www.iso.org/standard/87890.html
- ISO, **ISO 965-1:2026**, current metric thread tolerance-system edition and engagement-length groups: https://www.iso.org/standard/87889.html
- Tissenbach, metric thread dimensions and tap-drill sizes for M3 ×0.5: https://www.tissenbach.com/en/tools/threads

The ISO documents are normative references. The web-based thread chart is only a basic-dimension lookup aid. Actual limits, gauges and acceptance requirements must be taken from the applicable purchased standards and released drawings.
