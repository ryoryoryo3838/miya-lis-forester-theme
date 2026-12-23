# SPDX-License-Identifier: CC0-1.0
"""The picture a page is shared with (og:image): the top of the page itself.

A card is the site name, the page's heading as Forester sets it, taxon, title
and [address], and the first level of its table of contents, in the site's own
faces and colours (tokens.css), larger so that it reads in a small preview. A
page without a table of contents is its heading alone.

decorate.py makes a Card for each page, whose address goes in the page's head,
and draws them all at the end with a headless Chrome: CHROME names one, else
the first of BROWSERS on PATH (GitHub's Ubuntu runners have google-chrome).
Where there is none, or a card cannot be drawn, theme/og.png, the site name
alone, stands in for it, so a build never fails for its cards. That picture is
committed; run this file to draw it again after a change to STYLE:

    python3 scripts/cards.py
"""

import hashlib
import html
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path

WIDTH, HEIGHT = 1200, 630
BROWSERS = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome")

here = Path(__file__).resolve().parent
theme = here.parent / "theme"

# IBM Plex Sans JP (SIL OFL 1.1) is kept beside this script rather than fetched
# from Google Fonts as the pages do: a card drawn before the face arrives would
# have no Japanese in it.
STYLE = """
@font-face { font-family: "IBM Plex Sans JP"; font-weight: 400; src: url("%(fonts)s/ibm-plex-sans-jp-japanese-400-normal.woff2"); }
@font-face { font-family: "IBM Plex Sans JP"; font-weight: 700; src: url("%(fonts)s/ibm-plex-sans-jp-japanese-700-normal.woff2"); }
* { box-sizing: border-box; }
html, body { margin: 0; background: var(--surface); }
.card { width: 1200px; height: 630px; padding: 44px 64px 0; overflow: hidden; color: var(--ink); font-family: var(--font-sans); font-variant-ligatures: contextual; }
.logo { font: 700 44px/54px var(--font-sans); color: var(--ink-muted); }
h1 { font: 700 84px/1.3 var(--font-sans); margin: 24px 0 0; overflow-wrap: anywhere; word-break: auto-phrase; }
.taxon { color: var(--ink-muted); }
.slug { font-weight: 300; color: var(--ink-muted); white-space: nowrap; text-decoration: underline dotted 4px var(--green); text-underline-offset: 10px; }
ul { list-style: none; margin: 24px 0 0; padding: 0; font: 400 38px/56px var(--font-sans); color: var(--ink-muted); }
li { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
i { display: inline-block; width: 22px; height: 22px; margin-right: 22px; vertical-align: 2px; background: var(--orange); }
b { color: var(--ink-taxon); }
"""

# A long heading is set smaller until it takes three lines, and a table of
# contents that runs past the foot ends in the site's "…".
FIT = """
document.fonts.ready.then(() => {
  const h1 = document.querySelector("h1"), list = document.querySelector("ul");
  for (let size = 84; size > 40 && h1.offsetHeight > size * 1.3 * 3 + 2; size -= 4) h1.style.fontSize = size + "px";
  const over = () => list.getBoundingClientRect().bottom > 630 - 32;
  if (!list || !over()) return;
  const more = document.createElement("li");
  more.textContent = "…";
  list.append(more);
  while (list.children.length > 1 && over()) more.previousElementSibling.remove();
  if (list.children.length === 1) list.remove();
});
"""


class Contents(HTMLParser):
    """The first level of a Forester table of contents, as (taxon, title)."""

    def __init__(self):
        super().__init__()
        self.items = []
        self.lists = self.taxon = self.bullet = 0
        self.spans = []

    def handle_starttag(self, tag, attrs):
        cls = (dict(attrs).get("class") or "").split()
        if tag == "ul":
            self.lists += 1
        elif tag == "li" and self.lists == 1:
            self.items.append(["", ""])
        elif tag == "a" and "bullet" in cls:
            self.bullet += 1
        elif tag == "span":
            self.spans.append("taxon" in cls)
            self.taxon += self.spans[-1]

    def handle_endtag(self, tag):
        if tag == "ul":
            self.lists -= 1
        elif tag == "a":
            self.bullet = 0
        elif tag == "span" and self.spans:
            self.taxon -= self.spans.pop()

    def handle_data(self, data):
        if self.lists == 1 and self.items and not self.bullet:
            self.items[-1][0 if self.taxon else 1] += data


def text(fragment):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]*>", "", fragment))).strip()


class Card:
    def __init__(self, name, page, site_name, english=False):
        heading = re.search(r"<article\b.*?<h1>(.*?)</h1>", page, re.S)
        heading = heading.group(1) if heading else ""
        taxon = re.search(r'<span\s+class="taxon">(.*?)</span>', heading, re.S)
        slug = re.search(r'<a\s+class="slug"[^>]*>(.*?)</a>', heading, re.S)
        taxon, slug = (text(m.group(1)) if m else "" for m in (taxon, slug))
        title = text(re.sub(r'<span\s+class="taxon">.*?</span>|<a\s+class="slug".*?</a>', "", heading, flags=re.S))
        toc = re.search(r'<nav\s+id="toc">(.*?)</nav>', page, re.S)
        contents = Contents()
        contents.feed(toc.group(1) if toc else "")
        self.contents = [(kind.strip(), re.sub(r"\s+", " ", name).strip()) for kind, name in contents.items]
        self.alt = " ".join(x for x in (taxon, title) if x) + " — " + site_name

        esc = html.escape
        body = '<div class="logo">« %s</div><h1>%s%s%s</h1>' % (
            esc(site_name), '<span class="taxon">%s</span> ' % esc(taxon) if taxon else "", esc(title),
            ' <span class="slug">%s</span>' % esc(slug) if slug else "")
        if self.contents:
            body += "<ul>%s</ul>" % "".join("<li><i></i><b>%s%d.</b> %s</li>" % (esc(kind) + " " if kind else "", n, esc(name))
                                            for n, (kind, name) in enumerate(self.contents, 1))
        self.lang = "en" if english else "ja"
        self.body = body
        self.name = "og/%s.png" % name
        # As with the stylesheets, the address changes when the picture does,
        # so a service that kept the old picture fetches the new one.
        self.version = hashlib.sha256((self.lang + body + STYLE + FIT).encode()).hexdigest()[:10]

    def document(self):
        return ('<!DOCTYPE html><html lang="%s"><meta charset="utf-8"><link rel="stylesheet" href="%s"><style>%s</style>'
                '<div class="card">%s</div><script>%s</script></html>') % (
                    self.lang, (theme / "tokens.css").as_uri(), STYLE % {"fonts": (here / "card-fonts").as_uri()}, self.body, FIT)


def browser():
    named = os.environ.get("CHROME")
    return named or next(filter(None, map(shutil.which, BROWSERS)), None)


def crop(data):
    """The first HEIGHT rows of a PNG. Chrome's window can be taller than the
    page it shows, so cards are drawn in a taller one and cut here; a PNG row
    refers only to rows above it, so the rest is simply left out."""
    chunks, at = [], 8
    while at < len(data):
        size, kind = struct.unpack(">I4s", data[at:at + 8])
        chunks.append((kind, data[at + 8:at + 8 + size]))
        at += size + 12
    width, height, depth, colour, _, _, interlace = struct.unpack(">IIBBBBB", chunks[0][1])
    if data[:8] != b"\x89PNG\r\n\x1a\n" or (width, depth, interlace) != (WIDTH, 8, 0) or height < HEIGHT or colour not in (2, 6):
        raise ValueError("not a card")
    rows = zlib.decompress(b"".join(body for kind, body in chunks if kind == b"IDAT"))
    rows = rows[:HEIGHT * (1 + WIDTH * {2: 3, 6: 4}[colour])]
    header = struct.pack(">IIBBBBB", WIDTH, HEIGHT, depth, colour, 0, 0, 0)
    return data[:8] + b"".join(
        struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
        for kind, body in ((b"IHDR", header), (b"IDAT", zlib.compress(rows, 9)), (b"IEND", b"")))


def draw(card, chrome, destination):
    with tempfile.TemporaryDirectory() as work:
        page, shot = Path(work, "card.html"), Path(work, "card.png")
        page.write_text(card.document(), encoding="utf-8")
        subprocess.run(
            [chrome, "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
             "--force-device-scale-factor=1", "--window-size=%d,%d" % (WIDTH, HEIGHT + 200), "--virtual-time-budget=5000",
             "--user-data-dir=" + os.path.join(work, "profile"), "--screenshot=%s" % shot, page.as_uri()],
            check=True, timeout=60, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        destination.write_bytes(crop(shot.read_bytes()))


def write_cards(cards, output):
    """Draw every card into output/og/; returns how many were drawn."""
    os.makedirs(os.path.join(output, "og"), exist_ok=True)
    chrome = browser()

    def one(card):
        destination = Path(output, card.name)
        try:
            if chrome:
                draw(card, chrome, destination)
                return True
        except (OSError, subprocess.SubprocessError, ValueError, struct.error, zlib.error):
            pass
        shutil.copyfile(theme / "og.png", destination)
        return False

    with ThreadPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as pool:
        drawn = sum(pool.map(one, cards))
    if drawn < len(cards):
        print("::warning::cards.py: %d of %d share cards were not drawn%s; the site's own card stands in" % (
            len(cards) - drawn, len(cards), "" if chrome else " (no Chrome found; set CHROME)"), file=sys.stderr)
    return drawn


if __name__ == "__main__":
    plain_card = Card("site", '<article><h1>MIYA-LIS.NET</h1>', "")
    plain_card.body = "<h1>MIYA-LIS.NET</h1>"
    draw(plain_card, browser() or sys.exit("cards.py: no Chrome found; set CHROME"), theme / "og.png")
