import subprocess
import os
import argparse
import numpy as np
from pathlib import Path

from run_comsol import (
    ROOT, BIN, COMPILER, BATCH, validate_csv
)


JAVA = ROOT / "scripts" / "SurfacePostprocessor.java"
CLASS = JAVA.with_suffix(".class")


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--model", nargs="+", required=True
    )

    args = parser.parse_args()

    subprocess.run(
        [str(COMPILER), str(JAVA)],
        cwd=JAVA.parent,
        check=True,
    )

    if not CLASS.is_file():
        raise FileNotFoundError(CLASS)

    for filename in args.model:

        model = Path(filename).resolve()

        if not model.is_file():
            raise FileNotFoundError(model)

        # Reference time grid from the solved discharge data
        run_id = model.parent.name

        discharge_file = (
                model.parent / f"{run_id}_discharge.csv"
        )

        discharge = np.loadtxt(
            discharge_file,
            delimiter=",",
            comments="%",
            ndmin=2,
        )

        reference_time = discharge[:, 0]

        if len(reference_time) < 2:
            raise ValueError("Insufficient discharge records.")

        if not np.isfinite(reference_time).all():
            raise ValueError("Invalid discharge timestamps.")

        if not np.all(np.diff(reference_time) > 0):
            raise ValueError("Non-increasing discharge timestamps.")

        output = model.parent / "surface_analysis"

        output.mkdir(exist_ok=False)

        env = os.environ.copy()

        env.update({
            "CEI_INPUT_MODEL": str(model),
            "CEI_OUTPUT_DIR": str(output),
        })

        print(f"Postprocessing: {model.name}")

        subprocess.run(
            [
                str(BATCH),
                "-inputfile", str(CLASS),
                "-outputfile",
                str(output / "batch_output.mph"),
                "-nosave",
                "-batchlog",
                str(output / "postprocess.log"),
                "-batchlogout",
            ],
            cwd=output,
            env=env,
            check=True,
        )

        for electrode in ("graphite", "LNMO"):

            for metric in ("min", "max", "average"):

                file = output / (
                    f"{electrode}_surface_{metric}.csv"
                )

                info = validate_csv(file, 2)

                surface = np.loadtxt(
                    file,
                    delimiter=",",
                    comments="%",
                    ndmin=2,
                )

                if info["rows"] != len(reference_time):
                    raise ValueError(
                        f"Unexpected row count: {file}"
                    )

                if not np.allclose(
                        surface[:, 0],
                        reference_time,
                        rtol=0,
                        atol=1e-7,
                ):
                    raise ValueError(
                        f"Time grid mismatch: {file}"
                    )

                print(
                    file.name,
                    info["rows"],
                    "rows validated"
                )

        print(f"Completed: {model.name}")


if __name__ == "__main__":
    main()