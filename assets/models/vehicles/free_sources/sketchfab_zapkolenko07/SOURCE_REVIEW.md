# Hyundai Elantra 2024 — Sketchfab candidate

**Status:** candidate found; official download pending through the Sketchfab website. No model file has been downloaded yet.

- Model: Hyundai Elantra 2024
- Creator: zapkolenko07
- Sketchfab model UID: 79d6bb8fde5847fd883c8e0152f08806
- Source page: https://sketchfab.com/3d-models/hyundai-elantra-2024-79d6bb8fde5847fd883c8e0152f08806
- Published: 2026-10-18
- Downloadable flag: true
- Geometry: 181,478 vertices; 318,465 faces
- Materials: 23; UV mapped; no animation
- Licence: Creative Commons Attribution 4.0 International (CC BY 4.0); author credit required; commercial use permitted.

## Important limitations

The page has no descriptive text. The title identifies it as a 2024 Elantra, but does not establish that the model is the exact 2025 US SE trim. Inspect front fascia, rear fascia, wheels, tires, interior, mesh separation, scale and normals after downloading. Target the 2025 Hyundai Elantra SE US dimensions: 4.676 m overall length, 1.826 m width, 1.415 m height and 2.720 m wheelbase. The 2024 model is not approved for platform fitment until these checks pass.

The official Sketchfab download API requires authentication. The model page is opened in Firefox on the workstation; download only through Sketchfab's official website after the account holder signs in if prompted. No login credentials or API tokens were accessed, and no download restriction was bypassed.

Required attribution: “Hyundai Elantra 2024” by zapkolenko07, Sketchfab, CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/.


## Download and Blender verification — 2026-12-13

- Downloaded original: `/home/richnel/Téléchargements/hyundai_elantra_2024.glb`.
- Preserved original and copied the asset into `assets/models/vehicles/free_sources/sketchfab_zapkolenko07/hyundai_elantra_2024.glb`.
- File size: 16,934,120 bytes. SHA-256: `d796eecc5797320f84ad4f85e1a710335a6b1eddffa8a3d8ed613d35dd3325e6`.
- GLB 2.0 metadata confirms title `Hyundai Elantra 2024`, author `zapkolenko07`, source Sketchfab model UID `79d6bb8fde5847fd883c8e0152f08806`, license CC BY 4.0.
- Blender 5.2.5 import succeeded: 255 scene objects, 133 mesh objects, 23 imported materials, approximately 318,299 triangles. GLB metadata contains no image or texture entries.
- Inspection scene: `cad/vehicle/blender/sketchfab_elantra_2024_inspection_v1.blend`.
- Preview render: `assets/renders/sketchfab_elantra_2024_inspection_v1.png`.
- Blender inspection scene applies a 180-degree X-axis rotation to the imported mesh objects around the model center to make the vehicle upright in the preview. The downloaded GLB itself is not modified.
- Measured model bounds in the inspection scene: approximately 4.728946 m (length) × 2.037800 m (width) × 1.412933 m (height). Estimated wheelbase from wheel centers: 2.6966 m.
- Official 2025 US Elantra SE reference used by the project: 4.676 m × 1.826 m × 1.415 m; wheelbase 2.720 m. The model's width differs materially, and its product page identifies it as a 2024 Elantra, not a confirmed 2025 US SE trim.
- Adoption status remains **PENDING / NOT APPROVED for final fitment** until we compare the body dimensions (including whether the model's width includes mirrors), front/rear details, and wheel positions against the 2025 US SE reference. Do not use it yet as the authoritative fitment envelope or claim it is an exact SE trim.


## Correction après audit séparé de la largeur — 2026-12-13

La première mesure de largeur 2.0378 m était l'enveloppe globale et incluait les cinq maillages identifiés comme candidats des rétroviseurs. Elle ne doit pas être comparée directement à la largeur publiée par Hyundai. En excluant ces cinq maillages, la largeur du corps de véhicule est 1.7858 m, soit environ 40 mm de moins que les 1.8263 m de la référence 2025 SE. Les mesures d'empattement, de voie et de section de pneu montrent aussi des écarts significatifs. Le modèle reste donc un candidat visuel, pas un gabarit de validation mécanique. Voir `docs/project/presentation/ELANTRA_GEOMETRY_AUDIT_V1_2026-12-13.md` et `assets/renders/sketchfab_elantra_2024_orthographic_review_v1.png`.


## Correction and fitment audit — 2026-12-13

The first global-width comparison was not apples-to-apples: the 2.037800 m lateral bound includes a five-object cluster around the side-mirror region. Excluding those mirror-candidate meshes gives a body-only width of **1.785821 m**. Hyundai's 2025 SE page lists 71.9 in (1.82626 m) as body width; therefore the comparable body-only model width is about 40.4 mm narrower (−2.21%). The earlier direct comparison of 2.0378 m against 1.826 m is superseded. The 2.0378 m figure should be treated as a likely mirror-to-mirror envelope, not body width. Exact mirror-only classification is still a geometry interpretation, but the five meshes share the side-mirror position and span.

### Dimensional comparison against 2025 US Elantra SE

Reference values converted from Hyundai USA's SE specification page: length 184.1 in = 4.67614 m; width 71.9 in = 1.82626 m; height 55.7 in = 1.41478 m; wheelbase 107.1 in = 2.72034 m; front/rear track 62.7/63.1 in = 1.59258/1.60274 m. The same page identifies the SE wheel/tire package as 15-inch alloy wheels and 195/65 R15 tyres (https://www.hyundaiusa.com/us/en/vehicles/2025-elantra/se).

| Measurement | Sketchfab model | 2025 SE reference | Difference |
|---|---:|---:|---:|
| Length | 4.72895 m | 4.67614 m | +52.8 mm (+1.13%) |
| Body width (mirror-candidate meshes excluded) | 1.78582 m | 1.82626 m | −40.4 mm (−2.21%) |
| Height | 1.41293 m | 1.41478 m | −1.8 mm (−0.13%) |
| Wheelbase (wheel-center estimate) | 2.69610 m | 2.72034 m | −24.2 mm (−0.89%) |
| Front track (wheel-center estimate) | 1.53069 m | 1.59258 m | −61.9 mm (−3.89%) |
| Rear track (wheel-center estimate) | 1.53069 m | 1.60274 m | −72.0 mm (−4.49%) |

### Wheel/tire audit

- Four tyre meshes have a measured outer diameter of approximately 627.78 mm and a section width of 225.90 mm.
- The SE's nominal 195/65 R15 tyre dimensions imply a theoretical outer diameter of 634.50 mm and nominal section width of 195 mm. Model outer diameter is close (−1.06%), but measured section width is about 30.9 mm wider (+15.85%).
- A separate wheel-related geometry element spans roughly 0.48 m, but its exact semantic role has not been conclusively isolated; do not use that measurement as a certified rim diameter.
- The official SE package is 15-inch / 195/65 R15. The model's wheel geometry and 225.9 mm width do not currently establish an SE wheel match.

### Inspection artifacts

Four orthographic previews generated from the Blender inspection scene:
- `assets/renders/elantra_orthographic_inspection_v1/elantra_front.png`
- `assets/renders/elantra_orthographic_inspection_v1/elantra_rear.png`
- `assets/renders/elantra_orthographic_inspection_v1/elantra_left_side.png`
- `assets/renders/elantra_orthographic_inspection_v1/elantra_top.png`

### Decision

Keep the downloaded GLB as a **visual reference / provisional body proxy only**. Do not use its raw wheel track, tyre width, or uncorrected body dimensions for robot fitment calculations. The target remains the 2025 US Elantra SE. For engineering envelopes, continue using Hyundai's published specification dimensions and explicitly modeled SE wheel/tire/track reference until a confirmed SE-specific 3D asset or measured reference geometry is available. No source GLB data was altered.


## Fresh geometry re-audit — 2026-12-28

The v2 audit imports the original GLB into a clean Blender scene and reproduces the two wheel-mesh bounding-box-centre spacings at about 1.530690 m. A separate 1.486887 m spacing comes from object origins and is not treated as tyre-centre spacing. The mean tyre mesh bounding-box diameter is 627.779 mm and the mean minimum extent is 225.898 mm. Source SHA-256 remains `d796eecc5797320f84ad4f85e1a710335a6b1eddffa8a3d8ed613d35dd3325e6`. Full report and method: `docs/mechanical/elantra-2024-candidate-geometry-audit-v2.md`. The model remains a visual candidate only, not a verified 2025 US SE fitment envelope.
