# (source, language, section hint, url). Hints: bg, world, fin, tech, ai, health, mixed
G, N, B = "https://www.theguardian.com/", "https://rss.nytimes.com/services/xml/rss/nyt/", "https://feeds.bbci.co.uk/news/"
GN = "https://news.google.com/rss/search?hl=en-US&gl=US&ceid=US:en&q="  # Reuters and CNN publish no feeds of their own
NBC, CNBC = "https://feeds.nbcnews.com/nbcnews/public/", "https://www.cnbc.com/id/%s/device/rss/rss.html"
FEEDS = [
    ("Nova", "bg", "mixed", "https://nova.bg/rss/latest"),
    ("БНТ", "bg", "mixed", "https://bntnews.bg/bg/rss/news.xml"),
    ("Kaldata", "bg", "tech", "https://www.kaldata.com/feed"),
    ("BBC", "en", "world", B + "world/rss.xml"), ("BBC", "en", "world", B + "politics/rss.xml"),
    ("BBC", "en", "fin", B + "business/rss.xml"), ("BBC", "en", "tech", B + "technology/rss.xml"),
    ("BBC", "en", "health", B + "health/rss.xml"),
    ("The Guardian", "en", "world", G + "world/rss"), ("The Guardian", "en", "fin", G + "business/rss"),
    ("The Guardian", "en", "tech", G + "technology/rss"),
    ("NYT", "en", "world", N + "World.xml"), ("NYT", "en", "world", N + "Politics.xml"),
    ("NYT", "en", "fin", N + "Business.xml"), ("NYT", "en", "tech", N + "Technology.xml"),
    ("NYT", "en", "health", N + "Health.xml"),
    ("NBC News", "en", "world", NBC + "world"), ("NBC News", "en", "world", NBC + "politics"),
    ("NBC News", "en", "fin", NBC + "business"), ("NBC News", "en", "tech", NBC + "tech"),
    ("CNBC", "en", "world", CNBC % "100727362"), ("CNBC", "en", "fin", CNBC % "10000664"),
    ("CNBC", "en", "tech", CNBC % "19854910"),
    ("Reuters", "en", "world", GN + "site:reuters.com/world+when:2d"), ("Reuters", "en", "fin", GN + "site:reuters.com/business+when:2d"),
    ("Reuters", "en", "fin", GN + "site:reuters.com/markets+when:2d"), ("Reuters", "en", "tech", GN + "site:reuters.com/technology+when:2d"),
    ("CNN", "en", "mixed", GN + "site:cnn.com+when:2d"),
    ("Al Jazeera", "en", "mixed", "https://www.aljazeera.com/xml/rss/all.xml"),
    ("OpenAI", "en", "ai", "https://openai.com/news/rss.xml"),
    ("Anthropic", "en", "ai", "https://www.anthropic.com/news"),
    ("Google", "en", "ai", "https://blog.google/products/gemini/rss/"),
    ("Google", "en", "ai", "https://blog.google/technology/ai/rss/"),
]
