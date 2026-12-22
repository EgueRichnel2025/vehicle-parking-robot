<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Repository audit — 2026-12-11

## Scope and safety

Read-only inventory of the local repository `vehicle-parking-robot`.
No existing source, CAD model, simulation result, animation, video, or directory was moved, renamed, deleted, or rewritten during this audit.

Repository root:
`/media/richnel/Richnel_disque/Projet/vehicle-parking-robot`

Branch and baseline observed:
- Branch: `main`
- HEAD: `d720654 refactor: document software stack boundaries`
- Upstream: `origin/main`
- At audit time: 9 tracked files modified and 228 untracked status entries.
- The working tree was therefore already dirty before any restructuring. Preserve this state; do not reset, clean, checkout, stash, or overwrite it without a separate explicit decision.

## Inventory

Total files found by recursive scan (excluding .git, Python caches, pytest cache, virtual environments and node_modules): 1,491.

| Extension | Count |
|---|---:|
| PNG | 734 |
| JSON | 164 |
| JPG | 137 |
| Python | 134 |
| MP4 | 70 |
| Markdown | 55 |
| CSV | 48 |
| XML | 30 |
| glTF | 26 |
| OBJ | 13 |
| GLB | 11 |
| NPZ | 10 |
| STL | 4 |
| SVG | 4 |

Approximate directory sizes:
- `assets/`: 1.5 GB
- `ma validation/`: 756 MB
- `simulation/`: 121 MB
- `archive/`: 149 MB
- `cad/`: 19 MB
- `docs/`: 396 KB
- `video/`: 1.1 MB

Domain counts:
- `simulation/models/`: 58 Python files and 26 XML models.
- `simulation/results/`: 49 JSON, 39 CSV, 347 PNG and 10 NPZ files.
- `assets/animations/`: 28 MP4 files.
- `ma validation/`: 20 MP4, 44 JSON, 75 PNG and 50 JPG files.
- `video/`: 31 Python files, 9 JSON, 2 CSV and 7 Markdown files.

## Positive findings

1. The repository already separates major technical areas: `cad/`, `simulation/`, `src/`, `docs/`, `assets/`, `tests/` and `logs/`.
2. CAD models are mostly named, and the inspected glTF files have named meshes.
3. `pyproject.toml` defines optional dependency groups for visualization, perception, physics and development.
4. `src/` has initial boundaries for control, coordination, navigation and perception.
5. The test suite currently passes: `python3 -m pytest -q` → 1 passed.
6. `tests/test_package_boundaries.py` checks that core control imports without loading optional stacks.

## Problems to address

### A. The root README is stale

The current README still presents the project as being at the first 3D mock-up stage, while the repository now contains later mechanical studies, multiple CAD assemblies, MuJoCo models, fault-injection experiments and a developed visual demonstration workflow. The project status needs a factual rewrite, not just cosmetic edits.

### B. Video production workflow is mixed into the engineering repository

`video/` contains many successive generators for similar scenes, including mechanical-proof scripts V1–V12 and multiple studio renderer versions. The versions are useful research history, but there is no single obvious index distinguishing current entry points, superseded experiments, rejected attempts and approved outputs.

### C. Review deliverables and working material are mixed

`ma validation/` combines review videos, contact sheets, raw screenshots, QA JSON, timelines and other working artifacts. The directory name contains a space and does not communicate a stable artifact policy.

### D. Assets and simulation outputs need curation

`assets/animations/` contains 28 MP4 files, not only lightweight animations. `simulation/results/` contains useful numerical results alongside hundreds of generated frame images. We need to distinguish reproducible source data, reference results, selected presentation media and regenerable intermediate frames.

### E. Archive hygiene

`archive/` contains a nested downloaded Three.js pilot including `node_modules`. The archive is not currently tracked by Git, but it occupies about 149 MB locally. Keep meaningful rejected experiments and provenance; do not preserve installed dependencies as project source.

### F. CAD catalogue and source-of-truth policy are missing

There are 26 glTF files in `cad/` (plus other formats), including individual mechanisms, robot variants, vehicle references and combined assemblies. A central catalogue is needed with model ID, purpose, revision, source/build script, units, dimensions, configuration, dependencies, validation status and preview.

The CAD source, neutral exchange files and visualization exports must be distinguished. glTF/GLB should not silently become the only editable engineering source.

### G. Generated artifacts are not governed consistently

The current `.gitignore` excludes Python caches, some local assistant traces and selected render/frame outputs, but does not define a complete policy for generated videos, review exports, temporary workspaces, or CAD build outputs. Define an artifact policy before adding broad ignore rules; do not ignore useful evidence or delete existing media.

## Recommended target organization

Keep a single repository (monorepo), but give each technical domain a clear home:

```text
vehicle-parking-robot/
├── README.md
├── CONTRIBUTING.md
├── CODE_OF_CONDUCT.md
├── LICENSE                 # only after license decision
├── pyproject.toml
├── requirements-*.txt
├── .github/
│   ├── ISSUE_TEMPLATE/
│   ├── PULL_REQUEST_TEMPLATE.md
│   └── workflows/
├── cad/
│   ├── vehicle/
│   ├── robot/
│   ├── mechanisms/
│   ├── assemblies/
│   ├── drawings/
│   └── exports/
├── assets/
│   ├── references/
│   ├── renders/
│   ├── diagrams/
│   ├── animations/
│   └── approved-demos/
├── docs/
│   ├── project/
│   ├── specifications/
│   ├── mechanical/
│   ├── robotics/
│   ├── software/
│   ├── simulation/
│   ├── validation/
│   ├── decisions/
│   └── archive-index/
├── simulation/
│   ├── models/
│   ├── worlds/
│   ├── scenarios/
│   ├── experiments/
│   └── results/
├── src/
│   ├── control/
│   ├── coordination/
│   ├── navigation/
│   └── perception/
├── tests/
├── tools/
│   ├── cad/
│   ├── simulation/
│   └── media/
├── logs/
└── archive/
```

This is a target proposal, not an instruction to move files immediately. Existing scripts and references must be mapped and tested before paths change. The current `video/` scripts should first be inventoried and classified; only then decide whether to retain `video/` or migrate them into `tools/media/`.

## Naming convention proposal

- Directories and Python modules: lowercase `snake_case`.
- Use domain/component/configuration/revision in CAD filenames.
- Avoid ambiguous names such as `final`, `new`, `test2` and undocumented abbreviations.
- Keep revision identifiers stable and use a model catalogue to identify the current recommended revision.
- Include units in names only where needed to disambiguate values (for example `support_height_40mm`).
- Do not rename files until all import paths, generator outputs, XML references, manifests and documentation links are mapped.

Examples:
- `robot_platform_compact_v2_deployed.gltf`
- `wheel_lift_module_v1_assembly.step`
- `double_nut_deployment_transmission_v3.glb`
- `build_wheel_lift_module.py`
- `test_lift_supervisor_interlocks.py`

## CAD quality and model catalogue requirements

Every principal mechanism/assembly should have:
- a clearly identified source model and exported visualization model;
- consistent units, origin, axes and assembly coordinate system;
- named components and meaningful hierarchy;
- documented dimensions and mass/material assumptions where known;
- retracted, deployed and operating configurations where applicable;
- orthographic views, dimensioned drawings and an exploded view;
- collision/interference checks and a validation report;
- a preview render and a short purpose/limitations note.

Suggested catalogue fields:
`model_id, name, subsystem, revision, source_file, export_files, build_script, units, dimensions, configuration, dependencies, validation_status, limitations, preview`.

Never label a CAD model as validated merely because it renders or exports successfully.

## Safe implementation order

1. Freeze this audit as the baseline; preserve the current dirty working tree.
2. Build a file-level manifest with Git tracking state, size, file type, domain, likely role and references.
3. Classify every existing artifact: active source, generated output, approved evidence, superseded experiment, rejected experiment, local-only dependency or unknown.
4. Define the final directory map and an old-path → new-path migration table.
5. Create a migration branch only after the baseline has been safely preserved and the existing uncommitted work has been understood.
6. Move one domain at a time, update references, run tests and verify generated outputs.
7. Build the CAD catalogue and standardize the model review package.
8. Rewrite the README and contribution workflow using verified project status.
9. Add CI only after tests and environment installation are reproducible.

## Audit conclusion

The repository is not fundamentally without structure. It has the beginnings of a sound engineering monorepo, but its accumulated experiments, generated outputs, review media and CAD revisions have outgrown the original organization. The right solution is a controlled migration with provenance and validation—not a destructive cleanup or a wholesale rename.


## Generated inventory manifest

A file-level CSV manifest was generated after the initial audit:
- `docs/project/repository-file-inventory-2026-12-11.csv`
- 1,490 rows including one directory-level record for the nested `node_modules` bundle (the vendor tree itself is intentionally not expanded).
- Git states in the manifest: 172 tracked, 9 modified, 684 untracked files, 624 ignored files, and 1 directory inside the untracked archive.
- Each file row records path, domain, extension, byte size, Git state and a provisional role. The role is a triage hint, not a final engineering classification.

The manifest is a working inventory. The next step is to validate references and classify artifacts with domain knowledge before migration.


## Post-cleanup update — 11 December 2026

The media/source cleanup was executed after this baseline audit. The original repository-file-inventory-2026-12-11.csv remains a pre-cleanup snapshot and should not be read as the current file list. See CLEANUP_REPORT_2026-12-11.md and CLEANUP_MANIFEST_2026-12-11.csv for the resulting state and recovery paths.


## État après les nettoyages manuels et techniques — 11 décembre 2026

Ce document et son inventaire CSV décrivent le dépôt avant les suppressions successives. Depuis, le propriétaire a retiré assets/parking_world_v1/ et assets/approved-demos/, puis le nettoyage a retiré les captures temporaires de parking, les keyframes et les dossiers d’images de simulation. Pour les nombres actuels, consulter CLEANUP_REPORT_2026-12-11.md ; les manifests de rendus et de frames documentent les fichiers supprimés.
