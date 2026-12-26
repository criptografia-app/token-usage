<p align="center"><img src="assets/banner.svg" alt="token-usage — CRIPTOGRAFIA, a Sec/AI-first company" width="100%"></p>

<p align="center">
  <a href="https://criptografia.app"><img src="https://raw.githubusercontent.com/criptografia-app/www.criptografia.app/main/assets/img/logo-turing.png" alt="CRIPTOGRAFIA logo" width="84"></a>
</p>

<h1 align="center">token-usage</h1>

<p align="center"><strong>Which agent, feature or PR burned the budget?</strong><br>
Turn LLM usage logs into cost by model, agent, feature and PR — with a budget gate for CI, before the invoice arrives.</p>

<p align="center"><a href="https://github.com/criptografia-app/token-usage/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/criptografia-app/token-usage/actions/workflows/ci.yml/badge.svg"></a> <img alt="status: beta · pre-revenue" src="https://img.shields.io/badge/status-beta%20%C2%B7%20pre-revenue-e09040?style=flat-square&labelColor=04060a"> <img alt="GitHub Action: ready" src="https://img.shields.io/badge/GitHub%20Action-ready-F7C948?style=flat-square&labelColor=04060a"> <img alt="python: stdlib only" src="https://img.shields.io/badge/python-stdlib%20only-3776AB?style=flat-square&labelColor=04060a"> <img alt="gate: budget exit code" src="https://img.shields.io/badge/gate-budget%20exit%20code-19f59a?style=flat-square&labelColor=04060a"> <img alt="license: MIT" src="https://img.shields.io/badge/license-MIT-c8a448?style=flat-square&labelColor=04060a"></p>

<p align="center">
  <a href="https://criptografia.app"><strong>criptografia.app</strong></a> ·
  <a href="mailto:marco@criptografia.app">marco@criptografia.app</a> ·
  <a href="https://github.com/criptografia-app">github.com/criptografia-app</a>
</p>

---

> **One line:** point it at the usage logs you already have; get a per-PR /
> per-agent cost report and a CI gate that fails the build when spend crosses
> your line. Python stdlib only, zero dependencies, no account, no telemetry.

## Why this exists — the stakes

Agents spend money while nobody is watching. A retry loop, a prompt that
grew by 40k tokens, a model swap in one PR — each is invisible until the
provider invoice lands at month-end, aggregated into a single number that
tells you nothing about *which* agent, feature or pull request burned it.
By then the bleed has run for weeks.

The fix is boring and effective: **price every call where it happens, and
gate it in CI.** Most LLM SDKs already return token counts per call. If your
code logs them (or you add one log line), `token-usage` turns those logs into
attribution — model, agent, feature, PR — and an exit code your pipeline can
enforce *before* the money is gone. Cost is a security-adjacent problem: an
agent that can spend unboundedly is an agent with an unbounded blast radius.

## Features

| Feature | What you get |
|---|---|
| **Cost attribution** | Totals and breakdowns by model · agent · feature · PR, sorted by spend |
| **Budget gate** | `--budget 5.00` → exit code `2` when exceeded; any CI can fail on it |
| **GitHub Action** | Composite action, report in the job summary, `total-cost-usd` / `over-budget` outputs |
| **Flexible input** | JSON array, `{"records": [...]}`, single object, or JSONL; multiple files at once |
| **Field aliases** | `prompt_tokens`/`completion_tokens`, `pull_request`/`pr_number`, nested `tags: {…}` |
| **Editable pricing** | Built-in table for 14 common OpenAI / Anthropic / Google models, overridable via `--pricing` |
| **No silent drops** | Unpriced models are counted as $0 **and flagged by name** in the report — never hidden |
| **Markdown + JSON** | Human report for PRs/summaries, machine JSON for dashboards and alerts |
| **Zero dependencies** | One Python file, stdlib only. Audit it in minutes; run it anywhere Python 3 runs |

## How it works

```mermaid
flowchart LR
    A["Your agents<br/>log usage per call"] --> B["token-usage<br/>prices every record"]
    B --> C["Cost breakdown<br/>model · agent · feature · PR"]
    C --> D{"Over budget?"}
    D -- "no · exit 0" --> E["Ship"]
    D -- "yes · exit 2" --> F["CI fails<br/>before the invoice"]
    style A fill:#04060a,stroke:#F7C948,color:#f5efe0
    style C fill:#0e0c07,stroke:#e09040,color:#f5efe0
    style E fill:#04060a,stroke:#19f59a,color:#f5efe0
    style F fill:#04060a,stroke:#e09040,color:#f5efe0
```

## Quickstart (< 30 seconds)

```bash
git clone https://github.com/criptografia-app/token-usage
cd token-usage
python3 token_usage.py examples/sample.jsonl --budget 1.00
```

That's it — no install step, no dependencies. Against your own logs:

```bash
python3 token_usage.py usage.jsonl --budget 5.00
python3 token_usage.py usage.jsonl --format both \
    --output report.md --json-output report.json
python3 token_usage.py day1.jsonl day2.jsonl --pricing my-pricing.json
```

Exit codes: `0` within budget (or no budget set) · `2` over budget · `1` error.

## Real output

Verbatim from the command above, on the bundled
[`examples/sample.jsonl`](examples/sample.jsonl) (5 calls, 3 PRs, 4 agents):

```markdown
## LLM token usage report

- **Total cost:** $0.4865
- **Calls:** 5
- **Input tokens:** 340,000
- **Output tokens:** 19,400
- **Budget:** $1.00 — **within budget**

### By model

| model | Calls | Input tokens | Output tokens | Cost (USD) |
|---|---:|---:|---:|---:|
| claude-sonnet-4 | 1 | 80,000 | 5,000 | $0.3150 |
| gpt-4o | 1 | 45,000 | 3,200 | $0.1445 |
| gemini-2.0-flash | 1 | 200,000 | 10,000 | $0.0240 |
| gpt-4o-mini | 2 | 15,000 | 1,200 | $0.0030 |

### By agent

| agent | Calls | Input tokens | Output tokens | Cost (USD) |
|---|---:|---:|---:|---:|
| coder | 1 | 80,000 | 5,000 | $0.3150 |
| reviewer | 2 | 57,000 | 4,000 | $0.1468 |
| summarizer | 1 | 200,000 | 10,000 | $0.0240 |
| triage | 1 | 3,000 | 400 | $0.0007 |

### By feature

| feature | Calls | Input tokens | Output tokens | Cost (USD) |
|---|---:|---:|---:|---:|
| codegen | 1 | 80,000 | 5,000 | $0.3150 |
| pr-review | 2 | 57,000 | 4,000 | $0.1468 |
| changelog | 1 | 200,000 | 10,000 | $0.0240 |
| issue-triage | 1 | 3,000 | 400 | $0.0007 |

### By PR

| PR | Calls | Input tokens | Output tokens | Cost (USD) |
|---|---:|---:|---:|---:|
| 43 | 2 | 83,000 | 5,400 | $0.3157 |
| 42 | 2 | 57,000 | 4,000 | $0.1468 |
| 44 | 1 | 200,000 | 10,000 | $0.0240 |

_Prices come from an editable table and change over time; verify against your provider before budgeting._
```

Tighten the budget and the gate bites — `--budget 0.10` prints the same
report with `**Budget:** $0.10 — **OVER BUDGET**`, writes
`OVER BUDGET: $0.4865 > $0.10` to stderr, and exits `2`.

## GitHub Action

Drop this into a workflow; the report lands in the job summary and the job
fails if the budget is exceeded:

```yaml
name: LLM cost gate
on: [pull_request]

jobs:
  token-usage:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - id: cost
        uses: criptografia-app/token-usage@main
        with:
          log-path: usage.jsonl
          budget-usd: "5.00"          # optional; omit for report-only
          # pricing-path: pricing.json  # optional custom prices
      - run: echo "This PR cost $${{ steps.cost.outputs.total-cost-usd }}"
```

| Action input / output | Required | Meaning |
|---|---|---|
| `log-path` (input) | yes | Usage log file (`.json` / `.jsonl`), relative to the repo |
| `budget-usd` (input) | no | Fail the job if total cost exceeds this many USD |
| `pricing-path` (input) | no | JSON pricing file overriding the built-in table |
| `total-cost-usd` (output) | — | Total cost in USD, for later steps |
| `over-budget` (output) | — | `'true'` if total cost exceeded `budget-usd` |

## Log format

One record per LLM call. JSON (array, `{"records": [...]}`, or single
object) or JSONL:

```json
{"model": "gpt-4o-mini", "input_tokens": 12000, "output_tokens": 800,
 "agent": "reviewer", "feature": "pr-review", "pr": "42"}
```

| Field | Aliases | Notes |
|---|---|---|
| `model` | — | Defaults to `unknown` if absent (and gets flagged as unpriced) |
| `input_tokens` | `prompt_tokens` | Defaults to `0` |
| `output_tokens` | `completion_tokens` | Defaults to `0` |
| `agent` / `feature` | nested `tags.agent` / `tags.feature` | Missing → grouped under `untagged` |
| `pr` | `pull_request`, `pr_number`, `tags.pr` | Missing → `untagged` |

## Configuration

| Flag | Default | Meaning |
|---|---|---|
| `logs` (positional, 1+) | — | Usage log file(s): `.json` or `.jsonl` |
| `--budget USD` | none | Budget in USD; exit code `2` if total cost exceeds it |
| `--pricing FILE` | built-in table | JSON pricing file overriding/extending defaults |
| `--format markdown\|json\|both` | `markdown` | What to print to stdout |
| `--output FILE` | — | Also write the markdown report to this file |
| `--json-output FILE` | — | Also write the JSON report to this file |
| `--github-output FILE` | `$GITHUB_OUTPUT` | Append `total-cost-usd` / `over-budget` here (CI) |

### Pricing

Built-in prices (USD per 1M tokens) cover 14 common OpenAI / Anthropic /
Google models and live in [`pricing.json`](pricing.json) — **editable on
purpose: provider prices change often and vary by tier and region. Verify
against your provider's current pricing page before budgeting.** Override or
extend with your own file (`{"model": {"input": x, "output": y}}`, optionally
wrapped in `{"pricing": {...}}`):

```bash
python3 token_usage.py usage.jsonl --pricing my-pricing.json
```

Models with no price are counted as $0 and flagged with a warning naming
them — a report that quietly under-counts is worse than no report.

## Roadmap

- [ ] Per-PR budget deltas (this PR vs. base branch) as a PR comment
- [ ] Cached-token and reasoning-token pricing tiers
- [ ] Provider log adapters (common SDK / gateway export formats)
- [ ] Trend mode: cost per day/agent across log archives, with anomaly flags
- [ ] Hosted FinOps + agent-security review across repos — talk to us (below)

Roadmap items are intentions, not commitments or dates. Issues and PRs that
move them forward are very welcome.

## Research alignment — Anthropic `crypto-notes`

In December 2026 Anthropic published
[`crypto-notes`](https://github.com/anthropics/crypto-notes), a public set of
cryptography research notes (rough, unpolished, CC0/MIT). We track it because
it works on exactly the problems CRIPTOGRAFIA builds for: post-quantum
signatures, threshold signing, and what happens to custody when the
cryptography changes underneath it.

**Honest framing:** the constructions below are *research we align our
roadmap with* — they are **not implemented in this tool today**, and nothing
here is an endorsement by Anthropic. Where a note maps to something this
tool already does, we say so; where it is future work, we say that too.

Honest version first: **no `crypto-notes` note is about LLM cost
accounting**, and this tool implements no cryptography. It exists because
agents that move money or hold keys must also be accountable for what
they spend — the FinOps half of the same governance problem the rest of
the family addresses.

The one place the research touches this tool's roadmap: post-quantum
operations are not free.
[000001 — Threshold ML-DSA](https://github.com/anthropics/crypto-notes/blob/main/notes/000001-threshold-ml-dsa/README.md) works out, in bytes
per signer per signature, what quorum signing costs under different trust
assumptions — from a plain list of signatures to megabytes. When PRIVATE
desks approve transactions by threshold signature, that cost belongs in
the same per-agent budget view this tool already builds for LLM tokens.
**Roadmap thinking, not a feature today.**

What is true today: LLM usage logs in, cost by model/agent/feature/PR
out, CI budget gate. Stdlib only, no account, no telemetry.

## FAQ

**Do I need an account, API key or telemetry opt-out?**
No. It reads local files and prints a report. Nothing leaves your machine.

**My logs use different field names.**
The common aliases above are handled. Anything else: a five-line transform to
JSONL with `model`, `input_tokens`, `output_tokens` is enough — tags are
optional and group under `untagged` when missing.

**Are the built-in prices accurate?**
They are a starting point, frozen when written. Providers change prices;
verify against your provider and override with `--pricing`. The report says
this on every run, deliberately.

**What if a model isn't in the pricing table?**
It's counted as $0 and named in a warning line. Add it to your pricing file
and re-run — no silent under-counting.

**Can it gate something other than GitHub Actions?**
Yes — it's an exit code. GitLab CI, Jenkins, a cron job, a pre-push hook:
`python3 token_usage.py usage.jsonl --budget 5.00 || alert`.

**Does it estimate tokens from text?**
No — it prices the token counts your provider/SDK already reported. Counting
from raw text would be a guess; your logs are the ground truth.

## Tests

```bash
python3 -m unittest discover -s tests -v   # 7 tests, stdlib only
# or: python3 -m pytest tests/ -q
```

## Work with CRIPTOGRAFIA — pricing & CTA

This tool is **free and MIT-licensed**. What we sell is the work around it:
reviewing your agent fleet, wiring these checks into your pipeline, and
fixing what they find.

|  |  |
|---|---|
| 🌐 Site | [criptografia.app](https://criptografia.app) |
| ✉️ Email | [marco@criptografia.app](mailto:marco@criptografia.app) |
| 🔎 Diagnosis | Agent-security / PQC diagnosis from **US$400** — a scoped, written assessment of where your agents leak, overspend, or break under attack |

**CRIPTOGRAFIA is a Sec/AI-first company** — security for AI agents and
post-quantum migration. Cryptography is our wedge, inside the security budget.

## The Sec/AI-first family

| Repo | What it does |
|---|---|
| [pqc-scan](https://github.com/criptografia-app/pqc-scan) | Post-quantum crypto inventory for your codebase — GitHub Action |
| [agent-guardrails](https://github.com/criptografia-app/agent-guardrails) | Scan agent & MCP configs for risky permissions |
| [mcp-audit](https://github.com/criptografia-app/mcp-audit) | MCP server blast-radius audit |
| [agent-pentest](https://github.com/criptografia-app/agent-pentest) | Authorized red-team harness for agents you own |
| [token-usage](https://github.com/criptografia-app/token-usage) | LLM cost attribution + CI budget gate | ← **you are here**
| [prompt-injection-suite](https://github.com/criptografia-app/prompt-injection-suite) | Benign canary prompt-injection tests for CI |
| [private-desk-lite](https://github.com/criptografia-app/private-desk-lite) | Fail-closed policy engine for agent actions |
| [pqc-roadmap](https://github.com/criptografia-app/pqc-roadmap) | Post-quantum migration roadmap generator |
| [secops-panel](https://github.com/criptografia-app/secops-panel) | SecOps dashboard demo for agent fleets |
| [genesis-card-kit](https://github.com/criptografia-app/genesis-card-kit) | Cold-storage onboarding kit (Genesis Card) |

## Honest status

Beta, pre-revenue, building in public. No clients, no revenue and no traction
claimed; no certifications claimed. Findings are leads for human review —
not a guarantee of safety and not a compliance certificate. If something
here is wrong, open an issue: corrections are welcome and credited.

## License

MIT — see [LICENSE](LICENSE). Use it, fork it, ship it.

<p align="center">
  <a href="https://criptografia.app"><img src="https://raw.githubusercontent.com/criptografia-app/www.criptografia.app/main/assets/img/logo-turing.png" alt="CRIPTOGRAFIA" width="44"></a><br>
  <sub><strong>CRIPTOGRAFIA</strong> · Sec/AI-first · security that can't lose your sats</sub>
</p>
