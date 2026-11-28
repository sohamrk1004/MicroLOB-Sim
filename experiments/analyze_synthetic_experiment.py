import csv
from pathlib import Path


# Locate the CSV file relative to the repository structure.
DATA_FILE = (
    Path(__file__).parent.parent
    / "results"
    / "synthetic_experiment_results.csv"
)


def load_records():
    """
    Read the experiment CSV and return all rows as dictionaries.
    """
    records = []

    with DATA_FILE.open("r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            records.append(row)

    return records


def find_record(records, event_description):
    """
    Find a recorded state using its event description.
    """
    for record in records:
        if record["event"] == event_description:
            return record

    return None


def calculate_change(before, after, metric):
    """
    Calculate the absolute change in a numeric metric.
    """
    before_value = float(before[metric])
    after_value = float(after[metric])

    return after_value - before_value


def print_timeline(records):
    """
    Print all experiment states in chronological order.
    """
    print("\nFULL EXPERIMENT TIMELINE")
    print("=" * 110)

    for record in records:
        print(
            f"Event {record['event_number']:>2} | "
            f"{record['event']:<35} | "
            f"Bid: {record['best_bid']:<7} | "
            f"Ask: {record['best_ask']:<7} | "
            f"Spread: {record['spread']:<7} | "
            f"Bid depth: {record['bid_depth']:<5} | "
            f"Ask depth: {record['ask_depth']:<5} | "
            f"Bid levels: {record['bid_levels']:<3} | "
            f"Ask levels: {record['ask_levels']:<3} | "
            f"Trades: {record['trade_count']:<3} | "
            f"Volume: {record['execution_volume']}"
        )


def print_comparison(before, after, metrics):
    """
    Display selected metrics before and after an event.
    """
    print(f"\n{before['event']} -> {after['event']}")
    print("-" * 90)

    for metric in metrics:
        before_value = float(before[metric])
        after_value = float(after[metric])

        difference = after_value - before_value

        print(
            f"{metric:<20} "
            f"{before_value:>10.2f} -> "
            f"{after_value:>10.2f} | "
            f"Change: {difference:+.2f}"
        )


def print_execution_summary(pre_execution, post_execution):
    """
    Summarize the effect of the incoming order.
    """
    print("\nEXECUTION SUMMARY")
    print("=" * 90)

    ask_depth_change = calculate_change(
        pre_execution,
        post_execution,
        "ask_depth"
    )

    trade_count_change = calculate_change(
        pre_execution,
        post_execution,
        "trade_count"
    )

    execution_volume_change = calculate_change(
        pre_execution,
        post_execution,
        "execution_volume"
    )

    spread_change = calculate_change(
        pre_execution,
        post_execution,
        "spread"
    )

    print(f"Change in ask depth: {ask_depth_change:+.2f}")
    print(f"New trades generated: {trade_count_change:+.2f}")
    print(f"New execution volume: {execution_volume_change:+.2f}")
    print(f"Change in spread: {spread_change:+.2f}")


def print_final_order_summary(post_execution, final_state):
    """
    Summarize the effect of the final resting bid.
    """
    print("\nFINAL RESTING ORDER SUMMARY")
    print("=" * 90)

    bid_depth_change = calculate_change(
        post_execution,
        final_state,
        "bid_depth"
    )

    bid_levels_change = calculate_change(
        post_execution,
        final_state,
        "bid_levels"
    )

    best_bid_change = calculate_change(
        post_execution,
        final_state,
        "best_bid"
    )

    spread_change = calculate_change(
        post_execution,
        final_state,
        "spread"
    )

    print(f"Change in bid depth: {bid_depth_change:+.2f}")
    print(f"Change in bid levels: {bid_levels_change:+.2f}")
    print(f"Change in best bid: {best_bid_change:+.2f}")
    print(f"Change in spread: {spread_change:+.2f}")


def main():
    records = load_records()

    if not records:
        print("No records found in the CSV.")
        return

    print("SYNTHETIC ORDER BOOK ANALYSIS")
    print("=" * 110)

    # Display every recorded state.
    print_timeline(records)

    # Identify the important states in the experiment.
    pre_execution = find_record(
        records,
        "Add ask at existing price"
    )

    post_execution = find_record(
        records,
        "Process incoming buy order"
    )

    final_state = find_record(
        records,
        "Add bid after execution"
    )

    # Verify that the expected event descriptions exist.
    if pre_execution is None:
        print("\nError: Pre-execution state was not found.")
        return

    if post_execution is None:
        print("\nError: Post-execution state was not found.")
        return

    if final_state is None:
        print("\nError: Final state was not found.")
        return

    # Compare the order book before and after execution.
    print_comparison(
        pre_execution,
        post_execution,
        [
            "best_bid",
            "best_ask",
            "spread",
            "bid_depth",
            "ask_depth",
            "bid_levels",
            "ask_levels",
            "trade_count",
            "execution_volume",
        ]
    )

    # Compare the book after execution with the final resting order.
    print_comparison(
        post_execution,
        final_state,
        [
            "best_bid",
            "best_ask",
            "spread",
            "bid_depth",
            "ask_depth",
            "bid_levels",
            "ask_levels",
            "trade_count",
            "execution_volume",
        ]
    )

    # Summarize the incoming buy order's impact.
    print_execution_summary(
        pre_execution,
        post_execution
    )

    # Summarize the final resting bid's impact.
    print_final_order_summary(
        post_execution,
        final_state
    )

    print("\nAnalysis completed successfully.")


if __name__ == "__main__":
    main()