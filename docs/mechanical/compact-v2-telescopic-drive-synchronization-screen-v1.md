# Compact V2 telescopic arm — drive synchronization screening (V1)

**Status:** kinematic ratio proposal only; no drive architecture selected.

## Candidate relationship

The V2 stop/lock geometry report records a single-input candidate with two nominal screw leads:

- Outer stage lead: 4 mm/revolution.
- Inner stage relative lead: 8 mm/revolution.
- Common input used for the arithmetic: 24 revolutions.

Therefore:

```
outer stage travel = 4 mm/rev × 24 rev = 96 mm
inner relative travel = 8 mm/rev × 24 rev = 192 mm
total tip travel = 96 mm + 192 mm = 288 mm
```

The inner stage's relative travel is twice the outer-stage travel; the combined tip travel is three times the outer-stage travel. The combined kinematic output is 12 mm per common input revolution when the two stage displacements are added.

This only demonstrates that the proposed lead values reproduce the target 96 mm + 192 mm motion on paper. It does not demonstrate that two screws can be driven by one motor through a realizable shared telescopic torque path.

## Hardware not yet defined

The current CAD scene does not package or qualify:

- Either screw shaft, its diameter, unsupported length, root form or end machining.
- Nuts, anti-backlash features, lubrication or nut attachment.
- A sliding spline or telescopic torque-transmission shaft between moving stages.
- Radial/thrust bearings, bearing spacing, housings or retention.
- Anti-rotation guides and the reaction path for screw torque.
- Motor, gearbox, coupling, brake, encoder or end-of-travel sensing.

The scene does not verify torque distribution, efficiency, backlash, synchronization error, critical speed, screw buckling, bearing life, motor power, thermal duty or a jam/fault response. Lock pins are separate manual geometric proxies and are not a substitute for a verified drive brake or safety lock.

## Next engineering sequence

1. Compare a mechanically coupled dual-screw concept against independent screw drives with closed-loop synchronization.
2. Select screw forms, diameters, leads and nut arrangement from the actual arm load cases and available package envelope.
3. Design the sliding torque path and anti-rotation reaction path through the full 288 mm tip travel.
4. Calculate axial load, torque, buckling, critical speed, bearing reactions, motor/gearbox sizing and duty cycle.
5. Add physical supports and drive parts to the CAD model, then validate full-stroke interference and service access.
6. Separately size the hard stops and removable pins for impact, shear, bearing stress, fatigue and retention before any loaded-motion test.

Until those gates are completed, the 4/8 mm-per-revolution values must remain labelled as a synchronization candidate, not a selected drivetrain or build specification.
