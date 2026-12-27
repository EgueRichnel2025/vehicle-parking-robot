# Compact V2 Mecanum pin enlargement and packaging compatibility screen

## Why this follow-up exists

The preliminary pin beam screen flags the current Ø3 mm roller pin under the provisional front Mecanum wheel load. A 150 MPa illustrative bending-stress threshold gives a beam-theory diameter of approximately 10.322 mm for the uniform roller-length load case (11.477 mm for the concentrated midspan bound). These are stress-screen outputs, not material allowables or a selected pin size.

This follow-up asks whether a pin of that order can fit the existing narrowed wheel without creating a new geometric conflict.

## Enlarged bore and side-plate hole

A 0.2 mm diametral running-clearance scenario is applied to the 10.322 mm pin, giving a 10.522 mm roller bore and side-plate hole. Enlarging the holes in place reduces the current 3.066 mm outer ligament to approximately -0.595 mm. To recover the 3 mm screening ligament with the current 87.4 mm side-plate diameter, the hole centres would need to move inward by approximately 3.595 mm.

## Consequence of moving the roller axes inward

Holding the side-plate axial position and the 44.2 mm tread envelope fixed, the simple geometric reconstruction implies:

- Roller centreline radius falls from 35.2 mm to approximately 31.165 mm.
- Roller midspan barrel radius must grow from 9.0 mm to approximately 13.035 mm.
- The barrel's inner radial envelope would overlap the current 19 mm-radius hub sleeve by approximately 0.869 mm.
- A circumscribed midspan-circle comparison indicates approximately 4.751 mm overlap between adjacent roller envelopes.

The adjacent-roller metric is a conservative circle screen, not an exact intersection result for the skewed barrel meshes. The hub result is likewise a first-order radial envelope screen. Both indicate that simply moving the existing axes inward is not a viable drop-in modification; the barrel, roller count/pattern, hub and side plates need coordinated redesign.

The larger bore also reduces the current barrel wall to approximately 3.739 mm at midspan and 2.773 mm near the roller end before any profile recentering. These are geometric wall estimates only, not strength checks.

## Interpretation

The current wheel cannot be made mechanically adequate by replacing the Ø3 mm pin alone. The shaft, roller bore and barrel profile, side-plate hole pattern, hub diameter and roller spacing are coupled. This audit does not choose a new architecture. It identifies why a new roller/pin/hub layout is needed before producing another full Blender scene.

No exact 3D CAD intersection test was performed for the enlarged-pin geometry. No bearing/bushing, material, running fit, pin retention, contact pressure, fatigue, FEA or physical test is available. The 150 MPa threshold and 0.2 mm clearance are illustrative scenarios only. No pin size, material or manufacturing release is approved.

Detailed scenario calculations are stored in `simulation/results/compact_v2_mecanum_pin_redesign_packaging_v1.json`.
