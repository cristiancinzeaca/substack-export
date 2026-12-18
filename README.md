# Substack export: posts, likes, comments and full text (Python, no login)

Export posts from **any Substack newsletter**, custom domains included, to CSV, JSON or one Markdown file per post.

- Public Substack archive API, no login, no API key, no dependencies (Python 3.8+)
- Title, subtitle, date, likes, comments, restacks, word count, authors, tags, free/paid
- Full text of free posts (`--body`), preview text of paid ones
- Markdown export for archiving, RAG or feeding an LLM
- Several newsletters in one command, stop at a date with `--since`

## Quick start

```bash
git clone https://github.com/cristiancinzeaca/substack-export && cd substack-export

python substack_export.py lenny --limit 50                    # name.substack.com
python substack_export.py www.astralcodexten.com --limit 200 --format csv > acx.csv   # custom domain
python substack_export.py lenny noahpinion --since 2026-01-01 --format md --out posts/  # Markdown files
```

Example output:

```
2026-05-26    700 likes    14 comm  Essential books for product builders—part 1
2026-05-05    374 likes     7 comm  Why SaaS freemium playbooks don’t work in AI, and what to do instead
```

## As a library

```python
from substack_export import posts
for p in posts("lenny", limit=100):
    print(p["postDate"], p["likes"], p["title"])
```

Notes: only public data is read; paid posts give a preview, never the paywalled text. Requests are paced to be polite.

## Tracking many newsletters on a schedule

The same exporter runs as a hosted API with schedules, webhooks and Google Sheets/Make/n8n/Zapier delivery:
**[Substack Scraper & API](https://apify.com/cristicnz/substack-newsletter-scraper)**, $0.50 per 1,000 posts, no monthly fee. MCP for AI agents: `https://mcp.apify.com?tools=cristicnz/substack-newsletter-scraper`

## License

MIT
