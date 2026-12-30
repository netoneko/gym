import csv
import sys
from collections import defaultdict

counts = defaultdict(int)
with open(sys.argv[1], newline="") as source:
    for row in csv.DictReader(source):
        if row["state"] == "shipped":
            counts[row["warehouse"]] = int(row["units"])
with open(sys.argv[2], "w", newline="") as destination:
    writer = csv.writer(destination)
    writer.writerow(["warehouse", "units"])
    writer.writerows(counts.items())
