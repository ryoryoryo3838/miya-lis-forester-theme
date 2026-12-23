# miya-lis-forester-theme

The theme of [miya-lis.net](https://miya-lis.net): a stock
[Forester](https://www.forester-notes.org/) 6.0 forest, dressed afterwards in
the Seimiya design system. Forester itself is not patched; `forester build`
runs as is, and this repository post-processes the HTML it writes.

Split out of [miya-lis.net](https://github.com/ryoryoryo3838/miya-lis.net)
with its history; the site uses it as a git submodule.

## Use

From the forest root (where `forest.toml` is), after `forester build`:

```sh
python3 path/to/miya-lis-forester-theme/scripts/decorate.py
```

## What it does

- `scripts/decorate.py` rewrites every page in `output/`: the share metadata
  and title in the head, the theme's stylesheets and script, `« MIYA-LIS.NET`
  for `« Home`, the site navigation above the page (its links come from the
  forest's `navigation` tree), a side view for narrow screens with copies of
  the table of contents and the backmatter, dates in Japanese, a
  `data-taxon` attribute on each tree's section, the site root and a 404 page.
  What Forester wrote inside a tree is left as it is. If Forester's markup
  changes so that a step finds nothing to rewrite, the script stops rather
  than writing a half-dressed site.
- `scripts/cards.py`, called by it, draws the picture each page is shared with
  (`og:image`): the site name, the page's heading and the first level of its
  table of contents, in the site's own faces and colours. It needs a headless
  Chrome (`CHROME`, or one on `PATH`); without one, `theme/og.png` is used.
- `theme/tokens.css` (the design system's tokens) and `theme/miya.css` are
  linked after Forester's `style.css`.
- `theme/side.js` handles scrolling around the navigation, [Back to top], and
  the [BibTeX] copy buttons. Forester's own scripts are untouched.
- The icons, card and manifest are copied into `output/` over Forester's.

Site-specific values (the site name, description, the portrait) are still
written into the theme.

## Licences

`miya.css`, `side.js` and the layouts are CC0-1.0. The fonts in
`theme/fonts/` keep their own licences (`theme/LICENSES/`): Monaspace Neon and
Inria under the SIL OFL 1.1, KaTeX's under MIT. IBM Plex Sans JP (SIL OFL
1.1) is loaded from Google Fonts by the pages; the copy in
`scripts/card-fonts/` is only for drawing the cards. The Font Awesome Free 6.7.2 icon shapes are
CC BY 4.0 (credited in `miya.css`).
