import csv
from pathlib import Path

import matplotlib.pyplot as plt


ROOT_DIR = Path(__file__).parent.parent

DATA_FILE = ROOT_DIR / "results" / "synthetic_experiment_results.csv"
FIGURE_DIR = ROOT_DIR / "results" / "figures"


def load_records():
    records = []

    with DATA_FILE.open("r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            records.append(row)

    return records


def numeric_values(records, column):
    values = []

    for record in records:
        value = record[column]

        if value == "":
            values.append(None)
        else:
            values.append(float(value))

    return values


def create_spread_figure(records):
    event_numbers = [
        int(record["event_number"])
        for record in records
    ]

    spreads = numeric_values(records, "spread")

    plt.figure(figsize=(10, 6))

    plt.plot(
        event_numbers,
        spreads,
        marker="o"
    )

    plt.xlabel("Event Number")
    plt.ylabel("Spread (price units)")
    plt.title("Bid-Ask Spread Across Experiment Events")
    plt.grid(True)

    plt.figtext(
        0.5,
        0.01,
        "Caption: Spread changes after each recorded book event. "
        "Data were generated using a fixed synthetic order sequence "
        "in MicroLOB-Sim.",
        ha="center",
        wrap=True,
        fontsize=9
    )

    plt.tight_layout(rect=[0, 0.06, 1, 1])

    output_file = FIGURE_DIR / "spread_over_events.png"

    plt.savefig(output_file, dpi=300)
    plt.close()

    print("Saved:", output_file)


def create_depth_figure(records):
    event_numbers = [
        int(record["event_number"])
        for record in records
    ]

    bid_depth = [
        int(record["bid_depth"])
        for record in records
    ]

    ask_depth = [
        int(record["ask_depth"])
        for record in records
    ]

    plt.figure(figsize=(10, 6))

    plt.plot(
        event_numbers,
        bid_depth,
        marker="o",
        label="Bid Depth"
    )

    plt.plot(
        event_numbers,
        ask_depth,
        marker="o",
        label="Ask Depth"
    )

    plt.xlabel("Event Number")
    plt.ylabel("Displayed Quantity (units)")
    plt.title("Displayed Bid and Ask Depth Across Events")
    plt.legend()
    plt.grid(True)

    plt.figtext(
        0.5,
        0.01,
        "Caption: Total resting quantity on each side of the book "
        "after each event. Data were generated using a fixed "
        "synthetic order sequence in MicroLOB-Sim.",
        ha="center",
        wrap=True,
        fontsize=9
    )

    plt.tight_layout(rect=[0, 0.06, 1, 1])

    output_file = FIGURE_DIR / "displayed_depth_over_events.png"

    plt.savefig(output_file, dpi=300)
    plt.close()

    print("Saved:", output_file)


def create_volume_figure(records):
    event_numbers = [
        int(record["event_number"])
        for record in records
    ]

    execution_volume = [
        int(record["execution_volume"])
        for record in records
    ]

    plt.figure(figsize=(10, 6))

    plt.step(
        event_numbers,
        execution_volume,
        where="post",
        marker="o"
    )

    plt.xlabel("Event Number")
    plt.ylabel("Cumulative Execution Volume (units)")
    plt.title("Cumulative Execution Volume Across Events")
    plt.grid(True)

    plt.figtext(
        0.5,
        0.01,
        "Caption: Cumulative quantity executed as the synthetic "
        "event sequence is processed. Data were generated using "
        "a fixed synthetic order sequence in MicroLOB-Sim.",
        ha="center",
        wrap=True,
        fontsize=9
    )

    plt.tight_layout(rect=[0, 0.06, 1, 1])

    output_file = FIGURE_DIR / "execution_volume_over_events.png"

    plt.savefig(output_file, dpi=300)
    plt.close()

    print("Saved:", output_file)


def main():
    if not DATA_FILE.exists():
        print("Error: Experiment CSV not found.")
        print(DATA_FILE)
        return

    FIGURE_DIR.mkdir(parents=True, exist_ok=True)

    records = load_records()

    if not records:
        print("Error: CSV contains no records.")
        return

    create_spread_figure(records)
    create_depth_figure(records)
    create_volume_figure(records)

    print("\nAll figures generated successfully.")


if __name__ == "__main__":
    main()