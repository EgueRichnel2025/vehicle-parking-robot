<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Licensing and file attribution

This repository uses a **multi-license** arrangement. The SPDX identifier in a
file is the primary indication of the license applying to that file. The
unmodified license texts are included beside this document.

## 1. Apache License 2.0 — software and simulation source

**SPDX:** `Apache-2.0`
**Full text:** [`Apache-2.0.txt`](Apache-2.0.txt)

Applies to project-authored source code in:

- `src/**/*.py`
- `tests/**/*.py`
- `tools/**/*.py`
- `cad/**/*.py` (CAD generators and utilities are software)
- `simulation/**/*.py` (simulation, analysis and visualization programs)
- `simulation/**/*.xml` (project-authored MuJoCo/MJCF simulation models)
- `.github/**/*.yml` and `.github/**/*.yaml` (project-authored GitHub configuration)
- `pyproject.toml` and `requirements-*.txt` (project build and dependency configuration)

The license does not cover third-party libraries or assets merely used by this
software. Their own licenses continue to apply.

## 2. CERN Open Hardware Licence Version 2 — Weakly Reciprocal

**SPDX:** `CERN-OHL-W-2.0`
**Full text:** [`CERN-OHL-W-2.0.txt`](CERN-OHL-W-2.0.txt)

This license is reserved for **project-authored, editable hardware-design source
files** when those source files are added and individually marked with the SPDX
identifier. Examples include native mechanical CAD assemblies, editable part
files, fabrication drawings and complete design-source packages.

**No current native mechanical CAD source file has been positively identified
and assigned this license in this licensing pass.** In particular:

- Python CAD generators remain software under Apache-2.0.
- glTF, STL and OBJ exports are exchange/visualization artifacts; they are not
  automatically treated as the complete preferred source form of a hardware
  design.
- MuJoCo/MJCF files are simulation models, not manufacturing CAD sources.
- Third-party vehicle references, manufacturer data and photographs are not
  relicensed by this repository.

When an eligible hardware source is introduced, add the SPDX identifier to the
file, preserve contributor/copyright notices, and ensure the complete
corresponding source is available as required by CERN-OHL-W-2.0.

## 3. Creative Commons Attribution 4.0 International

**SPDX:** `CC-BY-4.0`
**Full text:** [`CC-BY-4.0.txt`](CC-BY-4.0.txt)

Applies to original, project-authored explanatory documentation and preliminary
technical diagrams marked with that identifier, including:

- `README.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`
- `docs/**/*.md`
- `docs/project/repository/THIRD_PARTY_ASSET_REGISTER_2026-12-12.csv` (curated inventory only)
- project-authored Markdown guides elsewhere in the repository, except the
  excluded paths below
- `assets/diagrams/preliminary/*.svg`

Reuse must provide appropriate attribution, a link to the license and an
indication of changes, as required by CC BY 4.0. This license does not grant
patent or trademark rights.

## 4. Explicit exclusions and third-party material

The following are **not covered by a blanket license grant** in this repository:

- `assets/references/**` — reference photographs, source documents and related
  third-party material; consult each source and its terms.
- `assets/renders/**`, `assets/animations/**`, `assets/videos/**` — generated
  media and composites are not blanket-licensed here; inspect embedded or
  referenced third-party material and per-file notices before reuse.
- CAD exports, assemblies, reports, parameter tables, CSV/JSON datasets and
  simulation result files unless a file carries an explicit applicable SPDX
  notice or a separate license statement.
- files copied from external projects, manufacturer catalogues, public datasets
  or other sources; their original licenses and usage restrictions remain.
- local-only logs and temporary/cache files.

A repository path or file extension alone does not establish ownership. Do not
remove third-party attribution or infer permission from the presence of a file
in this repository.

## 5. Attribution and contribution

Copyright remains with the respective authors/contributors. This repository
has not introduced a blanket copyright transfer or a Contributor License
Agreement. Contributors must only submit material they have the right to
contribute, identify third-party content and preserve its notices. If a
contribution changes the license scope of a file, the change must be explicit
in the pull request and reviewed before merging.

The project maintainer must verify contributor permissions, third-party rights,
and any patent/confidentiality strategy before publishing hardware-design
sources under CERN-OHL-W-2.0. The third-party asset rights audit and register are project-authored records; they do not grant rights to the external assets they describe. See [`THIRD_PARTY_ASSET_RIGHTS_AUDIT_2026-12-12.md`](../docs/project/repository/THIRD_PARTY_ASSET_RIGHTS_AUDIT_2026-12-12.md).

The inclusion of a license text does not itself prove that the repository has rights to apply it to every artifact.
