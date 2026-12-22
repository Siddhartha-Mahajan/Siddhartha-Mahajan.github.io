# A003829 visualisation bundle

This is a static, publishable mathematical-blog bundle for the manuscript visualisation.

Entry point: `index.html`.

Contents:

- `index.html` — the article page.
- `assets/css/styles.css` — all styling.
- `assets/js/main.js` — the small circle-selector interaction.
- `assets/figures/*.svg` — local SVG visualisations for n=3 through n=9.
- `assets/images/m20_construction_annotated.png` — manuscript construction image retained for reference if needed by future edits.

- `configurations/n9.json` to `n32.json`: point sets for the lower bounds table.
- `verify.py`: recounts and certifies them (needs numpy and mpmath).

No bounds plot is included.

The page is self-contained for static hosting: it uses local CSS/JS/SVG assets and no external fonts or JavaScript libraries.
