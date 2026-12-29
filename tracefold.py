"""Build a self-contained API latency report from a CSV of completed requests."""
import argparse
import csv
import json
import math
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

FIELDS = ["timestamp", "route", "status", "duration_ms"]
MAX_ROWS = 250_000


def load(stream):
    """Accept route templates only. Drop query strings and redact nothing implicitly."""
    reader = csv.reader(stream, strict=True)
    if next(reader, None) != FIELDS:
        raise ValueError("Expected header " + ",".join(FIELDS))
    rows = []
    routes = set()
    for line, values in enumerate(reader, 2):
        try:
            stamp, route, status, latency = values
            moment = datetime.fromisoformat(stamp)
            if moment.tzinfo is None:
                raise ValueError("timezone required")
            route = route.split("?", 1)[0]
            if not re.fullmatch(r"/[a-zA-Z0-9_./:{}-]{0,99}", route):
                raise ValueError("invalid route template")
            if not re.fullmatch(r"[1-5][0-9]{2}", status):
                raise ValueError("invalid HTTP status")
            duration = float(latency)
            if not math.isfinite(duration) or not 0 <= duration <= 86_400_000:
                raise ValueError("invalid latency")
            minute = moment.astimezone(timezone.utc).replace(second=0, microsecond=0)
        except (ValueError, OverflowError) as exc:
            raise ValueError(f"Row {line}: {exc}") from exc
        routes.add(route)
        if len(routes) > 50 or len(rows) >= MAX_ROWS:
            raise ValueError("Limit input to 50 route templates and 250,000 requests")
        rows.append((minute, route, int(status), duration))
    if not rows:
        raise ValueError("No requests to report")
    return sorted(rows)


def summarize(rows):
    times = sorted(row[3] for row in rows)
    n = len(times)

    def percentile(p):
        return times[math.ceil(p * n / 100) - 1]

    return dict(n=n, p50=percentile(50), p95=percentile(95), p99=percentile(99),
                errors=sum(row[2] >= 500 for row in rows))


def analyze(rows):
    """Aggregate exact per-route and global percentiles from raw samples."""
    rows = sorted(rows)
    start = rows[0][0]
    span = int((rows[-1][0] - start).total_seconds() // 60) + 1
    if span > 1440:
        raise ValueError("Use a recording spanning at most 1,440 UTC minute buckets")
    groups = defaultdict(list)
    for row in rows:
        groups["All routes"].append(row)
        groups[row[1]].append(row)
    series = {}
    for name, group in groups.items():
        buckets = defaultdict(list)
        for row in group:
            index = int((row[0] - start).total_seconds() // 60)
            buckets[index].append(row)
        series[name] = dict(summary=summarize(group),
                            minutes=[summarize(buckets[i]) if i in buckets else None
                                     for i in range(span)])
    return dict(start=start.isoformat(), series=series)


def render(report, budget=250):
    if not 1 <= budget <= 86_400_000:
        raise ValueError("Choose a budget from 1 to 86400000 ms")
    template = Path(__file__).with_name("report.html").read_text(encoding="utf-8")
    payload = json.dumps(report, separators=(",", ":"), allow_nan=False).replace("<", r"\u003c")
    return template.replace("__BUDGET__", str(budget)).replace("__DATA__", payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("-o", "--output", type=Path, default=Path("latency.html"))
    parser.add_argument("--budget", type=int, default=250, help="p95 threshold in ms")
    parser.add_argument("--fail-on-breach", action="store_true",
                        help="Exit 1 when overall p95 exceeds the budget")
    args = parser.parse_args()
    try:
        if args.output.resolve() == args.csv.resolve():
            raise ValueError("Choose a separate report path")
        with args.csv.open(encoding="utf-8-sig", newline="") as source:
            report = analyze(load(source))
        html = render(report, args.budget)
        args.output.write_text(html, encoding="utf-8", newline="\n")
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    summary = report["series"]["All routes"]["summary"]
    print(json.dumps(summary))
    return int(args.fail_on_breach and summary["p95"] > args.budget)


if __name__ == "__main__":
    raise SystemExit(main())
