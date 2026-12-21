<h1 align="center">Asperay AI 爬虫与 GEO 可见度体检工具</h1>

<p align="center">
  <strong>零依赖 Python CLI · CI/CD GitHub Action · BYOK 实时 AI 引用采样 · 15 家顶流品牌公开看板</strong>
</p>

<p align="center">
  一键排查 CDN / 防火墙对 <code>OAI-SearchBot</code>、<code>GPTBot</code>、<code>PerplexityBot</code>、<code>ClaudeBot</code> 的静默 403/429 拦截，检查商业实体 <code>JSON-LD</code>、<code>/llms.txt</code> 与非 JS 静态可读性，支持导出单页 HTML 报告与自带 Key 实时买方引用实测——<strong>完全免费，不绑定任何收费 SaaS 积分</strong>。
</p>

<p align="center">
  <a href="https://asperay-geo.github.io/ai-crawler-robots-check/">15 家顶流品牌在线看板</a> ·
  <a href="https://geo.asperay.com/zh">Asperay · 长路微明官网</a> ·
  <a href="SKILL.md">Agent SKILL.md</a> ·
  <a href="README.md">English</a>
</p>

---

## 效果预览

### 1. 终端实测与单页 HTML 诊断报告导出

只需 Python 3.9+（标准库零外部依赖），5 秒跑完单站体检并导出苹果极简风 HTML 报告：

<p align="center">
  <img src="./docs/assets/cli-preview.png" alt="Asperay AI Crawler Audit CLI Output" width="100%" />
</p>

### 2. 15 家顶流科技与制造品牌公开基准看板

仓库内置 Vercel、Supabase、Cloudflare、Netlify、Notion、Sentry、Resend、Linear、PostHog、Figma、Xometry、Protolabs、PCBWay、JLCPCB 等 15 家知名网站的公开实测存档，支持明暗主题切换与按行业筛选（详见 `docs/index.html` 或 [GitHub Pages 在线看板](https://asperay-geo.github.io/ai-crawler-robots-check/)）：

<p align="center">
  <img src="./docs/assets/workbench-preview.png" alt="Asperay Public AI Crawler Benchmark Workbench" width="100%" />
</p>

---

## 我们为什么要做这个工具

2026 年 12 月，Asperay（长路微明）团队实测了 **106 家谷歌前三页出海 B2B 制造独立站** 与 **34 家北美 FABTECH 2026 参展商**（配合 36 轮真实英文买方 AI 联网提问）：

| 实测指标 | 真实观测结果 |
| :--- | :---: |
| 谷歌前三页纯制造独立站在 6 轮 AI 买方推荐中出现 **0 次** 的比例 | **71.4% (15 / 21)** |
| 已经主动上线 `/llms.txt` 但 AI 推荐率依然为 **0%** 的站点 | **60.0% (3 / 5)** |
| 普通浏览器返回 `200 OK`，但 AI 爬虫遭遇 `403` / `429` / `520` 拦截 | **28.6% (6 / 21)** |
| 首页缺失核心商业实体 `JSON-LD`（`Organization` / `Service` / `Product`） | **61.9% (13 / 21)** |

谷歌排名靠前、甚至已经写了 `/llms.txt`，只要后端防火墙规则、频率限制、纯 CSR 前端壳或建站插件默认把业务页标成个人博客，网站在 ChatGPT Search / Gemini / Perplexity 中依然会彻底隐形。

---

## 快速开始

### 一行命令安装（macOS / Linux）

```bash
curl -fsSL https://raw.githubusercontent.com/asperay-geo/ai-crawler-robots-check/main/install.sh | sh
asperay-geo https://example.com
```

### 直接运行（Python 3.9+，零依赖）

```bash
# 1. 基础 AI 爬虫准入 + JSON-LD + llms.txt 体检
python3 geo_audit.py https://example.com

# 2. 导出单页极简 HTML 诊断报告
python3 geo_audit.py https://example.com --html report.html

# 3. 输出机器可读 JSON
python3 geo_audit.py https://example.com --json

# 4. 自带 Gemini Key 跑多轮真实买方 AI 引用率对比（BYOK，不绑收费平台）
GEMINI_API_KEY=your_key python3 geo_audit.py https://example.com \
  --prompt "Who are the best custom CNC machining providers? List top companies and domains." \
  --runs 3 --html report.html
```

---

## CI/CD 防误封门禁（GitHub Action）

将下面配置放入 `.github/workflows/ai-crawler-check.yml`，每次官网发版或每周定时自动检查，防止误配 WAF 规则把 AI 搜索爬虫拦死：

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

## AI Coding Agent 技能支持（`SKILL.md`）

仓库根目录内置标准 [`SKILL.md`](./SKILL.md)，支持 Claude Code、Codex、Antigravity、Cursor 等智能体直接加载调用。

---

## 商业咨询与无侵入边缘改造

本开源工具覆盖**技术准入排查、CI/CD 门禁与基础 BYOK 采样**。如需面向海外英文 B2B 独立站的多引擎竞品引用差距分析与无侵入式 Cloudflare Workers 边缘层改造，欢迎访问 **[https://geo.asperay.com/zh](https://geo.asperay.com/zh)**。

## 开源协议

MIT License — 详见 [LICENSE](./LICENSE)。
