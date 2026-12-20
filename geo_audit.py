#!/usr/bin/env python3
"""
Asperay AI Crawler & GEO Visibility Audit CLI (v2.0)
Zero-dependency diagnostic tool to inspect whether AI search engines
(ChatGPT Search, Perplexity, Claude, Google AI) can actually access and parse your website.

Maintained by Asperay Engineering (https://geo.asperay.com)
License: MIT
"""

import argparse
import json
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

VERSION = "2.0.0"

USER_AGENTS = {
    "Browser": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "OAI-SearchBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot",
    "GPTBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; GPTBot/1.2; +https://openai.com/gptbot",
    "PerplexityBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot",
    "ClaudeBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; ClaudeBot/1.0; +claudebot@anthropic.com",
}

ROBOTS_BOTS = [
    "OAI-SearchBot",
    "GPTBot",
    "PerplexityBot",
    "ClaudeBot",
    "Google-Extended",
]

COMMERCIAL_SCHEMA_TYPES = {
    "Organization",
    "Corporation",
    "LocalBusiness",
    "ProfessionalService",
    "Service",
    "Product",
    "Offer",
    "FAQPage",
    "ManufacturingBusiness",
}

SSL_CTX = ssl.create_default_context()
SSL_CTX.check_hostname = False
SSL_CTX.verify_mode = ssl.CERT_NONE


def normalize_url(raw: str) -> str:
    raw = raw.strip()
    if not raw.startswith(("http://", "https://")):
        raw = "https://" + raw
    return raw


def fetch(url: str, ua: str, timeout: int = 8) -> dict:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": ua,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        },
    )
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as resp:
            body = resp.read(250_000).decode("utf-8", errors="ignore")
            return {
                "status": resp.status,
                "ms": round((time.time() - t0) * 1000),
                "headers": {k.lower(): v for k, v in resp.headers.items()},
                "body": body,
                "error": None,
            }
    except urllib.error.HTTPError as e:
        try:
            body = e.read(40_000).decode("utf-8", errors="ignore")
        except Exception:
            body = ""
        return {
            "status": e.code,
            "ms": round((time.time() - t0) * 1000),
            "headers": {k.lower(): v for k, v in e.headers.items()} if e.headers else {},
            "body": body,
            "error": f"HTTP {e.code}",
        }
    except Exception as e:
        return {
            "status": 0,
            "ms": round((time.time() - t0) * 1000),
            "headers": {},
            "body": "",
            "error": str(e)[:120],
        }


def parse_robots(robots_text: str) -> dict:
    lines = [re.sub(r"#.*$", "", ln).strip() for ln in robots_text.splitlines()]
    groups = []
    agents, rules = [], []
    for ln in lines:
        if not ln:
            if agents:
                groups.append((agents, rules))
                agents, rules = [], []
            continue
        m = re.match(r"^user-agent\s*:\s*(.+)$", ln, re.I)
        if m:
            if rules:
                groups.append((agents, rules))
                agents, rules = [], []
            agents.append(m.group(1).strip().lower())
            continue
        m2 = re.match(r"^(disallow|allow)\s*:\s*(.*)$", ln, re.I)
        if m2 and agents:
            rules.append((m2.group(1).lower(), m2.group(2).strip()))
    if agents:
        groups.append((agents, rules))

    result = {}
    for bot in ROBOTS_BOTS:
        b = bot.lower()
        matched = []
        source = "explicit"
        for ags, rls in groups:
            if b in ags:
                matched.extend(rls)
        if not matched:
            source = "wildcard"
            for ags, rls in groups:
                if "*" in ags:
                    matched.extend(rls)
        blocked = any(d == "disallow" and v == "/" for d, v in matched)
        allowed = any(d == "allow" and v == "/" for d, v in matched)
        result[bot] = f"BLOCKED ({source})" if (blocked and not allowed) else "ALLOWED"
    return {
        "bots": result,
        "has_sitemap": bool(re.search(r"^sitemap\s*:", robots_text, re.I | re.M)),
        "has_content_signal": "content-signal" in robots_text.lower(),
    }


def extract_visible_text_len(html: str) -> int:
    s = re.sub(r"<script[\s\S]*?</script>", " ", html, flags=re.I)
    s = re.sub(r"<style[\s\S]*?</style>", " ", s, flags=re.I)
    s = re.sub(r"<noscript[\s\S]*?</noscript>", " ", s, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    return len(re.sub(r"\s+", " ", s).strip())


def extract_jsonld_types(html: str) -> list:
    types = []
    for m in re.finditer(r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>([\s\S]*?)</script>', html, re.I):
        try:
            obj = json.loads(m.group(1).strip())
        except Exception:
            continue
        stack = [obj]
        while stack:
            cur = stack.pop()
            if isinstance(cur, dict):
                t = cur.get("@type")
                if isinstance(t, str):
                    types.append(t)
                elif isinstance(t, list):
                    types.extend(str(x) for x in t)
                for v in cur.values():
                    if isinstance(v, (dict, list)):
                        stack.append(v)
            elif isinstance(cur, list):
                stack.extend(cur)
    return sorted(set(types))


def audit_url(raw_url: str, timeout: int = 8) -> dict:
    url = normalize_url(raw_url)
    parsed = urllib.parse.urlparse(url)
    origin = f"{parsed.scheme}://{parsed.netloc}"

    robots_res = fetch(f"{origin}/robots.txt", USER_AGENTS["Browser"], timeout)
    robots_info = parse_robots(robots_res["body"]) if robots_res["status"] == 200 else {
        "bots": {b: f"HTTP_{robots_res['status']}" for b in ROBOTS_BOTS},
        "has_sitemap": False,
        "has_content_signal": False,
    }

    llms_res = fetch(f"{origin}/llms.txt", USER_AGENTS["Browser"], timeout)
    has_llms_txt = (
        llms_res["status"] == 200
        and len(llms_res["body"].strip()) > 40
        and "<html" not in llms_res["body"][:300].lower()
    )

    browser_res = fetch(url, USER_AGENTS["Browser"], timeout)
    visible_len = extract_visible_text_len(browser_res["body"])
    jsonld_types = extract_jsonld_types(browser_res["body"])
    commercial_schema = sorted(set(jsonld_types) & COMMERCIAL_SCHEMA_TYPES)

    live_bots = {}
    for bot in ["OAI-SearchBot", "GPTBot", "PerplexityBot", "ClaudeBot"]:
        r = fetch(url, USER_AGENTS[bot], timeout)
        body_low = r["body"][:2000].lower()
        blocked = (
            r["status"] in (403, 429, 503)
            or "just a moment..." in body_low
            or "attention required! | cloudflare" in body_low
            or ("access denied" in body_low and len(r["body"]) < 8000)
        )
        live_bots[bot] = {
            "status": r["status"],
            "ms": r["ms"],
            "blocked": blocked,
        }

    # 100 分制健康评分
    score = 100
    issues = []

    if robots_res["status"] >= 500:
        score -= 25
        issues.append(f"/robots.txt returned HTTP {robots_res['status']} (crawlers may pause indexing on 5xx).")
    elif robots_res["status"] == 403:
        score -= 30
        issues.append("/robots.txt is blocked by WAF/Challenge (HTTP 403).")
    elif robots_res["status"] != 200:
        score -= 5
        issues.append(f"/robots.txt returned HTTP {robots_res['status']}.")

    for bot, st in robots_info["bots"].items():
        if str(st).startswith("BLOCKED"):
            penalty = 20 if bot in ("OAI-SearchBot", "PerplexityBot") else 10
            score -= penalty
            issues.append(f"robots.txt blocks {bot} ({st}).")

    waf_blocked = [f"{b} (HTTP {v['status']})" for b, v in live_bots.items() if v["blocked"]]
    if waf_blocked:
        score -= 30
        issues.append("Live WAF/Server blocked AI bots: " + ", ".join(waf_blocked))

    if browser_res["status"] == 200 and visible_len < 400:
        score -= 20
        issues.append(f"Non-JS HTML contains very little text ({visible_len} chars) — possible CSR rendering gap.")

    if browser_res["status"] == 200 and not commercial_schema:
        score -= 15
        issues.append("Missing commercial JSON-LD entities (Organization / Service / Product / Offer).")

    if not has_llms_txt:
        score -= 5
        issues.append("No /llms.txt manifest detected.")

    score = max(0, score)

    return {
        "target_url": url,
        "score": score,
        "browser_http": browser_res["status"],
        "robots_http": robots_res["status"],
        "robots_bots": robots_info["bots"],
        "robots_has_sitemap": robots_info["has_sitemap"],
        "robots_has_content_signal": robots_info["has_content_signal"],
        "live_bot_http": live_bots,
        "has_llms_txt": has_llms_txt,
        "non_js_text_chars": visible_len,
        "jsonld_types": jsonld_types,
        "commercial_schema_found": commercial_schema,
        "issues": issues,
    }


def print_report(res: dict) -> None:
    print(f"\nAsperay AI Crawler & GEO Visibility Audit v{VERSION}")
    print("=" * 62)
    print(f"Target URL       : {res['target_url']}")
    print(f"Readiness Score  : {res['score']} / 100")
    print(f"Browser HTTP     : {res['browser_http']}  |  Non-JS Text: {res['non_js_text_chars']} chars")
    print(f"robots.txt HTTP  : {res['robots_http']}  |  Sitemap: {'Yes' if res['robots_has_sitemap'] else 'No'}  |  llms.txt: {'Yes' if res['has_llms_txt'] else 'No'}")
    print("-" * 62)
    print("AI Crawler Matrix (robots.txt rule vs. Live HTTP Response):")
    for bot in ["OAI-SearchBot", "GPTBot", "PerplexityBot", "ClaudeBot"]:
        r_rule = res["robots_bots"].get(bot, "-")
        live = res["live_bot_http"][bot]
        flag = "BLOCKED" if live["blocked"] or str(r_rule).startswith("BLOCKED") else "OK"
        print(f"  {bot:15s} | robots: {r_rule:18s} | live: HTTP {live['status']:<3d} ({live['ms']}ms)  [{flag}]")
    print("-" * 62)
    print(f"Commercial JSON-LD: {', '.join(res['commercial_schema_found']) or 'None detected'}")
    if res["issues"]:
        print("\nDetected Visibility Issues:")
        for idx, issue in enumerate(res["issues"], 1):
            print(f"  {idx}. {issue}")
    else:
        print("\nNo critical crawlability or baseline entity blockers detected.")
    print("=" * 62)
    print("Need multi-run AI buyer prompt benchmarks or non-intrusive edge remediation?")
    print("-> https://geo.asperay.com\n")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Check whether AI search crawlers (ChatGPT Search, Perplexity, Claude, Google AI) can access and parse your site."
    )
    parser.add_argument("url", help="Target website URL or domain (e.g. example.com)")
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    parser.add_argument("--timeout", type=int, default=8, help="HTTP timeout in seconds (default: 8)")
    args = parser.parse_args()

    res = audit_url(args.url, timeout=args.timeout)
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print_report(res)


if __name__ == "__main__":
    main()
