# Web-search options for building the Question Bank

Collected 2026-10-02 from official pricing and docs pages, read through a summarizing fetch. Check the numbers again before relying on them for billing. "Unverified" means the source did not confirm the value.

| Option | Cost (USD) | Free tier | Limits | Separate key? | Notes |
|---|---|---|---|---|---|
| OpenRouter `web` plugin / `:online` | Exa engine: $0.007/request (includes up to 10 results). Parallel engine: $0.001/request (Fast). Perplexity: $0.005/request. LLM tokens billed on top. | None | Default 5 results | No (uses the OpenRouter key) | Returns an LLM answer with citations, not a list of raw results |
| Tavily | $8 per 1k basic searches (pay-as-you-go) | 1,000 credits/month, no card | 100 RPM on a dev key | Yes | Built for LLMs: returns cleaned snippets |
| Brave Search API | $5 per 1k requests | $5 credit/month (about 1k searches) | 50 QPS | Yes | Has its own search index |
| Exa (direct) | $4 per 1k (Instant), $7 per 1k (Auto) | $10 credit/month | 10 QPS | Yes | Semantic search |
| DuckDuckGo (`ddgs`) | $0 | Unlimited in theory | Rate-limited without warning | No | Unofficial scraper, "for educational purposes only". Prototypes only |
| Serper (Google results) | About $1 per 1k (pack prices unverified) | 2,500 free queries | 50–300 QPS (unverified) | Yes | Google search results (SERP) |
| Jina Search | At least 10k tokens per search (price per token unverified) | 10M tokens (about 1k searches) | 100 RPM | Yes | Returns markdown |
| SearXNG | $0 if self-hosted | Unlimited when self-hosted | Depends on the instance | No | Self-hosting conflicts with "nothing runs locally" |

## Sources

- https://openrouter.ai/docs/guides/features/web-search
- https://docs.tavily.com/documentation/api-credits
- https://docs.tavily.com/documentation/rate-limits
- https://brave.com/search/api/
- https://exa.ai/pricing
- https://exa.ai/docs/reference/rate-limits
- https://pypi.org/project/ddgs/
- https://serper.dev/
- https://jina.ai/reader/
- https://docs.searxng.org/dev/search_api.html
