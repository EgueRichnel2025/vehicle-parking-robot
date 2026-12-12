# Render assets

This directory stores curated technical stills and CAD/simulation review images, not raw video frame dumps.

## Retained content

- Robot CAD previews and retracted/deployed configurations.
- Latest robot mechanism studio V7 board, contact overview, axle details and transparency/opaque comparisons.
- Mechanical design boards and selected views for arm pivots, double-nut linkage/transmission, four-wheel lift, retraction, withdrawal, transport, underbody clearance and exhaust variants.
- Quantitative simulation plots and selected mechanical-validation comparisons.

## QA reports

Machine-readable render and export reports are stored in `assets/renders/reports/`. The rendering scripts write their JSON QA summaries there; the PNG/JPEG boards and views remain directly in this directory.

## Curation rules

- Keep one latest approved board or view per design iteration family.
- Do not store extracted MP4 keyframes, camera-angle probes, exploratory test shots or duplicate low-resolution previews here.
- Put numerical simulation results in simulation/results/; keep generated frame sequences out of the repository and regenerate them from their source scripts when needed.
- The removed parking-scene V1 and old master-film contact sheets are historical and are not part of the active render set.
