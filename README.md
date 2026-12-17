# ai-crawler-robots-check

A tiny, zero-dependency Python 3 script to check whether a domain's `robots.txt` allows or blocks major AI search crawlers.

## Supported Crawlers
- `OAI-SearchBot` (ChatGPT Search)
- `ChatGPT-User` (ChatGPT Live Fetch)
- `GPTBot` (OpenAI)
- `PerplexityBot` (Perplexity)
- `ClaudeBot` (Anthropic)
- `Googlebot` / `Google-Extended`
- `bingbot` (Bing / ChatGPT Search Index)

## Usage

```bash
python3 check_ai_bots.py geo.asperay.com
```

Requires Python 3.8+ (standard library only, no external packages).

## Why this matters
Many legacy B2B and e-commerce websites unintentionally block AI search crawlers in `robots.txt`, making their product specifications invisible to ChatGPT Search and Perplexity.

For full multi-engine visibility diagnostics, non-intrusive deployment, and first-party AI citation tracking, see [geo.asperay.com](https://geo.asperay.com).
