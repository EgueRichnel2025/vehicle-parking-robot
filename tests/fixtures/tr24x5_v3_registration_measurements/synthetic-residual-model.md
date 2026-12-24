# Synthetic joint covariance model — tests only

This fixture documents only the shape and meaning of the software test data. It is not a real survey, uncertainty budget, instrument specification, covariance study, Monte Carlo result, calibration record or engineering acceptance. Every number in automated tests is invented.

## synthetic-joint-covariance-model

The tests build a zero-mean multivariate-normal perturbation vector in the canonical order: all local point XYZ perturbations (mm), all portal-global point XYZ perturbations (mm), global-frame rotation-vector perturbations (rad), then global-frame translation perturbations (mm). The matrix is a synthetic positive-semidefinite joint covariance with a few deliberately correlated local/global X-coordinate terms.

The nonlinear model applies the nominal rigid transform to perturbed local coordinates, applies a global-frame rotation-vector perturbation about the portal origin using Rodrigues' formula, adds a global translation perturbation, and subtracts perturbed portal-global coordinates. The scalar output is the maximum Euclidean residual over the complete datum set.

## synthetic-covariance-evidence

Fictional evidence pointer used by tests to check that the covariance model has a traceable reference. It does not certify the covariance values or their physical relevance.
