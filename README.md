<p align="center"><img src="assets/banner.svg" alt="token-usage — CRIPTOGRAFIA, a Sec/AI-first company" width="100%"></p>

<p align="center">
  <a href="https://criptografia.app"><img src="https://raw.githubusercontent.com/criptografia-app/www.criptografia.app/main/assets/img/logo-turing.png" alt="CRIPTOGRAFIA logo" width="84"></a>
</p>

<h1 align="center">token-usage</h1>

<p align="center"><strong>Which agent, feature or PR burned the budget?</strong><br>
Turn LLM usage logs into cost by model, agent, feature and PR — with a budget gate for CI, before the invoice arrives.</p>

<p align="center"><img alt="status: beta · pre-revenue" src="https://img.shields.io/badge/status-beta%20%C2%B7%20pre-revenue-e09040?style=flat-square&labelColor=04060a"> <img alt="GitHub Action: ready" src="https://img.shields.io/badge/GitHub%20Action-ready-F7C948?style=flat-square&labelColor=04060a"> <img alt="python: stdlib only" src="https://img.shields.io/badge/python-stdlib%20only-3776AB?style=flat-square&labelColor=04060a"> <img alt="gate: budget exit code" src="https://img.shields.io/badge/gate-budget%20exit%20code-19f59a?style=flat-square&labelColor=04060a"> <img alt="license: MIT" src="https://img.shields.io/badge/license-MIT-c8a448?style=flat-square&labelColor=04060a"></p>

<p align="center">
  <a href="https://criptografia.app"><strong>criptografia.app</strong></a> ·
  <a href="mailto:marco@criptografia.app">marco@criptografia.app</a> ·
  <a href="https://github.com/criptografia-app">github.com/criptografia-app</a>
</p>

---

## Why this exists

|  |  |
|---|---|
| **Cost attribution** | by model · agent · feature · PR |
| **Budget gate** | CI fails when spend crosses your line |
| **Editable pricing** | pricing.json you control, verify vs provider |
| **No silent drops** | unpriced models flagged, never hidden |

```mermaid
flowchart LR
    A["Usage logs"] --> B["token-usage"] --> C["Cost breakdown"] --> D["Budget gate"] --> E["FinOps decision"]
    style A fill:#04060a,stroke:#F7C948,color:#f5efe0
    style C fill:#0e0c07,stroke:#e09040,color:#f5efe0
    style E fill:#04060a,stroke:#19f59a,color:#f5efe0
```


**Beta.** A tiny, dependency-free (Python stdlib only) tool that turns LLM
usage logs into a cost report — by model, agent, feature and PR — with a
budget gate for CI.

> Honest status: this is a new, pre-revenue open-source beta from
> [CRIPTOGRAFIA](https://criptografia.app). No customers, no traction claims —
> just a useful tool, MIT-licensed. Feedback welcome.

## The problem

Your agents call models all day. The provider invoice tells you the total at
the end of the month — not which agent, feature or PR burned it, and not
before the money is gone. If your code already logs usage (most SDKs return
token counts per call), `token-usage` prices those logs and answers
"what did this PR / agent / feature cost?" in CI, where you can still act.

## Log format

JSON (array, `{"records": [...]}`, or single object) or JSONL, one call per
record:

```json
{"model": "gpt-4o-mini", "input_tokens": 12000, "output_tokens": 800,
 "agent": "reviewer", "feature": "pr-review", "pr": "42"}
```

Aliases accepted: `prompt_tokens` / `completion_tokens`, `pull_request` /
`pr_number`, and nested `tags: {agent, feature, pr}`. Missing tags group
under `untagged`. See [`examples/sample.jsonl`](examples/sample.jsonl).

## Quickstart — CLI

```bash
python3 token_usage.py examples/sample.jsonl --budget 1.00
python3 token_usage.py usage.jsonl --format both \
    --output report.md --json-output report.json
```

Exit codes: `0` ok, `2` over budget, `1` error — so any CI can gate on it.

## Quickstart — GitHub Action

```yaml
- uses: criptografia-app/token-usage@v1   # adjust to the published ref
  with:
    log-path: usage.jsonl
    budget-usd: "5.00"        # optional; job fails if exceeded
    # pricing-path: pricing.json   # optional custom prices
```

The report is appended to the job summary; outputs `total-cost-usd` and
`over-budget` are available to later steps.

## Pricing

Built-in prices (USD per 1M tokens) cover common OpenAI / Anthropic / Google
models and live in [`pricing.json`](pricing.json) — **editable on purpose:
provider prices change often and vary by tier and region. Verify against
your provider's current pricing page before budgeting.** Override or extend
with `--pricing your-pricing.json`. Models with no price are counted as $0
and flagged with a warning in the report, never silently dropped.

## Example output

Real output from the sample fixture (`--budget 1.00`):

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
```

…followed by the same breakdown by agent, feature and PR.

## Tests

```bash
python3 -m unittest discover -s tests -v   # or: python3 -m pytest tests/ -q
```

---

## Work with CRIPTOGRAFIA

> **Hosted token FinOps + agent-security review across repos — talk to us.**

**CRIPTOGRAFIA is a Sec/AI-first company** — security for AI agents and
post-quantum migration. Cryptography is our wedge, inside the security budget.

|  |  |
|---|---|
| 🌐 Site | [criptografia.app](https://criptografia.app) |
| ✉️ Email | [marco@criptografia.app](mailto:marco@criptografia.app) |
| 🔎 Diagnosis | PQC / agent-security diagnosis from **US$400** |

## The Sec/AI-first family

| Repo | What it does |
|---|---|
| [pqc-scan](https://github.com/criptografia-app/pqc-scan) | PQC inventory Action |
| [agent-guardrails](https://github.com/criptografia-app/agent-guardrails) | agent/MCP config scan |
| [mcp-audit](https://github.com/criptografia-app/mcp-audit) | MCP blast-radius audit |
| [agent-pentest](https://github.com/criptografia-app/agent-pentest) | authorized agent pentest |
| [token-usage](https://github.com/criptografia-app/token-usage) | LLM cost + budget gate | ← **you are here**
| [prompt-injection-suite](https://github.com/criptografia-app/prompt-injection-suite) | injection test suite |
| [private-desk-lite](https://github.com/criptografia-app/private-desk-lite) | fail-closed policy engine |
| [pqc-roadmap](https://github.com/criptografia-app/pqc-roadmap) | PQC migration roadmap |
| [secops-panel](https://github.com/criptografia-app/secops-panel) | SecOps dashboard demo |
| [genesis-card-kit](https://github.com/criptografia-app/genesis-card-kit) | cold-storage onboarding |

## Honest status

Beta, pre-revenue, building in public. No clients or traction claimed, no
certifications claimed. Findings are leads for human review — not a guarantee
of safety and not a compliance certificate.

## License

MIT — see [LICENSE](LICENSE).

<p align="center">
  <a href="https://criptografia.app"><img src="https://raw.githubusercontent.com/criptografia-app/www.criptografia.app/main/assets/img/logo-turing.png" alt="CRIPTOGRAFIA" width="44"></a><br>
  <sub><strong>CRIPTOGRAFIA</strong> · Sec/AI-first · security that can't lose your sats</sub>
</p>
