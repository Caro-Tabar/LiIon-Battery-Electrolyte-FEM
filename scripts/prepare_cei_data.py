from pathlib import Path

from analyze_cei_performance import (
    configurations,
    load_run,
)


ROOT = Path(__file__).resolve().parents[1]

SOURCE = ROOT / "runs"
DEST = ROOT / "data" / "CEI_performance_v01"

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

    if not headers or len(numerical) < 2:
        raise ValueError(f"Invalid source CSV: {source}")

    with destination.open(
        "x", encoding="utf-8"
    ) as f:

        f.write(
            headers[-1] + "\n"
            + "\n".join(numerical) + "\n"
        )


def main():

    configs = configurations()

    # Validate original datasets before publication.
    for config in configs:
        load_run(SOURCE, config["run"])

    DEST.mkdir(parents=True, exist_ok=False)

    count = 0

    for config in configs:

        run = config["run"]

        src = SOURCE / run
        dst = DEST / run

        dst.mkdir()

        for suffix in SUFFIXES:

            filename = f"{run}_{suffix}.csv"

            publish_csv(
                src / filename,
                dst / filename,
            )

            count += 1

        surface = dst / "surface_analysis"
        surface.mkdir()

        for electrode in ("graphite", "LNMO"):

            for metric in ("min", "max", "average"):

                filename = (
                    f"{electrode}_surface_{metric}.csv"
                )

                publish_csv(
                    src / "surface_analysis" / filename,
                    surface / filename,
                )

                count += 1

        # Validate published dataset.
        load_run(DEST, run)

    print(f"Published {count} scientific CSV files.")


if __name__ == "__main__":
    main()