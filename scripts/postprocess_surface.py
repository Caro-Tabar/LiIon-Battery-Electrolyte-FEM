import subprocess
import os
import argparse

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

                if info["rows"] != 301:
                    raise ValueError(
                        f"Unexpected row count: {file}"
                    )

                print(
                    file.name,
                    info["rows"],
                    "rows validated"
                )

        print(f"Completed: {model.name}")


if __name__ == "__main__":
    main()