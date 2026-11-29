from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SOURCE = ROOT / "runs"
DEST = ROOT / "data" / "numerical_verification_v01"

SUFFIXES = [
    "discharge",
    "graphite_concentration",
    "LNMO_concentration",
    "electrolyte_minimum",
]


def publish_csv(source, destination):

    lines = source.read_text(
        encoding="utf-8-sig"
    ).splitlines()

    headers = [
        line for line in lines
        if line.startswith("%")
    ]

    numerical = [
        line for line in lines
        if line.strip() and not line.startswith("%")
    ]

    if len(numerical) != 301:
        raise ValueError(f"Unexpected row count: {source}")

    # Retain column names and units, remove COMSOL metadata.
    destination.write_text(
        headers[-1] + "\n" + "\n".join(numerical) + "\n",
        encoding="utf-8",
    )


def main():

    DEST.mkdir(parents=True, exist_ok=False)

    count = 0

    for number in range(1, 9):

        run = f"DFN_{number:03d}"

        src = SOURCE / run
        dst = DEST / run

        dst.mkdir()

        for suffix in SUFFIXES:

            filename = f"{run}_{suffix}.csv"

            publish_csv(src / filename, dst / filename)

            count += 1

        surface = dst / "surface_analysis"
        surface.mkdir()

        for electrode in ("graphite", "LNMO"):

            for metric in ("min", "max", "average"):

                filename = f"{electrode}_surface_{metric}.csv"

                publish_csv(
                    src / "surface_analysis" / filename,
                    surface / filename,
                )

                count += 1

    print(f"Published {count} scientific CSV files.")


if __name__ == "__main__":
    main()