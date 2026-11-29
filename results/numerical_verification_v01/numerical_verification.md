# DFN Numerical Verification

## Scope

LNMO/graphite full-cell DFN model at 298.15 K,
0.2 C discharge, without added CEI resistance.

## Verification methodology

Eight simulations isolate main mesh, particle mesh,
maximum time step, and relative solver tolerance.
Comparisons use 301 common stored solution times.

## Acceptance criteria

- Maximum voltage difference < 5 mV
- Energy difference < 0.5%
- Particle surface error < 1% of saturation
- Solid lithium inventory drift < 0.1%

Overall result: **PASS**

## Selected baseline

- Run: DFN-006
- Main mesh: 130 elements
- Particle mesh: 20 radial elements
- Maximum time step: 30 s
- Relative tolerance: 1e-4
- Final voltage: 3.957978 V
- Capacity: 1.097173 mAh
- Energy: 4.990888 mWh

## Figures

![Discharge curves](discharge_comparison.png)

![Voltage convergence](voltage_convergence.png)

![Surface convergence](surface_convergence.png)

![Baseline concentrations](baseline_concentrations.png)

## Limitations

This study establishes engineering-level numerical
agreement within the tested configurations.
It does not establish formal asymptotic convergence
or experimental validation. Reverification is required
for higher C-rates and modified CEI physics.

Fixed-duration capacity is imposed by current and time
and is therefore not an independent convergence metric.

Particle surface extrema and averages are spatial
summary statistics, not pointwise error estimates.