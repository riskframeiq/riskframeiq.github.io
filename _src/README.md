# RiskFrameIQ website

Static site for GitHub Pages. The HTML in the repository root is generated: edit `_src`, then rebuild.

    python _src/build.py --check

Python 3 only, nothing to install. `--check` verifies links, ids, headings, descriptions and titles.
Folders starting with `_` are not published by the default GitHub Pages build.

| Change | Where |
| --- | --- |
| Contact email, LinkedIn, domain | `site.json` |
| Page text and metadata | `pages/` |
| Header, footer, closing call to action | `partials/` |
| Drawings | `diagrams/` |
| Colors, type, layout | `../assets/site.css` |
| Fonts | `partials/fonts.html`, plus the Content-Security-Policy in `partials/layout.html` |
| Social sharing image | `social.html`, rendered at 1200x630 to `../assets/social.png` |

While `email` in `site.json` is empty, the contact page points to LinkedIn. Once it is set, the address leads.

Red marks a finding or the first priority. Do not use it for decoration.
Inline styles and scripts are blocked by the Content-Security-Policy.
