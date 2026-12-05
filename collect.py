"""Reads the feeds, sorts items into categories, writes data/news.json and data/report.json."""
import html, json, os, re, sys, urllib.request, urllib.robotparser
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit
from feeds import FEEDS

AGENT = "moite-novini/0.1 (+https://github.com/Petya7/moite-novini)"

def words(pattern):
    return re.compile(r"\b(?:%s)" % pattern, re.I)

SKIP_URL = re.compile(r"/(sports?|football|culture|lifestyle|entertainment|arts|weather|showbiz|travel|food|fashion|games)/", re.I)
SKIP_SECTIONS = {"Спорт", "Още от Nova", "Любопитно", "Шоу"}
SKIP = words(r"football\b|premier league|champions league|tennis\b|футбол|волейбол|тенис\b|хороскоп|прогноза за времето|времето (?:днес|утре)")
AI = words(r"AI\b|A\.I\.|artificial intelligence|LLMs?\b|OpenAI|Anthropic|ChatGPT|chatbot|изкуствен\w* интелект|ИИ\b|чатбот")
FIN = words(r"euro\b|eurozone|inflation|econom|bank|market|stocks?\b|tax|budget|tariff|interest rate|евро(?:то|зона\w*)?\b|инфлаци|икономи|банк|данъ|бюджет|лихв|заплат|пенси|цени(?:те)?\b")
POL = words(r"election|parliament|government|president|minister|senate|congress|summit|ceasefire|sanction|избор|парламент|депутат|правителств|президент|министър|министр|министерств|кабинет|парти[яи]|кмет|общин|протест|власт|държав|закон|прокур|МОН\b|НАТО\b|примири|преговор")
MAJOR = words(r"war\b|earthquake|flood|wildfire|hurricane|explosion|outbreak|pandemic|vaccine|disaster|война|земетресени|наводнени|пожар|взрив|епидеми|ваксин|бедстви|авари|без (?:ток|парно|вода)|криза")
BG_PLACE = words(r"българ|софия|народното събрание")
ABROAD = words(r"сащ\b|русия|украйна|китай|израел|иран|турция|европейск|нато\b|тръмп|путин|германия|франция|великобритания")

def categorize(hint, lang, title, summary, url, section=""):
    """Returns bg, world, fin, tech, ai, other, or None when the item is not wanted."""
    text = f"{title} {summary}"
    if section in SKIP_SECTIONS or SKIP_URL.search(urlsplit(url).path) or SKIP.search(title):
        return None
    if section == "Светът":
        hint = "world"
    if hint == "ai" or AI.search(text if hint == "tech" else title):
        return "ai"
    if hint in ("tech", "fin"):
        return hint
    if hint == "health" or MAJOR.search(title):
        return "other"
    if section == "Светът":
        return "world" if POL.search(text) or FIN.search(text) is None else "fin"
    if POL.search(text):
        return "bg" if lang == "bg" and (BG_PLACE.search(text) or not ABROAD.search(text)) else "world"
    if FIN.search(text):
        return "fin"
    return "world" if hint == "world" else None

def clean(text, limit=0):
    text = " ".join(re.sub(r"<[^>]+>", " ", html.unescape(text or "")).split())
    if limit and len(text) > limit:
        text = text[:limit].rsplit(" ", 1)[0] + "…"
    return text

def when(value):
    value = (value or "").strip()
    for parse in (parsedate_to_datetime, lambda v: datetime.fromisoformat(v.replace("Z", "+00:00"))):
        try:
            d = parse(value)
            return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)
        except (TypeError, ValueError):
            pass
    return None

def parse(xml):
    """RSS 2.0 or Atom bytes -> list of dicts with title, url, summary, date."""
    out = []
    for node in ET.fromstring(xml).iter():
        if node.tag.rsplit("}", 1)[-1] not in ("item", "entry"):
            continue
        f = {}
        for child in node:
            name = child.tag.rsplit("}", 1)[-1]
            if name == "link" and child.get("href"):
                if child.get("rel", "alternate") == "alternate":
                    f["link"] = child.get("href")
            else:
                f.setdefault(name, "".join(child.itertext()))
        title, url = clean(f.get("title")), (f.get("link") or "").strip()
        if title and url.startswith(("https://", "http://")):
            out.append({"title": title, "url": url, "section": clean(f.get("category")),
                        "summary": clean(f.get("description") or f.get("summary"), 220),
                        "date": when(f.get("pubDate") or f.get("published") or f.get("updated") or f.get("date"))})
    return out

def build(results, now, dropped=None):
    """results: [(source, lang, hint, items)] -> newest first, one entry per URL, last 48 hours."""
    seen, news = set(), []
    # Specific sections first, so a story listed in two feeds keeps the better hint.
    for source, lang, hint, items in sorted(results, key=lambda r: r[2] in ("world", "mixed")):
        for i in items:
            d, key = i["date"], i["url"].split("?")[0] if "id=" not in i["url"] else i["url"]
            if not d or d < now - timedelta(hours=48) or d > now + timedelta(hours=1) or key in seen:
                continue
            seen.add(key)
            cat = categorize(hint, lang, i["title"], i["summary"], i["url"], i.get("section", ""))
            if cat:
                news.append({**i, "date": d.isoformat(), "source": source, "lang": lang, "cat": cat})
            elif dropped is not None and lang == "bg":
                dropped.append(f"{source} | {i['title']} | {i['url']} | {i.get('section', '')}")
    return sorted(news, key=lambda n: n["date"], reverse=True)

def get(url):
    """Fetches a URL unless the site's robots.txt forbids it."""
    parts = urlsplit(url)
    robots = urllib.robotparser.RobotFileParser()
    try:
        robots.parse(download(f"{parts.scheme}://{parts.netloc}/robots.txt").decode("utf-8", "replace").splitlines())
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise RuntimeError(f"robots.txt: HTTP {e.code}")
        robots.parse([])
    if not robots.can_fetch(AGENT, url):
        raise RuntimeError("blocked by robots.txt")
    return download(url)

def download(url):
    request = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(request, timeout=25) as response:
        return response.read(5_000_000)

def main():
    results, report = [], []
    for source, lang, hint, url in FEEDS:
        row = {"source": source, "url": url}
        try:
            items = parse(get(url))
            results.append((source, lang, hint, items))
            newest = max((i["date"] for i in items if i["date"]), default=None)
            row.update(items=len(items), newest=newest and newest.isoformat())
        except Exception as e:  # one broken feed must not stop the rest
            row["error"] = f"{type(e).__name__}: {e}"[:200]
        report.append(row)
        print(json.dumps(row, ensure_ascii=False))
    now = datetime.now(timezone.utc)
    dropped = []
    news = build(results, now, dropped)
    os.makedirs("data", exist_ok=True)
    for name, value in (("news", {"updated": now.isoformat(), "items": news}), ("report", report), ("dropped", dropped)):
        with open(f"data/{name}.json", "w", encoding="utf-8") as out:
            json.dump(value, out, ensure_ascii=False)
    print(len(news), "items")
    if not news:
        sys.exit("nothing collected")

if __name__ == "__main__":
    main()
