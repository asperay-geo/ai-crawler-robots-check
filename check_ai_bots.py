#!/usr/bin/env python3
"""Zero-dependency robots.txt checker for major AI search crawlers."""

import sys
import urllib.request
from urllib.robotparser import RobotFileParser

BOTS = [
    ("OAI-SearchBot", "ChatGPT Search"),
    ("ChatGPT-User", "ChatGPT Live User Fetch"),
    ("GPTBot", "OpenAI Crawler"),
    ("PerplexityBot", "Perplexity"),
    ("ClaudeBot", "Anthropic Claude"),
    ("Googlebot", "Google Search / AI Overviews"),
    ("Google-Extended", "Google AI"),
    ("bingbot", "Bing / ChatGPT Index"),
]


def normalize_domain(raw: str) -> str:
    domain = raw.strip().removeprefix("https://").removeprefix("http://").split("/")[0]
    return f"https://{domain}"


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python3 check_ai_bots.py <domain>")
        return 1

    base_url = normalize_domain(sys.argv[1])
    robots_url = f"{base_url}/robots.txt"
    print(f"Checking {robots_url} ...\n")

    req = urllib.request.Request(robots_url, headers={"User-Agent": "ai-crawler-robots-check/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            content = resp.read().decode("utf-8", errors="replace")
    except Exception as exc:
        print(f"Could not fetch robots.txt ({exc}). Crawlers generally treat 404 as allow-all, 403/5xx as blocked.")
        return 1

    rp = RobotFileParser()
    rp.parse(content.splitlines())

    print(f"{'Crawler':<18} {'Platform':<28} {'Root (/) Access'}")
    print("-" * 64)
    for bot, label in BOTS:
        allowed = rp.can_fetch(bot, f"{base_url}/")
        status = "ALLOWED" if allowed else "BLOCKED"
        print(f"{bot:<18} {label:<28} {status}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
