#!/usr/bin/env python3
"""
Asperay AI Crawler & GEO Visibility Audit CLI (v3.0.0)
Zero-dependency diagnostic tool + BYOK live AI citation benchmark + CI/CD gate.

Checks whether AI search engines (ChatGPT Search, Perplexity, Claude, Google AI)
can actually crawl, parse, and cite your website — without requiring any paid SaaS key.

Maintained by Asperay Engineering (https://geo.asperay.com)
License: MIT
"""

import argparse
import concurrent.futures
import html as html_lib
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

VERSION = "3.0.0"

USER_AGENTS = {
    "Browser": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "OAI-SearchBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot",
    "GPTBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; GPTBot/1.2; +https://openai.com/gptbot",
    "PerplexityBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot",
    "ClaudeBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; ClaudeBot/1.0; +claudebot@anthropic.com",
}

LIVE_BOTS = ["OAI-SearchBot", "GPTBot", "PerplexityBot", "ClaudeBot"]
ROBOTS_BOTS = ["OAI-SearchBot", "GPTBot", "PerplexityBot", "ClaudeBot", "Google-Extended"]

COMMERCIAL_SCHEMA_TYPES = {
    "Organization",
    "Corporation",
    "LocalBusiness",
    "ProfessionalService",
    "Service",
    "Product",
    "Offer",
    "FAQPage",
    "SoftwareApplication",
    "ManufacturingBusiness",
}

SSL_CTX = ssl.create_default_context()
SSL_CTX.check_hostname = False
SSL_CTX.verify_mode = ssl.CERT_NONE


def ctext(text: str, code: str, use_color: bool) -> str:
    if not use_color:
        return text
    return f"\033[{code}m{text}\033[0m"


def normalize_url(raw: str) -> str:
    raw = raw.strip()
    if not raw.startswith(("http://", "https://")):
        raw = "https://" + raw
    return raw


def root_domain(url: str) -> str:
    host = urllib.parse.urlparse(url).netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    return host.split(":")[0]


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
            body = resp.read(280_000).decode("utf-8", errors="ignore")
            return {
                "status": resp.status,
                "ms": round((time.time() - t0) * 1000),
                "headers": {k.lower(): v for k, v in resp.headers.items()},
                "body": body,
                "final_url": resp.geturl(),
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
            "final_url": url,
            "error": f"HTTP {e.code}",
        }
    except Exception as e:
        return {
            "status": 0,
            "ms": round((time.time() - t0) * 1000),
            "headers": {},
            "body": "",
            "final_url": url,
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


def extract_visible_text_len(html_str: str) -> int:
    s = re.sub(r"<script[\s\S]*?</script>", " ", html_str, flags=re.I)
    s = re.sub(r"<style[\s\S]*?</style>", " ", s, flags=re.I)
    s = re.sub(r"<noscript[\s\S]*?</noscript>", " ", s, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    return len(re.sub(r"\s+", " ", s).strip())


def extract_jsonld_info(html_str: str) -> tuple:
    types = []
    has_sameas = False
    for m in re.finditer(r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>([\s\S]*?)</script>', html_str, re.I):
        raw = m.group(1).strip()
        if "sameas" in raw.lower():
            has_sameas = True
        try:
            obj = json.loads(raw)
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
    return sorted(set(types)), has_sameas


def run_gemini_byok_benchmark(domain: str, prompt: str, runs: int, model: str, api_key: str) -> dict:
    """BYOK live grounded citation sampling via Google Gemini API (no SaaS account required)."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={urllib.parse.quote(api_key)}"
    base = domain.split(".")[0].lower()
    tokens = [domain.lower()] + ([base] if len(base) >= 4 else [])

    mentioned = 0
    cited = 0
    competitor_counts = {}
    run_logs = []

    for i in range(1, runs + 1):
        payload = json.dumps({
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "tools": [{"google_search": {}}],
        }).encode("utf-8")
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=45, context=SSL_CTX) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            cand = (data.get("candidates") or [{}])[0]
            parts = cand.get("content", {}).get("parts") or []
            text = "\n".join(p.get("text", "") for p in parts if isinstance(p, dict))
            chunks = (cand.get("groundingMetadata") or {}).get("groundingChunks") or []
            sources = list(dict.fromkeys((c.get("web") or {}).get("title", "").strip().lower() for c in chunks if (c.get("web") or {}).get("title")))
            is_cited = any(domain.lower() in s for s in sources)
            is_mentioned = is_cited or any(tok in text.lower() for tok in tokens)
            if is_cited:
                cited += 1
            if is_mentioned:
                mentioned += 1
            for s in sources:
                if domain.lower() not in s:
                    competitor_counts[s] = competitor_counts.get(s, 0) + 1
            run_logs.append({"run": i, "mentioned": is_mentioned, "cited": is_cited, "sources": sources[:6]})
        except Exception as e:
            run_logs.append({"run": i, "error": str(e)[:120]})
        if i < runs:
            time.sleep(0.4)

    top_competitors = sorted(competitor_counts.items(), key=lambda x: -x[1])[:8]
    return {
        "provider": "gemini-grounded-byok",
        "model": model,
        "prompt": prompt,
        "runs": runs,
        "mentioned_runs": mentioned,
        "cited_runs": cited,
        "mention_rate_pct": round(mentioned / max(runs, 1) * 100, 1),
        "citation_rate_pct": round(cited / max(runs, 1) * 100, 1),
        "top_cited_domains": [{"domain": k, "hits": v} for k, v in top_competitors],
        "run_logs": run_logs,
    }


def audit_url(raw_url: str, timeout: int = 8) -> dict:
    url = normalize_url(raw_url)
    parsed = urllib.parse.urlparse(url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    dom = root_domain(url)

    # 并发抓取基准、robots、llms 和四大 AI 爬虫，提速 4x
    with concurrent.futures.ThreadPoolExecutor(max_workers=7) as ex:
        f_robots = ex.submit(fetch, f"{origin}/robots.txt", USER_AGENTS["Browser"], timeout)
        f_llms = ex.submit(fetch, f"{origin}/llms.txt", USER_AGENTS["Browser"], timeout)
        f_browser = ex.submit(fetch, url, USER_AGENTS["Browser"], timeout)
        f_bots = {b: ex.submit(fetch, url, USER_AGENTS[b], timeout) for b in LIVE_BOTS}

        robots_res = f_robots.result()
        llms_res = f_llms.result()
        browser_res = f_browser.result()
        bot_raw = {b: fut.result() for b, fut in f_bots.items()}

    robots_info = parse_robots(robots_res["body"]) if robots_res["status"] == 200 else {
        "bots": {b: f"HTTP_{robots_res['status']}" for b in ROBOTS_BOTS},
        "has_sitemap": False,
        "has_content_signal": False,
    }

    has_llms_txt = (
        llms_res["status"] == 200
        and len(llms_res["body"].strip()) > 40
        and "<html" not in llms_res["body"][:300].lower()
    )

    body = browser_res["body"]
    visible_len = extract_visible_text_len(body)
    jsonld_types, has_sameas = extract_jsonld_info(body)
    commercial_schema = sorted(set(jsonld_types) & COMMERCIAL_SCHEMA_TYPES)

    has_canonical = bool(re.search(r'<link[^>]+rel=["\']canonical["\']', body, re.I))
    has_meta_desc = bool(re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\'][^"\']+["\']', body, re.I))
    h1_count = len(re.findall(r"<h1\b[^>]*>", body, re.I))
    meta_robots = " ".join(re.findall(r'<meta[^>]+name=["\']robots["\'][^>]+content=["\']([^"\']+)["\']', body, re.I))
    x_robots = browser_res["headers"].get("x-robots-tag", "")
    has_noindex = "noindex" in meta_robots.lower() or "noindex" in x_robots.lower() or "noai" in meta_robots.lower()

    live_bots = {}
    for bot in LIVE_BOTS:
        r = bot_raw[bot]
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

    score = 100
    issues = []
    any_crawler_blocked = False

    if robots_res["status"] >= 500:
        score -= 25
        issues.append(f"/robots.txt returned HTTP {robots_res['status']} (crawlers may pause indexing on 5xx).")
    elif robots_res["status"] == 403:
        score -= 30
        any_crawler_blocked = True
        issues.append("/robots.txt is blocked by WAF/Challenge (HTTP 403).")
    elif robots_res["status"] != 200:
        score -= 5
        issues.append(f"/robots.txt returned HTTP {robots_res['status']}.")

    for bot, st in robots_info["bots"].items():
        if str(st).startswith("BLOCKED"):
            any_crawler_blocked = True
            penalty = 20 if bot in ("OAI-SearchBot", "PerplexityBot") else 10
            score -= penalty
            issues.append(f"robots.txt blocks {bot} ({st}).")

    waf_blocked = [f"{b} (HTTP {v['status']})" for b, v in live_bots.items() if v["blocked"]]
    if waf_blocked:
        any_crawler_blocked = True
        score -= 30
        issues.append("Live WAF/Server blocked AI crawlers: " + ", ".join(waf_blocked))

    if has_noindex:
        score -= 25
        issues.append("Page declares noindex/noai in meta robots or X-Robots-Tag.")

    if browser_res["status"] == 200 and visible_len < 400:
        score -= 20
        issues.append(f"Non-JS HTML contains very little text ({visible_len} chars) — possible CSR rendering gap.")

    if browser_res["status"] == 200 and not commercial_schema:
        score -= 15
        issues.append("Missing commercial JSON-LD entities (Organization / Service / Product / Offer).")

    if browser_res["status"] == 200 and not has_canonical:
        score -= 5
        issues.append("Missing <link rel=\"canonical\"> declaration.")

    if not has_llms_txt:
        score -= 5
        issues.append("No /llms.txt manifest detected.")

    score = max(0, score)

    return {
        "audited_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "domain": dom,
        "target_url": url,
        "score": score,
        "any_crawler_blocked": any_crawler_blocked,
        "browser_http": browser_res["status"],
        "ttfb_ms": browser_res["ms"],
        "robots_http": robots_res["status"],
        "robots_bots": robots_info["bots"],
        "robots_has_sitemap": robots_info["has_sitemap"],
        "robots_has_content_signal": robots_info["has_content_signal"],
        "live_bot_http": live_bots,
        "has_llms_txt": has_llms_txt,
        "has_canonical": has_canonical,
        "has_meta_desc": has_meta_desc,
        "has_sameas": has_sameas,
        "h1_count": h1_count,
        "has_noindex": has_noindex,
        "non_js_text_chars": visible_len,
        "jsonld_types": jsonld_types,
        "commercial_schema_found": commercial_schema,
        "issues": issues,
    }


def render_html_report(res: dict) -> str:
    esc = html_lib.escape
    score = res["score"]
    score_color = "#16a34a" if score >= 85 else ("#d97706" if score >= 60 else "#dc2626")

    bot_rows = []
    for b in LIVE_BOTS:
        rule = res["robots_bots"].get(b, "-")
        lv = res["live_bot_http"][b]
        is_bad = lv["blocked"] or str(rule).startswith("BLOCKED")
        badge = '<span class="pill bad">BLOCKED</span>' if is_bad else '<span class="pill ok">ALLOWED</span>'
        bot_rows.append(
            f"<tr><td><code>{esc(b)}</code></td><td>{esc(str(rule))}</td>"
            f"<td>HTTP {lv['status']} ({lv['ms']}ms)</td><td>{badge}</td></tr>"
        )

    issues_html = (
        "".join(f"<li>{esc(i)}</li>" for i in res["issues"])
        if res["issues"]
        else "<li class='ok-text'>No critical crawlability or baseline entity blockers detected.</li>"
    )

    byok_html = ""
    if res.get("ai_benchmark"):
        bm = res["ai_benchmark"]
        comp_rows = "".join(
            f"<tr><td>{esc(c['domain'])}</td><td>{c['hits']} / {bm['runs']}</td></tr>"
            for c in bm.get("top_cited_domains", [])[:6]
        ) or "<tr><td colspan='2'>No competitor citations captured.</td></tr>"
        byok_html = f"""
        <section class="card">
          <h2>Live AI Buyer Prompt Benchmark (BYOK)</h2>
          <p class="muted">Prompt: <em>{esc(bm['prompt'])}</em> · Model: <code>{esc(bm['model'])}</code></p>
          <div class="grid3">
            <div class="stat"><div class="lbl">Mention Rate</div><div class="val">{bm['mention_rate_pct']}%</div><div class="sub">{bm['mentioned_runs']} / {bm['runs']} runs</div></div>
            <div class="stat"><div class="lbl">Citation Rate</div><div class="val">{bm['citation_rate_pct']}%</div><div class="sub">{bm['cited_runs']} / {bm['runs']} runs</div></div>
            <div class="stat"><div class="lbl">Top Competitor</div><div class="val sm">{esc(bm['top_cited_domains'][0]['domain']) if bm.get('top_cited_domains') else 'N/A'}</div><div class="sub">Most frequently cited</div></div>
          </div>
          <table><thead><tr><th>Cited Competitor Domain</th><th>Citation Frequency</th></tr></thead><tbody>{comp_rows}</tbody></table>
        </section>"""

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>AI Search Visibility Audit — {esc(res['domain'])}</title>
<style>
  :root {{ --bg:#ffffff; --card:#fafafa; --border:#e5e7eb; --text:#111827; --muted:#6b7280; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; padding:32px 20px; font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif; background:var(--bg); color:var(--text); line-height:1.55; }}
  .wrap {{ max-width:860px; margin:0 auto; }}
  header {{ display:flex; justify-content:space-between; align-items:flex-end; border-bottom:1px solid var(--border); padding-bottom:18px; margin-bottom:24px; gap:16px; flex-wrap:wrap; }}
  .kicker {{ font-size:12px; font-weight:700; letter-spacing:0.08em; color:var(--muted); text-transform:uppercase; }}
  h1 {{ margin:4px 0 0; font-size:26px; letter-spacing:-0.02em; }}
  h2 {{ margin:0 0 12px; font-size:16px; }}
  .score {{ font-size:42px; font-weight:800; color:{score_color}; line-height:1; }}
  .score small {{ font-size:16px; color:var(--muted); font-weight:600; }}
  .grid4 {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(160px,1fr)); gap:12px; margin-bottom:20px; }}
  .grid3 {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:12px; margin:14px 0; }}
  .stat {{ background:var(--card); border:1px solid var(--border); border-radius:12px; padding:14px 16px; }}
  .stat .lbl {{ font-size:12px; color:var(--muted); }}
  .stat .val {{ font-size:22px; font-weight:700; margin-top:4px; }}
  .stat .val.sm {{ font-size:16px; word-break:break-all; }}
  .stat .sub {{ font-size:12px; color:var(--muted); margin-top:2px; }}
  .card {{ background:var(--card); border:1px solid var(--border); border-radius:14px; padding:18px 20px; margin-bottom:18px; }}
  table {{ width:100%; border-collapse:collapse; font-size:14px; }}
  th, td {{ text-align:left; padding:10px 8px; border-bottom:1px solid var(--border); }}
  th {{ font-size:12px; color:var(--muted); text-transform:uppercase; }}
  .pill {{ display:inline-block; padding:2px 10px; border-radius:999px; font-size:12px; font-weight:700; }}
  .pill.ok {{ background:#dcfce7; color:#166534; }}
  .pill.bad {{ background:#fee2e2; color:#991b1b; }}
  ul {{ margin:0; padding-left:20px; font-size:14px; }}
  li {{ margin-bottom:6px; }}
  .muted {{ color:var(--muted); font-size:13px; margin:0 0 10px; }}
  footer {{ margin-top:28px; padding-top:14px; border-top:1px solid var(--border); font-size:12px; color:var(--muted); display:flex; justify-content:space-between; flex-wrap:wrap; gap:8px; }}
  a {{ color:#111827; }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <div class="kicker">Asperay AI Crawler &amp; GEO Visibility Audit v{VERSION}</div>
      <h1>{esc(res['domain'])}</h1>
      <div class="muted">{esc(res['target_url'])} · Audited {esc(res['audited_at'])}</div>
    </div>
    <div class="score">{score}<small> / 100</small></div>
  </header>

  <div class="grid4">
    <div class="stat"><div class="lbl">Browser HTTP</div><div class="val">{res['browser_http']}</div><div class="sub">TTFB {res['ttfb_ms']}ms</div></div>
    <div class="stat"><div class="lbl">Non-JS Text</div><div class="val">{res['non_js_text_chars']}</div><div class="sub">Static HTML chars</div></div>
    <div class="stat"><div class="lbl">robots.txt / llms.txt</div><div class="val">{res['robots_http']} / {'Yes' if res['has_llms_txt'] else 'No'}</div><div class="sub">Sitemap: {'Yes' if res['robots_has_sitemap'] else 'No'}</div></div>
    <div class="stat"><div class="lbl">Commercial Schema</div><div class="val">{len(res['commercial_schema_found'])}</div><div class="sub">sameAs: {'Yes' if res['has_sameas'] else 'No'}</div></div>
  </div>

  <section class="card">
    <h2>AI Crawler Access Matrix</h2>
    <table>
      <thead><tr><th>Crawler</th><th>robots.txt Directive</th><th>Live HTTP Response</th><th>Status</th></tr></thead>
      <tbody>{"".join(bot_rows)}</tbody>
    </table>
  </section>

  {byok_html}

  <section class="card">
    <h2>Detected Technical &amp; Entity Findings</h2>
    <ul>{issues_html}</ul>
  </section>

  <footer>
    <span>Generated by open-source CLI: <strong>asperay-geo/ai-crawler-robots-check</strong></span>
    <span>Non-intrusive B2B GEO engineering: <a href="https://geo.asperay.com">https://geo.asperay.com</a></span>
  </footer>
</div>
</body>
</html>"""


def print_report(res: dict, use_color: bool = True) -> None:
    score = res["score"]
    sc_code = "32;1" if score >= 85 else ("33;1" if score >= 60 else "31;1")
    print()
    print(ctext(f"Asperay AI Crawler & GEO Visibility Audit v{VERSION}", "1", use_color))
    print("=" * 68)
    print(f"Target URL       : {res['target_url']}")
    print(f"Readiness Score  : {ctext(f'{score} / 100', sc_code, use_color)}")
    print(f"Browser HTTP     : {res['browser_http']} ({res['ttfb_ms']}ms)  |  Non-JS Text: {res['non_js_text_chars']} chars")
    print(f"robots.txt HTTP  : {res['robots_http']}  |  Sitemap: {'Yes' if res['robots_has_sitemap'] else 'No'}  |  llms.txt: {'Yes' if res['has_llms_txt'] else 'No'}")
    print(f"Canonical / H1   : {'Yes' if res['has_canonical'] else 'No'} / {res['h1_count']}  |  sameAs: {'Yes' if res['has_sameas'] else 'No'}")
    print("-" * 68)
    print(ctext("AI Crawler Matrix (robots.txt vs. Live HTTP):", "1", use_color))
    for bot in LIVE_BOTS:
        r_rule = res["robots_bots"].get(bot, "-")
        live = res["live_bot_http"][bot]
        is_bad = live["blocked"] or str(r_rule).startswith("BLOCKED")
        flag = ctext("[BLOCKED]", "31;1", use_color) if is_bad else ctext("[OK]", "32;1", use_color)
        print(f"  {bot:15s} | robots: {r_rule:18s} | live: HTTP {live['status']:<3d} ({live['ms']:>4d}ms)  {flag}")
    print("-" * 68)
    print(f"Commercial JSON-LD: {', '.join(res['commercial_schema_found']) or 'None detected'}")

    if res.get("ai_benchmark"):
        bm = res["ai_benchmark"]
        print("-" * 68)
        print(ctext(f"Live AI Buyer Benchmark ({bm['model']}, {bm['runs']} runs):", "1", use_color))
        print(f"  Mention Rate : {bm['mention_rate_pct']}% ({bm['mentioned_runs']}/{bm['runs']})  |  Citation Rate: {bm['citation_rate_pct']}% ({bm['cited_runs']}/{bm['runs']})")
        if bm.get("top_cited_domains"):
            top_str = ", ".join(f"{c['domain']} ({c['hits']}/{bm['runs']})" for c in bm["top_cited_domains"][:5])
            print(f"  Top Cited    : {top_str}")

    if res["issues"]:
        print("\n" + ctext("Detected Visibility Issues:", "33;1", use_color))
        for idx, issue in enumerate(res["issues"], 1):
            print(f"  {idx}. {issue}")
    else:
        print("\n" + ctext("No critical crawlability or baseline entity blockers detected.", "32;1", use_color))
    print("=" * 68)
    print("Full multi-engine citation audits & non-intrusive edge remediation:")
    print("-> https://geo.asperay.com\n")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Check whether AI search crawlers (ChatGPT Search, Perplexity, Claude, Google AI) can access, parse, and cite your website."
    )
    parser.add_argument("url", help="Target website URL or domain (e.g. example.com)")
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    parser.add_argument("--html", metavar="FILE", help="Export a clean single-page HTML audit report")
    parser.add_argument("--prompt", help="Optional BYOK buyer prompt to run live Gemini grounded citation sampling (requires GEMINI_API_KEY or GOOGLE_API_KEY)")
    parser.add_argument("--runs", type=int, default=3, help="Number of live AI benchmark runs when --prompt is set (default: 3)")
    parser.add_argument("--model", default="gemini-2.5-flash-lite", help="Gemini model for --prompt BYOK benchmark")
    parser.add_argument("--timeout", type=int, default=8, help="HTTP timeout in seconds (default: 8)")
    parser.add_argument("--min-score", type=int, default=0, help="CI gate: exit with code 1 if score is below threshold")
    parser.add_argument("--fail-on-block", action="store_true", help="CI gate: exit with code 1 if any major AI crawler is blocked")
    parser.add_argument("--no-color", action="store_true", help="Disable ANSI colors in terminal output")
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    args = parser.parse_args()

    res = audit_url(args.url, timeout=args.timeout)

    if args.prompt:
        api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        if not api_key:
            print("Error: --prompt requires GEMINI_API_KEY or GOOGLE_API_KEY in environment.", file=sys.stderr)
            sys.exit(2)
        res["ai_benchmark"] = run_gemini_byok_benchmark(res["domain"], args.prompt, max(1, args.runs), args.model, api_key)

    if args.html:
        out_p = Path(args.html)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(render_html_report(res), encoding="utf-8")

    if args.json:
        print(json.dumps(res, indent=2))
    else:
        use_color = sys.stdout.isatty() and not args.no_color and not os.environ.get("NO_COLOR")
        print_report(res, use_color=use_color)
        if args.html:
            print(f"HTML report saved to: {args.html}")

    # CI/CD gate checks
    if args.fail_on_block and res["any_crawler_blocked"]:
        sys.exit(1)
    if args.min_score > 0 and res["score"] < args.min_score:
        sys.exit(1)


if __name__ == "__main__":
    main()
