import argparse
import csv
import json
import sys
import subprocess

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

CONFIG = ROOT / "configs" / "cei_sweep_v01.csv"

TEMPLATE = (
    ROOT / "templates" / "DFN_CEI_Template_v01.mph"
)

RUNNER = ROOT / "scripts" / "run_comsol.py"

POSTPROCESSOR = (
    ROOT / "scripts" / "postprocess_surface.py"
)


def completed(folder, run_id):

    metadata_file = folder / "run_metadata.json"

    if not metadata_file.is_file():
        return False

    metadata = json.loads(
        metadata_file.read_text(encoding="utf-8")
    )

    if metadata.get("status") != "completed":
        return False

    required = [
        folder / f"{run_id}.mph",
        folder / "solver.log",
    ]

    for suffix in (
        "voltage",
        "discharge",
        "discharge_lastpoint",
        "graphite_concentration",
        "LNMO_concentration",
        "electrolyte_minimum",
    ):

        required.append(
            folder / f"{run_id}_{suffix}.csv"
        )

    for electrode in ("graphite", "LNMO"):

        for metric in ("min", "max", "average"):

            required.append(
                folder / "surface_analysis"
                / f"{electrode}_surface_{metric}.csv"
            )

    return all(
        p.is_file() and p.stat().st_size > 0
        for p in required
    )


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--dry-run",
        action="store_true",
    )

    parser.add_argument(
        "--resume",
        action="store_true",
    )

    args = parser.parse_args()

    with CONFIG.open(
        encoding="utf-8-sig",
        newline="",
    ) as f:

        experiments = list(csv.DictReader(f))

    if not experiments:
        raise ValueError("Empty experiment design.")

    ids = [r["run_id"] for r in experiments]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate run IDs.")

    if not TEMPLATE.is_file():
        raise FileNotFoundError(TEMPLATE)

    for number, experiment in enumerate(
        experiments, start=1
    ):

        run_id = experiment["run_id"]

        folder = ROOT / "runs" / run_id

        model = folder / f"{run_id}.mph"

        print("\n" + "=" * 60)

        print(
            f"Experiment {number}/{len(experiments)}"
        )

        print(f"Run: {run_id}")

        print(f"C-rate: {experiment['C_rate']}")

        print(
            "CEI resistance:",
            experiment["R_CEI_ohm_m2"],
            "ohm*m^2",
        )

        if folder.exists():

            if args.resume and completed(folder, run_id):

                print("Existing completed run. Skipping.")

                continue

            raise FileExistsError(
                f"Existing incomplete or protected run: {folder}"
            )

        command = [
            sys.executable,
            str(RUNNER),

            "--run-id", run_id,
            "--template", str(TEMPLATE),

            "--mesh", experiment["mesh_factor"],
            "--radial", experiment["N_radial"],
            "--rtol", experiment["rtol"],

            "--temperature", experiment["temperature_K"],
            "--crate", experiment["C_rate"],

            "--duration", experiment["duration_s"],
            "--dt", experiment["dt_max_s"],
            "--output-dt", experiment["dt_out_s"],

            "--v-cutoff", experiment["V_cutoff"],
            "--r-cei", experiment["R_CEI_ohm_m2"],
        ]

        if args.dry_run:

            print("Configuration checked.")

            continue

        subprocess.run(
            command,
            cwd=ROOT,
            check=True,
        )

        subprocess.run(
            [
                sys.executable,
                str(POSTPROCESSOR),
                "--model",
                str(model),
            ],
            cwd=ROOT,
            check=True,
        )

        if not completed(folder, run_id):
            raise RuntimeError(
                f"Incomplete experiment: {run_id}"
            )

        print(f"Completed: {run_id}")

    if args.dry_run:

        print("\nDry run completed.")

    else:

        print("\nAll CEI experiments completed.")


if __name__ == "__main__":
    main()