# GEO & SEO Readiness MCP — Lite

[![alicexixi85/geo-seo-mcp-pro MCP server](https://glama.ai/mcp/servers/alicexixi85/geo-seo-mcp-pro/badges/score.svg)](https://glama.ai/mcp/servers/alicexixi85/geo-seo-mcp-pro)

🌐 **English** | **[简体中文说明与国内支付宝购买入口（无需外币卡）](README_ZH.md)**

We ran this open-source [MCP](https://modelcontextprotocol.io) check against our own site after a silent deploy rollback and caught two `FAIL`s that browser tests missed: our trial page's `canonical` and `og:url` pointed to another host (we rolled back the deploy, so the live URL now passes 4/4; output below is from before the fix). Five checks, no API key, Python 3.10+.

```text
$ python3 server.py --check https://replay.usethelever.com/mds/en/trial
  "summary": {"PASS": 3, "WARN": 1, "FAIL": 2, "UNMEASURED": 0, "INFO": 0},
  "fix_first": [
    "[structured_data_and_canonical] FAIL: canonical points to another host (usethelever.com); answer engines may attribute this page elsewhere.",
    "[structured_data_and_canonical] FAIL: og:url points to another host (usethelever.com); answer engines may attribute this page elsewhere.",
    "[structured_data_and_canonical] WARN: no JSON-LD found in the initial HTML. ..."
  ],
```

**Try it in 10 seconds (no MCP client needed):**

```bash
git clone https://github.com/alicexixi85/geo-seo-mcp-pro.git && cd geo-seo-mcp-pro
python3 server.py --check https://your-site.com
```

**No install? Try the free web version:** [AI Crawler Checker](https://usethelever.com/tools/ai-crawler-checker) runs the core checks in your browser.

Listed in the [official MCP Registry](https://registry.modelcontextprotocol.io/v0/servers?search=geo-seo-mcp-pro) as `io.github.alicexixi85/geo-seo-mcp-pro` and on [Glama](https://glama.ai/mcp/servers/alicexixi85/geo-seo-mcp-pro).

## Five-site live check (run 2026-11-29)

Output from `python3 server.py --check <url>` run on November 29, 2026:

| Public site | PASS | WARN | FAIL | Top `fix_first` finding |
|---|---|---|---|---|
| `en.usethelever.com` | 4 | 1 | 0 | `sitemap` lists URLs on other hosts |
| `react-saas.com` | 2 | 3 | 1 | `/llms.txt` not available; no JSON-LD, `canonical`, or `og:url` in initial HTML |
| `saasstarter.work` | 3 | 2 | 1 | `/llms.txt` not available; no `canonical` or `og:url` |
| `positivustheme.vercel.app` | 1 | 1 | 2 | `/llms.txt` not available; `/sitemap.xml` 404; `/robots.txt` not found |
| `saastart.app` | 0 | 4 | 2 | `/llms.txt` not available; `/sitemap.xml` 404; `/robots.txt` not found; no JSON-LD |

## Tools

| Tool | What it checks |
|---|---|
| `quick_readiness_report` | Runs every check below and returns a `fix_first` list (FAIL before WARN). |
| `check_ai_crawler_access` | `robots.txt` rules for the page path, split into **AI search crawlers** (`OAI-SearchBot`, `PerplexityBot`, `Claude-SearchBot`), **AI training crawlers** (`GPTBot`, `ClaudeBot`, `Google-Extended`, `CCBot`) and `Googlebot`/`Bingbot`. Blocking training crawlers is reported as a policy choice, not an error. |
| `check_llms_txt` | Whether `/llms.txt` exists, is Markdown rather than an HTML soft-404, and has a title, sections and links. |
| `extract_structured_data` | JSON-LD types (including `@graph`), invalid JSON-LD, `canonical` and `og:url` pointing to another host, missing meta description, and pages whose initial HTML is an almost-empty JavaScript shell. |
| `check_sitemap` | Finds the sitemap from `robots.txt` or `/sitemap.xml`, detects `urlset` vs `sitemapindex`, counts URLs (reads up to 4 MiB, gzip supported). |

Every finding is labelled `PASS`, `WARN`, `FAIL`, `INFO` or `UNMEASURED`. When a site blocks the request (403/429, timeouts), the check says `UNMEASURED` instead of guessing.

## Install

```bash
git clone https://github.com/alicexixi85/geo-seo-mcp-pro.git
```

**Claude Desktop** (`claude_desktop_config.json`) / **Cursor** (`~/.cursor/mcp.json`):

```json
{
  "mcpServers": {
    "geo-seo-readiness": {
      "command": "python3",
      "args": ["/absolute/path/to/geo-seo-mcp-pro/server.py"]
    }
  }
}
```

**Docker**

```bash
docker build -t geo-seo-readiness-lite .
docker run -i --rm geo-seo-readiness-lite
```

**One-off check in a terminal**

```bash
python3 server.py --check https://example.com
```

## Example prompts

- "Run a quick readiness report for https://example.com and tell me the three fixes that matter most."
- "Does my robots.txt block OAI-SearchBot or PerplexityBot on /pricing?"
- "Is my canonical tag pointing somewhere it shouldn't?"

Background on the five checks: [Is your site invisible to ChatGPT Search? Five checks you can run in a minute](https://dev.to/alicexixi85/is-your-site-invisible-to-chatgpt-search-five-checks-you-can-run-in-a-minute-1a18).

## Limits (read before relying on results)

- Checks the **initial HTML response** only. It does not execute JavaScript, so JSON-LD injected client-side is not seen (the tool tells you when the page looks like a JavaScript shell).
- `robots.txt` is only one layer. A CDN or WAF (for example Cloudflare bot settings) can still block crawlers by user agent; verify those settings separately.
- Refuses localhost and private network addresses. Public `http`/`https` URLs only.
- Does not produce a single "score". Rankings and citations depend on much more than technical readiness.

## Commercial edition (Pro v2.2)

This repository is the free, MIT-licensed Lite server. A separate paid edition (**GEO & SEO Readiness MCP Suite v2.2**) adds headless-Chromium rendering for SPAs, hidden citation-blocker header checks (`X-Robots-Tag` / `noai`), weighted two-site competitor comparison, 5 ready-to-deploy fix patches (`robots.txt`, `llms.txt`, `llms-full.txt`, `schema.jsonld`, `head-meta.html`), and a 4-page bilingual (`zh-CN` / `en`) white-label A4 PDF client report for agencies. A sample report is in [`GEO_SEO_MCP_2_1_Sample_4Page_Audit_Report.pdf`](GEO_SEO_MCP_2_1_Sample_4Page_Audit_Report.pdf); details and early-bird code `LAUNCH30` are on [Gumroad](https://dejunchen770231.gumroad.com/l/geo-seo-mcp-pro). The Lite server is complete on its own and does not require the paid edition.

> **中文用户直达**：本仓为 MIT 免费开源核心版（10 秒跑完 5 项基础检测）。如需完整工程版（Chromium SPA 动态渲染、隐形反收录阻断排查、5 份上线补丁与 4 页中文 A4 白牌报告，含**国内官网版**与**外贸独立站纯中文版**，适配豆包 / DeepSeek / Kimi），国内用户可直接走 **[支付宝 AI 付公开货架（君博AI实战技能工坊）](https://skillpay.alipay.com/public/junbo-skills)** 人民币一次买断，无需外币卡；详见 [简体中文说明](README_ZH.md)。海外美元支付见 [Gumroad Pro](https://dejunchen770231.gumroad.com/l/geo-seo-mcp-pro)。

## License

MIT. Built by [@alicexixi85](https://github.com/alicexixi85). Issues and pull requests welcome.

<!-- mcp-name: io.github.alicexixi85/geo-seo-mcp-pro -->
