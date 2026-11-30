import argparse
import csv
import hashlib
import json
import math
import os
import subprocess
import time

from pathlib import Path
from datetime import datetime, timezone


ROOT = Path(__file__).resolve().parents[1]

BIN = Path(
    r"C:\Program Files\COMSOL\COMSOL63"
    r"\Multiphysics\bin\win64"
)

BATCH = BIN / "comsolbatch.exe"
COMPILER = BIN / "comsolcompile.exe"

JAVA = ROOT / "scripts" / "ComsolRunner.java"
CLASS = JAVA.with_suffix(".class")

TEMPLATE = (
    ROOT / "templates" / "DFN_Template_v01.mph"
)

EXPORTS = {
    "voltage": 2,
    "discharge": 5,
    "graphite_concentration": 3,
    "LNMO_concentration": 3,
    "electrolyte_minimum": 2,
    "discharge_lastpoint": None,
}


def sha256(path):

    digest = hashlib.sha256()

    with path.open("rb") as f:
        for block in iter(
            lambda: f.read(1024 * 1024), b""
        ):
            digest.update(block)

    return digest.hexdigest()


def validate_csv(path, expected_columns):

    rows = []

    with path.open(
        encoding="utf-8-sig"
    ) as f:

        for line in f:

            line = line.strip()

            if not line or line.startswith("%"):
                continue

            row = next(csv.reader([line]))
            values = [float(x) for x in row]

            if expected_columns is not None:
                if len(values) != expected_columns:
                    raise ValueError(
                        f"Incorrect column count: {path}"
                    )

            if not all(map(math.isfinite, values)):
                raise ValueError(
                    f"Invalid numerical value: {path}"
                )

            rows.append(values)

    if not rows:
        raise ValueError(f"Empty CSV: {path}")

    return {
        "rows": len(rows),
        "columns": len(rows[0]),
        "first_row": rows[0],
        "last_row": rows[-1],
        "sha256": sha256(path),
    }


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--run-id", required=True)
    parser.add_argument("--test", action="store_true")

    parser.add_argument("--mesh", type=int, default=2)
    parser.add_argument("--radial", type=int, default=10)

    parser.add_argument("--dt", type=float, default=60)
    parser.add_argument("--output-dt", type=float, default=60)

    parser.add_argument("--duration", type=float, default=18000)
    parser.add_argument("--rtol", type=float, default=1e-4)

    parser.add_argument("--temperature", type=float, default=298.15)
    parser.add_argument("--crate", type=float, default=0.2)

    parser.add_argument(
        "--template",
        type=Path,
        default=TEMPLATE,
    )

    parser.add_argument(
        "--v-cutoff",
        type=float,
        default=3.5,
    )

    parser.add_argument(
        "--r-cei",
        type=float,
        default=None,
        help="Cathode film resistance in ohm*m^2",
    )

    args = parser.parse_args()

    template = args.template.resolve()

    if not args.run_id.replace("_", "").isalnum():
        raise ValueError("Invalid run ID")

    for path in (BATCH, COMPILER, JAVA, template):
        if not path.is_file():
            raise FileNotFoundError(path)

    parent = (
        "automation_tests" if args.test else "runs"
    )

    output = ROOT / parent / args.run_id

    # Refuse to overwrite ANY existing run
    output.mkdir(parents=True, exist_ok=False)

    metadata_file = output / "run_metadata.json"

    parameters = {
        "mesh_factor": str(args.mesh),
        "N_radial": str(args.radial),
        "dt_max": f"{args.dt}[s]",
        "dt_out": f"{args.output_dt}[s]",
        "t_end": f"{args.duration}[s]",
        "rtol_num": str(args.rtol),
        "T_cell": f"{args.temperature}[K]",
        "C_rate": str(args.crate),
        "V_cutoff": f"{args.v_cutoff}[V]",
    }

    if args.r_cei is not None:

        if not math.isfinite(args.r_cei) or args.r_cei < 0:
            raise ValueError("Invalid CEI resistance.")

        parameters["R_CEI"] = (
            f"{args.r_cei}[ohm*m^2]"
        )

    metadata = {
        "run_id": args.run_id,
        "status": "running",
        "start_utc": datetime.now(timezone.utc).isoformat(),
        "template": str(template),
        "template_sha256": sha256(template),
        "parameters": parameters,
        "expected_mesh_elements": 65 * args.mesh,
    }

    start = time.perf_counter()

    try:

        print("Compiling Java runner...")

        subprocess.run(
            [str(COMPILER), str(JAVA)],
            cwd=JAVA.parent,
            check=True,
        )

        if not CLASS.is_file():
            raise FileNotFoundError(CLASS)

        metadata["java_source_sha256"] = sha256(JAVA)

        env = os.environ.copy()

        env.update({
            "CEI_TEMPLATE": str(template),
            "CEI_OUTPUT_DIR": str(output),
            "CEI_RUN_ID": args.run_id,
        })

        for name, value in parameters.items():
            env[f"CEI_{name}"] = value

        log = output / "solver.log"

        print("Starting COMSOL:", args.run_id)

        subprocess.run(
            [
                str(BATCH),
                "-inputfile", str(CLASS),
                "-outputfile", str(output / "batch_output.mph"),
                "-nosave",
                "-batchlog", str(log),
                "-batchlogout",
            ],
            cwd=output,
            env=env,
            check=True,
        )

        solved = output / f"{args.run_id}.mph"

        if not solved.is_file():
            raise FileNotFoundError(solved)

        metadata["exports"] = {}

        for suffix, columns in EXPORTS.items():

            file = output / f"{args.run_id}_{suffix}.csv"

            metadata["exports"][suffix] = validate_csv(
                file, columns
            )

        metadata["status"] = "completed"
        metadata["model_sha256"] = sha256(solved)

        print("All six exports passed basic validation.")

    except Exception as exc:

        metadata["status"] = "failed"
        metadata["error"] = repr(exc)

        raise

    finally:

        metadata["elapsed_seconds"] = (
            time.perf_counter() - start
        )

        metadata["end_utc"] = (
            datetime.now(timezone.utc).isoformat()
        )

        metadata_file.write_text(
            json.dumps(metadata, indent=2),
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()