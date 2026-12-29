# Tracefold

[Explore the sample report](https://anhaj0.github.io/tracefold/) · [Python CLI](tracefold.py) · [Tests](test_tracefold.py)

A Python command-line tool that turns HTTP request logs into one interactive HTML file. Use it after a load test to investigate latency spikes and server errors. It requires Python 3.11+ and its standard library.

## A passing benchmark can still hide a slow endpoint

The synthetic demo contains 3,540 requests across three routes. Its aggregate p95 is **196.3 ms**, within a 250 ms budget. Select `/predict` to isolate two slow periods. Choose a period to inspect its peak, then use the left and right arrow keys to step through the neighbouring minutes. At 09:18 UTC, the generator records no traffic. The chart marks that gap explicitly.

## Run locally

```sh
python example.py > traffic.csv
python tracefold.py traffic.csv -o latency.html --budget 250
python -m unittest -v
```

Open `latency.html` in a browser. The report works offline. Filtering routes and changing the budget only affects the displayed analysis.

For a CI check, append `--fail-on-breach`. The CLI prints a JSON summary and exits with code 1 if the **aggregate** p95 exceeds the budget. Invalid input or command arguments exit with code 2. The interactive chart applies the same threshold separately to each minute.

## Input contract

```csv
timestamp,route,status,duration_ms
2026-11-03T09:00:00Z,/search,200,43.1
2026-11-03T09:00:04Z,/predict,503,420
```

- Use ISO 8601 timestamps with an explicit UTC offset, HTTP statuses 100–599 and finite, nonnegative durations up to 24 hours.
- Supply route templates such as `/orders/:id`. Query strings are stripped. Paths are retained, so replace identifiers and confidential names before generating or sharing a report.
- Maximum 250,000 rows, 50 route templates and 1,440 UTC minute buckets. Requests are sorted in memory. The report holds summaries and endpoint names, without individual request records.

## How the numbers work

Percentiles use nearest rank over raw durations, including failures. Global p95 is recalculated across all requests. A minute with one request uses that single measurement. Treat sparse intervals cautiously. Slow periods are consecutive observed minutes with p95 strictly above budget. A gap ends a period. Server errors count only HTTP 5xx.

`python build_demo.py` regenerates the hosted example from deterministic synthetic traffic. Keep real reports outside a public repository.
