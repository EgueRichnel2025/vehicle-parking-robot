# Compact V2 — threaded captive-nut geometry candidate V2

**Status:** independent reopen validation passed for the 144-site threaded-interface envelope. This is not a helical-thread, strength or manufacturing release.

## Decision and correction to V1

The previous outboard-drive candidate V1 placed a 3.0 mm smooth cylindrical shank through a 3.2 mm clearance bore in a 3.2 mm-bore captive nut. That proved only a geometric pass-through and did **not** define an axial threaded connection. The nut could not clamp the layers through the intended thread interface.

V2 corrects that mismatch with a custom captive-nut envelope and an M3 × 0.5 thread-interface proxy. The V1 scene remains unchanged.

## Why a standard ISO 4032 M3 hex nut was not adopted

Published ISO 4032 dimension tables give an M3 nut width across flats of 5.32–5.50 mm and thickness of 2.15–2.40 mm. A Würth catalogue listing for an ISO 4032 M3 nut confirms the nominal 5.5 mm wrench width and 2.4 mm height.

The full-assembly Boolean screen tested six regular-hex pocket sizes on all 16 monoblocks, with nine pockets per interface:

| Pocket AF | Minimum topology result | Clearance to 5.50 mm maximum nut AF | Decision from this screen |
|---:|---|---:|---|
| 5.55 mm | 16/16 monoblocks remain one watertight component | 0.05 mm total, 0.025 mm per flat | Topology passes, but nominal fit allowance is very tight |
| 5.60 mm | At least one monoblock splits | 0.10 mm total | Topology rejected |
| 5.65 mm | At least one monoblock splits | 0.15 mm total | Topology rejected |
| 5.70 mm | At least one monoblock splits | 0.20 mm total | Topology rejected |
| 5.75 mm | At least one monoblock splits | 0.25 mm total | Topology rejected |
| 5.80 mm | At least one monoblock splits | 0.30 mm total | Topology rejected |

This is an ideal sharp-hex Boolean comparison with no manufacturing tolerance applied. It does not prove that every commercial nut shape collides at the larger dimensions, but the only topology-passing pocket in this tested range leaves just 0.025 mm per flat against the maximum across-flats size. That is not a robust production fit basis.

For this reason V2 retains the smaller custom AF5.3 mm captive-nut envelope rather than forcing the ISO 4032 M3 nut into the existing carrier. The custom external nut dimensions are not ISO 4032 dimensions.

## V2 thread-interface geometry

The candidate reuses the outboard-head package and all 144 existing attachment centres. The custom captive nut is 5.3 mm AF × 2.5 mm thick, with a 2.5 mm tap-drill/minor-bore proxy. The screw has a 3.0 mm nominal M3 major-diameter designation and a simplified 2.387 mm minor-diameter core segment inside the nut.

| Feature | V2 geometry |
|---|---:|
| Thread designation | M3 × 0.5 |
| Nominal pitch | 0.5 mm |
| Nominal major diameter | 3.0 mm |
| Captive-nut tap-drill bore proxy | Ø2.5 mm |
| Screw thread-root core proxy | Ø2.387 mm |
| Root-to-bore radial clearance | 0.0565 mm |
| Captive-nut thickness / engagement envelope | 2.5 mm |
| Nominal pitch count through nut | 5 |
| Screw overrun beyond nut inner face | 0.2 mm |
| Through-layer clearance holes | Ø3.2 mm |
| Through-shank envelope outside nut | Ø3.0 mm |

The thread-root proxy starts at the nut's outboard face. A short runout shoulder is placed 0.2 mm into the Ø3.2 mm clearance passage before the nut. This avoids placing the shoulder in the nut's bearing plane. The independent reopen validator then checks that the reduced core spans the nut and extends 0.2 mm beyond its inner face.

A 2.5 mm drill is the common tap-drill reference for M3 × 0.5. The basic external-thread minor/root diameter reference is approximately 2.387 mm. The thread fit-class candidate is marked **6H, unconfirmed**; the governing internal/external tolerance pair has not been selected or checked against a released drawing.

**The helical thread form is deliberately not modelled.** The internal hole is a tap-drill proxy; the screw's reduced section is a root-core proxy. The nominal 3.0 mm external thread crest and the matching female flanks are represented by design metadata, not by intersecting helical surfaces. The 0.0565 mm clearance is a proxy clearance between these simplified cylindrical envelopes, not the actual thread-flank fit.

The nominal engagement envelope is 2.5 / 0.5 = five pitches. This is not a claim of five fully formed or load-bearing thread turns: tap lead, entry chamfer, thread runout and actual threading practice can reduce the effective engaged length.

## Independent reopen validation

- Scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_outboard_drive_threaded_captive_nut_candidate_v2.blend`
- Builder: `simulation/experiments/mechanical-design/build_compact_v2_mecanum_outboard_drive_threaded_captive_nut_candidate_v2.py`
- Builder report: `simulation/results/compact_v2_mecanum_outboard_drive_threaded_captive_nut_candidate_v2.json`
- Independent validator: `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_outboard_drive_threaded_captive_nut_candidate_v2.py`
- Validation report: `simulation/results/compact_v2_mecanum_outboard_drive_threaded_captive_nut_candidate_v2_validation.json`
- Tests: `tests/test_mecanum_outboard_drive_threaded_captive_nut_candidate_v2.py`
- ISO 4032 nut fit screen: `simulation/experiments/mechanical-design/screen_compact_v2_mecanum_iso4032_m3_pocket_size_v1.py`
- ISO 4032 screen report: `simulation/results/compact_v2_mecanum_iso4032_m3_pocket_size_screen_v1.json`
- ISO 4032 screen tests: `tests/test_mecanum_iso4032_m3_pocket_size_screen_v1.py`

The validator reopened the saved V2 scene and reported:

| Check | Result |
|---|---:|
| Caps, monoblocks and side plates | 16 / 16 each, watertight single components |
| Captive-nut envelopes | 144 / 144, watertight |
| Fastener envelopes | 144 / 144, watertight |
| Measured tapped-bore diameter range | approximately 2.500 mm (within mesh tolerance) |
| Measured root-core diameter range | 2.386998–2.386999 mm |
| Measured engagement envelope | 2.500 mm at all 144 sites |
| Thread-interface envelope checks | 144 / 144 passed |
| Fastener-to-nut envelope intersections | 0 |
| Fastener-to-monoblock / cap / internal component intersections | 0 |
| Driver corridor samples / hits | 1,872 / 0 |
| Raised-arm sweep | 181 sampled frames; 0 AABB candidate pairs |
| Maximum axial package width | 43.242 mm / 44.0 mm |
| Remaining nominal axial margin | 0.758 mm |

The zero bolt-to-nut intersection count refers only to the tap-drill bore and root-core proxy geometry. It does not mean the physical threads have no contact. The intended helical thread-flank contact is absent from this proxy by design.

## Reproduction

From the repository root:

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_outboard_drive_threaded_captive_nut_candidate_v2.py
blender -b -t 2 --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_outboard_drive_threaded_captive_nut_candidate_v2.py
blender -b -t 2 --python simulation/experiments/mechanical-design/screen_compact_v2_mecanum_iso4032_m3_pocket_size_v1.py
pytest -q tests/test_mecanum_outboard_drive_threaded_captive_nut_candidate_v2.py tests/test_mecanum_iso4032_m3_pocket_size_screen_v1.py
```

## What this validation does not establish

No nut or screw material, strength class, thread tolerance pair, manufacturing process, coating, prevailing-torque method, locking feature, preload, tightening torque, clamp-load distribution, thread stripping resistance, bolt tensile/shear capacity, bearing pressure, local bending, fatigue life, wear or corrosion resistance is selected or validated. The 2.5 mm nut thickness and five-pitch nominal engagement are geometry inputs only. No finite-element/contact strength analysis, physical tapping trial, proof test or torque test has been performed.

The unchanged 0.5 mm residual cap floor, 0.5 mm residual head floor and 2.25 mm side-plate floor still require structural assessment. The existing 7.929 mm raised-arm AABB clearance and 15 mm bit-tip corridor remain discrete geometric screens, not loaded motion or hand/driver-body clearance proofs.

## Next engineering gate

1. Confirm whether a custom 5.3 mm AF × 2.5 mm M3 threaded insert can be manufactured and inspected repeatably.
2. Select the actual material and the internal/external M3 thread tolerance classes; verify thread form, entry chamfer, tap lead and effective full-thread engagement on a real sample.
3. Establish the actual fastener load, tightening/preload procedure and service duty before calculating thread stripping, screw stress, anti-rotation wall loading, local plate/cap bending and fatigue.
4. Only after those checks, decide whether to promote this geometry into a revised candidate scene or redesign the monoblock around a commercial nut.

**V2 is a more coherent threaded-interface geometry candidate than V1; it is not a qualified fastener joint. Structural, loaded-motion and manufacturing release remain false.**

## Reference data consulted

- Würth, ISO 4032 M3 brass hex nut product listing (M3, 5.5 mm width across flats, 2.4 mm height): https://eshop.wuerth.de/Hexagon-nut-ISO-4032-brass-plain-NUT-HEX-ISO4032-BRS-WS55-M3/030093.sku/en/US/EUR/
- AmesWeb, ISO 4032 metric hex-nut dimensional chart (M3 across-flats range and thickness range): https://amesweb.info/Fasteners/Nut/Metric-Hex-Nut-Sizes-Dimensions-Chart.aspx
- Tissenbach, metric thread dimensions and tap-drill sizes (M3 × 0.5 pitch, Ø2.5 mm tap drill, basic external thread-root diameter): https://www.tissenbach.com/en/tools/threads

The reference charts are engineering lookup aids, not substitutes for the purchased part's certificate, the governing standards or inspection data.
