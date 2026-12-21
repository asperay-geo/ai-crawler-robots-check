<h1 align="center">Asperay AI Crawler &amp; GEO Visibility Audit</h1>

<p align="center">
  <strong>Zero-dependency CLI · CI/CD GitHub Action · BYOK Live AI Citation Benchmark · Public Workbench</strong>
</p>

<p align="center">
  Catch silent Cloudflare/WAF blocks against <code>OAI-SearchBot</code>, <code>GPTBot</code>, <code>PerplexityBot</code>, and <code>ClaudeBot</code>, audit commercial <code>JSON-LD</code> &amp; <code>/llms.txt</code>, export single-page HTML reports, and run live BYOK buyer-prompt benchmarks — with <strong>no paid SaaS key required</strong>.
</p>

<p align="center">
  <a href="https://asperay-geo.github.io/ai-crawler-robots-check/">Live Public Benchmark (15 Brands)</a> ·
  <a href="https://geo.asperay.com">Asperay GEO</a> ·
  <a href="SKILL.md">Agent SKILL.md</a> ·
  <a href="README.zh-CN.md">简体中文</a>
</p>

---

## See It in Action

### 1. Terminal Audit &amp; Single-Page HTML Export

Run a 5-second diagnostic on any domain with standard Python 3.9+ (zero `pip install` needed):

<p align="center">
  <img src="./docs/assets/cli-preview.png" alt="Asperay AI Crawler Audit CLI Output" width="100%" />
</p>

### 2. Public Benchmark Workbench (15 Leading Brands)

Explore live archived audits across Vercel, Supabase, Cloudflare, Netlify, Notion, Sentry, Resend, Linear, PostHog, Figma, Xometry, Protolabs, PCBWay, and JLCPCB in our static web workbench (`docs/index.html` / [GitHub Pages](https://asperay-geo.github.io/ai-crawler-robots-check/)):

<p align="center">
  <img src="./docs/assets/workbench-preview.png" alt="Asperay Public AI Crawler Benchmark Workbench" width="100%" />
</p>

---

## Why We Built This

In our December 2026 field study across **106 Google Top-30 B2B manufacturing sites** and **34 FABTECH 2026 exhibitors** (with 36 live grounded buyer prompts):

| Field Benchmark Metric | Observed Result |
| :--- | :---: |
| Google Top-30 pure manufacturing sites appearing **0 / 6 times** in live AI buyer prompts | **71.4% (15 / 21)** |
| Sites that already deployed `/llms.txt` yet still scored **0%** AI recommendations | **60.0% (3 / 5)** |
| Sites where browsers got `HTTP 200` while AI crawlers silently hit `403` / `429` / `520` | **28.6% (6 / 21)** |
| Sites missing core commercial `JSON-LD` (`Organization` / `Service` / `Product`) | **61.9% (13 / 21)** |

High Google rankings — and even publishing `/llms.txt` — do not help if a CDN rate limit, WAF rule, CSR rendering shell, or default CMS blog schema quietly shuts AI engines out.

---

## Quick Start

### One-Line Install (macOS / Linux)

```bash
curl -fsSL https://raw.githubusercontent.com/asperay-geo/ai-crawler-robots-check/main/install.sh | sh
asperay-geo https://example.com
```

### Run Directly (Zero Dependencies, Python 3.9+)

```bash
# 1. Instant AI crawler + schema + llms.txt audit
python3 geo_audit.py https://example.com

# 2. Export a clean single-page HTML diagnostic report
python3 geo_audit.py https://example.com --html report.html

# 3. Machine-readable JSON output
python3 geo_audit.py https://example.com --json

# 4. BYOK live AI buyer-prompt benchmark (uses your own Gemini API key, zero SaaS lock-in)
GEMINI_API_KEY=your_key python3 geo_audit.py https://example.com \
  --prompt "Who are the best custom CNC machining providers? List top companies and domains." \
  --runs 3 --html report.html
```

---

## CI/CD GitHub Action (Prevent Accidental AI Crawler Blocks)

Drop this into `.github/workflows/ai-crawler-check.yml` so every deployment verifies your CDN/WAF did not accidentally start returning `403` or `429` to AI search crawlers:

```yaml
name: AI Crawler & GEO Check
on:
  push:
    branches: [main]
  schedule:
    - cron: '0 9 * * 1'

jobs:
  geo-audit:
    runs-on: ubuntu-latest
    steps:
      - uses: asperay-geo/ai-crawler-robots-check@main
        with:
          url: 'https://yourdomain.com'
          min-score: '80'
          fail-on-block: 'true'
          html-report: 'geo-audit-report.html'
```

---

## Coding Agent Support (`SKILL.md`)

This repository includes a standard [`SKILL.md`](./SKILL.md) so coding agents (Claude Code, Codex, Antigravity, Cursor) can run AI crawlability and BYOK citation checks directly during technical SEO or deployment reviews.

---

## What It Checks

1. **`robots.txt` AI Directives**: Parses explicit and wildcard rules for `OAI-SearchBot`, `GPTBot`, `PerplexityBot`, `ClaudeBot`, and `Google-Extended`, plus `Sitemap` and Cloudflare `Content-Signal` flags.
2. **Live WAF / Rate-Limit Simulation**: Concurrently probes the target URL with standard AI crawler User-Agents to catch silent `HTTP 403`, `HTTP 429`, `HTTP 520`, and Cloudflare challenge pages.
3. **Non-JS HTML Readability (CSR Risk)**: Measures static visible text without JavaScript execution.
4. **Commercial Entity Schema (`JSON-LD`)**: Checks for `Organization`, `Service`, `Product`, `Offer`, `FAQPage`, `SoftwareApplication`, and `sameAs` entity links.
5. **Baseline Hygiene**: Verifies `/llms.txt`, `<link rel="canonical">`, `meta description`, `H1`, `noindex/noai`, and TTFB.
6. **BYOK Live Citation Benchmark (`--prompt`)**: Optionally runs multi-turn grounded Gemini queries using your own API key to report mention rate, citation rate, and top cited competitor domains.

---

## Need Non-Intrusive Edge Remediation?

This CLI handles **technical crawlability, CI guardrails, and baseline BYOK sampling**. For full multi-engine buyer benchmarking and non-intrusive Cloudflare Workers edge remediation on legacy B2B sites, visit **[https://geo.asperay.com](https://geo.asperay.com)**.

## License

MIT License — see [LICENSE](./LICENSE).
