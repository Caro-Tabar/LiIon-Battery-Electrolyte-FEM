# Full-Cell CEI Resistance Sensitivity

## Executive Summary

A literature-informed LNMO/graphite Doyle-Fuller-Newman
battery model was used to quantify the influence of
cathode-electrolyte interphase resistance on full-cell
electrochemical performance.

The investigation includes 42 simulations covering
baseline rate capability, numerical refinement, a
28-run factorial resistance study, and refined
engineering acceptance boundaries.

## 1. Baseline Rate Capability

Discharge rates from 0.1C to 5C were investigated
at 298.15 K.

Increasing the rate to 5C reduced delivered energy
by 5.44% relative to the 0.1C reference.

All baseline simulations reached their predefined
nominal capacity. This does not establish maximum
experimentally accessible capacity.

![Rate capability](rate_capability.png)

![Energy retention](rate_energy_retention.png)

## 2. Electrochemical Transport Limitations

At 5C, the minimum electrolyte concentration
decreased to 723.47 mol/m3, representing a 27.65%
decrease relative to the initial concentration.

The maximum LNMO particle-surface lithiation
reached 96.57%, indicating substantial solid-state
concentration gradients.

![Electrolyte transport](electrolyte_transport.png)

![LNMO surface lithiation](LNMO_surface_lithiation.png)

## 3. CEI Resistance Factorial Study

Four discharge rates and seven area-specific film
resistances were investigated using a full factorial
design.

The resistance range was 0 to 0.1 ohm*m2, defined
relative to electrochemically active particle area.

![CEI voltage polarization](CEI_voltage_capacity.png)

![Energy retention](CEI_energy_heatmap.png)

![Capacity retention](CEI_capacity_heatmap.png)

At 5C, a film resistance of 0.1 ohm*m2 caused:

- 12.24% accessible capacity loss.
- 16.60% delivered energy loss.

Retention is calculated relative to the
zero-resistance simulation at the same discharge rate.

## 4. Engineering Acceptance Boundary

The proposed engineering acceptance criteria are:

- Capacity retention >= 99%.
- Energy retention >= 95%.

Twenty-six of the 28 factorial configurations
satisfied both criteria.

Additional refined simulations narrowed the 5C
acceptance boundary:

| Resistance (ohm*m2) | Capacity retention | Result |
|---|---:|---|
| 0.0100 | 99.499% | Pass |
| 0.0125 | 99.198% | Pass |
| 0.0150 | 98.887% | Fail |

Linear interpolation estimates the acceptance
boundary at approximately 0.0141 ohm*m2.

A conservative resistance target of 0.01 ohm*m2
was selected for subsequent particle-scale modeling.

![Acceptance boundary](CEI_acceptance_boundary.png)

## 5. Material Engineering Targets

For a homogeneous ohmic interphase:

R_CEI = thickness / effective ionic conductivity

The selected resistance target implies a minimum
effective ionic conductivity of 1e-6 S/m for a
10 nm homogeneous interphase.

![Material targets](CEI_material_design_map.png)

These targets provide conditional engineering
requirements rather than experimentally measured
material properties.

## 6. Numerical Verification

Five additional high-rate and nonzero-resistance
refinement comparisons satisfied the predefined
numerical acceptance criteria.

The maximum voltage difference among these
comparisons was below 0.34 mV.

All 42 simulations passed the integrated solid
lithium inventory conservation check.

Discharge performance was evaluated at the earliest
applicable nominal-duration, voltage-cutoff, or
concentration-safeguard endpoint.

Threshold crossings were estimated using linear
interpolation between stored solution points.

See:

- [Simulation manifest](run_manifest.csv)
- [Performance summary](performance_summary.csv)
- [Numerical refinement](refinement_summary.csv)
- [Material targets](CEI_material_targets.csv)

## 7. Scientific Limitations

The full-cell model is literature-informed and
numerically verified for the investigated conditions,
but not experimentally validated.

The CEI is represented as a homogeneous, constant,
area-specific film resistance.

Dynamic CEI growth, spatial heterogeneity, parasitic
reactions and electronic passivation are not yet
represented.

The acceptance criteria are project-defined engineering
targets rather than universal industry standards.

The estimated resistance boundary is interpolated,
not directly simulated. Refined CEI configurations
use the standard-mesh zero-resistance reference.

Numerical refinement was performed for selected
conditions rather than every factorial combination.

Molecular DFT descriptors cannot directly determine
CEI conductivity, thickness or growth kinetics.

## 8. Next Phase

Develop an explicit particle-scale finite element model
to investigate CEI thickness, effective ionic conductivity,
spatial heterogeneity and local lithium transport.

Compare the resulting effective interphase resistance
against the full-cell engineering targets established
in this investigation.