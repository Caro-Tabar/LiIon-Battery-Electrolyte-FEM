import csv
from itertools import product
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "configs" / "cei_sweep_v01.csv"

C_RATES = [0.2, 1, 3, 5]

R_CEI_VALUES = [
    0,
    0.0001,
    0.001,
    0.005,
    0.01,
    0.05,
    0.1,
]


def main():

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    rows = []

    combinations = product(
        C_RATES,
        R_CEI_VALUES,
    )

    for number, (crate, resistance) in enumerate(
        combinations, start=18
    ):

        duration = 3600.0 / crate

        rows.append({
            "run_id": f"DFN_{number:03d}",
            "C_rate": crate,
            "R_CEI_ohm_m2": resistance,
            "mesh_factor": 2,
            "N_radial": 20,
            "rtol": 1e-4,
            "temperature_K": 298.15,
            "V_cutoff": 3.5,
            "duration_s": duration,
            "dt_max_s": min(30, duration / 600),
            "dt_out_s": duration / 300,
        })

    with OUTPUT.open(
        "x",
        newline="",
        encoding="utf-8",
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=list(rows[0]),
        )

        writer.writeheader()
        writer.writerows(rows)

    print(f"Generated {len(rows)} experiments.")
    print(f"Configuration: {OUTPUT}")


if __name__ == "__main__":
    main()