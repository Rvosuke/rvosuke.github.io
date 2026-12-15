# Zeyang Bai · 白泽阳

Bilingual academic homepage for [baizey.rvosuke.com](https://baizey.rvosuke.com/). GitHub Pages serves the HTML, CSS, JavaScript, fonts and media directly. The complete English profile and publications remain readable without JavaScript.

## Run locally

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Open [the homepage](http://127.0.0.1:8000/) or use [English](http://127.0.0.1:8000/?lang=en) and [中文](http://127.0.0.1:8000/?lang=zh). The language switch and color theme save a local preference. A query such as [3D reconstruction](http://127.0.0.1:8000/?filter=reconstruction#publications) selects a topic. Each paper also has a stable fragment, such as [#kiwi](http://127.0.0.1:8000/#kiwi).

## Update the site

- Edit both language versions of the introduction, contact links, experience, education, service and honors in [index.html](index.html).
- Edit [publications.json](publications.json) for the paper list. The array sets the display order. A venue label uses `{year}` for the publication year. The optional `equal` value counts the authors sharing first authorship from the start of the list. Use `distinction` for an award or presentation label and `distinctionUrl` for its official announcement. Add `bib.note` if the distinction should also appear in the citation.
- Put local media in [assets/papers](assets/papers/) and document its origin in [sources.json](assets/papers/sources.json). The three media fields are the filename, original width and height. A matching `-thumb.webp` file loads in the list. The full figure or optional video opens on demand.
- Edit [styles.css](styles.css), [site.js](site.js) and [orbit.js](orbit.js) at the repository root. The [design notes](docs/design.md) cover the layout, type and controls.

After editing the paper list, media or frontend sources, run the following command with Python 3.

```sh
python3 scripts/prepare_assets.py
```

The script regenerates the marked publications block in `index.html` and writes content-hashed copies of CSS and JavaScript into `assets/site/`. Include the updated HTML and generated files together when publishing. Older bundles support readers with cached HTML. The two legacy pages forward existing bookmarks to the relevant homepage section. The custom domain is set in `CNAME`.

## Refresh the public CV

The [one-page CV](assets/Zeyang-Bai-CV.pdf) uses the local fonts and shares titles, authors, links, years and author credits with the website. Update the biographical text and short venue labels in [scripts/prepare_cv.py](scripts/prepare_cv.py) when needed. The generator checks page boundaries. Review the resulting page before publishing it.

```sh
python3 -m pip install reportlab fonttools brotli
python3 scripts/prepare_cv.py
```

## Verify

```sh
python3 scripts/prepare_assets.py --check
node --check site.js
node --check orbit.js
python3 -m pip install playwright
python3 -m playwright install chromium
python3 tests/smoke.py
```

The browser suite starts a temporary local server. It checks both languages across 13 viewport widths, legacy links, keyboard access, filters, citations, media, theme preferences, reduced motion and browser fallbacks. The video tests require H.264 support. Use `CHROMIUM_PATH` to choose a system browser. With the corresponding Playwright browsers installed, `BROWSER=firefox` or `BROWSER=webkit` runs the same suite in those engines.
