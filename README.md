# AI Crawler & GEO Visibility Audit CLI

Zero-dependency Python CLI maintained by **[Asperay GEO](https://geo.asperay.com)** to quickly inspect whether major AI search crawlers (`OAI-SearchBot`, `GPTBot`, `PerplexityBot`, `ClaudeBot`, `Google-Extended`) can actually reach, crawl, and extract commercial entities from your website.

## Why We Built This

In our December 2026 benchmark of **21 Google Top-30 B2B manufacturing websites** (across custom CNC machining, injection molding, and turnkey PCB assembly):

| Benchmark Metric | Observed Result |
| :--- | :---: |
| Google Top-30 B2B sites appearing **0 times** across 6 live AI buyer queries | **71.4% (15 / 21)** |
| Sites that already deployed `/llms.txt` yet still scored **0%** AI recommendations | **60.0% (3 / 5)** |
| Sites where browsers got `HTTP 200` while AI crawlers hit `403` / `429` / `520` | **28.6% (6 / 21)** |
| Sites missing core commercial JSON-LD (`Organization` / `Service` / `Product`) | **61.9% (13 / 21)** |

High Google rankings—and even deploying `/llms.txt`—do not guarantee AI search visibility if a CDN rule, WAF rate limit, CSR rendering shell, or missing commercial entity layer quietly blocks AI engines.

## Quick Start

Requires Python 3.9+ (standard library only, **zero external dependencies**):

```bash
python3 geo_audit.py https://example.com
```

Output machine-readable JSON (useful for CI/CD checks):

```bash
python3 geo_audit.py https://example.com --json
```

## What It Checks

1. **`robots.txt` AI Crawler Directives**: Parses explicit and wildcard rules for `OAI-SearchBot`, `GPTBot`, `PerplexityBot`, `ClaudeBot`, and `Google-Extended`, plus `Sitemap` and Cloudflare `Content-Signal` flags.
2. **Live WAF / Server Status Simulation**: Sends live requests with standard AI crawler User-Agents to catch silent `HTTP 403`, `HTTP 429`, `HTTP 520`, and Cloudflare challenge walls that browsers never see.
3. **Non-JS HTML Readability (CSR Risk)**: Measures visible text extracted without JavaScript execution.
4. **Commercial Entity Schema (`JSON-LD`)**: Detects whether core business entities (`Organization`, `Service`, `Product`, `Offer`, `FAQPage`) are declared.
5. **`/llms.txt` Presence**: Checks whether a valid non-HTML `/llms.txt` manifest is served.

## Limitations & Full Multi-Engine Diagnostics

This CLI covers **technical crawlability and baseline entity hygiene**. Earning consistent citations in ChatGPT Search, Perplexity, and Google AI also requires multi-run buyer prompt benchmarking, competitor citation-gap analysis, and non-intrusive structured remediation.

Learn more at **[https://geo.asperay.com](https://geo.asperay.com)**.

## License

MIT License — see [LICENSE](LICENSE).
