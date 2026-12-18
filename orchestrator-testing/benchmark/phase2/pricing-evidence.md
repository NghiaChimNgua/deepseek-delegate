# DeepSeek pricing evidence for Phase 2

- **Retrieved:** 2026-12-17 04:20 UTC (11:20 Asia/Saigon), Thursday.
- **Source:** https://api-docs.deepseek.com/quick_start/pricing (official "Models & Pricing" page, HTTP 200, no redirect). The page shows no last-updated date.
- **Model used by upstream:** `deepseek-flash` (upstream `DEFAULT_MODEL`). The page says this name is served by DeepSeek-V4.1-Flash-1214.

| deepseek-flash, USD per 1M tokens | Off-peak | Peak |
|---|---|---|
| Input, cache hit | 0.003 | 0.006 |
| Input, cache miss | 0.15 | 0.30 |
| Output | 0.60 | 1.20 |

- **Context length:** 1M tokens. **Max output:** 384K (393,216, the same as upstream `API_MAX_TOKENS`).
- **Peak hours:** 01:00–04:00 and 06:00–10:00 UTC, Monday to Friday, excluding Chinese public holidays. All other hours are off-peak.
- **Billing:** on total input and output tokens. Thinking mode is the default.

Web search snippets from third-party sites quoted older V4 Flash rates ($0.14 input, $0.28 output). They were ignored, because the official page is authoritative.

## Rule used for the US$1.00 cap

The rule is conservative: it never under-counts.

- Every input token is priced at the **peak cache-miss** rate, $0.30/M. The upstream tool footer reports `prompt_tokens` but not cache hits.
- Every completion token, including reasoning, is priced at the **peak output** rate, $1.20/M.
- Before each paid request, the worst case is the estimated input (at 2.5 characters per token) plus the full 393,216-token output maximum. A request runs only if the cumulative conservative spend plus that worst case is at most US$1.00.
- A paid request that returns no token footer stops all later paid requests, because its usage cannot be verified.
