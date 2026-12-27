# obesinfo.ch

Source of the patient information site **obesinfo.ch**: what Swiss basic health insurance reimburses for
obesity treatment, and how to renew the cost approval in time. The site is in French, German, Italian and English.

The pages are plain HTML files. They store nothing, send nothing, and load nothing from other servers.

The page `obesite` explains obesity as a disease in plain words. Each sentence carries the numbers of the sources it
rests on; the numbered source list is at the foot of that page. When a sentence changes, check it against its sources.

The pictures are line drawings and plain figures written directly in the pages (SVG and CSS), in the same black ink as
the text: there are no image files. The figures on the obesity page (the BMI ruler, the hundred dots) show numbers
that are also in the text beside them; when a number changes in the text, change the figure too. The pictures of the
home page are in `src/build_site.py`.

## What is where

| Path | What it is |
| --- | --- |
| `docs/` | The public site. GitHub Pages publishes this folder. **Generated: do not edit by hand.** |
| `src/pages/` | The five working pages (calendar, pen instructions, coverage, understanding obesity, about). Edit these. |
| `src/build_site.py` | Builds `docs/` from the working pages: adds the menu, the home page, the draft stamp and the hosting notice. The home page texts and the menu labels are in this file. |
| `src/check_site.py` | Opens every page in a browser in four languages and three screen widths and reports problems, including a missing picture. |
| `src/fonts/` | Fira Sans (SIL Open Font License, see the licence file in that folder). |

## Changing the site

1. Edit a page in `src/pages/`, or the texts in `src/build_site.py`.
2. `python3 src/build_site.py`
3. `python3 src/check_site.py` (needs Playwright for Python and Chrome)
4. Commit `src/` and `docs/` together and push. GitHub publishes the change within a few minutes.

## Settings in `src/build_site.py`

- `DRAFT`: `True` puts a draft stamp on every page.
- `INDEXABLE`: `False` asks search engines not to list the pages. Set it to `True` when the site may be found.
- `DOMAIN`: the site's own address. It is written to `docs/CNAME`.
- `FORM`: the address of the "report an error" form.

## Content

General information, not medical advice. The publisher is responsible for checking the medical and
insurance content.
