import csv
import hashlib
import json
import platform
import subprocess
from pathlib import Path


ROOT_DIR = Path(__file__).parent.parent

DATA_FILE = ROOT_DIR / "results" / "synthetic_experiment_results.csv"
MANIFEST_FILE = ROOT_DIR / "results" / "reproducibility_manifest.json"


def calculate_sha256(file_path):
    """
    Calculate the SHA-256 hash of a file.
    """
    hasher = hashlib.sha256()

    with file_path.open("rb") as file:
        while True:
            chunk = file.read(8192)

            if not chunk:
                break

            hasher.update(chunk)

    return hasher.hexdigest()


def load_event_records():
    """
    Load experiment rows from the CSV.
    """
    records = []

    with DATA_FILE.open("r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for record in reader:
            records.append(record)

    return records


def get_git_commit():
    """
    Return the current Git commit hash if available.
    """
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT_DIR,
            capture_output=True,
            text=True,
            check=True
        )

        return result.stdout.strip()

    except (subprocess.CalledProcessError, FileNotFoundError):
        return "Unavailable"


def create_manifest(records):
    """
    Build a reproducibility record for the synthetic experiment.
    """
    event_records = [
        record
        for record in records
        if record["event_number"] != "0"
    ]

    manifest = {
        "experiment_name": "Synthetic Order Book Structural Experiment",
            "experiment_type": "Deterministic synthetic experiment",

        "parameters": {
            "resting_orders": [
                {
                    "order_id": "B001",
                    "side": "BUY",
                    "price": 100.00,
                    "quantity": 40,
                    "timestamp": 1
                },
                {
                    "order_id": "B002",
                    "side": "BUY",
                    "price": 99.00,
                    "quantity": 30,
                    "timestamp": 2
                },
                {
                    "order_id": "B003",
                    "side": "BUY",
                    "price": 100.00,
                    "quantity": 20,
                    "timestamp": 3
                },
                {
                    "order_id": "S001",
                    "side": "SELL",
                    "price": 102.00,
                    "quantity": 30,
                    "timestamp": 4
                },
                {
                    "order_id": "S002",
                    "side": "SELL",
                    "price": 103.00,
                    "quantity": 50,
                    "timestamp": 5
                },
                {
                    "order_id": "S003",
                    "side": "SELL",
                    "price": 102.00,
                    "quantity": 25,
                    "timestamp": 6
                }
            ],

            "incoming_order": {
                "order_id": "B004",
                "side": "BUY",
                "price": 103.00,
                "quantity": 65,
                "timestamp": 7
            },

            "final_resting_order": {
                "order_id": "B005",
                "side": "BUY",
                "price": 101.00,
                "quantity": 15,
                "timestamp": 8
            }
        },

        "random_seed": {
            "value": None,
            "status": "Not applicable",
            "reason": "The experiment uses a fixed event sequence and no random generation."
        },

        "event_count": len(event_records),
        "recorded_state_count": len(records),

        "output": {
            "csv_path": str(DATA_FILE.relative_to(ROOT_DIR)),
            "sha256": calculate_sha256(DATA_FILE)
        },

        "software": {
            "python_version": platform.python_version(),
            "python_implementation": platform.python_implementation(),
            "platform": platform.platform(),
            "git_commit": get_git_commit()
        }
    }

    return manifest


def save_manifest(manifest):
    """
    Write the metadata to a JSON file.
    """
    MANIFEST_FILE.parent.mkdir(parents=True, exist_ok=True)

    with MANIFEST_FILE.open("w", encoding="utf-8") as file:
        json.dump(
            manifest,
            file,
            indent=4
        )

    print("Manifest saved to:")
    print(MANIFEST_FILE)


def print_summary(manifest):
    """
    Print the important reproducibility details.
    """
    print("\nEXPERIMENT REPRODUCIBILITY RECORD")
    print("=" * 60)

    print("Experiment:", manifest["experiment_name"])
    print("Event count:", manifest["event_count"])
    print("Recorded states:", manifest["recorded_state_count"])
    print("Random seed:", manifest["random_seed"]["status"])
    print("CSV:", manifest["output"]["csv_path"])
    print("SHA-256:", manifest["output"]["sha256"])
    print("Python:", manifest["software"]["python_version"])
    print("Platform:", manifest["software"]["platform"])
    print("Git commit:", manifest["software"]["git_commit"])


def main():
    if not DATA_FILE.exists():
        print("Error: Experiment CSV not found.")
        print(DATA_FILE)
        return

    records = load_event_records()

    if not records:
        print("Error: Experiment CSV contains no records.")
        return

    manifest = create_manifest(records)

    save_manifest(manifest)
    print_summary(manifest)

    print("\nReproducibility record completed.")


if __name__ == "__main__":
    main()