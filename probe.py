import os
from collect import get
os.makedirs("data", exist_ok=True)
open("data/anthropic.html", "wb").write(get("https://www.anthropic.com/news"))
