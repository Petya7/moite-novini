import unittest
from datetime import datetime, timezone
from collect import build, categorize, is_release, merge, parse, parse_anthropic

RSS = b"""<rss version="2.0"><channel>
<item><title>Euro rises</title><link>https://x.test/a</link><description>&lt;p&gt;Markets &amp;amp; money&lt;/p&gt;</description><pubDate>Sat, 05 Dec 2026 10:00:00 +0200</pubDate></item>
<item><title>Bad link</title><link>javascript:alert(1)</link></item>
<item><title>No date</title><link>https://x.test/b</link></item></channel></rss>"""
NOW = datetime(2026, 12, 5, 12, tzinfo=timezone.utc)

def cat(title, hint="mixed", lang="en", url="https://x.test/news/1"):
    return categorize(hint, lang, title, "", url)

class Tests(unittest.TestCase):
    def test_parse_cleans_html_and_drops_unsafe_links(self):
        items = parse(RSS)
        self.assertEqual([i["title"] for i in items], ["Euro rises", "No date"])
        self.assertEqual(items[0]["summary"], "Markets & money")

    def test_build_dedupes_and_skips_undated(self):
        news = build([("A", "en", "fin", parse(RSS)), ("A", "en", "world", parse(RSS))], NOW)
        self.assertEqual([(n["title"], n["cat"], n["date"]) for n in news],
                         [("Euro rises", "fin", "2026-12-05T08:00:00+00:00")])

    def test_categories(self):
        self.assertEqual(cat("OpenAI shows a new model", "tech"), "ai")
        self.assertEqual(cat("Powerful earthquake hits region", "world"), "other")
        self.assertEqual(cat("Депутатите гласуваха бюджета", lang="bg"), "bg")
        self.assertEqual(cat("Президентът на Франция с изявление", lang="bg"), "world")
        self.assertEqual(cat("Инфлацията в еврозоната", lang="bg"), "fin")
        self.assertIsNone(cat("Premier League results"))
        self.assertIsNone(cat("Anything", "world", url="https://x.test/sport/1"))
        self.assertIsNone(cat("A cat learns to open doors"))

    def test_nova_sections(self):
        c = lambda title, section: categorize("mixed", "bg", title, "", "https://x.test/n", section)
        self.assertEqual(c("Снаряд удари танкер край ОАЕ", "Светът"), "world")
        self.assertEqual(c("Квартали в София останаха без парно заради аварии", "България"), "other")
        self.assertIsNone(c("Резултати от кръга", "Спорт"))
        self.assertEqual(c("Мадяр започва процедура за нова конституция на Унгария", "Светът"), "world")

    def test_bnt_sections(self):
        c = lambda section: categorize("mixed", "bg", "Нещо се случи", "", "https://x.test/n", section)
        self.assertEqual(c("Политика / У нас"), "bg")
        self.assertEqual(c("Европа / По света"), "world")
        self.assertIsNone(c("Любопитно / По света"))

    def test_releases(self):
        self.assertTrue(is_release("OpenAI", "ChatGPT for Sheets", "Product"))
        self.assertTrue(is_release("CNBC", "Google launches new Gemini tool", ""))
        self.assertTrue(is_release("Google", "Gemini now helps you write formulas in Sheets", ""))
        self.assertFalse(is_release("CNBC", "AI fears hit markets", ""))
        self.assertFalse(is_release("Anthropic", "Anthropic launches roadshow for proposed initial public offering", ""))
        self.assertFalse(is_release("OpenAI", "How we measure alignment", "Safety"))

    def test_anthropic_page(self):
        page = b'<div>Oct 15, 2026</div><div><a href="/news/policy">Policy</a></div></div><a tabindex="-1" href="/news/an-update"><h3>An update</h3></a>'
        self.assertEqual([(i["title"], i["section"], i["url"]) for i in parse_anthropic(page)],
                         [("An update", "Policy", "https://www.anthropic.com/news/an-update")])

    def test_anthropic_model_launch_outside_news_path(self):
        page = b'<div>Sep 28, 2026</div><div><a href="/news/announcements">A</a></div></div><a href="/claude-x"><h3>Introducing Claude X</h3></a>'
        item = parse_anthropic(page)[0]
        self.assertEqual(item["url"], "https://www.anthropic.com/claude-x")
        self.assertTrue(is_release("Anthropic", item["title"], item["section"]))

    def test_merge_keeps_a_week(self):
        old = [{"url": u, "date": d} for u, d in (("a", "2026-12-04T00:00:00+00:00"), ("b", "2026-11-01T00:00:00+00:00"))]
        self.assertEqual([n["url"] for n in merge(old, [], NOW)], ["a"])

    def test_first_seen(self):
        old = [{"url": "a", "date": "2026-12-05T00:00:00+00:00"},
               {"url": "b", "date": "2026-12-05T00:00:00+00:00", "first_seen": "2026-12-05T06:00:00+00:00"}]
        new = [{"url": "b", "date": "2026-12-05T00:00:00+00:00"}, {"url": "c", "date": "2026-12-05T09:00:00+00:00"}]
        got = {n["url"]: n["first_seen"] for n in merge(old, new, NOW, "2026-12-05T07:00:00+00:00")}
        self.assertEqual(got, {"a": "2026-12-05T07:00:00+00:00", "b": "2026-12-05T06:00:00+00:00", "c": NOW.isoformat()})

    def test_tuned_categories(self):
        c = lambda hint, lang, title, summary="": categorize(hint, lang, title, summary, "https://x.test/a")
        self.assertIsNone(c("fin", "en", "‘The Odyssey’ Leads Golden Globe Nominations"))
        self.assertIsNone(c("fin", "en", "These Classic Cars Also Have a Secret Weapon"))
        self.assertIsNone(c("health", "en", "Worst A&Es for corridor care revealed"))
        self.assertEqual(c("health", "en", "Nigeria declared free of Ebola after 42-day monitoring period"), "other")
        self.assertIsNone(c("tech", "bg", "RustDesk 1.5.4"))
        self.assertEqual(c("mixed", "bg", "Бюджетната комисия прие за второ четене бюджета на Здравната каса"), "bg")
        self.assertEqual(c("mixed", "bg", "Кризата с парното в София: Как ще бъдат компенсирани абонатите на Топлофикация?"), "bg")
        self.assertEqual(c("fin", "en", "Stocks Sink on Inflation Fears and Sign of A.I. Slowdown"), "fin")
        self.assertEqual(c("tech", "en", "Micron is a battleground stock", "AI demand for memory chips"), "tech")

    def test_said_is_not_ai(self):
        self.assertEqual(cat("Minister said talks continue"), "world")

if __name__ == "__main__":
    unittest.main()
