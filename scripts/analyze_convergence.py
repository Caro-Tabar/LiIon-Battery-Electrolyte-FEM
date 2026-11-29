import numpy as np
import pandas as pd
import argparse
import matplotlib.pyplot as plt

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "data" / "numerical_verification_v01"
OUT = ROOT / "results" / "numerical_verification_v01"

# Numerical configurations:
# run, main elements, radial elements, dt_max, rtol
CONFIGS = [
    ("DFN_001", 65, 10, 60, 1e-4),
    ("DFN_002", 130, 10, 60, 1e-4),
    ("DFN_003", 260, 10, 60, 1e-4),
    ("DFN_004", 130, 20, 60, 1e-4),
    ("DFN_005", 130, 40, 60, 1e-4),
    ("DFN_006", 130, 20, 30, 1e-4),
    ("DFN_007", 130, 20, 15, 1e-4),
    ("DFN_008", 130, 20, 30, 1e-5),
]

PAIRS = [
    ("Main mesh", "DFN_001", "DFN_002"),
    ("Main mesh", "DFN_002", "DFN_003"),
    ("Radial mesh", "DFN_002", "DFN_004"),
    ("Radial mesh", "DFN_004", "DFN_005"),
    ("Time step", "DFN_004", "DFN_006"),
    ("Time step", "DFN_006", "DFN_007"),
    ("Tolerance", "DFN_006", "DFN_008"),
]

CSMAX = {
    "graphite": 30389.0,
    "LNMO": 24358.0,
}

VOLTAGE_TOL_MV = 5.0
ENERGY_TOL_PCT = 0.5
SURFACE_TOL_PCT = 1.0
MASS_TOL_PCT = 0.1

EXPECTED_TIME = np.arange(0, 18001, 60)

plt.rcParams.update({
    "font.size": 11,
    "axes.grid": True,
    "grid.alpha": 0.2,
    "figure.dpi": 150,
    "savefig.dpi": 300,
})


def read_csv(path, columns):

    arr = np.loadtxt(
        path,
        delimiter=",",
        comments="%",
        ndmin=2,
    )

    if arr.shape != (301, columns):
        raise ValueError(
            f"Unexpected dimensions: {path}: {arr.shape}"
        )

    if not np.isfinite(arr).all():
        raise ValueError(f"Invalid numerical data: {path}")

    if not np.array_equal(arr[:, 0], EXPECTED_TIME):
        raise ValueError(f"Unexpected time grid: {path}")

    return arr


def load_run(run):

    folder = RUNS / run

    data = {
        "discharge": read_csv(
            folder / f"{run}_discharge.csv", 5
        ),
        "graphite": read_csv(
            folder / f"{run}_graphite_concentration.csv", 3
        ),
        "LNMO": read_csv(
            folder / f"{run}_LNMO_concentration.csv", 3
        ),
        "electrolyte": read_csv(
            folder / f"{run}_electrolyte_minimum.csv", 2
        ),
        "surface": {},
    }

    for electrode in CSMAX:

        data["surface"][electrode] = {}

        for metric in ("min", "max", "average"):

            path = (
                folder / "surface_analysis"
                / f"{electrode}_surface_{metric}.csv"
            )

            data["surface"][electrode][metric] = (
                read_csv(path, 2)[:, 1]
            )

        s = data["surface"][electrode]

        if (
            np.any(s["min"] < 0)
            or np.any(s["max"] > CSMAX[electrode])
            or np.any(s["min"] > s["average"] + 1e-8)
            or np.any(s["average"] > s["max"] + 1e-8)
        ):
            raise ValueError(
                f"Invalid surface concentrations: {run}"
            )

    return data


def energy(data):

    d = data["discharge"]

    # Trapezoidal integration of voltage against capacity
    return np.sum(
        0.5 * (d[1:, 1] + d[:-1, 1])
        * np.diff(d[:, 2])
    )


def lithium_inventory(data):

    # Solid lithium inventory per unit cell area, mol/m²
    graphite = 0.549 * 49e-6 * data["graphite"][:, 1]
    lnmo = 0.404 * 64e-6 * data["LNMO"][:, 1]

    return graphite + lnmo


def conservation_error(data):

    inventory = lithium_inventory(data)

    return (
        100 * np.max(np.abs(inventory - inventory[0]))
        / inventory[0]
    )


def performance(run, data):

    d = data["discharge"]

    return {
        "run": run,
        "initial_voltage_V": d[0, 1],
        "final_voltage_V": d[-1, 1],
        "capacity_mAh": d[-1, 2],
        "energy_mWh": energy(data),
        "duration_s": d[-1, 0],
        "minimum_electrolyte_mol_m3": (
            data["electrolyte"][:, 1].min()
        ),
        "lithium_drift_pct": conservation_error(data),
    }


def compare(study, name_a, name_b, runs):

    a, b = runs[name_a], runs[name_b]

    dv = 1000 * (
        a["discharge"][:, 1] - b["discharge"][:, 1]
    )

    ea, eb = energy(a), energy(b)

    row = {
        "study": study,
        "run_a": name_a,
        "run_b": name_b,
        "max_voltage_error_mV": np.max(np.abs(dv)),
        "voltage_rmse_mV": np.sqrt(np.mean(dv**2)),
        "energy_error_pct": 100 * abs(ea - eb) / abs(eb),
        "max_lithium_drift_pct": max(
            conservation_error(a),
            conservation_error(b),
        ),
        "max_electrolyte_error_mol_m3": np.max(
            np.abs(
                a["electrolyte"][:, 1]
                - b["electrolyte"][:, 1]
            )
        ),
    }

    for electrode, csmax in CSMAX.items():

        errors = []

        for metric in ("min", "max", "average"):

            error = np.max(np.abs(
                a["surface"][electrode][metric]
                - b["surface"][electrode][metric]
            ))

            row[f"{electrode}_{metric}_error_mol_m3"] = error

            errors.append(error)

        row[f"{electrode}_surface_error_pct"] = (
            100 * max(errors) / csmax
        )

    row["passed"] = (
        row["max_voltage_error_mV"] < VOLTAGE_TOL_MV
        and row["energy_error_pct"] < ENERGY_TOL_PCT
        and row["max_lithium_drift_pct"] < MASS_TOL_PCT
        and row["graphite_surface_error_pct"] < SURFACE_TOL_PCT
        and row["LNMO_surface_error_pct"] < SURFACE_TOL_PCT
    )

    return row


def save_figure(fig, filename):

    fig.tight_layout()
    fig.savefig(OUT / filename)
    plt.close(fig)


def make_figures(runs, comparisons):

    # Figure 1: All discharge curves
    fig, ax = plt.subplots(figsize=(8, 5))

    for run, data in runs.items():

        d = data["discharge"]

        ax.plot(d[:, 0] / 3600, d[:, 1], label=run)

    ax.set(
        xlabel="Discharge time (h)",
        ylabel="Cell voltage (V)",
        title="DFN discharge curves across numerical configurations",
    )

    ax.legend(fontsize=8, ncol=2)

    save_figure(fig, "discharge_comparison.png")

    labels = [
        f"{r.run_a[-3:]} vs {r.run_b[-3:]}"
        for r in comparisons.itertuples()
    ]

    x = np.arange(len(labels))

    # Figure 2: Maximum voltage differences
    fig, ax = plt.subplots(figsize=(9, 5))

    ax.bar(x, comparisons["max_voltage_error_mV"])

    ax.axhline(
        VOLTAGE_TOL_MV,
        linestyle="--",
        label="Acceptance criterion",
    )

    ax.set(
        ylabel="Maximum voltage difference (mV)",
        title="Numerical convergence: terminal voltage",
        yscale="log",
    )

    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=30)
    ax.legend()

    save_figure(fig, "voltage_convergence.png")

    # Figure 3: Particle-surface concentration errors
    fig, ax = plt.subplots(figsize=(9, 5))

    ax.bar(
        x - 0.18,
        comparisons["graphite_surface_error_pct"],
        width=0.36,
        label="Graphite",
    )

    ax.bar(
        x + 0.18,
        comparisons["LNMO_surface_error_pct"],
        width=0.36,
        label="LNMO",
    )

    ax.axhline(
        SURFACE_TOL_PCT,
        linestyle="--",
        label="Acceptance criterion",
    )

    ax.set(
        ylabel="Maximum surface error (% of saturation)",
        title="Numerical convergence: particle-surface concentration",
        yscale="log",
    )

    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=30)
    ax.legend()

    save_figure(fig, "surface_convergence.png")

    # Figure 4: Selected baseline concentration evolution
    baseline = runs["DFN_006"]

    fig, axes = plt.subplots(
        1, 2, figsize=(11, 4.5), sharex=True
    )

    for ax, electrode in zip(axes, CSMAX):

        t = EXPECTED_TIME / 3600
        s = baseline["surface"][electrode]

        ax.plot(
            t,
            baseline[electrode][:, 1],
            label="Particle average",
        )

        ax.plot(
            t,
            s["average"],
            linestyle="--",
            label="Mean particle surface",
        )

        ax.fill_between(
            t,
            s["min"],
            s["max"],
            alpha=0.2,
            label="Surface spatial range",
        )

        ax.set(
            xlabel="Discharge time (h)",
            ylabel="Lithium concentration (mol/m³)",
            title=electrode,
        )

        ax.legend(fontsize=8)

    save_figure(fig, "baseline_concentrations.png")


def write_report(comparisons, summary):

    passed = bool(comparisons["passed"].all())

    baseline = summary.loc[
        summary["run"] == "DFN_006"
    ].iloc[0]

    report = [
        "# DFN Numerical Verification",
        "",
        "## Scope",
        "",
        "LNMO/graphite full-cell DFN model at 298.15 K,",
        "0.2 C discharge, without added CEI resistance.",
        "",
        "## Verification methodology",
        "",
        "Eight simulations isolate main mesh, particle mesh,",
        "maximum time step, and relative solver tolerance.",
        "Comparisons use 301 common stored solution times.",
        "",
        "## Acceptance criteria",
        "",
        "- Maximum voltage difference < 5 mV",
        "- Energy difference < 0.5%",
        "- Particle surface error < 1% of saturation",
        "- Solid lithium inventory drift < 0.1%",
        "",
        f"Overall result: **{'PASS' if passed else 'FAIL'}**",
        "",
        "## Selected baseline",
        "",
        "- Run: DFN-006",
        "- Main mesh: 130 elements",
        "- Particle mesh: 20 radial elements",
        "- Maximum time step: 30 s",
        "- Relative tolerance: 1e-4",
        f"- Final voltage: {baseline.final_voltage_V:.6f} V",
        f"- Capacity: {baseline.capacity_mAh:.6f} mAh",
        f"- Energy: {baseline.energy_mWh:.6f} mWh",
        "",
        "## Figures",
        "",
        "![Discharge curves](discharge_comparison.png)",
        "",
        "![Voltage convergence](voltage_convergence.png)",
        "",
        "![Surface convergence](surface_convergence.png)",
        "",
        "![Baseline concentrations](baseline_concentrations.png)",
        "",
        "## Limitations",
        "",
        "This study establishes engineering-level numerical",
        "agreement within the tested configurations.",
        "It does not establish formal asymptotic convergence",
        "or experimental validation. Reverification is required",
        "for higher C-rates and modified CEI physics.",
        "",
        "Fixed-duration capacity is imposed by current and time",
        "and is therefore not an independent convergence metric.",
        "",
        "Particle surface extrema and averages are spatial",
        "summary statistics, not pointwise error estimates.",
    ]

    (OUT / "numerical_verification.md").write_text(
        "\n".join(report),
        encoding="utf-8",
    )


def main():
    global RUNS, OUT

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--input-dir",
        type=Path,
        default=RUNS,
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=OUT,
    )

    args = parser.parse_args()

    RUNS = args.input_dir.resolve()
    OUT = args.output_dir.resolve()

    runs = {
        config[0]: load_run(config[0])
        for config in CONFIGS
    }

    manifest = pd.DataFrame(
        CONFIGS,
        columns=[
            "run",
            "main_elements",
            "radial_elements",
            "dt_max_s",
            "relative_tolerance",
        ],
    )

    manifest["particle_element_order"] = 2
    manifest["temperature_K"] = 298.15
    manifest["C_rate"] = 0.2
    manifest["duration_s"] = 18000
    manifest["output_interval_s"] = 60
    manifest["added_CEI_resistance"] = False

    summary = pd.DataFrame([
        performance(run, data)
        for run, data in runs.items()
    ])

    comparisons = pd.DataFrame([
        compare(study, a, b, runs)
        for study, a, b in PAIRS
    ])

    # Preserve earlier reports
    OUT.mkdir(parents=True, exist_ok=False)

    manifest.to_csv(
        OUT / "run_manifest.csv", index=False
    )

    summary.to_csv(
        OUT / "performance_summary.csv", index=False
    )

    comparisons.to_csv(
        OUT / "convergence_summary.csv", index=False
    )

    make_figures(runs, comparisons)
    write_report(comparisons, summary)

    print(comparisons.to_string(index=False))
    print("\nAll comparisons passed:",
          comparisons["passed"].all())

    print("\nResults saved to:", OUT)


if __name__ == "__main__":
    main()