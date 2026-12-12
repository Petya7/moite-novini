"""Builds the public site: _site/index.html (the page in a full document) and _site/data.json (the collected news)."""
import os, shutil, sys

HEAD = """<!DOCTYPE html>
<html lang="bg">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex">
<meta name="description" content="Личен четец на новини от български и чужди сайтове.">
</head>
<body>
"""

def build(src="site/index.html", data="data/news.json", out="_site"):
    os.makedirs(out, exist_ok=True)
    with open(src, encoding="utf-8") as page:
        html = HEAD + page.read() + "\n</body>\n</html>\n"
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)
    shutil.copyfile(data, os.path.join(out, "data.json"))

if __name__ == "__main__":
    build(*sys.argv[1:])
