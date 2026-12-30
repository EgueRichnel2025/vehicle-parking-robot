# Compact V2 Mecanum roller axle-pin bending screen

> **Revision warning (30 December 2026):** This V1 screen uses an earlier 3.0 mm pin and 47.718 mm support span. It is historical evidence only and is not the geometry basis for the current V3 scene. Use `compact-v2-mecanum-phase-aware-roller-pin-load-v1.md` together with the V3 physical-load-path report for current phase-aware screening. The updated screen still does not qualify pin strength.

## Purpose and load basis

The narrowed Mecanum packaging candidate retains Ø3.0 mm roller axle-pin proxies passing through Ø3.2 mm roller bores. The independent CAD geometry check confirms the pins clear the roller meshes, but that geometric result says nothing about the pins' ability to carry the vehicle load.

This first-pass screen uses the existing closed-loop support-load scenario: vehicle mass 1,268.5 kg, provisional 60% front axle share, 55 cm CG-height assumption and static front/rear corner reactions from `hardware_runtime_closed_loop_v1.json`. The support reactions on the front axle are divided equally among the four Mecanum floor wheels on the front platform, giving approximately 1,865.96 N per front Mecanum wheel; the rear wheel load is approximately 1,243.97 N. These are model assumptions, not measured axle loads.

## Pin beam idealization

Each roller pin is idealized as a simply supported circular beam between the two side-plate hole-centre planes. The CAD candidate places the side plates at ±16.871 mm in the global Y direction; with 45-degree pin inclination, the support span along the pin axis is approximately 47.718 mm. The barrel roller's axial load span is approximately 25.993 mm.

The baseline assumes the bottom roller carries the full wheel normal load, distributed uniformly over the roller's full axial length. Two additional sensitivities are retained: a concentrated midspan point-load bound, and idealized equal sharing by 2 or 4 roller pins. Dynamic load multipliers of 1.0, 1.5 and 2.0 are swept. Equal roller sharing and dynamic factors are sensitivity inputs only, not confirmed operating behavior.

Elastic deflection uses a steel-like Young's modulus scenario of 200 GPa. No steel grade or pin material has been selected. Bending and transverse shear stresses are calculated from elementary beam theory; local pin/plate bearing, contact pressure, fatigue and nonlinear effects are outside this model.

## Baseline result: existing Ø3 mm pin

| Quantity | Result |
|---|---:|
| Front Mecanum wheel normal load | 1,865.96 N |
| Pin support span | 47.718 mm |
| Uniform central load span | 25.993 mm |
| Maximum bending moment | 16,197 N·mm |
| Maximum bending stress | 6,111 MPa |
| Maximum transverse shear stress | 176 MPa |
| Elastic midspan deflection | 4.631 mm |

The concentrated midspan point-load bound is more demanding. Even the four-way equal load-sharing sensitivity leaves the Ø3 mm pin's calculated bending stress at roughly one quarter of the single-roller result. The baseline therefore flags the present Ø3 mm pin proxy for coordinated redimensioning; the CAD fit clearance must not be mistaken for mechanical adequacy.

## Diameter sensitivity

The uniform-load front-wheel case gives these theoretical diameters for selected screening stress thresholds:

| Screening bending-stress threshold | Calculated diameter |
|---:|---:|
| 100 MPa | 11.82 mm |
| 150 MPa | 10.32 mm |
| 200 MPa | 9.38 mm |
| 250 MPa | 8.71 mm |

These thresholds are not material allowables and do not constitute a pin selection or safety factor. For a 150 MPa screening threshold, the concentrated point-load bound increases the calculated diameter to approximately 11.48 mm. A larger pin cannot simply be substituted: the existing roller bore is only 3.2 mm, so the roller hollow section, side-plate hole pattern, plate ligaments, roller bearing arrangement and packaging all require a coordinated redesign.

## What remains unresolved

The actual number of rollers sharing the ground load, the effective contact patch, the roller-end bearing/bushing design, pin-hole bearing pressure, plate flexibility, roller shell stresses, pin fatigue spectrum, impact factors, material/heat treatment, tolerances and wear are unknown. No nonlinear contact analysis, FEA, proof test or physical prototype test has been performed. The 200 GPa modulus and stress thresholds are analytical scenarios only. No loaded movement, lifting, pin diameter, material or manufacturing release is authorized.

Detailed calculations and sensitivity cases are stored in `simulation/results/compact_v2_mecanum_roller_pin_bending_v1.json`.
