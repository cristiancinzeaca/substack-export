#!/usr/bin/env python3
"""Export posts from any Substack newsletter (custom domains too) to CSV/JSON/Markdown.

Uses Substack's public archive API. No login, no API key, Python 3.8+ standard library only.

    python substack_export.py lenny --limit 50 --format csv > lenny.csv
    python substack_export.py https://www.platformer.news --since 2026-01-01 --body --format md --out posts/
"""
import argparse, csv, html, json, os, re, sys, time, urllib.parse, urllib.request

UA = "Mozilla/5.0 (compatible; substack-export/1.0; +https://github.com/cristiancinzeaca/substack-export)"
COLS = ["publication", "postDate", "title", "subtitle", "url", "audience", "likes", "comments", "restacks", "wordcount", "authors", "tags"]


def base_url(p):
    s = p.strip().rstrip("/")
    if not re.match(r"^https?://", s, re.I):
        s = "https://" + s if "." in s else f"https://{s}.substack.com"
    u = urllib.parse.urlparse(s)
    return f"{u.scheme}://{u.netloc}"


def _get(url):
    for attempt in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"accept": "application/json", "user-agent": UA}), timeout=45) as r:
                return json.load(r)
        except Exception as e:
            code = getattr(e, "code", None)
            if code and 400 <= code < 500 and code != 429:
                return None
            time.sleep(2 * (attempt + 1))
    return None


def to_text(h):
    h = re.sub(r"(?is)<(script|style).*?</\1>", " ", h or "")
    h = re.sub(r"(?i)</(p|h\d|li|blockquote|div)>|<br\s*/?>", "\n", h)
    t = html.unescape(re.sub(r"<[^>]+>", "", h))
    return re.sub(r"\n\s*\n+", "\n\n", re.sub(r"[ \t]+", " ", t)).strip()


def posts(publication, limit=20, since=None, body=False, only_free=False):
    """Yield posts of one newsletter, newest first."""
    base, cursor, n = base_url(publication), None, 0
    while n < limit:
        url = f"{base}/api/v1/archive?sort=new&limit=20" + (f"&cursor={urllib.parse.quote(cursor)}" if cursor else "")
        d = _get(url)
        items = d if isinstance(d, list) else (d or {}).get("posts")
        if not items:
            return
        for x in items:
            if since and (x.get("post_date") or "") < since:
                return
            if only_free and x.get("audience") != "everyone":
                continue
            row = {"publication": base, "postDate": (x.get("post_date") or "")[:19], "title": x.get("title"),
                   "subtitle": x.get("subtitle"), "url": x.get("canonical_url"),
                   "audience": "free" if x.get("audience") == "everyone" else x.get("audience"),
                   "likes": x.get("reaction_count"), "comments": x.get("comment_count"), "restacks": x.get("restacks"),
                   "wordcount": x.get("wordcount"),
                   "authors": ", ".join(b.get("name", "") for b in x.get("publishedBylines") or []),
                   "tags": ", ".join(t.get("name", "") for t in x.get("postTags") or []), "slug": x.get("slug")}
            if body:
                h = x.get("body_html")
                if not h:
                    full = _get(f"{base}/api/v1/posts/{x.get('slug')}") or {}
                    h = full.get("body_html")
                    time.sleep(0.3)
                row["bodyText"] = to_text(h) if h else x.get("truncated_body_text")
            yield row
            n += 1
            if n >= limit:
                return
        cursor = None if isinstance(d, list) else d.get("nextCursor")
        if not cursor:
            return
        time.sleep(0.4)


def main():
    p = argparse.ArgumentParser(description="Export Substack newsletter posts (no login).")
    p.add_argument("publication", nargs="+", help="name (lenny), name.substack.com or custom domain")
    p.add_argument("--limit", type=int, default=20, help="posts per newsletter")
    p.add_argument("--since", help="YYYY-MM-DD, stop at older posts")
    p.add_argument("--body", action="store_true", help="include full text (free posts) or preview (paid)")
    p.add_argument("--free-only", action="store_true")
    p.add_argument("--format", default="table", choices=["table", "csv", "json", "md"])
    p.add_argument("--out", default="substack_md", help="folder for --format md")
    a = p.parse_args()
    rows = [r for pub in a.publication for r in posts(pub, a.limit, a.since, a.body or a.format == "md", a.free_only)]
    if a.format == "json":
        print(json.dumps(rows, indent=2, ensure_ascii=False))
    elif a.format == "csv":
        w = csv.DictWriter(sys.stdout, fieldnames=COLS + (["bodyText"] if a.body else []), extrasaction="ignore")
        w.writeheader(); w.writerows(rows)
    elif a.format == "md":
        os.makedirs(a.out, exist_ok=True)
        for r in rows:
            fn = os.path.join(a.out, f'{r["postDate"][:10]}-{r["slug"]}.md')
            with open(fn, "w", encoding="utf-8") as f:
                f.write(f'# {r["title"]}\n\n{r["subtitle"] or ""}\n\n{r["url"]} · {r["postDate"][:10]}\n\n{r.get("bodyText") or ""}\n')
        print(f"wrote {len(rows)} files to {a.out}/", file=sys.stderr)
    else:
        for r in rows:
            print(f'{r["postDate"][:10]}  {r["likes"] or 0:>5} likes  {r["comments"] or 0:>4} comm  {(r["title"] or "")[:70]}')
    print(f"\n{len(rows)} posts. Tracking many newsletters on a schedule, or need it as an API? "
          "Hosted version: https://apify.com/cristicnz/substack-newsletter-scraper", file=sys.stderr)


if __name__ == "__main__":
    main()
