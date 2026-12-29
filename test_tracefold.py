import io
import unittest
from tracefold import load, analyze, render

HEADER = "timestamp,route,status,duration_ms\n"


def run(data):
    return analyze(load(io.StringIO(HEADER + data)))


class ReportTests(unittest.TestCase):
    def test_bucket_gaps_timezone_and_sorting(self):
        data = run("2026-01-01T06:32:12+05:30,/a,500,5\n2026-01-01T01:00Z,/a,400,7")
        self.assertEqual(data["start"], "2026-01-01T01:00:00+00:00")
        group = data["series"]["All routes"]
        self.assertIsNone(group["minutes"][1])
        self.assertEqual(group["summary"]["errors"], 1)

    def test_percentiles_use_raw_samples(self):
        data = run("2026-01-01T00:00Z,/a,200,10\n" * 19 + "2026-01-01T00:01Z,/b,503,500")
        totals = data["series"]["All routes"]["summary"]
        self.assertEqual((totals["p95"], totals["p99"]), (10, 500))
        self.assertEqual(data["series"]["/b"]["summary"]["p50"], 500)

    def test_removes_query_parameters(self):
        html = render(run("2026-01-01T00:00Z,/a?user=private,200,15"))
        self.assertNotIn("user=private", html)
        self.assertNotIn("__DATA__", html)

    def test_rejects_invalid_input(self):
        for bad in ["", "2026-01-01T00:00,/a,200,4", "2026-01-01T00:00Z,/a,200,nan",
                    "2026-01-01T00:00Z,/a,600,0", "2026-01-01T00:00Z,/a,200,-3",
                    "2026-01-01T00:00Z,/a<script>,200,1"]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                run(bad)

    def test_caps_sparse_span(self):
        with self.assertRaises(ValueError):
            run("2026-01-01T00:00Z,/x,200,4\n2026-01-02T00:00Z,/x,200,4")

    def test_single_sample(self):
        data = run("2026-01-01T00:00Z,/x,204,0")
        self.assertEqual(data["series"]["/x"]["summary"]["p95"], 0)
        with self.assertRaises(ValueError):
            render(data, 0)
