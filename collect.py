"""Reads the feeds, sorts items into categories, writes data/news.json and data/report.json."""
import html, json, os, re, sys, urllib.request, urllib.robotparser
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit
from feeds import FEEDS
from group import assign_groups

AGENT = "moite-novini/0.1 (+https://github.com/Petya7/moite-novini)"

def words(pattern):
    return re.compile(r"\b(?:%s)" % pattern, re.I)

SKIP_URL = re.compile(r"/(sports?|football|culture|lifestyle|entertainment|arts|weather|showbiz|travel|food|fashion|games)/", re.I)
SKIP_SECTIONS = {"Времето", "Спорт", "Още от Nova", "Любопитно", "Шоу"}
SKIP = words(r"golden globes?|златен глобус|oscars?\b|grammys?|emmys?|box office|celebrit|red carpet|tv show|reality show|cast on\b|сериал|певиц|football\b|premier league|champions league|tennis\b|футбол|волейбол|тенис\b|хороскоп|прогноза за времето|времето (?:днес|утре)")
AI = words(r"Amodei|Altman|Hassabis|Claude\b|Gemini\b|Copilot\b|Grok\b|DeepSeek|Mistral\b|AI\b|A\.I\.|artificial intelligence|LLMs?\b|OpenAI|Anthropic|ChatGPT|chatbot|изкуствен\w* интелект|ИИ\b|чатбот")
BIZ = words(r"trillion|contract|monopoly|antitrust|regulator|nvidia|retirement|renationalis|compan|deal|billion|million|revenue|profit|sales|investor|merger|acquisition|trade|oil\b|gas\b|prices?\b|jobs?\b|retail|earnings|ceo\b|bitcoin|crypto|fed\b|dollar|pound|gold\b|\$|£|€|wall street|nasdaq|nyse|airline|shopping|consumer|growth|debt|loan|рекорд|компани|цен[аи]\b|сделк|милиард|милион|златото|акци[ия]")
HEALTH = words(r"outbreak|epidemic|pandemic|ebola|measles|virus|vaccin|quarantine|bird flu|cholera|mpox|\bWHO\b|C\.?D\.?C\b|health emergency|ваксин|епидеми|ебола|морбили|грип|карантин|зараз")
SOFTWARE = re.compile(r"^[^а-яА-Я]*\d+\.\d+")  # Kaldata lists program versions: "RustDesk 1.5.4"
STOCKS = words(r"stocks?\b|shares\b|markets?\b|wall street|bitcoin")
FIN = words(r"euro\b|eurozone|inflation|econom|bank|market|stocks?\b|tax|budget|tariff|interest rate|евро(?:то|зона\w*)?\b|инфлаци|икономи|банк|данъ|бюджет|лихв|заплат|пенси|цени(?:те)?\b")
POL = words(r"lawmakers|hearing|inquiry|election|parliament|government|president|minister|senate|congress|summit|ceasefire|sanction|избор|парламент|депутат|правителств|президент|министър|министр|министерств|кабинет|парти[яи]|кмет|общин|протест|власт|държав|закон|прокур|МОН\b|НАТО\b|примири|преговор")
MAJOR = words(r"war\b|earthquake|flood|wildfire|hurricane|explosion|outbreak|pandemic|vaccine|disaster|война|земетресени|наводнени|пожар|взрив|епидеми|ваксин|бедстви|авари|без (?:ток|парно|вода)|криза")
PRODUCT = words(r"Google\b|Microsoft\b|Amazon\b|Apple\b|Meta\b|ChatGPT|OpenAI|Codex\b|Anthropic|Claude\b|Gemini\b|Copilot\b|Grok\b|DeepSeek|Mistral\b|Llama\b|Meta AI")
LAUNCH = words(r"launch|introduc|announc|releas|unveil|rolls? out|rolling out|now\b|available|new\b|debut|meet the new|пуска|пусна|представ|нова функ|нов модел|вече (?:може|позволява)")
OFFICIAL = {"OpenAI", "Anthropic", "Google"}
BUSINESS = words(r"offering|IPO\b|roadshow|shares\b|partnership|donat|S-1\b|stock|debut price|rises\b|falls\b")
POL_BG = words(r"Топлофикаци|надзорн|комисия|ГЕРБ|ДПС|ПП-ДБ|БСП|ИТН\b|Възраждане\b|Борисов|Пеевски|Радев|премиер|вицепремиер|омбудсман|референдум|вот\b|реформ|синдикат|наредба|законопроект")
BG_PLACE = words(r"българ|софия|народното събрание")
ABROAD = words(r"сащ\b|русия|украйна|китай|израел|иран|турция|европейск|нато\b|тръмп|путин|германия|франция|великобритания")

def categorize(hint, lang, title, summary, url, section=""):
    """Returns bg, world, fin, tech, ai, other, or None when the item is not wanted."""
    text = f"{title} {summary}"
    if SKIP_URL.search(urlsplit(url).path) or SKIP.search(title):
        return None
    if re.match(r"here.s the latest", title, re.I) or lang == "bg" and SOFTWARE.search(title):
        return None
    tags = {t.strip() for t in section.split("/")}  # БНТ: "Политика / У нас"
    if tags & SKIP_SECTIONS:
        return None
    if tags & {"Светът", "По света"}:
        hint = "world"
    if hint == "ai" or AI.search(title) and not (hint == "fin" and STOCKS.search(title)):
        return "ai"
    if hint == "tech":
        return hint
    if hint == "fin":
        return "fin" if FIN.search(text) or BIZ.search(text) else "world" if POL.search(text) else None
    if "Политика" in tags and lang == "bg":
        return "world" if "По света" in tags else "bg"
    if lang == "bg" and POL_BG.search(title):
        return "bg" if BG_PLACE.search(text) or not ABROAD.search(text) else "world"
    if hint == "health":
        return "other" if HEALTH.search(text) else None
    if MAJOR.search(title):
        return "other"
    if hint == "world" and lang == "bg":
        return "world" if POL.search(text) or FIN.search(text) is None else "fin"
    if POL.search(text) or lang == "bg" and POL_BG.search(text):
        return "bg" if lang == "bg" and (BG_PLACE.search(text) or not ABROAD.search(text)) else "world"
    if FIN.search(text):
        return "fin"
    return "world" if hint == "world" else None

def is_release(source, title, section):
    """A new AI product or feature, as opposed to other news about AI."""
    if BUSINESS.search(title):
        return False
    if source in OFFICIAL:
        return section == "Product" or bool(LAUNCH.search(title) and PRODUCT.search(title))
    return bool(PRODUCT.search(title) and LAUNCH.search(title))

def parse_anthropic(page):
    """The Anthropic news page has no feed, so read date, title and link from its list."""
    html_ = re.sub(r"<(script|style|svg)\b.*?</\1>", "", page.decode("utf-8", "replace"), flags=re.S)
    date_, link = r"([A-Z][a-z]{2} \d{1,2}, \d{4})", r'<a[^>]*href="(/[a-z0-9/-]+)"[^>]*>'
    rows = re.findall(r"<div[^>]*>" + date_ + r"</div><div[^>]*>(?:<a[^>]*>([^<]*)</a>)?</div></div>"
                      + link + r"<h\d[^>]*>(.*?)</h\d>", html_, re.S)
    # Featured cards: <time> in a header, then the first heading inside or after a link.
    for card in re.findall(r"<article[^>]*><header.*?</article>", html_, re.S):
        day_ = re.search(r"<time[^>]*>" + date_ + "</time>", card)
        href = re.search(r'href="(/(?!news/(?:announcements|features|product)")[a-z0-9-]+(?:/[a-z0-9-]+)?)"', card.split("</header>", 1)[-1])
        head = re.search(r"<h[2-4][^>]*>(.*?)</h[2-4]>", card, re.S)
        if day_ and href and head:
            rows.append((day_[1], "", href[1], head[1]))
    out, seen = [], set()
    for date, section, path, title in rows:
        if path in seen:
            continue
        seen.add(path)
        day = datetime.strptime(date, "%b %d, %Y").replace(hour=12, tzinfo=timezone.utc)
        out.append({"title": clean(title), "url": "https://www.anthropic.com" + path, "summary": "",
                    "section": clean(section), "date": day, "dayonly": True})
    if not out:
        raise ValueError("page layout not recognised")
    return out

def merge(old, new, now, prev_updated=None):
    """Keeps 7 days of history, so items that leave a feed are not lost.
    Every item remembers `first_seen`, the run that first collected it (older items: the previous run)."""
    kept = {}
    for n in old:
        if "hint" in n:  # apply the current rules to older items too
            cat = categorize(n["hint"], n["lang"], n["title"], n["summary"], n["url"], n.get("section", ""))
            if not cat:
                continue
            n = {**n, "cat": cat, "release": cat == "ai" and is_release(n["source"], n["title"], n.get("section", ""))}
        kept[n["url"]] = {**n, "first_seen": n.get("first_seen") or prev_updated or n["date"]}
    for n in new:
        kept[n["url"]] = {**n, "first_seen": kept.get(n["url"], {}).get("first_seen") or now.isoformat()}
    def fresh(n):  # official AI releases stay a month, everything else a week
        days = 30 if n.get("release") and n.get("source") in OFFICIAL else 7
        return n["date"] >= (now - timedelta(days=days)).isoformat()
    return sorted(filter(fresh, kept.values()), key=lambda n: n["date"], reverse=True)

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
            days = 2
            if source in OFFICIAL:
                days = 30 if is_release(source, i["title"], i.get("section", "")) else 7
            if not d or d < now - timedelta(days=days) or d > now + timedelta(hours=1) or key in seen:
                continue
            seen.add(key)
            cat = categorize(hint, lang, i["title"], i["summary"], i["url"], i.get("section", ""))
            if cat:
                news.append({**i, "date": d.isoformat(), "source": source, "lang": lang, "cat": cat, "hint": hint,
                             "release": cat == "ai" and is_release(source, i["title"], i.get("section", ""))})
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
            items = (parse_anthropic if source == "Anthropic" else parse)(get(url))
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
    try:
        with open("data/news.json", encoding="utf-8") as previous:
            before = json.load(previous)
        news = merge(before["items"], news, now, before.get("updated"))
    except FileNotFoundError:
        pass
    news = assign_groups(news, OFFICIAL)
    os.makedirs("data", exist_ok=True)
    for name, value in (("news", {"updated": now.isoformat(), "items": news}), ("report", report), ("dropped", dropped)):
        with open(f"data/{name}.json", "w", encoding="utf-8") as out:
            json.dump(value, out, ensure_ascii=False)
    print(len(news), "items")
    if not news:
        sys.exit("nothing collected")

if __name__ == "__main__":
    main()
