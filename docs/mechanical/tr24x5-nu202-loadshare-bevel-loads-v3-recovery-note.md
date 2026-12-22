# V3 signed bevel-load results — recovery note (2026-12-22)

## Recovery status

The original file `screen_tr24x5_nu202_loadshare_bevel_loads_v3.py` and the CSV `loadshare_bevel_axial_sign_sweep_v3.csv` could not be read from the external NTFS project volume. Their rsync recovery copies were entirely zero-filled. Neither file was present in the repository's Git `HEAD` or index. The local Git history also has an unreadable loose object, so it could not be used to retrieve these uncommitted files.

The complete result snapshot `tr24x5_nu202_loadshare_bevel_loads_v3.json` was preserved on the internal SSD and verified with SHA-256:

`91a186b0d9b29adad4e6cce90f7ce9fa7947885c88562af6b145ed52b36dc877`

The snapshot contains 384 sign/direction scenarios, 48 load-case summary groups, and 96 axial-sign rows. The summary and orientation CSVs were also preserved and have been regenerated from the snapshot for a consistent export.

## What the restored Python file does

`screen_tr24x5_nu202_loadshare_bevel_loads_v3.py` is now a **recovery adapter**, not the original calculation program. It verifies the snapshot checksum and expected row counts, then exports:

- `loadshare_bevel_load_case_summary_v3.csv`
- `loadshare_bevel_axial_sign_sweep_v3.csv`
- `loadshare_bevel_orientation_scenarios_v3.csv`

It does not recalculate gear forces, shaft reactions, bearing loads, or stresses. A future full solver rebuild must be separately implemented, reviewed against the engineering assumptions, and independently validated. The saved status remains `NOT_DESIGN_RELEASE`.

## Engineering boundary

This recovery restores access to the recorded V3 results and their tabular exports. It does not validate the physical assumptions, gear ratings, bearing selection, or mechanical design. No CAD or hardware changes are included.
