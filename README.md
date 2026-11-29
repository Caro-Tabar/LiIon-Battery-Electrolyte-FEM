# CEI-Scout: Multiscale Battery FEM

## Project Overview

A computational electrochemical modeling framework
investigating cathode-electrolyte interphase (CEI)
transport, resistance, and degradation in high-voltage
LNMO/graphite lithium-ion batteries.

This project extends the CEI-Scout molecular discovery
workflow from DFT and machine learning to continuum-scale
finite element modeling.

## Technologies

- COMSOL Multiphysics 6.3
- Battery Design Module
- Finite Element Method (FEM)
- Doyle-Fuller-Newman (DFN/P2D) model
- Java API
- Python
- Git

## Project Status

- [x] Full-cell DFN model
- [x] Baseline discharge simulation
- [x] Lithium conservation verification
- [x] Preliminary main mesh convergence
- [ ] Automated simulation pipeline
- [ ] Radial mesh convergence
- [ ] Temporal convergence
- [ ] Rate capability analysis
- [ ] Particle-scale CEI modeling
- [ ] CEI growth and degradation
- [ ] Multiscale design optimization
- [ ] 3D particle modeling

## Related Project

[AI-Assisted CEI Materials Discovery](https://github.com/Caro-Tabar/AI-Discovery-CEI-battery)

## Scientific Limitations

Molecular DFT descriptors do not directly determine
continuum CEI conductivity or growth kinetics.
The FEM investigation establishes conditional engineering
performance targets for candidate interphase materials.