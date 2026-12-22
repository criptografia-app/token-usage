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

    def test_dated_and_prefixed_model_names_are_priced(self):
        pricing = tu.load_pricing(None)
        for name, key in (("claude-sonnet-4-20250514", "claude-sonnet-4"),
                          ("gpt-4o-2024-08-06", "gpt-4o"),
                          ("openai/gpt-4o-mini", "gpt-4o-mini"),
                          ("gpt-4.1-mini-2025-04-14", "gpt-4.1-mini"),
                          ("gpt-4o-mini-audio-preview", "gpt-4o-mini")):
            self.assertEqual(tu.resolve_model(name, pricing), key, name)
        self.assertIsNone(tu.resolve_model("mystery-1", pricing))
        rec = [tu.normalize({"model": "claude-sonnet-4-20250514",
                             "input_tokens": 10**6, "output_tokens": 10**6})]
        self.assertEqual(tu.summarize(rec, pricing)["total"]["cost_usd"], 18.0)

    def test_unpriced_model_fails_budget_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "u.jsonl"
            log.write_text(json.dumps({"model": "mystery-1", "input_tokens": 5,
                                       "output_tokens": 5}) + "\n")
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(tu.main([str(log), "--budget", "100"]), 3)
                self.assertEqual(tu.main([str(log)]), 0)  # report-only stays 0

    def test_usage_object_and_cache_tokens(self):
        rec = tu.normalize({"model": "claude-sonnet-4", "usage": {
            "input_tokens": 10**6, "output_tokens": 0,
            "cache_read_input_tokens": 10**6, "cache_creation_input_tokens": 10**6}})
        self.assertEqual(rec["input_tokens"], 10**6)
        pricing = tu.load_pricing(None)
        # no cache rates in the table: billed at the input rate (3.00) each
        self.assertEqual(tu.summarize([rec], pricing)["total"]["cost_usd"], 9.0)
        pricing["claude-sonnet-4"].update(cache_read=0.30, cache_write=3.75)
        self.assertAlmostEqual(tu.summarize([rec], pricing)["total"]["cost_usd"], 7.05)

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
