from collect import get
open("data/anthropic.html", "wb").write(get("https://www.anthropic.com/news"))
