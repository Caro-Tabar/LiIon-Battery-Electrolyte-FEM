import csv
import sys
import subprocess
import argparse

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

CONFIG = ROOT / "configs" / "rate_sweep_v01.csv"

TEMPLATE = (
    ROOT / "templates" / "DFN_Rate_Template_v01.mph"
)

RUNNER = ROOT / "scripts" / "run_comsol.py"

POSTPROCESSOR = (
    ROOT / "scripts" / "postprocess_surface.py"
)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--dry-run",
        action="store_true",
    )

    args = parser.parse_args()

    with CONFIG.open(
        encoding="utf-8-sig",
        newline="",
    ) as f:

        experiments = list(csv.DictReader(f))

    if not experiments:
        raise ValueError("Empty experiment configuration.")

    run_ids = [r["run_id"] for r in experiments]

    if len(run_ids) != len(set(run_ids)):
        raise ValueError("Duplicate run IDs.")

    # Check all directories before starting any simulations.
    for run_id in run_ids:

        folder = ROOT / "runs" / run_id

        if folder.exists():
            raise FileExistsError(folder)

    if not TEMPLATE.is_file():
        raise FileNotFoundError(TEMPLATE)

    for experiment in experiments:

        run_id = experiment["run_id"]
        crate = float(experiment["C_rate"])

        if crate <= 0:
            raise ValueError("C-rate must be positive.")

        # Nominal discharge duration
        duration = 3600.0 / crate

        # Target 300 output intervals per nominal discharge
        dt_out = duration / 300

        # At least 600 maximum-size internal steps
        # over the nominal discharge duration
        dt_max = min(30.0, duration / 600)

        model = ROOT / "runs" / run_id / f"{run_id}.mph"

        command = [
            sys.executable,
            str(RUNNER),

            "--run-id", run_id,

            "--template", str(TEMPLATE),

            "--mesh", experiment["mesh_factor"],

            "--radial", experiment["N_radial"],

            "--rtol", experiment["rtol"],

            "--temperature", experiment["temperature_K"],

            "--crate", str(crate),

            "--duration", str(duration),

            "--dt", str(dt_max),

            "--output-dt", str(dt_out),

            "--v-cutoff", experiment["V_cutoff"],
        ]

        print("\n" + "=" * 60)

        print(f"Experiment: {run_id}")
        print(f"C-rate: {crate}")
        print(f"Duration: {duration:g} s")
        print(f"Maximum step: {dt_max:g} s")
        print(f"Output interval: {dt_out:g} s")

        if args.dry_run:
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

        print(f"Completed: {run_id}")

    if args.dry_run:
        print("\nDry run completed. No simulations executed.")
    else:
        print("\nAll rate experiments completed.")


if __name__ == "__main__":
    main()