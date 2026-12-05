"""Temporary: finds which extra feeds exist. Respects robots.txt through collect.get."""
import json, os, re
from collect import get, parse

URLS = ["https://bntnews.bg/", "https://bntnews.bg/bg/rss", "https://bntnews.bg/rss.xml", "https://bntnews.bg/bg/rss/news.xml",
        "https://news.bnt.bg/", "https://nova.bg/rss", "https://nova.bg/news", "https://btvnovinite.bg/rss",
        "https://www.anthropic.com/news", "https://www.anthropic.com/sitemap.xml", "https://openai.com/news/rss.xml"]
out = {}
for url in URLS:
    try:
        body = get(url)
        text = body.decode("utf-8", "replace")
        row = {"bytes": len(body), "feeds": sorted(set(re.findall(r'[^"\'<> ]*(?:rss|feed)[^"\'<> ]*', text, re.I)))[:30]}
        try:
            items = parse(body)
            row["items"] = [[i["title"], i.get("section"), str(i["date"])] for i in items[:15]]
        except Exception:
            pass
        if "anthropic" in url:
            row["links"] = re.findall(r"/news/[a-z0-9-]+", text)[:40]
            at = text.find('href="/news/', len(text) // 4)
            row["sample"] = text[at - 300:at + 1800] if url.endswith("news") else text[text.find("/news/") - 200:][:900]
    except Exception as e:
        row = {"error": f"{type(e).__name__}: {e}"[:200]}
    out[url] = row
os.makedirs("data", exist_ok=True)
json.dump(out, open("data/probe.json", "w"), ensure_ascii=False)
