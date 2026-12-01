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

## Full-Cell Rate Capability and CEI Sensitivity

The project includes 50 production FEM simulations
covering numerical verification, discharge rate
capability, and cathode interphase resistance.

A 28-run factorial experiment investigated the
interaction between discharge rate and CEI resistance.

### Key Findings

- At 5C, a CEI resistance of 0.1 ohm*m2 reduced
  accessible capacity by 12.24% and energy by 16.60%.
- The largest tested passing resistance at 5C was
  0.0125 ohm*m2 under the selected engineering criteria.
- A conservative CEI resistance target of 0.01 ohm*m2
  was established for subsequent particle-scale modeling.
- For a homogeneous 10 nm interphase, this corresponds
  to an effective ionic conductivity of at least 1e-6 S/m.

![CEI energy retention](results/CEI_performance_v01/CEI_energy_heatmap.png)

![CEI design boundary](results/CEI_performance_v01/CEI_acceptance_boundary.png)

[Full CEI performance report](results/CEI_performance_v01/CEI_performance_report.md)

### Reproducing the CEI Analysis

Run:

`python scripts/analyze_cei_performance.py --input-dir data/CEI_performance_v01 --output-dir results/reproduced_CEI_performance`

The numerical dataset and analysis workflow are
distributed independently of the COMSOL model files.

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
- [x] Rate capability analysis
- [x] CEI resistance sensitivity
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