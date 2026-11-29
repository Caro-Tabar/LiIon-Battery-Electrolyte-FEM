# CEI-Scout: Multiscale Battery FEM

## Project Overview

A computational electrochemical modeling framework investigating cathode-electrolyte interphase (CEI) transport, resistance, and degradation in high-voltage LNMO/graphite lithium-ion batteries.

This project extends the CEI-Scout molecular discovery workflow from DFT and machine learning to continuum-scale finite element modeling.

## Technologies

- COMSOL Multiphysics 6.3
- Battery Design Module
- Finite Element Method (FEM)
- Doyle-Fuller-Newman (DFN/P2D) model
- COMSOL Java API
- Python, NumPy, Pandas and Matplotlib
- Git and GitHub

## Current Results

A literature-informed LNMO/graphite full-cell model was developed and numerically verified through eight controlled simulations.

| Numerical parameter | Selected configuration |
|---|---|
| Main geometry mesh | 130 elements |
| Particle radial mesh | 20 elements |
| Maximum time step | 30 s |
| Relative solver tolerance | 1e-4 |
| Time-dependent degrees of freedom | 6,486 |

All seven refinement comparisons satisfied the predefined voltage, energy, solid lithium conservation and particle-surface concentration criteria.

The selected baseline model predicts a delivered capacity of 1.09717 mAh and discharge energy of 4.99089 mWh at C/5 and 298.15 K over five hours.

## Numerical Verification

![Numerical convergence](results/numerical_verification_v01/voltage_convergence.png)

[Full numerical verification report](results/numerical_verification_v01/numerical_verification.md)

The simulation workflow integrates native COMSOL Java automation, Python orchestration, automated postprocessing, numerical validation and version-controlled scientific analysis.

## Reproducing the Numerical Analysis

Install the Python dependencies:

`python -m pip install -r requirements.txt`

Regenerate the numerical summaries and figures using the published scientific dataset:

`python scripts/analyze_convergence.py --output-dir results/reproduced_verification`

COMSOL is not required to reproduce the numerical analysis. Recomputing the original FEM solutions requires a licensed COMSOL installation and the corresponding MPH model template, which is not currently distributed with this repository.

## Project Status

- [x] Full-cell DFN model
- [x] Baseline discharge simulation
- [x] Solid lithium conservation verification
- [x] Main geometry mesh convergence
- [x] Automated simulation pipeline
- [x] Radial mesh convergence
- [x] Temporal convergence
- [x] Solver tolerance verification
- [x] Automated particle-surface postprocessing
- [x] Reproducible numerical analysis
- [ ] Rate capability analysis
- [ ] CEI resistance sensitivity
- [ ] Particle-scale CEI modeling
- [ ] CEI growth and degradation
- [ ] Multiscale design optimization
- [ ] 3D particle modeling

## Related Project

[AI-Assisted CEI Materials Discovery](https://github.com/Caro-Tabar/AI-Discovery-CEI-battery)

## Scientific Limitations

The current model is literature-informed and numerically verified, but not experimentally validated.

The convergence study establishes numerical agreement within the tested baseline operating conditions rather than formal asymptotic convergence. Additional verification is required for higher discharge rates and modified CEI physics.

Molecular DFT descriptors do not directly determine continuum CEI conductivity or growth kinetics. The FEM investigation establishes conditional engineering performance targets for candidate interphase materials.