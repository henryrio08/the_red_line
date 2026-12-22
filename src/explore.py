import csv
from collections import Counter

with open("data/raw/hdma_2024_milwaukee.csv", newline="", encoding='utf-8') as file:
    reader = csv.DictReader(file)
    print(reader.fieldnames)
    row_count = 0
    action_counts = Counter()
    purchase_counts = Counter()
    for row in reader:
        row_count += 1
        action_counts[row['action_taken']] += 1
        if (
            row['action_taken'] in {"1", "2", "3"} and
            row['loan_purpose'] == "1" and
            row["occupancy_type"] == "1"
        ):
            purchase_counts[row['action_taken']] += 1

    print("Total rows:", row_count)
    for action, count in sorted(action_counts.items()):
        print(f"Action: {action}, Count: {count}")

    decisions = action_counts["1"] + action_counts["2"] + action_counts["3"]
    denied = action_counts["3"]
    denial_rate = denied / decisions if decisions > 0 else 0

    print("Decisions:", decisions)
    print("Denied:", denied)
    print("Denial Rate (%):", round(denial_rate * 100, 2))