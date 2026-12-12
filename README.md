# Моите новини

Личен четец на новини от български и чужди сайтове (БНТ, Nova, Kaldata, BBC, The Guardian, NYT, NBC News, CNBC, Al Jazeera, OpenAI, Anthropic, Google).

- `collect.py` чете емисиите (само ако `robots.txt` на сайта позволява), подрежда новините по категории и ги записва в `data/`.
- `group.py` обединява една и съща новина от няколко сайта.
- `site/index.html` е страницата; `build_site.py` я подготвя за публикуване.
- `.github/workflows/news.yml` обновява новините в 07:00 и 18:00 българско време и публикува сайта в GitHub Pages.

Тестове: `python -m unittest discover -s tests -t .`
