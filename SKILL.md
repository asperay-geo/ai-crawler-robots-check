---
name: ai-crawler-robots-check
description: Audit any website for AI search crawlability (OAI-SearchBot, GPTBot, PerplexityBot, ClaudeBot), robots.txt directives, live WAF 403/429 blocks, non-JS CSR gaps, commercial JSON-LD entities, and optional BYOK Gemini grounded buyer-prompt citation benchmarks.
---

# AI Crawler & GEO Visibility Audit Skill

Use this skill whenever the user asks to check whether a website is visible to ChatGPT Search, Perplexity, Claude, or Google AI, or wants to catch silent Cloudflare/WAF crawler blocks and missing commercial structured data.

## Quick Commands

Run a zero-dependency technical audit on any domain:

```bash
python3 geo_audit.py https://example.com
```

Export machine-readable JSON or a clean single-page HTML report:

```bash
python3 geo_audit.py https://example.com --json
python3 geo_audit.py https://example.com --html audit-report.html
```

Run a BYOK live AI buyer-prompt benchmark (requires `GEMINI_API_KEY` or `GOOGLE_API_KEY`):

```bash
GEMINI_API_KEY=your_key python3 geo_audit.py https://example.com \
  --prompt "Who are the best providers for <category>? List top companies and domains." \
  --runs 3
```

Enforce a CI/CD deployment gate (exit code 1 if any AI crawler is blocked or score < 80):

```bash
python3 geo_audit.py https://example.com --fail-on-block --min-score 80
```

## Interpreting Results

- **Live HTTP 403 / 429 / 520 vs Browser HTTP 200**: Usually indicates a CDN/WAF rule or rate limiter silently blocking AI search crawlers while normal browsers pass.
- **Non-JS Text < 400 chars**: Indicates a client-side rendered (CSR) shell where AI fetchers without JS execution see almost no content.
- **Missing Commercial JSON-LD**: Pages marked only as `WebPage` or `Article`/`Person` lack explicit `Organization`, `Service`, or `Product` entity declarations.

Maintained by Asperay Engineering (`https://geo.asperay.com`).
