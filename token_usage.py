#!/usr/bin/env python3
"""token-usage: cost reports for LLM usage logs. Python stdlib only.

Parses JSON / JSONL usage records, prices them from an editable table,
and reports cost by model, agent, feature and PR.

Record fields (aliases accepted):
  model                          (required-ish; "unknown" if absent)
  input_tokens  | prompt_tokens
  output_tokens | completion_tokens
  agent, feature, pr | pull_request | pr_number
  tags: {agent, feature, pr, ...}   (nested alternative)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

# Prices are USD per 1,000,000 tokens. EDIT THESE: provider prices change
# often, vary by region/tier, and this table is a starting point only.
# Verify against your provider's current pricing page before budgeting.
DEFAULT_PRICING = {
    "gpt-4o": {"input": 2.50, "output": 10.00},
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "gpt-4.1": {"input": 2.00, "output": 8.00},
    "gpt-4.1-mini": {"input": 0.40, "output": 1.60},
    "gpt-4.1-nano": {"input": 0.10, "output": 0.40},
    "o3": {"input": 2.00, "output": 8.00},
    "o4-mini": {"input": 1.10, "output": 4.40},
    "claude-sonnet-4": {"input": 3.00, "output": 15.00},
    "claude-3-5-sonnet": {"input": 3.00, "output": 15.00},
    "claude-3-5-haiku": {"input": 0.80, "output": 4.00},
    "claude-3-opus": {"input": 15.00, "output": 75.00},
    "gemini-2.0-flash": {"input": 0.10, "output": 0.40},
    "gemini-1.5-pro": {"input": 1.25, "output": 5.00},
    "gemini-1.5-flash": {"input": 0.075, "output": 0.30},
}


def load_pricing(path: str | None) -> dict:
    pricing = {k: dict(v) for k, v in DEFAULT_PRICING.items()}
    if path:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        # Accept {"model": {"input": x, "output": y}} or {"pricing": {...}}
        table = data.get("pricing", data)
        for model, rates in table.items():
            pricing[model] = {"input": float(rates["input"]),
                              "output": float(rates["output"])}
    return pricing


def _get(rec: dict, *names, default=None):
    tags = rec.get("tags") if isinstance(rec.get("tags"), dict) else {}
    for name in names:
        if rec.get(name) is not None:
            return rec[name]
        if tags.get(name) is not None:
            return tags[name]
    return default


def normalize(rec: dict) -> dict:
    return {
        "model": str(_get(rec, "model", default="unknown")),
        "input_tokens": int(_get(rec, "input_tokens", "prompt_tokens", default=0) or 0),
        "output_tokens": int(_get(rec, "output_tokens", "completion_tokens", default=0) or 0),
        "agent": str(_get(rec, "agent", default="untagged")),
        "feature": str(_get(rec, "feature", default="untagged")),
        "pr": str(_get(rec, "pr", "pull_request", "pr_number", default="untagged")),
    }


def parse_logs(paths: list[str]) -> list[dict]:
    records = []
    for path in paths:
        text = Path(path).read_text(encoding="utf-8").strip()
        if not text:
            continue
        parsed = None
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            parsed = None
        if isinstance(parsed, list):
            records.extend(normalize(r) for r in parsed)
        elif isinstance(parsed, dict) and isinstance(parsed.get("records"), list):
            records.extend(normalize(r) for r in parsed["records"])
        elif isinstance(parsed, dict):
            records.append(normalize(parsed))
        else:  # JSONL: one JSON object per line
            for lineno, line in enumerate(text.splitlines(), 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    records.append(normalize(json.loads(line)))
                except json.JSONDecodeError as exc:
                    raise ValueError(f"{path}:{lineno}: invalid JSON: {exc}") from exc
    return records


def cost_of(rec: dict, pricing: dict) -> float | None:
    rates = pricing.get(rec["model"])
    if rates is None:
        return None
    return (rec["input_tokens"] * rates["input"]
            + rec["output_tokens"] * rates["output"]) / 1_000_000


def summarize(records: list[dict], pricing: dict) -> dict:
    def bucket():
        return {"calls": 0, "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0}

    groups = {dim: defaultdict(bucket) for dim in ("model", "agent", "feature", "pr")}
    total = bucket()
    unknown_models = set()
    for rec in records:
        cost = cost_of(rec, pricing)
        if cost is None:
            unknown_models.add(rec["model"])
            cost = 0.0
        for target in [total] + [groups[dim][rec[dim]] for dim in groups]:
            target["calls"] += 1
            target["input_tokens"] += rec["input_tokens"]
            target["output_tokens"] += rec["output_tokens"]
            target["cost_usd"] += cost
    return {
        "total": total,
        "by_model": dict(groups["model"]),
        "by_agent": dict(groups["agent"]),
        "by_feature": dict(groups["feature"]),
        "by_pr": dict(groups["pr"]),
        "unknown_models": sorted(unknown_models),
    }


def _table(title: str, rows: dict) -> list[str]:
    lines = [f"### By {title}", "",
             f"| {title} | Calls | Input tokens | Output tokens | Cost (USD) |",
             "|---|---:|---:|---:|---:|"]
    for key in sorted(rows, key=lambda k: -rows[k]["cost_usd"]):
        r = rows[key]
        lines.append(f"| {key} | {r['calls']} | {r['input_tokens']:,} | "
                     f"{r['output_tokens']:,} | ${r['cost_usd']:.4f} |")
    lines.append("")
    return lines


def render_markdown(summary: dict, budget: float | None) -> str:
    t = summary["total"]
    lines = ["## LLM token usage report", "",
             f"- **Total cost:** ${t['cost_usd']:.4f}",
             f"- **Calls:** {t['calls']}",
             f"- **Input tokens:** {t['input_tokens']:,}",
             f"- **Output tokens:** {t['output_tokens']:,}"]
    if budget is not None:
        status = "OVER BUDGET" if t["cost_usd"] > budget else "within budget"
        lines.append(f"- **Budget:** ${budget:.2f} — **{status}**")
    if summary["unknown_models"]:
        lines.append("- **Warning:** no pricing for model(s) "
                     + ", ".join(f"`{m}`" for m in summary["unknown_models"])
                     + " — counted as $0. Add them to your pricing file.")
    lines.append("")
    for title, key in (("model", "by_model"), ("agent", "by_agent"),
                       ("feature", "by_feature"), ("PR", "by_pr")):
        lines.extend(_table(title, summary[key]))
    lines.append("_Prices come from an editable table and change over time; "
                 "verify against your provider before budgeting._")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="token-usage",
        description="Cost report for LLM usage JSON/JSONL logs (stdlib only).")
    ap.add_argument("logs", nargs="+", help="usage log file(s): .json or .jsonl")
    ap.add_argument("--pricing", help="JSON pricing file overriding defaults")
    ap.add_argument("--budget", type=float, default=None,
                    help="budget in USD; exit code 2 if total cost exceeds it")
    ap.add_argument("--format", choices=("markdown", "json", "both"),
                    default="markdown")
    ap.add_argument("--output", help="write markdown report to this file")
    ap.add_argument("--json-output", help="write JSON report to this file")
    ap.add_argument("--github-output", default=os.environ.get("GITHUB_OUTPUT"),
                    help="append total-cost-usd / over-budget here (CI)")
    args = ap.parse_args(argv)

    try:
        records = parse_logs(args.logs)
        summary = summarize(records, load_pricing(args.pricing))
    except (OSError, ValueError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    over = args.budget is not None and summary["total"]["cost_usd"] > args.budget
    summary["budget_usd"] = args.budget
    summary["over_budget"] = over

    markdown = render_markdown(summary, args.budget)
    if args.format in ("markdown", "both"):
        print(markdown, end="")
    if args.format in ("json", "both"):
        print(json.dumps(summary, indent=2))
    if args.output:
        Path(args.output).write_text(markdown, encoding="utf-8")
    if args.json_output:
        Path(args.json_output).write_text(
            json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    if args.github_output:
        with open(args.github_output, "a", encoding="utf-8") as fh:
            fh.write(f"total-cost-usd={summary['total']['cost_usd']:.4f}\n")
            fh.write(f"over-budget={'true' if over else 'false'}\n")
    if over:
        print(f"OVER BUDGET: ${summary['total']['cost_usd']:.4f} > "
              f"${args.budget:.2f}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
