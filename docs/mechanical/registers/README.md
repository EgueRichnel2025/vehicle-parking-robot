# Mechanical input evidence register

`mechanical-input-evidence-register-v1.csv` is the first consolidated intake register for the current critical mechanical release path. It turns the missing evidence described by the ROB-02 audit, P1 readiness audit and underbody integration notes into individually traceable requests.

- Every row starts as `MISSING`; no data has been fabricated or inferred.
- `owner` is `UNASSIGNED` until the project explicitly allocates responsibility.
- A source/authority and acceptance criterion are required for every item.
- `configuration_revision` must be updated when evidence is received; evidence from a different vehicle, robot revision, wheel/lift architecture or load state is not silently reusable.
- `method_and_uncertainty` must describe how the evidence is measured or verified and its uncertainty.
- `dependency` uses the IDs in the roadmap work packages or other register IDs; it is a planning hint, not proof that a dependency has passed.

The register is an evidence-request tracker, not a design calculation, approval, test record or release authorization. Update statuses only with linked evidence and reviewer/date. Allowed status progression is `MISSING`, `REQUESTED`, `RECEIVED_UNVERIFIED`, `UNDER_REVIEW`, `ACCEPTED`, `REJECTED`, or `NOT_APPLICABLE_WITH_RATIONALE`.
