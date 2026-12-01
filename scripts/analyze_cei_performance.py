import argparse
from pathlib import Path
from itertools import product

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[1]

CSMAX = {
    "graphite": 30389.0,
    "LNMO": 24358.0,
}

V_CUTOFF = 3.5
Q_TOL = 99.0
E_TOL = 95.0

RATES = [0.2, 1, 3, 5]

RESISTANCES = [
    0, 0.0001, 0.001, 0.005,
    0.01, 0.05, 0.1
]

plt.rcParams.update({
    "font.size": 11,
    "axes.grid": True,
    "grid.alpha": 0.2,
    "savefig.dpi": 300,
})


def configurations():

    rows = []

    def add(number, rate, resistance, study,
            mesh=130, radial=20, rtol=1e-4,
            step_divisor=600):

        duration = 3600 / rate

        rows.append({
            "run": f"DFN_{number:03d}",
            "study": study,
            "C_rate": rate,
            "R_CEI_ohm_m2": resistance,
            "main_elements": mesh,
            "radial_elements": radial,
            "relative_tolerance": rtol,
            "duration_s": duration,
            "dt_max_s": min(30, duration / step_divisor),
            "dt_out_s": duration / 300,
        })

    for number, rate in enumerate(
        [0.1, 0.2, 0.5, 1, 2, 3, 5],
        start=9
    ):
        add(number, rate, 0, "baseline_rate")

    add(16, 5, 0, "rate_refinement", 260, 40)

    add(
        17, 5, 0, "rate_refinement",
        260, 40, 1e-5, 1200
    )

    for number, (rate, resistance) in enumerate(
        product(RATES, RESISTANCES),
        start=18
    ):
        add(number, rate, resistance, "CEI_factorial")

    refined = [
        (46, 5, 0.005),
        (47, 5, 0.1),
        (48, 3, 0.1),
        (49, 5, 0.0125),
        (50, 5, 0.015),
    ]

    for number, rate, resistance in refined:
        add(
            number, rate, resistance,
            "CEI_refinement",
            260, 40, 1e-5, 1200
        )

    return rows


def read_csv(path, columns):

    arr = np.loadtxt(
        path,
        delimiter=",",
        comments="%",
        ndmin=2,
    )

    if arr.shape[1] != columns or len(arr) < 2:
        raise ValueError(f"Invalid dimensions: {path}")

    if not np.isfinite(arr).all():
        raise ValueError(f"Nonfinite values: {path}")

    if not np.all(np.diff(arr[:, 0]) > 0):
        raise ValueError(f"Invalid time grid: {path}")

    if abs(arr[0, 0]) > 1e-7:
        raise ValueError(f"Unexpected initial time: {path}")

    return arr


def load_run(root, run):

    folder = root / run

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
    }

    for electrode in CSMAX:

        for metric in ("min", "max", "average"):

            key = f"{electrode}_surface_{metric}"

            data[key] = read_csv(
                folder / "surface_analysis"
                / f"{key}.csv",
                2,
            )

    time = data["discharge"][:, 0]

    for name, arr in data.items():

        if len(arr) != len(time):
            raise ValueError(
                f"Row mismatch: {run}, {name}"
            )

        if not np.allclose(
            arr[:, 0], time,
            rtol=0, atol=1e-7
        ):
            raise ValueError(
                f"Time mismatch: {run}, {name}"
            )

    for electrode, csmax in CSMAX.items():

        low = data[f"{electrode}_surface_min"][:, 1]
        avg = data[f"{electrode}_surface_average"][:, 1]
        high = data[f"{electrode}_surface_max"][:, 1]

        if (
            np.any(low < -1e-8)
            or np.any(high > csmax + 1e-8)
            or np.any(low > avg + 1e-8)
            or np.any(avg > high + 1e-8)
        ):
            raise ValueError(
                f"Invalid surface concentrations: {run}"
            )

        bulk = data[electrode][:, 1]

        if np.any(bulk < 0) or np.any(bulk > csmax):
            raise ValueError(
                f"Invalid bulk concentration: {run}"
            )

    if np.any(data["electrolyte"][:, 1] <= 0):
        raise ValueError(
            f"Nonpositive electrolyte concentration: {run}"
        )

    return data


def first_crossing(time, margin):

    # Positive margin is physically acceptable.
    indices = np.flatnonzero(margin <= 0)

    if len(indices) == 0:
        return np.inf

    i = indices[0]

    if i == 0:
        return time[0]

    fraction = (
        margin[i - 1]
        / (margin[i - 1] - margin[i])
    )

    return (
        time[i - 1]
        + fraction * (time[i] - time[i - 1])
    )


def trim_at_time(arr, endpoint):

    time = arr[:, 0]

    if endpoint < time[0] or endpoint > time[-1]:
        raise ValueError("Endpoint outside stored solution.")

    trimmed = arr[time <= endpoint].copy()

    if trimmed[-1, 0] < endpoint:

        new_row = np.array([
            np.interp(endpoint, time, arr[:, j])
            for j in range(arr.shape[1])
        ])

        trimmed = np.vstack([trimmed, new_row])

    return trimmed


def effective_endpoint(data, nominal_duration):

    d = data["discharge"]
    t = d[:, 0]

    events = {
        "nominal_duration": nominal_duration,

        "voltage_cutoff": first_crossing(
            t, d[:, 1] - V_CUTOFF
        ),

        "graphite_depletion": first_crossing(
            t,
            data["graphite_surface_min"][:, 1]
            / CSMAX["graphite"] - 0.01,
        ),

        "LNMO_saturation": first_crossing(
            t,
            0.99 - data["LNMO_surface_max"][:, 1]
            / CSMAX["LNMO"],
        ),

        "electrolyte_depletion": first_crossing(
            t,
            data["electrolyte"][:, 1] - 100,
        ),
    }

    reason = min(events, key=events.get)
    endpoint = events[reason]

    if endpoint > t[-1] + 1e-7:
        raise ValueError(
            "Unexpected early termination without "
            "a detected cutoff or safeguard."
        )

    return min(endpoint, t[-1]), reason


def inventory(data):

    return (
        0.549 * 49e-6 * data["graphite"][:, 1]
        + 0.404 * 64e-6 * data["LNMO"][:, 1]
    )


def summarize(config, raw):

    endpoint, reason = effective_endpoint(
        raw, config["duration_s"]
    )

    data = {
        name: trim_at_time(arr, endpoint)
        for name, arr in raw.items()
    }

    d = data["discharge"]

    energy = np.sum(
        0.5 * (d[1:, 1] + d[:-1, 1])
        * np.diff(d[:, 2])
    )

    lithium = inventory(data)

    drift = (
        100 * np.max(np.abs(lithium - lithium[0]))
        / lithium[0]
    )

    if drift >= 0.1:
        raise ValueError(
            f"Lithium conservation failed: {config['run']}"
        )

    row = {
        **config,
        "stored_end_s": raw["discharge"][-1, 0],
        "effective_end_s": endpoint,
        "termination": reason,
        "initial_voltage_V": d[0, 1],
        "final_voltage_V": d[-1, 1],
        "capacity_mAh": d[-1, 2],
        "energy_mWh": energy,
        "mean_power_mW": energy / (endpoint / 3600),
        "min_electrolyte_mol_m3":
            data["electrolyte"][:, 1].min(),
        "graphite_min_theta":
            data["graphite_surface_min"][:, 1].min()
            / CSMAX["graphite"],
        "LNMO_max_theta":
            data["LNMO_surface_max"][:, 1].max()
            / CSMAX["LNMO"],
        "solid_lithium_drift_pct": drift,
    }

    return row, data


def add_retention(summary):

    for i, row in summary.iterrows():

        baseline_study = (
            "baseline_rate"
            if row["study"] in (
                "baseline_rate", "rate_refinement"
            )
            else "CEI_factorial"
        )

        ref = summary.loc[
            (summary["study"] == baseline_study)
            & (summary["R_CEI_ohm_m2"] == 0)
            & (summary["C_rate"] == row["C_rate"])
        ]

        if len(ref) != 1:
            raise ValueError("Invalid reference selection.")

        ref = ref.iloc[0]

        summary.loc[i, "capacity_retention_pct"] = (
            100 * row["capacity_mAh"]
            / ref["capacity_mAh"]
        )

        summary.loc[i, "energy_retention_pct"] = (
            100 * row["energy_mWh"]
            / ref["energy_mWh"]
        )

    summary["passed"] = (
        (summary["capacity_retention_pct"] >= Q_TOL)
        & (summary["energy_retention_pct"] >= E_TOL)
    )

    return summary


def compare_refinement(summary, runs):

    pairs = [
        ("DFN_015", "DFN_016"),
        ("DFN_016", "DFN_017"),
        ("DFN_042", "DFN_046"),
        ("DFN_045", "DFN_047"),
        ("DFN_038", "DFN_048"),
    ]

    rows = []

    indexed = summary.set_index("run")

    for name_a, name_b in pairs:

        a = runs[name_a]
        b = runs[name_b]

        sa = indexed.loc[name_a]
        sb = indexed.loc[name_b]

        end = min(
            sa.effective_end_s,
            sb.effective_end_s,
        )

        dt = sa.dt_out_s

        time = np.arange(0, end + 1e-9, dt)
        time = time[time <= end]

        def difference(key):

            xa = np.interp(
                time, a[key][:, 0], a[key][:, 1]
            )

            xb = np.interp(
                time, b[key][:, 0], b[key][:, 1]
            )

            return np.max(np.abs(xa - xb))

        row = {
            "run_a": name_a,
            "run_b": name_b,
            "max_voltage_error_mV":
                1000 * difference("discharge"),
            "energy_error_pct":
                100 * abs(
                    sa.energy_mWh - sb.energy_mWh
                ) / sb.energy_mWh,
            "capacity_error_pct":
                100 * abs(
                    sa.capacity_mAh - sb.capacity_mAh
                ) / sb.capacity_mAh,
            "termination_consistent":
                sa.termination == sb.termination,
        }

        for electrode, csmax in CSMAX.items():

            errors = [
                difference(
                    f"{electrode}_surface_{metric}"
                )
                for metric in ("min", "max", "average")
            ]

            row[f"{electrode}_surface_error_pct"] = (
                100 * max(errors) / csmax
            )

        row["passed"] = (
            row["max_voltage_error_mV"] < 5
            and row["energy_error_pct"] < 0.5
            and row["graphite_surface_error_pct"] < 1
            and row["LNMO_surface_error_pct"] < 1
            and row["termination_consistent"]
        )

        rows.append(row)

    return pd.DataFrame(rows)


def save(fig, output, filename):

    fig.tight_layout()
    fig.savefig(output / filename)
    plt.close(fig)


def make_figures(summary, runs, output):

    baseline = summary.loc[
        summary["study"] == "baseline_rate"
    ].sort_values("C_rate")

    factorial = summary.loc[
        summary["study"] == "CEI_factorial"
    ]

    # Figure 1: Baseline rate capability

    fig, ax = plt.subplots(figsize=(8, 5))

    for row in baseline.itertuples():

        d = runs[row.run]["discharge"]

        ax.plot(
            d[:, 2], d[:, 1],
            label=f"{row.C_rate:g}C"
        )

    ax.set(
        xlabel="Capacity (mAh)",
        ylabel="Cell voltage (V)",
        title="LNMO/graphite rate capability",
    )

    ax.legend()

    save(fig, output, "rate_capability.png")

    # Figure 2: Rate-dependent energy retention

    fig, ax = plt.subplots(figsize=(7, 4.5))

    ax.plot(
        baseline["C_rate"],
        100 * baseline["energy_mWh"]
        / baseline.iloc[0]["energy_mWh"],
        marker="o",
    )

    ax.set(
        xlabel="Discharge rate (C)",
        ylabel="Energy retention relative to 0.1C (%)",
        title="Baseline rate-dependent energy loss",
    )

    save(fig, output, "rate_energy_retention.png")

    # Figure 3: Electrolyte depletion

    fig, ax = plt.subplots(figsize=(8, 5))

    for row in baseline.itertuples():

        d = runs[row.run]["discharge"]
        e = runs[row.run]["electrolyte"]

        ax.plot(
            d[:, 2], e[:, 1],
            label=f"{row.C_rate:g}C"
        )

    ax.set(
        xlabel="Capacity (mAh)",
        ylabel="Minimum electrolyte concentration (mol/m³)",
        title="Electrolyte transport limitations",
    )

    ax.legend()

    save(fig, output, "electrolyte_transport.png")

    # Figure 4: Maximum LNMO surface lithiation

    fig, ax = plt.subplots(figsize=(8, 5))

    for row in baseline.itertuples():

        d = runs[row.run]["discharge"]

        surface = runs[row.run]["LNMO_surface_max"]

        ax.plot(
            d[:, 2],
            100 * surface[:, 1] / CSMAX["LNMO"],
            label=f"{row.C_rate:g}C",
        )

    ax.axhline(
        99, linestyle="--",
        label="Numerical safeguard"
    )

    ax.set(
        xlabel="Capacity (mAh)",
        ylabel="Maximum LNMO surface lithiation (%)",
        title="Solid-state transport limitations",
    )

    ax.legend()

    save(fig, output, "LNMO_surface_lithiation.png")

    # Figure 5: CEI polarization at all four rates

    fig, axes = plt.subplots(
        2, 2, figsize=(12, 9),
        sharex=True, sharey=True,
    )

    for ax, rate in zip(axes.flat, RATES):

        subset = factorial.loc[
            factorial["C_rate"] == rate
        ].sort_values("R_CEI_ohm_m2")

        for row in subset.itertuples():

            d = runs[row.run]["discharge"]

            ax.plot(
                d[:, 2], d[:, 1],
                label=f"{row.R_CEI_ohm_m2:g}",
            )

        ax.axhline(
            V_CUTOFF, linestyle="--"
        )

        ax.set(
            title=f"{rate:g}C",
            xlabel="Capacity (mAh)",
            ylabel="Voltage (V)",
        )

    axes.flat[0].legend(
        title="Film R (Ω·m²)",
        fontsize=8,
    )

    fig.suptitle("CEI-induced voltage polarization")

    save(fig, output, "CEI_voltage_capacity.png")

    # Figures 6 and 7: Performance heatmaps

    for metric, title, filename in [
        (
            "energy_retention_pct",
            "Energy retention (%)",
            "CEI_energy_heatmap.png",
        ),
        (
            "capacity_retention_pct",
            "Capacity retention (%)",
            "CEI_capacity_heatmap.png",
        ),
    ]:

        matrix = factorial.pivot(
            index="R_CEI_ohm_m2",
            columns="C_rate",
            values=metric,
        ).sort_index()

        fig, ax = plt.subplots(figsize=(7, 6))

        image = ax.imshow(
            matrix.values,
            aspect="auto",
            cmap="viridis",
            vmin=80,
            vmax=100,
        )

        for i in range(matrix.shape[0]):
            for j in range(matrix.shape[1]):

                value = matrix.iloc[i, j]

                ax.text(
                    j, i, f"{value:.2f}",
                    ha="center", va="center",
                    color="white" if value < 90 else "black",
                )

        ax.set_xticks(range(len(matrix.columns)))
        ax.set_xticklabels([
            f"{x:g}C" for x in matrix.columns
        ])

        ax.set_yticks(range(len(matrix.index)))
        ax.set_yticklabels([
            f"{x:g}" for x in matrix.index
        ])

        ax.set(
            xlabel="Discharge rate",
            ylabel="CEI resistance (Ω·m²)",
            title=title,
        )

        fig.colorbar(image, ax=ax)

        save(fig, output, filename)

    # Figure 8: Refined acceptance boundary at 5C

    subset = summary.loc[
        (summary["C_rate"] == 5)
        & summary["study"].isin([
            "CEI_factorial", "CEI_refinement"
        ])
        & (summary["R_CEI_ohm_m2"] <= 0.05)
    ].sort_values([
        "R_CEI_ohm_m2", "main_elements"
    ]).drop_duplicates(
        "R_CEI_ohm_m2", keep="last"
    )

    fig, ax = plt.subplots(figsize=(8, 5))

    ax.plot(
        subset["R_CEI_ohm_m2"],
        subset["capacity_retention_pct"],
        marker="o",
        label="Capacity retention",
    )

    ax.plot(
        subset["R_CEI_ohm_m2"],
        subset["energy_retention_pct"],
        marker="s",
        label="Energy retention",
    )

    ax.axhline(99, linestyle="--",
               label="Capacity target")

    ax.axhline(95, linestyle=":",
               label="Energy target")

    ax.axvspan(0.0125, 0.015, alpha=0.15,
               label="Tested boundary interval")

    ax.set(
        xlabel="CEI resistance (Ω·m²)",
        ylabel="Performance retention (%)",
        title="5C CEI engineering acceptance boundary",
    )

    ax.legend(fontsize=9)

    save(fig, output, "CEI_acceptance_boundary.png")

    # Figure 9: Conductivity-thickness design map

    thickness = np.logspace(0, 2, 200)

    fig, ax = plt.subplots(figsize=(8, 5))

    for resistance, label in [
        (0.01, "Conservative design target"),
        (0.0125, "Largest tested passing resistance"),
        (0.015, "Tested failing resistance at 5C"),
    ]:

        ax.loglog(
            thickness,
            thickness * 1e-9 / resistance,
            label=label,
        )

    ax.set(
        xlabel="CEI thickness (nm)",
        ylabel="Effective ionic conductivity (S/m)",
        title="CEI conductivity–thickness design map",
    )

    ax.legend(fontsize=9)

    save(fig, output, "CEI_material_design_map.png")


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--input-dir", type=Path,
        default=ROOT / "runs",
    )

    parser.add_argument(
        "--output-dir", type=Path,
        default=ROOT / "results" / "CEI_performance_v01",
    )

    args = parser.parse_args()

    configs = configurations()

    rows = []
    runs = {}

    for config in configs:

        run = config["run"]

        raw = load_run(args.input_dir, run)

        row, data = summarize(config, raw)

        rows.append(row)
        runs[run] = data

        print(f"Validated: {run}")

    summary = add_retention(pd.DataFrame(rows))

    refinement = compare_refinement(summary, runs)

    factorial = summary.loc[
        summary["study"] == "CEI_factorial"
    ]

    output = args.output_dir.resolve()

    output.mkdir(parents=True, exist_ok=False)

    pd.DataFrame(configs).to_csv(
        output / "run_manifest.csv",
        index=False,
    )

    summary.to_csv(
        output / "performance_summary.csv",
        index=False,
    )

    refinement.to_csv(
        output / "refinement_summary.csv",
        index=False,
    )

    for metric in (
        "capacity_retention_pct",
        "energy_retention_pct",
        "passed",
        "termination",
    ):

        factorial.pivot(
            index="R_CEI_ohm_m2",
            columns="C_rate",
            values=metric,
        ).to_csv(output / f"{metric}_matrix.csv")

    design = pd.DataFrame({
        "thickness_nm": [1, 5, 10, 20, 50, 100],
    })

    design["conservative_conductivity_S_m"] = (
        design["thickness_nm"] * 1e-9 / 0.01
    )

    design["tested_passing_conductivity_S_m"] = (
        design["thickness_nm"] * 1e-9 / 0.0125
    )

    design.to_csv(
        output / "CEI_material_targets.csv",
        index=False,
    )

    make_figures(summary, runs, output)

    print("\nTotal validated simulations:", len(summary))

    print(
        "Factorial configurations passed:",
        factorial["passed"].sum(),
        "/", len(factorial),
    )

    print(
        "All refinement comparisons passed:",
        refinement["passed"].all(),
    )

    print("\nRefinement summary:")

    print(refinement.to_string(index=False))

    print("\nResults saved to:", output)


if __name__ == "__main__":
    main()