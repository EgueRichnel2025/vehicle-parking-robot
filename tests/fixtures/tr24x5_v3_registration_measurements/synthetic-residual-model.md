# Synthetic registration uncertainty source blocks — tests only

This file documents the shape and meaning of automated software test data. It is not a real survey, uncertainty budget, instrument specification, covariance study, Monte Carlo result, calibration record or engineering acceptance. Every number in tests is invented and must never be used as a measurement or design input.

## synthetic-joint-source-model

The test fixture represents four independent source blocks. Local point-coordinate noise and portal-global point-coordinate noise are separate blocks. A shared datum-reference source maps the same latent X-offset variables into both local and portal-global coordinates, thereby creating explicit within-block cross-frame correlations. A fourth block maps three rotation-vector parameters (rad) and three translation parameters (mm) into the rigid-transform perturbations.

Each block contains source parameter identifiers, units, mean values, a covariance matrix, linear effects onto canonical target parameters, and evidence references. Sensitivity coefficient units are expressed as target-unit/source-unit. These values exist only to exercise the builder and Monte Carlo integration.

## synthetic-block-independence

The test model declares source blocks independent and cites this fixture section as its synthetic assumption evidence. This is a software test convention, not an assertion about any real instrument, survey, environment or calibration process. Correlations intentionally represented by the shared datum-reference block are not assumed independent within that block.

## synthetic-residual-model

For each Monte Carlo trial, the nominal rigid transform is applied to perturbed local coordinates, followed by a global-frame rotation-vector perturbation about the portal origin using Rodrigues' formula and a global translation perturbation. Perturbed portal-global coordinates are subtracted. The scalar output is the maximum Euclidean residual over the complete datum set.

## synthetic-covariance-evidence

Fictional evidence pointer used only to test traceability fields. It does not certify source covariance values, sensitivity coefficients, model assumptions or physical relevance.
