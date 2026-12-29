"""Generate a repeatable synthetic recording with one gap and a slow route."""
import csv
import random
import sys
from datetime import datetime, timedelta, timezone
from tracefold import FIELDS

rng = random.Random(42)
start = datetime(2026, 11, 3, 9, tzinfo=timezone.utc)
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(FIELDS)
for minute in range(60):
    if minute == 18:
        continue
    for second in range(60):
        stamp = start + timedelta(minutes=minute, seconds=second)
        route = rng.choice(["/search", "/search", "/predict", "/health"])
        slow = route == "/predict" and (24 <= minute <= 30 or 46 <= minute <= 48)
        base = {"/health": 9, "/predict": 115, "/search": 62}[route]
        duration = rng.lognormvariate(0, 0.3) * base + (rng.uniform(120, 430) if slow else 0)
        status = 503 if rng.random() < (0.18 if slow else 0.003) else 200
        writer.writerow([stamp.isoformat(), route, status, round(duration, 1)])
