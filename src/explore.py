import csv

with open("data/raw/hdma_2024_milwaukee.csv", newline="", encoding='utf-8') as file:
    reader = csv.DictReader(file)
    print(reader.fieldnames)
    row_count = 0
    for row in reader:
        row_count += 1
    print("Total rows:", row_count)