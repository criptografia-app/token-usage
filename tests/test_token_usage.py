"""Stdlib unittest suite (also runs under pytest)."""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import token_usage as tu

SAMPLE = Path(__file__).resolve().parents[1] / "examples" / "sample.jsonl"


class TestTokenUsage(unittest.TestCase):
    def test_parse_jsonl_and_aliases(self):
        records = tu.parse_logs([str(SAMPLE)])
        self.assertEqual(len(records), 5)
        # prompt_tokens/completion_tokens aliases + nested tags normalize.
        self.assertEqual(records[2]["input_tokens"], 80000)
        self.assertEqual(records[3]["agent"], "triage")
        self.assertEqual(records[3]["pr"], "43")

    def test_parse_json_forms(self):
        with tempfile.TemporaryDirectory() as tmp:
            arr = Path(tmp) / "a.json"
            arr.write_text(json.dumps([{"model": "gpt-4o-mini",
                                        "input_tokens": 10,
                                        "output_tokens": 5}]))
            wrapped = Path(tmp) / "b.json"
            wrapped.write_text(json.dumps({"records": [{"model": "gpt-4o"}]}))
            self.assertEqual(len(tu.parse_logs([str(arr), str(wrapped)])), 2)

    def test_cost_math_and_grouping(self):
        summary = tu.summarize(tu.parse_logs([str(SAMPLE)]),
                               tu.load_pricing(None))
        # gpt-4o: 45000*2.50 + 3200*10.00 per 1M = 0.1125 + 0.032 = 0.1445
        self.assertAlmostEqual(summary["by_model"]["gpt-4o"]["cost_usd"],
                               0.1445, places=9)
        self.assertEqual(summary["by_pr"]["42"]["calls"], 2)
        self.assertEqual(summary["by_agent"]["reviewer"]["calls"], 2)
        self.assertEqual(summary["unknown_models"], [])
        self.assertEqual(summary["total"]["calls"], 5)

    def test_unknown_model_counts_zero_and_warns(self):
        rec = [tu.normalize({"model": "mystery-1", "input_tokens": 10**6,
                             "output_tokens": 10**6})]
        summary = tu.summarize(rec, tu.load_pricing(None))
        self.assertEqual(summary["total"]["cost_usd"], 0.0)
        self.assertEqual(summary["unknown_models"], ["mystery-1"])
        self.assertIn("mystery-1", tu.render_markdown(summary, None))

    def test_custom_pricing_overrides(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "pricing.json"
            p.write_text(json.dumps({"mystery-1": {"input": 1.0,
                                                   "output": 2.0}}))
            rec = [tu.normalize({"model": "mystery-1",
                                 "input_tokens": 10**6,
                                 "output_tokens": 10**6})]
            summary = tu.summarize(rec, tu.load_pricing(str(p)))
            self.assertEqual(summary["total"]["cost_usd"], 3.0)

    def test_budget_exit_codes(self):
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(io.StringIO()):
            self.assertEqual(tu.main([str(SAMPLE), "--budget", "100"]), 0)
            self.assertEqual(tu.main([str(SAMPLE), "--budget", "0.01"]), 2)
            self.assertEqual(tu.main(["/nonexistent.jsonl"]), 1)
        self.assertIn("LLM token usage report", out.getvalue())
        self.assertIn("By PR", out.getvalue())

    def test_json_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "report.json"
            with redirect_stdout(io.StringIO()):
                self.assertEqual(
                    tu.main([str(SAMPLE), "--format", "json",
                             "--json-output", str(out)]), 0)
            data = json.loads(out.read_text())
            self.assertEqual(data["total"]["calls"], 5)
            self.assertFalse(data["over_budget"])


if __name__ == "__main__":
    unittest.main()
