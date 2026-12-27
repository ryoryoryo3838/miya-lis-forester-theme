"""Dress the forest Forester rendered in the site's own shell.

    python3 path/to/miya-lis-forester-theme/scripts/decorate.py

Run from the forest root (where forest.toml and output/ are), after
`forester build`. The theme's files are found beside this script.

Forester 6 renders every tree straight to HTML with its own stylesheet and
scripts. This adds what the site has on top, without touching what Forester
wrote between the tags:

- the theme's static files (icons, the web manifest, the plain card, fonts,
  tokens.css and miya.css), copied over Forester's own favicons;
- in every page's head, the share metadata a crawler reads (it reads the head
  only): each page's own title, description, how the page opens, and picture,
  a card drawn by cards.py; the site name in the title, and the theme's
  stylesheets;
- "« MIYA-LIS.NET" in place of Forester's "« Home", shown on every page;
- the site navigation and, on narrow screens, the table of contents and each
  part of the backmatter, each in a side panel opened from a bracketed
  vertical tab at the top of the right edge, as the first children of
  #main-wrapper, so a Forester htmx swap of #main-wrapper brings this page's
  along;
- on wide screens, the table of contents and, under it, copies of the
  backmatter's Context and Backlinks in one column beside the page that
  stays in sight as it scrolls (side.js takes the copies away once the
  backmatter itself is in view);
- dates on the meta line in Japanese (2026年8月2日);
- on every tree's <section>, data-taxon="contact" for a tree whose taxon is
  Contact, so the theme can style a kind of tree (Forester writes the taxon
  only as heading text);
- in a "> [!career]" callout, the period that opens each item ("2026年4月–"
  or "Apr 2023–Mar 2026") wrapped in .career-date and the rest in
  .career-what, so the theme can set the two in columns;
- in a "> [!timeline]" callout (the notes index, a bullet list by year),
  the year and the day that opens each item set as taxa ("2026.",
  "12月11日. title") and the venue after its " · " put on a line below;
- on a book note (taxon Book), its record under the heading: the cover
  (the image its content opens with, from the note's cover property) beside
  the authors, publisher, year, ISBN and catalogue record, one per row, read
  from the tree's source since Forester renders only some \\meta;
- on a book's record, each author a link to their page (taxon Person), and
  on that page, every tree that names them as a citation author (books,
  papers) under the heading, one per row;
- on a bookshelf (taxon Books), every book note under the heading, as
  covers on a shelf or as spines, switched with [ 表紙 / 背表紙 ], and on a
  record shelf (taxon Records) every record note (taxon Record) likewise,
  under the songs last added to a YouTube playlist (最近のfav) when the site
  has fetched them;
- on the About and Home pages, the profile that opens them wrapped in
  .portrait, which the theme sets the site owner's drawing beside;
- on a tree that has a translation — the English one is the same tree with
  -en after its id, aboutme and aboutme-en — [ EN / JP ] beside
  [Navigation], the current language underlined and the other a link, and
  hreflang links in the head. Both languages answer at one
  address, the Japanese tree's: the site's Worker (worker.js in the site
  repository) serves /aboutme/?lang=en from aboutme-en, remembers the choice
  in a cookie, and redirects /aboutme-en/ there, so the switch and the head
  name /aboutme/?lang=en and /aboutme/?lang=ja. An English page is
  lang="en" and keeps Forester's English dates;
- the site root as a copy of the Home tree;
- sitemap.xml, every page's canonical address with its translation's beside
  it, and a robots.txt that names it;
- a 404 page for wrangler's not_found_handling.

The navigation lists the links in the navigation tree's body, as the old XSLT
theme did, so the menu is still edited in the vault.
"""

import hashlib
import html
import json
import os
import re
import shutil
import sys
import unicodedata
from datetime import date, datetime, timedelta
from html.parser import HTMLParser

from cards import HEIGHT as CARD_H, WIDTH as CARD_W, Card, text as plain, write_cards

# The forest is the working directory; the theme is this repository, whose
# scripts/ holds this file.
site_dir = os.getcwd()
theme_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
output = os.path.join(site_dir, "output")
theme = os.path.join(theme_root, "theme")
layout = os.path.join(theme, "layout")

with open(os.path.join(site_dir, "forest.toml"), encoding="utf-8") as handle:
    site_url = re.search(r'^url\s*=\s*"([^"]+)"', handle.read(), re.M).group(1)

SITE_NAME = "MIYA-LIS.NET"
HOME = "index"
NAVIGATION = "navigation"
DESCRIPTION = "miyaのwebsite"  # for a page that says nothing of its own

def versioned(name):
    """The theme file's address with a digest of its contents appended, so a
    browser that cached an earlier copy fetches this one: the address changes
    exactly when the file does."""
    with open(os.path.join(theme, name), "rb") as handle:
        digest = hashlib.sha256(handle.read()).hexdigest()[:10]
    return "/%s?v=%s" % (name, digest)


# After Forester's style.css, so the theme's rules win where they overlap.
# IBM Plex Sans JP is the design system's Japanese face; its Latin face,
# Monaspace Neon, ships with the theme.
THEME_HEAD = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
    '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+JP:wght@300;400;700&amp;display=swap">'
    '<link rel="stylesheet" href="%s">'
    '<link rel="stylesheet" href="%s">'
    '<script defer src="%s"></script>'
) % (versioned("tokens.css"), versioned("miya.css"), versioned("side.js"))

MAIN_WRAPPER = re.compile(r'<div\s+id="main-wrapper"')


# surrogateescape: Forester 6.0 cuts its og:description at a byte count, which
# can split a Japanese character. That tag is replaced below; the rest of the
# page is written back byte for byte.
def read(path):
    with open(path, encoding="utf-8", errors="surrogateescape") as handle:
        return handle.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", errors="surrogateescape") as handle:
        handle.write(text)


# What Forester writes into the head and share_head() writes again, with the
# site's own card, description and canonical address.
FORESTER_SHARE = re.compile(
    r'<meta\s+property="og:[^"]*"\s+content="[^"]*">'
    r'|<meta\s+name="description"\s+content="[^"]*">'
    r'|<link\s+rel="(?:icon|apple-touch-icon|canonical)"[^>]*>'
)


def copy_theme():
    """Everything the pages link to; not the fragments or the script that
    generates the icons."""
    for parent, dirs, files in os.walk(theme):
        if parent == theme:
            dirs[:] = [d for d in dirs if d != "layout"]
        for name in files:
            source = os.path.join(parent, name)
            relative = os.path.relpath(source, theme)
            if parent == theme and name.endswith((".sh", ".html")):
                continue
            destination = os.path.join(output, relative)
            os.makedirs(os.path.dirname(destination), exist_ok=True)
            shutil.copyfile(source, destination)


class MenuParser(HTMLParser):
    """The links in a tree's first mainmatter, minus Forester's [slug] links."""

    def __init__(self):
        super().__init__()
        self.depth = 0
        self.mainmatter = None
        self.done = False
        self.link = None
        self.links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in VOID:
            return
        self.depth += 1
        if self.done:
            return
        if self.mainmatter is None:
            if tag == "div" and attrs.get("class") == "mainmatter":
                self.mainmatter = self.depth
            return
        if tag == "a" and attrs.get("href") and "slug" not in (attrs.get("class") or ""):
            self.link = [attrs["href"], ""]

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if tag == "a" and self.link is not None:
            self.links.append((self.link[0], self.link[1].strip()))
            self.link = None
        if self.mainmatter == self.depth:
            self.done = True
        self.depth -= 1

    def handle_data(self, data):
        if self.link is not None:
            self.link[1] += data


VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


def menu_links():
    path = os.path.join(output, NAVIGATION, "index.html")
    if not os.path.isfile(path):
        print("decorate.py: no %s tree; the menu is empty" % NAVIGATION, file=sys.stderr)
        return []
    parser = MenuParser()
    parser.feed(read(path))
    return parser.links


EN = "-en"


def is_english(entry):
    return bool(entry) and entry.endswith(EN)


def translation(entry, entries):
    """The tree that is this one in the other language, or None."""
    if not entry:
        return None
    other = entry[:-len(EN)] if is_english(entry) else entry + EN
    return other if other in entries else None


def base(entry):
    """The Japanese tree's id, whose address both languages share."""
    return entry[:-len(EN)] if is_english(entry) else entry


def path(entry, lang=None):
    """The tree's path on the site, with ?lang= when a language is named."""
    route = "/" if base(entry) == HOME else "/%s/" % base(entry)
    return route + ("?lang=%s" % lang if lang else "")


def address(entry, lang=None):
    """The tree's full address; an English tree's carries ?lang=en."""
    if lang is None and is_english(entry):
        lang = "en"
    return site_url.rstrip("/") + path(entry, lang)


def navigation(template, links, entry):
    """The navigation panel for one page, its link marked current (the first,
    when two links lead to the same tree)."""
    current = next((i for i, (href, _) in enumerate(links) if href.strip("/") == entry), None)
    items = "".join(
        '<li><a class="side-menu-link%s" href="%s"%s><span class="side-menu-bullet" aria-hidden="true">■</span>%s</a></li>' % (
            " is-current" if i == current else "",
            html.escape(href, quote=True),
            ' aria-current="page"' if i == current else "",
            html.escape(text),
        )
        for i, (href, text) in enumerate(links)
    )
    return template.replace("{{MENU}}", items)


MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]
FORESTER_DATE = re.compile(r'(class="meta-item">)(%s) (\d{1,2}), (\d{4})<' % "|".join(MONTHS))
def japanese(page):
    """Meta-line dates as the design system writes them."""
    return FORESTER_DATE.sub(
        lambda m: "%s%s年%d月%d日<" % (m.group(1), m.group(4), MONTHS.index(m.group(2)) + 1, int(m.group(3))), page)


# A tree's section and its heading's taxon, "Contact. " or "Contact <span
# class="section-number">"; Forester breaks lines between attributes.
TAXON = re.compile(r'<section(?=\s+class="block)([^>]*>\s*<header>\s*<h1>\s*<span\s+class="taxon">)([^<.]*[^<.\s])(?=\s*[.<])')


def mark_taxa(page):
    return TAXON.sub(lambda m: '<section data-taxon="%s"%s%s' % (
        html.escape(re.sub(r"\s+", "-", m.group(2).strip().lower()), quote=True), m.group(1), m.group(2)), page)


# A career callout, "> [!career]", holds lists whose items open with a period,
# as the vault's ORCID sync writes them: "2023年4月–2026年3月 ...",
# "2026年4月– ...", "Apr 2023–Mar 2026 ...", "Mar 2026 ...". The period and
# the rest of the item are each wrapped, so the theme can set them in two
# columns, the way it sets the contact list.
CAREER = re.compile(r'(<blockquote\b[^>]*data-callout="career"[^>]*>)(.*?)(</blockquote>)', re.S)
CAREER_DATE = r'(?:\d{4}-\d{2}(?:-\d{2})?|\d{4}年(?:\d{1,2}月(?:\d{1,2}日)?)?|(?:[A-Z][a-z]{2} (?:\d{1,2}, )?)?\d{4})'
CAREER_ITEM = re.compile(r'<li>\s*(%s(?:(?:–|&#8211;|&ndash;)(?:%s)?)?)\s+(.*?)\s*</li>' % (CAREER_DATE, CAREER_DATE), re.S)


def mark_career(page):
    item = r'<li><span class="career-date">\1</span><span class="career-what">\2</span></li>'
    return CAREER.sub(lambda m: m.group(1) + CAREER_ITEM.sub(item, m.group(2)) + m.group(3), page)


# A timeline callout, "> [!timeline]", the notes index, is a bullet list of
# writings, newest first, under an item per year:
#
#     - 2026
#         - 2026-12-11 [title](url) · note
#             - one line on what it is
#
# It is set the way Forester sets a tree's heading, the year and the day as
# taxa: the year item reads "2026." (.timeline-year), and an item that opens
# with a day reads "12月11日. title" (or, opening with a month, 2026-03,
# "3月. title") (.timeline-title, the day in a
# span.taxon around a <time>), with what follows its last " · " on a line of
# its own below (.timeline-meta > .timeline-venue). Nested items are left as
# they are.
TIMELINE = re.compile(r'(<blockquote\b[^>]*data-callout="timeline"[^>]*>)(.*?)(</blockquote>)', re.S)
TIMELINE_YEAR = re.compile(r'<li>(\s*(?:<p>\s*)?)(\d{4})(\s*(?:</p>\s*)?)(?=<(?:ul|ol)\b)', re.S)
TIMELINE_DAY = re.compile(r'<li>\s*(?:<p>\s*)?(\d{4})-(\d{2})(?:-(\d{2}))?\s+', re.S)
TIMELINE_END = re.compile(r'\s*(?:</p>\s*)?(?=<(?:ul|ol|/li)\b)', re.S)
TIMELINE_VENUE = re.compile(r'\s+(?:·|&middot;|&#183;)\s+([^<>]*?)\s*$', re.S)
SHORT_MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def timeline_item(body, english):
    out, at = [], 0
    for day in TIMELINE_DAY.finditer(body):
        end = TIMELINE_END.search(body, day.end())
        if not end:
            continue
        title = body[day.end():end.start()]
        venue = TIMELINE_VENUE.search(title)
        meta = ""
        if venue and venue.group(1):
            title = title[:venue.start()]
            meta = '<span class="timeline-meta"><span class="timeline-venue">%s</span></span>' % venue.group(1)
        year, month, date = day.groups()
        name = SHORT_MONTHS[int(month) - 1] if english else "%d月" % int(month)
        if date:
            label = "%s %d" % (name, int(date)) if english else "%s%d日" % (name, int(date))
        else:
            label = name
        out.append(body[at:day.start()])
        out.append('<li><span class="timeline-title"><span class="taxon"><time datetime="%s">%s</time>.</span> %s</span>%s'
                   % ("-".join(x for x in (year, month, date) if x), label, title.strip(), meta))
        at = end.end()
    out.append(body[at:])
    return "".join(out)


def mark_timeline(page, english=False):
    def items(m):
        body = TIMELINE_YEAR.sub(r'<li><span class="timeline-year"><span class="taxon">\2.</span></span>', m.group(2))
        return m.group(1) + timeline_item(body, english) + m.group(3)
    return TIMELINE.sub(items, page)


# A book note, a tree of taxon Book (the plugin's fetch-book writes one from
# an ISBN), opens with its bibliographic record: the cover, when the note's
# body opens with it, beside the book's authors, publisher, year, ISBN and
# catalogue record, one field per row between rules, set like the career
# list. Forester renders only some \meta (venue, external) and forest.json
# keeps one value per key, so the record is read from the tree's own source,
# trees/<id>.tree, where tree_of_md writes every value; venue and external
# then leave the meta line, since the record shows them. A record note, a tree
# of taxon Record, opens the same way with its sleeve, artists and label.
BOOK_HEADER = re.compile(r'(<section data-taxon="(?:book|record)"[^>]*>\s*<header>)(.*?)(</header>)'
                         r'(?:(\s*<div\s+class="mainmatter">\s*)((?:<p[^>]*>\s*)?(<img\b[^>]*>)(?:\s*</img>)?(?:\s*</p>)?)?)?', re.S)
# A book's spine image (the note's `spine`, from OpenCover or saved by hand)
# comes as an image whose alt is "spine"; it stands on the bookshelf, not in
# the book's page.
SPINE_IMAGE = re.compile(r'(?:<p[^>]*>\s*)?(<img\b[^>]*\salt="spine"[^>]*>)(?:\s*</img>)?(?:\s*</p>)?')
TREE_META = re.compile(r'\\meta\{([A-Za-z0-9-]+)\}\{((?:\\verbFMD\|.FMD|\\%|[^{}\\])*)\}', re.S)
BOOK_FIELDS = (("author", "著者", "Author"), ("venue", "出版", "Publisher"),
               ("publication-year", "出版年", "Year"), ("series", "レーベル", "Series"), ("isbn", "ISBN", "ISBN"),
               ("external", "書誌", "Record"))
RECORD_FIELDS = (("author", "アーティスト", "Artist"), ("venue", "レーベル", "Label"),
                 ("publication-year", "発売年", "Released"), ("external", "書誌", "Record"))
RECORD_HOSTS = {"musicbrainz.org": "MusicBrainz", "ndlsearch.ndl.go.jp": "NDLサーチ", "ci.nii.ac.jp": "CiNii Books", "www.hanmoto.com": "版元ドットコム"}


def tree_metas(tree_id):
    """Every \\meta of a tree in source order, as {key: [values]}."""
    path = os.path.join(site_dir, "trees", tree_id + ".tree")
    if not re.fullmatch(r"[A-Za-z0-9._-]+", tree_id) or not os.path.isfile(path):
        return {}
    metas = {}
    for key, value in TREE_META.findall(read(path)):
        value = re.sub(r"\\verbFMD\|(.)FMD", r"\1", value).replace("\\%", "%").strip()
        if value:
            metas.setdefault(key, []).append(value)
    return metas


def isbn_text(value):
    digits = re.sub(r"[^0-9X]", "", value.upper())
    return digits if len(digits) in (10, 13) else value


# A book's cover is 版元ドットコム's (img.hanmoto.com), shown from its own
# address, unaltered, to introduce the book; it is never copied to the site.
# Where it has none (it answers a 50x71 placeholder), or the note says
# `cover: none`, or the publisher is one that refuses individuals' use of
# covers, the book gets a cover drawn from its record (title, authors, label)
# instead; a cover saved in the note only fills in where 版元ドットコム has none.
# side.js swaps a cover that fails to load. The plugin's src/cover.ts has the
# same rules.
HANMOTO_COVER = "https://img.hanmoto.com/bd/img/%s.jpg"
HANMOTO_PAGE = "https://www.hanmoto.com/bd/isbn/%s"
# Publishers whose covers are not shown, by their ISBN prefix (978-4 and the
# publisher's code): one line takes a publisher's covers down.
NO_COVER_PUBLISHERS = {
    "978406": "講談社",  # grants no use to individuals (kodansha.co.jp/copyright.html)
    "978408": "集英社",  # reported to refuse individuals' use of covers
}
DRAWN_COLORS = ("#2f4f6f", "#7a3b2e", "#3d5a3d", "#5b4a7a", "#8a6d2f", "#6b3d5a", "#3a6a6a", "#5a5a5a")


def isbn13(value):
    digits = re.sub(r"[^0-9X]", "", (value or "").upper())
    if len(digits) == 10:
        body = "978" + digits[:9]
        digits = body + str((10 - sum(int(c) * (3 if i % 2 else 1) for i, c in enumerate(body)) % 10) % 10)
    return digits if re.fullmatch(r"97[89]\d{10}", digits) else None


def book_cover(metas, saved=None):
    """(the cover's address or None, the saved cover's address to fall back to, the book's 版元ドットコム page)."""
    isbn = isbn13((metas.get("isbn") or [""])[0])
    if "none" in metas.get("cover", []) or (isbn and isbn[:6] in NO_COVER_PUBLISHERS):
        return None, None, None
    if isbn:
        return HANMOTO_COVER % isbn, saved, HANMOTO_PAGE % isbn
    return saved, None, None


def drawn_cover(title, authors, label, color=None, cls="drawn-cover"):
    """A cover drawn from the book's record: a colour band, the title, the authors and the label at the foot."""
    color = color if color and SPINE_COLOR.fullmatch(color) else DRAWN_COLORS[hashlib.sha256((label or title).encode()).digest()[0] % len(DRAWN_COLORS)]
    return ('<span class="%s" style="--cover-color:%s" aria-hidden="true"><span class="drawn-band"></span>'
            '<span class="drawn-title">%s</span><span class="drawn-author">%s</span><span class="drawn-label">%s</span></span>') % (
                cls, color, title, authors, html.escape(label or ""))


def cover_image(src, fallback, cls):
    return '<img class="%s" src="%s" alt="" loading="lazy" crossorigin="anonymous"%s>' % (
        cls, html.escape(src, quote=True), ' data-fallback="%s"' % html.escape(fallback, quote=True) if fallback else "")


def book_record(metas, cover, english, fields=BOOK_FIELDS, kind=""):
    rows = []
    for key, ja, en in fields:
        values = metas.get(key)
        if not values:
            continue
        if key == "external":
            url = values[0]
            host = re.match(r"https?://([^/]+)", url)
            label = RECORD_HOSTS.get(host.group(1), host.group(1)) if host else url
            value = '<a class="link external" href="%s">%s</a>' % (html.escape(url, quote=True), html.escape(label))
        elif key == "isbn":
            value = html.escape(isbn_text(values[0]))
        elif key == "series":
            value = html.escape(" ".join([values[0]] + metas.get("call-number", [])[:1]))
        elif key == "author":
            value = ", ".join(author_link(name) for name in values)
        else:
            value = html.escape(", ".join(values))
        rows.append('<li><span class="book-field">%s</span><span class="book-value">%s</span></li>'
                    % (en if english else ja, value))
    if not rows and not cover and kind:
        return ""
    if kind:
        cover = re.sub(r"^<img\b", '<img class="book-cover"', cover) if cover else ""
    else:
        saved = re.search(r'\ssrc="([^"]+)"', cover) if cover else None
        src, fallback, page = book_cover(metas, html.unescape(saved.group(1)) if saved else None)
        title = html.escape((metas.get("title") or [""])[0])
        drawn = drawn_cover(title, html.escape(", ".join(metas.get("author", []))),
                            (metas.get("series") or metas.get("venue") or [""])[0], (metas.get("spine-color") or [None])[0],
                            "book-cover drawn-cover")
        image = cover_image(src, fallback, "book-cover") if src else ""
        cover = ('<a class="book-cover-link" href="%s">%s</a>' % (page, image) if image and page else image) + drawn
    fields = '<ul class="book-fields">%s</ul>' % "".join(rows) if rows else ""
    return '<div class="book-record%s">%s%s</div>' % (kind, cover, fields)


def mark_book(page, english=False):
    page = SPINE_IMAGE.sub("", page)
    def record(m):
        header = m.group(2)
        slug = re.search(r'class="slug"\s+href="/([^"/?#]+)', header)
        metas = tree_metas(slug.group(1)) if slug else {}
        for key in ("venue", "external"):
            for value in metas.get(key, []):
                value = re.escape(html.escape(value, quote=False))
                header = re.sub(r'<li\s+class="meta-item">(?:<a[^>]*>%s</a>|%s)</li>' % (value, value), "", header)
        music = m.group(1).startswith('<section data-taxon="record"')
        cover = None if slug and slug.group(1) in UNWRITTEN else m.group(6)
        if not music:
            title = re.search(r"<h1[^>]*>(.*?)</h1>", header, re.S)
            title = title and re.sub(r'<span\s+class="taxon">.*?</span>|<a\s+class="slug".*?</a>', "", title.group(1), flags=re.S)
            metas = dict(metas, title=[html.unescape(re.sub(r"<[^>]+>", "", title)).strip()] if title else [])
        record = book_record(metas, cover, english, *((RECORD_FIELDS, " is-music") if music else ()))
        return m.group(1) + header + m.group(3) + record + (m.group(4) or "")
    return BOOK_HEADER.sub(record, page)


# An author's page, a tree of taxon Person: a book's authors (and any tree's
# citation authors, \meta{author}) link to the page whose title is their name,
# spaces aside, and the page lists under its heading every tree that names them
# that way — books, papers — one per row between rules, the year in a muted
# column, then the title and the venue, the newest first. Gathered with the
# books, before any page is dressed.
TREE_PERSON = re.compile(r'\\taxon\{\s*Person\s*\}')
PERSON_HEADER = re.compile(r'(<section data-taxon="person"[^>]*>\s*<header>(.*?)</header>)', re.S)
PEOPLE = {}  # name key -> entry
WORKS = []   # {"entry", "title", "authors", "year", "venue"}


def name_key(name):
    return re.sub(r"\s+", "", name).lower()


def author_link(name):
    entry = PEOPLE.get(name_key(name))
    if not entry:
        return html.escape(name)
    return '<a class="link local" href="%s">%s</a>' % (html.escape(path(entry), quote=True), html.escape(name))


def page_title(page, entry):
    title = re.search(r"<title>(.*?)</title>", page, re.S)
    return html.unescape(title.group(1)).strip() if title else entry


def gather_people(entries):
    PEOPLE.clear()
    WORKS.clear()
    for entry in sorted(entries):
        source = os.path.join(site_dir, "trees", entry + ".tree")
        if is_english(entry) or not os.path.isfile(source):
            continue
        text = read(source)
        metas = tree_metas(entry)
        if not TREE_PERSON.search(text) and not metas.get("author"):
            continue
        title = page_title(read(os.path.join(output, entry, "index.html")), entry)
        if TREE_PERSON.search(text):
            PEOPLE.setdefault(name_key(title), entry)
        if metas.get("author"):
            WORKS.append({"entry": entry, "title": title, "authors": {name_key(a) for a in metas["author"]},
                          "year": (metas.get("publication-year") or [""])[0], "venue": (metas.get("venue") or [""])[0]})


def person_works(entry, english=False):
    keys = {key for key, person in PEOPLE.items() if person == entry}
    works = sorted((w for w in WORKS if w["authors"] & keys and w["entry"] != entry), key=lambda w: w["title"])
    works.sort(key=lambda w: w["year"], reverse=True)
    if not works:
        return ""
    rows = "".join(
        '<li><span class="work-year">%s</span><span class="work-what"><a class="link local" href="%s">%s</a>%s</span></li>'
        % (html.escape(w["year"]), html.escape(path(w["entry"]), quote=True), html.escape(w["title"]),
           '<span class="work-venue"> · %s</span>' % html.escape(w["venue"]) if w["venue"] else "")
        for w in works)
    return '<div class="person-works"><div class="person-works-title">%s</div><ul class="person-works-list">%s</ul></div>' % (
        "Works" if english else "著作", rows)


def mark_person(page, english=False):
    def works(m):
        slug = re.search(r'class="slug"\s+href="/([^"/?#]+)', m.group(2))
        return m.group(1) + (person_works(slug.group(1), english) if slug else "")
    return PERSON_HEADER.sub(works, page)


# A bookshelf, the tree of taxon Books: under its heading, every book note of
# the forest (taxon Book), the most recently made note first, in one of two
# views the reader switches between with [ 表紙 / 背表紙 ] (side.js keeps the
# choice): covers standing on a shelf, a 1px rule, with the title and the
# authors under it, or spines, the title and authors set vertically in a 1px
# line frame, a little taller or wider from book to book. A book with no cover
# yet stands as its spine in the covers view too. The books are gathered from
# the rendered pages (title, cover) and their sources (date, authors) before
# any page is dressed.
#
# A record shelf, the tree of taxon Records, is the same shelf for the record
# notes (taxon Record), switched with [ ジャケット / 背 ]: sleeves are square and
# all of one height, and one with no picture is a blank sleeve that carries the
# title and the artists (miya.css .is-music). A sleeve's picture is shown only
# for a record whose note says something about it: without notes the picture is
# left off the shelf and the note's page, and its file off the site.
TREE_TAXON = re.compile(r'\\taxon\{\s*(Book|Record)\s*\}')
TREE_DATE = re.compile(r'\\date\{([^{}]*)\}')
BOOKS_HEADER = re.compile(r'(<section data-taxon="(books|records)"[^>]*>\s*<header>.*?</header>)', re.S)
SHELF_VIEWS = {"books": (("covers", "表紙", "Covers"), ("spines", "背表紙", "Spines")),
               "records": (("covers", "ジャケット", "Sleeves"), ("spines", "背", "Spines"))}


UNWRITTEN = set()  # record notes with nothing written in them


def has_notes(page, record):
    """Whether a rendered note says anything after its record's cover."""
    body = page[record.end():].split("<footer", 1)[0] if record else ""
    return bool(html.unescape(re.sub(r"<!--.*?-->|<[^>]*>", "", body, flags=re.S)).strip())


def gather_books(entries):
    books = []
    UNWRITTEN.clear()
    for entry in entries:
        source = os.path.join(site_dir, "trees", entry + ".tree")
        if is_english(entry) or not os.path.isfile(source):
            continue
        text = read(source)
        taxon = TREE_TAXON.search(text)
        if not taxon:
            continue
        page = mark_taxa(read(os.path.join(output, entry, "index.html")))
        title = re.search(r"<title>(.*?)</title>", page, re.S)
        title = html.unescape(title.group(1)).strip() if title else entry
        spine = SPINE_IMAGE.search(page)
        spine = spine and re.search(r'\ssrc="([^"]+)"', spine.group(1))
        page = SPINE_IMAGE.sub("", page)
        cover = BOOK_HEADER.search(page)
        if taxon.group(1) == "Record" and not has_notes(page, cover):
            UNWRITTEN.add(entry)
        cover = cover and entry not in UNWRITTEN and cover.group(6) and re.search(r'\ssrc="([^"]+)"', cover.group(6))
        dates = TREE_DATE.findall(text)
        metas = tree_metas(entry)
        first = lambda key: (metas.get(key) or [None])[0]
        books.append({"entry": entry, "shelf": taxon.group(1).lower() + "s", "title": title, "cover": html.unescape(cover.group(1)) if cover else None,
                      "date": max(dates) if dates else "", "authors": metas.get("author", []),
                      "series": first("series"), "call-number": first("call-number"),
                      "spine-color": first("spine-color"), "spine-ink": first("spine-ink"),
                      "spine": html.unescape(spine.group(1)) if spine else None, "metas": metas})
    books.sort(key=lambda book: book["title"])
    books.sort(key=lambda book: book["date"], reverse=True)
    return books


# A book's spine, drawn from its note: a label whose spines follow a known
# rule (the note's series, from NDL's series title) gets its layout, the
# author's colour from spine-color or, failing that, from the cover (side.js);
# any other book takes its cover's colours. The call number and the label's
# name stand at the foot as text. A spine image (OpenCover's) replaces it all.
# The same rules are the plugin's src/spine.ts.
SPINE_LABELS = {"講談社文庫": "kodansha-bunko", "電撃文庫": "dengeki-bunko"}
SPINE_COLOR = re.compile(r"#[0-9A-Fa-f]{6}")
# 講談社文庫: each author's spines are one colour of the label's set, the
# author's choice. The groups below are read from a chart of authors by
# colour (names whose box could not be read with confidence are left out);
# the colours are the chart's flat ones, checked against photos of spines.
# An author not listed gets a plain paper spine; spine-color sets one.
KODANSHA_GROUPS = {
    "#2a2a2a": "横山秀夫",
    "#5bbd98": "北山猛邦 綾辻行人 司馬遼太郎 倉知淳 有川浩 高田崇史 須藤古都離 折原一 乃南アサ 古川薫",
    "#7ccdf0": ("重松清 高野和明 五木寛之 辻村深月 有栖川有栖 藤原伊織 秦建日子 早瀬乱 角岡伸彦 三浦明博 "
                "百田尚樹 桐野夏生 内田康夫 加納朋子 北村薫 芦辺拓 太田忠司 岡嶋二人 殊能将之 吉村昭 "
                "はやみねかおる いとうせいこう 永井均 中井英夫"),
    "#bdbcae": ("一穂ミチ 森博嗣 京極夏彦 丸谷才一 貫井徳郎 井上夢人 松本清張 池波正太郎 月村了衛 こだま "
                "斎藤栄 高村薫 福井晴敏 小野寺史宜"),
    "#b4b8de": "山口雅也 浅田次郎 伊坂幸太郎 吉川英治 小野不由美 佐野洋 五十嵐律人 浦賀和宏 黒崎緑 斎藤肇 司凍季 道尾秀介",
    "#c3d82c": "若竹七海 西條奈加 西澤保彦 霧舎巧 鎌田慧 水木しげる 畑村洋太郎 鯨統一郎 麻耶雄嵩 乙武洋匡 柳田邦男 ドウス昌代 鮎川哲也",
    "#d2aa7e": "滝口悠生 乾くるみ 蔵前仁一 小森健太朗 佐高信 船山馨 柳美里",
    "#e0456c": "吉橋通夫 香月日輪",
    "#f0a8c2": ("大山淳子 首藤瓜於 駒田信二 桜庭一樹 柴田よしき 清涼院流水 舞城王太郎 森村誠一 山村美紗 "
                "平岩弓枝 岸本英夫 橘もも 浅生鴨 南杏子 内田洋子"),
    "#ee6431": "吉川英梨 早坂吝 柴田錬三郎 陳舜臣 宮部みゆき 夏樹静子 西村寿行 山田正紀 田中芳樹 山田風太郎 高橋克彦",
    "#f5a12a": "東野圭吾 西村京太郎 真保裕一 山本一力 赤川次郎 篠田真由美 高野秀行 野村進 向田邦子",
    "#f8d02a": ("川上未映子 我孫子武丸 東浩紀 井上ひさし 石川英輔 佐藤究 島田荘司 池井戸潤 桑田佳祐 村上春樹 "
                "上橋菜穂子 泉麻人 恩田陸 内館牧子 高杉良 円城塔 村上龍 オノ・ヨーコ 歌野晶午 笠井潔 北森鴻 "
                "蘇部健一 竹本健治 二階堂黎人 法月綸太郎 吉村達也 山岡荘八 遠藤周作 中島らも 土橋章宏 甘糟りり子 阿刀田高"),
}
KODANSHA_COLORS = {name: color for color, names in KODANSHA_GROUPS.items() for name in names.split()}
# The author's part of the call number (kana and number), as read on photos of
# their spines; used when a note has no call number of its own.
KODANSHA_AUTHOR_NUMBERS = {
    "森博嗣": ("も", 28), "東野圭吾": ("ひ", 17), "川上未映子": ("か", 112), "西條奈加": ("さ", 110),
    "綾辻行人": ("あ", 52), "浅田次郎": ("あ", 70), "重松清": ("し", 61), "吉川英梨": ("よ", 45),
    "大山淳子": ("お", 114), "滝口悠生": ("た", 130),
}
# The call number: the author's kana and number, then the title's number (も28-73).
KODANSHA_NUMBER = re.compile(r"^\s*(\S)\s*(\d+)\s*[-‐－ー―]\s*(\d+)\s*$")


def spine_label(series):
    return SPINE_LABELS.get(re.sub(r"\s+", "", unicodedata.normalize("NFKC", series))) if series else None


# A series whose spines follow their own rule, by its title: イエスタデイを
# うたって (冬目景, 集英社) has a silver ground, the label's name at the top
# (BJ / YJC for volumes 1 to 7, GJ / YJC from 8), the title in bold gothic in
# the volume's colour, "vol." and the number in a disc of that colour, the
# author in black. The label's and the publisher's names (BJ/YJC, 集英社) are
# not drawn: they are theirs, not ours to reproduce. The volume is the number at the end
# of the title (none: 1). Colours measured on a photo of volumes 1 to 11, so
# approximate.
SERIES_SPINES = {
    "イエスタデイをうたって": {
        "colors": ("#c8442e", "#1f8aa0", "#2a4fb0", "#d0a828", "#9e2a2c", "#2f8f4a",
                   "#4a4aa8", "#e0702a", "#3aa84a", "#b03038", "#3a8ad0"),
    },
}


def series_spine(book, title, authors):
    name = unicodedata.normalize("NFKC", book["title"])
    for prefix, rule in SERIES_SPINES.items():
        if name.startswith(prefix):
            number = re.search(r"(\d+)\s*$", name[len(prefix):])
            volume = int(number.group(1)) if number else 1
            color = book.get("spine-color") or rule["colors"][(volume - 1) % len(rule["colors"])]
            return ('<span class="shelf-spine" data-label="series" style="--spine-color:%s">'
                    '<span class="shelf-spine-title">%s</span><span class="shelf-spine-foot"><span class="shelf-spine-volume">vol.'
                    '<span class="shelf-spine-disc">%d</span></span><span class="shelf-spine-author">%s</span></span></span>') % (
                        color, html.escape(prefix), volume, authors)
    return None


def book_spine(book, title, authors):
    special = series_spine(book, title, authors)
    if special:
        return special
    series = book.get("series")
    label = spine_label(series)
    if label == "kodansha-bunko" and not book.get("spine-color"):
        for name in book.get("authors", []):
            color = KODANSHA_COLORS.get(re.sub(r"\s+", "", unicodedata.normalize("NFKC", name)))
            if color:
                book = dict(book, **{"spine-color": color})
                break
    if label == "kodansha-bunko" and not book.get("spine-ink") and SPINE_COLOR.fullmatch(book.get("spine-color") or ""):
        # A dark spine takes white type.
        r, g, b = (int(book["spine-color"][i:i + 2], 16) for i in (1, 3, 5))
        if 0.299 * r + 0.587 * g + 0.114 * b < 90:
            book = dict(book, **{"spine-ink": "#ffffff"})
    style = "".join("--%s:%s;" % (key, book[key]) for key in ("spine-color", "spine-ink")
                    if book.get(key) and SPINE_COLOR.fullmatch(book[key]))
    foot = '<span class="shelf-spine-author">%s</span>' % authors
    number = KODANSHA_NUMBER.match(book.get("call-number") or "") if label == "kodansha-bunko" else None
    no = ""
    if number:
        # On 講談社文庫 the author's kana (in a dark disc) and number close the white band,
        # and the title's number opens the colour, small, above the title.
        foot += '<span class="shelf-spine-number"><span class="shelf-spine-kana">%s</span>%s</span>' % (
            html.escape(number.group(1)), number.group(2))
        no = '<span class="shelf-spine-no">%s</span>' % number.group(3)
    elif label == "kodansha-bunko" and any(
            re.sub(r"\s+", "", unicodedata.normalize("NFKC", name)) in KODANSHA_AUTHOR_NUMBERS for name in book.get("authors", [])):
        # Only the author's part is known: the kana disc and number, no title number.
        kana, num = next(KODANSHA_AUTHOR_NUMBERS[key] for key in (
            re.sub(r"\s+", "", unicodedata.normalize("NFKC", name)) for name in book.get("authors", []))
            if key in KODANSHA_AUTHOR_NUMBERS)
        foot += '<span class="shelf-spine-number"><span class="shelf-spine-kana">%s</span>%d</span>' % (kana, num)
    elif book.get("call-number"):
        foot += '<span class="shelf-spine-number">%s</span>' % html.escape(book["call-number"])
    if series and not label:
        foot += '<span class="shelf-spine-series">%s</span>' % html.escape(series)
    image = ('<img class="shelf-spine-image" src="%s" alt="" loading="lazy">' % html.escape(book["spine"], quote=True)
             if book.get("spine") else "")
    return ('<span class="shelf-spine%s"%s%s><span class="shelf-spine-head">%s</span>%s<span class="shelf-spine-title">%s</span>'
            '<span class="shelf-spine-foot">%s</span>%s</span>') % (
                " has-image" if image else "", ' data-label="%s"' % label if label else "", ' style="%s"' % style if style else "",
                "", no, title, foot, image)


# The bookshelf's books stand in clusters, as on a real shelf: each cluster
# ends in a way that holds its books up: a bookend on one side, something
# heavy (a pot, a stone, a box, a globe), or its last book leaning back on
# the others. A cluster's length and its ending come from its books' ids, so
# the shelf looks the same at every visit; the endings take turns, so no two
# clusters in a row end alike. The objects are thin line drawings in the muted ink, hidden from
# screen readers; the books keep their order (newest first).
SHELF_ENDS = ("bookend", "pot", "lean", "globe", "box", "lean", "stone")
SHELF_OBJECTS = {
    # width, height, left edge, path; drawn at the shelf's height scale (1 unit = 1/100 of a
    # book's height). The view box starts at the drawing's left edge, so it touches the last book.
    "bookend": (18, 62, 0, "M18 62V2h-4v56H0"),
    "pot": (38, 64, 6, "M8 30h32l-4 34H12z M6 24h36v6H6z M24 24C22 12 14 6 6 4c2 10 8 18 18 20z M24 24c2-12 10-20 20-22-2 12-8 20-20 22z"),
    "stone": (48, 30, 4, "M4 30C4 14 18 4 32 4s20 10 20 26z"),
    "box": (48, 40, 2, "M2 40V8h40v32z M2 8l8-6h40l-8 6 M42 40l8-6V2"),
    "globe": (36, 62, 4, "M22 6a18 18 0 1 0 .1 0z M4 24h36 M22 6c-8 6-8 30 0 36 M22 6c8 6 8 30 0 36 M22 42v12 M10 62h24 M22 54v8"),
}


def shelf_end(kind):
    width, height, left, d = SHELF_OBJECTS[kind]
    return ('<span class="shelf-end shelf-end-%s" aria-hidden="true"><svg viewBox="%d 0 %d %d" '
            'style="--w:%d;--h:%d" preserveAspectRatio="xMinYMax meet"><path d="%s"/></svg></span>') % (kind, left, width, height, width, height, d)


def shelf_clusters(books):
    """For each book, how its cluster ends after it (None inside a cluster)."""
    ends, count, clusters = [], 0, 0
    target = None
    for i, book in enumerate(books):
        digest = hashlib.sha256(("cluster:" + book["entry"]).encode()).digest()
        if target is None:
            target = 3 + digest[0] % 4
        count += 1
        if count >= target and i < len(books) - 1:
            kind = SHELF_ENDS[clusters % len(SHELF_ENDS)]
            ends.append(kind)
            clusters, count, target = clusters + 1, 0, None
        else:
            ends.append(None)
    return ends


def bookshelf(books, english=False, shelf="books"):
    books = [book for book in books if book["shelf"] == shelf]
    if not books:
        return ""
    items, index = [], []
    sourced = False
    ends = shelf_clusters(books) if shelf != "records" else [None] * len(books)
    for book, end in zip(books, ends):
        title = html.escape(book["title"])
        authors = html.escape(", ".join(book["authors"]))
        # The spine's height and width, from the id, so a book keeps its own.
        digest = hashlib.sha256(book["entry"].encode()).digest()
        if shelf == "records":
            cover = ('<img class="shelf-cover" src="%s" alt="" loading="lazy">' % html.escape(book["cover"], quote=True)
                     if book["cover"] else "")
        else:
            src, fallback, _ = book_cover(book["metas"], book["cover"])
            sourced = sourced or bool(src and src.startswith("https://img.hanmoto.com/"))
            # Without a cover the book stands as its spine (OpenCover's or drawn).
            cover = cover_image(src, fallback, "shelf-cover") if src else ""
        spine = ('<span class="shelf-spine"><span class="shelf-spine-title">%s</span><span class="shelf-spine-author">%s</span></span>'
                 % (title, authors)) if shelf == "records" else book_spine(book, title, authors)
        # A cluster ending "lean" leans its last book back on the others; a book
        # facing out stands, and the cluster takes a bookend instead.
        if end == "lean" and "<img" in cover:
            end = "bookend"
        items.append(
            '<li class="shelf-book%s%s" style="--spine-h:%d;--spine-w:%d">'
            '<a class="shelf-link" href="%s" title="%s"><span class="shelf-stand">%s%s'
            '</span><span class="shelf-caption"><span class="shelf-title">%s</span><span class="shelf-author">%s</span></span></a>%s</li>'
            % (" has-cover" if "<img" in cover else "", " leans" if end == "lean" else (" ends" if end else ""),
               digest[0] % 5, digest[1] % 4, path(book["entry"]),
               title + (" / " + authors if authors else ""), cover, spine, title, authors,
               # The object stands in the last book's item, so the two never part at a line break.
               shelf_end(end) if end and end != "lean" else ""))
        index.append('<li><a href="%s">%s</a>%s</li>' % (path(book["entry"]), title, '<span class="shelf-index-author">%s</span>' % authors if authors else ""))
    views = " / ".join('<button type="button" data-view="%s">%s</button>' % (view, en if english else ja)
                       for view, ja, en in SHELF_VIEWS[shelf])
    credit = ""
    if sourced:
        credit = ('<p class="shelf-credit">%s</p>' % (
            'Covers are shown from <a href="https://www.hanmoto.com/">Hanmoto.com</a> to introduce the books. '
            'If you hold the rights to a cover and object to it appearing here, please <a href="%s">contact me</a> '
            'and it will be taken down promptly.' % path("contact", "en") if english else
            '書影は<a href="https://www.hanmoto.com/">版元ドットコム</a>から、本の紹介のために表示しています。'
            '権利者の方で掲載に問題がある場合は、<a href="%s">お問い合わせ</a>ください。すみやかに取り下げます。' % path("contact")))
    return ('<div class="bookshelf%s" data-view="covers"><div class="bookshelf-views" role="group" aria-label="%s">[ %s ]</div>'
            '<ul class="bookshelf-books">%s</ul>%s%s</div>') % (
                " is-music" if shelf == "records" else "", "View" if english else "表示", views, "".join(items),
                # Every title in a plain list, as the packed shelf shows few of them whole.
                "" if shelf == "records" else '<details class="shelf-index"><summary>%s</summary><ol>%s</ol></details>' % (
                    "All titles" if english else "書名の一覧", "".join(index)),
                credit)


# The songs last added to a YouTube playlist stand above the record shelf, on
# a shelf of their own that shows sleeves and no text; each sleeve is named to
# a screen reader and on hover, and opens its song. The site's scripts/favs.py
# writes them, their pictures' addresses included, to .projection/favs.json;
# without that file the record shelf stands alone. A YouTube thumbnail, wider
# than a sleeve, is cut to a square by miya.css (object-fit). The line under
# the shelf names where the songs and pictures are from, as YouTube asks.
def recent_favs(english=False):
    source = os.path.join(site_dir, ".projection", "favs.json")
    if not os.path.isfile(source):
        return ""
    favs = json.loads(read(source))
    if not favs["songs"]:
        return ""
    items = []
    for song in favs["songs"]:
        title, artist = html.escape(song["title"], quote=True), html.escape(song["artist"], quote=True)
        name = "%s — %s" % (title, artist)
        if song["picture"]:
            sleeve = '<img class="shelf-cover" src="%s" alt="%s" loading="lazy">' % (html.escape(song["picture"], quote=True), name)
        else:
            sleeve = ('<span class="shelf-spine"><span class="shelf-spine-title">%s</span>'
                      '<span class="shelf-spine-author">%s</span></span>' % (title, artist))
        items.append('<li class="shelf-book%s"><a class="shelf-link" href="%s" title="%s"><span class="shelf-stand">%s</span></a></li>'
                     % (" has-cover" if song["picture"] else "", html.escape(song["url"], quote=True), name, sleeve))
    link = '<span class="link external"><a href="%s">%s</a></span>'
    note = " · ".join((
        link % (html.escape(favs["playlist"], quote=True), "YouTube playlist" if english else "YouTubeの再生リスト"),
        ("Pictures: " if english else "画像: ") + (", " if english else "、").join(favs["sources"]),
        link % ("https://www.youtube.com/t/terms", "Terms" if english else "規約"),
        link % ("https://policies.google.com/privacy", "Privacy" if english else "プライバシー")))
    return ('<h2 class="shelf-heading">%s</h2>'
            '<div class="bookshelf is-music is-recent" data-view="covers"><ul class="bookshelf-books">%s</ul></div>'
            '<p class="shelf-note">%s</p>') % ("Recent favourites" if english else "最近のfav", "".join(items), note)


# The shelf page lists its books as ordinary links ([[book]] in a bulleted
# list), and the shelf stands in the list's order. The list is the first one
# in the page's own text whose every item is a single link to a tree; the
# shelf replaces it (its titles are under the shelf, in 書名の一覧). A book
# note the list leaves out is not on the shelf, and a link that is not a
# published tree (a private note) is passed over. An English page takes its
# twin's list when it has none. A page with no such list shows every book,
# newest first, as before.
SHELF_SECTION = re.compile(r'<section data-taxon="(?:books|records)"[^>]*>\s*<header>.*?</header>\s*<div\s+class="mainmatter">', re.S)
SHELF_LIST = re.compile(r'<(ul|ol)\b[^>]*>(.*?)</\1>', re.S)
SHELF_ITEM = re.compile(r'<li>\s*<span\s+class="link local">\s*<a\s+href="/([^"/?#]+)/?(?:\?[^"]*)?"[^>]*>.*?</a>\s*</span>\s*</li>', re.S)


def shelf_list(page):
    """The page's book list: (its span in the page, the linked trees in order), or None."""
    section = SHELF_SECTION.search(page)
    if not section:
        return None
    end = page.find("<section", section.end())
    for match in SHELF_LIST.finditer(page, section.end(), end if end >= 0 else len(page)):
        items = re.findall(r"<li\b", match.group(2))
        linked = SHELF_ITEM.findall(match.group(2))
        if items and len(linked) == len(items):
            return match.span(), linked
    return None


SHELF_ORDERS = {}  # shelf page -> its books' trees, in the list's order


def gather_shelf_orders(entries):
    for entry in entries:
        source = os.path.join(output, entry, "index.html")
        found = os.path.isfile(source) and shelf_list(mark_taxa(read(source)))
        if found:
            SHELF_ORDERS[entry] = found[1]


def mark_bookshelf(page, books, english=False, entry=None):
    found = shelf_list(page)
    if found:
        (start, end), _ = found
        page = page[:start] + page[end:]
    order = SHELF_ORDERS.get(entry) or (SHELF_ORDERS.get(entry[:-len(EN)]) if entry and is_english(entry) else None)
    if order:
        known = {book["entry"]: book for book in books}
        books = [known[name] for name in dict.fromkeys(order) if name in known]

    def shelves(m):
        shelf = bookshelf(books, english, m.group(2))
        recent = recent_favs(english) if m.group(2) == "records" else ""
        if recent and shelf:
            shelf = '<h2 class="shelf-heading">%s</h2>%s' % ("Recommended" if english else "おすすめ", shelf)
        return m.group(1) + recent + shelf
    return BOOKS_HEADER.sub(shelves, page)


# The journal: a note a day (taxon Dates), which stands in the report of its
# week (Weekly), that in its month's (Monthly) and that in its year's (Yearly).
# Each is named by its id: 261119, 26W47 (ISO 8601's week, from Monday), 2611,
# 26. A week belongs to the month and year of its Thursday, so it has one
# place; a period without a report still heads what was written in it. Only
# published notes are in output/, so nothing here tells of any other.
#
# The journal's page, a tree of taxon Daily, shows all of it as nested trees,
# newest first (daily_timeline). That page and every note of the journal also
# have a small calendar in the side column, above Context (daily_calendar).
JOURNAL_IDS = {"year": re.compile(r"\d{2}"), "month": re.compile(r"\d{4}"),
               "week": re.compile(r"\d{2}W\d{2}"), "day": re.compile(r"\d{6}")}
JOURNAL_TAXA = {"yearly": "year", "monthly": "month", "weekly": "week", "dates": "day"}
JOURNAL_TAXON = re.compile(r"\\taxon\{\s*(Yearly|Monthly|Weekly|Dates|Daily)\s*\}", re.I)
DAILY_HEADER = re.compile(r'(<section data-taxon="daily"[^>]*>\s*<header>.*?</header>)', re.S)
DAY_NAME = re.compile(r"(?:\d{2}|\d{4})(-?)\d{2}\1\d{2}")  # a title that is only the day
WEEKDAYS = "月火水木金土日"
DAY_LENGTH = 110


class Journal:
    def __init__(self):
        self.pages = set()  # the trees of taxon Daily
        self.notes = {}     # entry -> {"kind", "week", "title", "opening"}
        self.tree = {}      # year -> month -> Monday of the week -> [day]


JOURNAL = Journal()


def day_opening(page):
    """How a note of the journal opens: its paragraphs and list items before
    any subtree, as plain text."""
    start = MAINMATTER.search(page, max(page.find("<article"), 0))
    body = re.split(r"<footer|<section", page[start.end():], maxsplit=1)[0] if start else ""
    parts = [plain(part) for part in re.findall(r"<(?:p|li)\b[^>]*>(.*?)(?=</?(?:p|li|ul|ol)\b)", body, re.S)]
    words = " ".join(part for part in parts if part)
    return words[:DAY_LENGTH - 1].rstrip(" ,.、。") + "…" if len(words) > DAY_LENGTH else words


def day_id(day):
    return day.strftime("%y%m%d")


def week_id(week):
    year, number, _ = week.isocalendar()
    return "%02dW%02d" % (year % 100, number)


def gather_journal(entries):
    JOURNAL.__init__()
    for entry in sorted(entries):
        source = os.path.join(site_dir, "trees", entry + ".tree")
        if not os.path.isfile(source):
            continue
        tree = read(source)
        taxon = JOURNAL_TAXON.search(tree)
        if taxon:
            kind = JOURNAL_TAXA.get(taxon.group(1).lower())
            if not kind:
                JOURNAL.pages.add(entry)
                continue
        elif (JOURNAL_IDS["day"].fullmatch(entry) and "\\taxon{" not in tree
              and DAY_NAME.fullmatch(page_title(read(os.path.join(output, entry, "index.html")), entry))):
            kind = "day"  # an old day note: no taxon, but its title is its date
        else:
            continue
        if not JOURNAL_IDS[kind].fullmatch(entry):
            continue
        year, week = 2000 + int(entry[:2]), None
        try:
            if kind == "week":
                week = date.fromisocalendar(year, int(entry[3:]), 1)
            elif kind == "day":
                day = date(year, int(entry[2:4]), int(entry[4:]))
                week = day - timedelta(day.weekday())
            elif kind == "month":
                date(year, int(entry[2:]), 1)
        except ValueError:
            continue
        if week:
            thursday = week + timedelta(3)
            days = JOURNAL.tree.setdefault(thursday.year, {}).setdefault(thursday.month, {}).setdefault(week, [])
            if kind == "day":
                days.append(day)
        else:
            months = JOURNAL.tree.setdefault(year, {})
            if kind == "month":
                months.setdefault(int(entry[2:]), {})
        page = read(os.path.join(output, entry, "index.html"))
        title = page_title(page, entry)
        JOURNAL.notes[entry] = {"kind": kind, "week": week, "opening": day_opening(page),
                                "title": "" if title == entry or DAY_NAME.fullmatch(title) else title}


def report_heading(label, entry, tag, current=None, span=""):
    """A period as Forester heads a tree: its name as the taxon, then its
    report's title and [id], or, without a report, the days it spans."""
    note = JOURNAL.notes.get(entry)
    if note:
        link = '<a class="slug" href="%s"%s>[%s]</a>' % (path(entry), ' aria-current="page"' if entry == current else "", entry)
        rest = " ".join(x for x in (html.escape(note["title"]), link) if x)
    else:
        rest = '<span class="daily-span">%s</span>' % span if span else ""
    return '<%s class="daily-heading"><span class="taxon">%s.</span> %s</%s>' % (tag, label, rest, tag)


def report_opening(entry):
    words = JOURNAL.notes.get(entry, {}).get("opening")
    return '<p class="daily-opening">%s</p>' % html.escape(words) if words else ""


def newest(periods):
    return sorted(periods.items(), reverse=True)


def daily_timeline():
    out = []
    for year, months in newest(JOURNAL.tree):
        entry, inner = "%02d" % (year % 100), []
        for month, weeks in newest(months):
            groups = []
            for week, days in newest(weeks):
                items = []
                for day in sorted(days, reverse=True):
                    note = JOURNAL.notes[day_id(day)]
                    title = " " + html.escape(note["title"]) if note["title"] else ""
                    items.append('<li><a class="daily-link" href="%s"><span class="daily-day"><span class="taxon"><time datetime="%s">%s%d日（%s）</time>.</span>%s</span>'
                                 '<span class="daily-opening">%s</span></a></li>'
                                 % (path(day_id(day)), day.isoformat(), "" if day.month == month else "%d月" % day.month, day.day,
                                    WEEKDAYS[day.weekday()], title, html.escape(note["opening"])))
                end = week + timedelta(6)
                span = "%d月%d日–%s%d日" % (week.month, week.day, "" if end.month == week.month else "%d月" % end.month, end.day)
                groups.append("<li>%s%s%s</li>" % (
                    report_heading("W%02d" % week.isocalendar()[1], week_id(week), "h4", span=span), report_opening(week_id(week)),
                    '<ul class="daily-days">%s</ul>' % "".join(items) if items else ""))
            report = "%s%02d" % (entry, month)
            inner.append("<li>%s%s%s</li>" % (report_heading("%d月" % month, report, "h3"), report_opening(report),
                                              "<ul>%s</ul>" % "".join(groups) if groups else ""))
        out.append('<section class="daily-year">%s%s%s</section>' % (
            report_heading("%d年" % year, entry, "h2"), report_opening(entry), "<ul>%s</ul>" % "".join(inner) if inner else ""))
    return '<div class="daily">%s</div>' % "".join(out)


def mark_daily(page):
    return DAILY_HEADER.sub(lambda m: m.group(1) + daily_timeline(), page) if JOURNAL.tree else page


def calendar_fold(heading, inside, opened):
    """A period of the calendar that folds, or, with only its own report, does not."""
    if not inside:
        return "<div>%s</div>" % heading
    return "<details%s><summary>%s</summary>%s</details>" % (" open" if opened else "", heading, inside)


def daily_calendar(entry):
    """The side column's calendar: the months that hold something, each a fold,
    the one the page is in open. A month lists only the weeks with a note or a
    report, and
    a week shows a day without one as a dot, so a month of a few days is as
    short as what was written in it. None for a page outside the journal."""
    note = JOURNAL.notes.get(entry)
    if not JOURNAL.tree or not (note or entry in JOURNAL.pages):
        return None
    year = 2000 + int(entry[:2]) if note else max(JOURNAL.tree)
    month = None
    if note and note["week"]:
        thursday = note["week"] + timedelta(3)
        year, month = thursday.year, thursday.month
    elif note and note["kind"] == "month":
        month = int(entry[2:])
    month = month or max(JOURNAL.tree[year], default=None)
    years = []
    for y, months in newest(JOURNAL.tree):
        folds = []
        for m, weeks in newest(months):
            rows = []
            for week, days in sorted(weeks.items()):
                cells = []
                for day in (week + timedelta(n) for n in range(7)):
                    if day in days:
                        cells.append('<td><a href="%s"%s><time datetime="%s">%d</time></a></td>' % (
                            path(day_id(day)), ' aria-current="page"' if day_id(day) == entry else "", day.isoformat(), day.day))
                    else:
                        cells.append("<td>·</td>")
                name = "W%02d" % week.isocalendar()[1]
                report = JOURNAL.notes.get(week_id(week))
                if report:
                    name = '<a href="%s" title="%s"%s>%s</a>' % (path(week_id(week)), html.escape(report["title"] or week_id(week), quote=True),
                                                                 ' aria-current="page"' if week_id(week) == entry else "", name)
                rows.append('<tr><th scope="row">%s.</th>%s</tr>' % (name, "".join(cells)))
            table = '<table><thead><tr><td></td>%s</tr></thead><tbody>%s</tbody></table>' % (
                "".join('<th scope="col">%s</th>' % d for d in WEEKDAYS), "".join(rows)) if rows else ""
            folds.append("<li>%s</li>" % calendar_fold(report_heading("%d月" % m, "%02d%02d" % (y % 100, m), "span", entry), table,
                                                       (y, m) == (year, month)))
        years.append(calendar_fold(report_heading("%d年" % y, "%02d" % (y % 100), "span", entry),
                                   "<ul>%s</ul>" % "".join(folds) if folds else "", y == year))
    return '<section class="block side-calendar"><header><h1>Calendar</h1></header><div class="mainmatter">%s</div></section>' % "".join(years)


# The pages that open with the profile of the person this site belongs to: the
# About tree itself and Home, which embeds it without its heading. The profile
# is whatever stands before the first subtree, or the end of the block it is
# in, and it is wrapped so the theme can set the portrait beside all of it.
# Forester's wrapping of a heading-less transclusion is not relied on: the
# wrap starts at the first paragraph of the page's mainmatter.
PORTRAIT_TREES = {"aboutme", "index", "aboutme-en", "index-en"}
MAINMATTER = re.compile(r'<div\s+class="mainmatter">')
PROFILE_END = re.compile(r'<section\b|</section>|</div>')


def mark_portrait(page):
    start = MAINMATTER.search(page, max(page.find("<article"), 0))
    start = page.find("<p", start.end()) if start else -1
    if start < 0:
        return page
    end = PROFILE_END.search(page, start)
    end = end.start() if end else len(page)
    return page[:start] + '<div class="portrait">' + page[start:end] + "</div>" + page[end:]


TOC = re.compile(r'<nav\s+id="toc">(.*?)</nav>', re.S)
FOOTER = re.compile(r'<footer>(.*?)</footer>', re.S)
ID = re.compile(r'\sid="[^"]*"')


def top_sections(html_text):
    """The top-level <section>s of a fragment, in order."""
    parts, depth, start = [], 0, None
    for m in re.finditer(r"<section\b|</section>", html_text):
        if m.group(0) == "</section>":
            depth -= 1
            if depth == 0:
                parts.append(html_text[start:m.end()])
        else:
            if depth == 0:
                start = m.start()
            depth += 1
    return parts


# Forester's backmatter headings, and the side panel each becomes.
BACKMATTER = ("Context", "Backlinks", "Related", "References", "Contributions")
# The parts of it that wide screens also show under the table of contents.
SIDE_BACKMATTER = ("Context", "Backlinks")


def backmatter(page, names):
    """Copies of the parts of the page's backmatter headed by one of names, as
    (heading, section), in the page's order; ids are dropped so each anchor
    stays unique."""
    footer = FOOTER.search(page)
    parts = []
    for section in top_sections(footer.group(1)) if footer else []:
        heading = re.search(r"<h1>(.*?)</h1>", section, re.S)
        name = re.sub(r"<[^>]+>", "", heading.group(1)).strip() if heading else ""
        if name in names:
            parts.append((name, ID.sub("", section)))
    return parts


def side_column(page, calendar=None):
    """Wide screens: the table of contents and, under it, copies of the
    backmatter's Context and Backlinks, in one column to the right of the page
    that stays in sight as the page scrolls. side.js takes the copies away once
    the backmatter itself comes into view at the foot of the page. A page of the
    journal has its calendar between the two. A page with neither keeps Forester's layout."""
    copies = "".join(section for _, section in backmatter(page, SIDE_BACKMATTER))
    if copies:
        copies = '<nav class="side-backmatter" aria-label="Context and backlinks">%s</nav>' % copies
    if calendar:
        copies = '<nav class="side-calendars" aria-label="Calendar">%s</nav>%s' % (calendar, copies)
    toc = TOC.search(page)
    if toc:
        return page[:toc.start()] + '<div class="side-column">' + toc.group(0) + copies + "</div>" + page[toc.end():]
    if not copies:
        return page
    return re.sub(r"</article>(?=\s*</main>)", lambda m: m.group(0) + '<div class="side-column">' + copies + "</div>",
                  page, count=1)


def side_view(page, nav_part, other=None, calendar=None):
    """The navigation above the page, and, for narrow screens, the side view:
    copies of the table of contents and of each part of the backmatter, one
    after the other in a column to the right of the page, reached by
    bracketed vertical links on its edge, in sight beside the page. Copies,
    so the wide layout keeps Forester's own; their ids are dropped so each
    anchor stays unique. Returns the side view, the same tabs for the page's
    left edge, the navigation above the page, and [Navigation], which goes
    beside the site name and scrolls up to it."""
    parts = []
    toc = TOC.search(page)
    if toc:
        parts.append(("toc", "Table of Contents", ID.sub("", toc.group(1)), " side-part--narrow"))
    if calendar:
        parts.append(("calendar", "Calendar", calendar, " side-part--narrow"))
    for name, section in backmatter(page, BACKMATTER):
        parts.append((name.lower(), name, section, " side-part--narrow"))
    links = lambda cls: "".join('<a class="%s side-tab--%s" href="#side-%s">[%s]</a>' % (cls, key, key, name)
                                for key, name, _, _ in parts)
    # On a computer the tabs also stand on the page's left edge, and [Back to
    # page] also on the side view's right edge (miya.css shows them there).
    strip = ('%s<a class="side-tab back-to-top" href="#home-link">[Back to top]</a>' % links("side-tab"))
    back = '<a class="side-tab side-back--narrow%s" href="#page-view">[Back to page]</a>'
    view = (
        '<aside class="side-view" aria-label="Navigation and contents">'
        '<nav class="side-strip" aria-label="Jump to">%s</nav><div class="side-body">%s'
        '<div class="side-parts">%s</div>%s</div></aside>'
    ) % (strip, back % "",
         "".join('<section class="side-part%s" id="side-%s">%s</section>' % (cls, key, body)
                 for key, _, body, cls in parts),
         back % " side-back--right")
    edge = '<nav class="side-strip side-strip--left" aria-label="Jump to">%s</nav>' % strip
    nav_top = '<nav class="nav-top" id="nav-top" aria-label="Navigation">%s</nav>' % nav_part
    # [Navigation] beside the site name scrolls up to the navigation above the page.
    # [ EN / JP ] after it: this page's language underlined, the other a
    # link to this tree in that language.
    switch = ""
    if other:
        current = "ja" if is_english(other) else "en"

        def choice(lang, label):
            if lang == current:
                return '<span class="side-lang-current" aria-current="true">%s</span>' % label
            return '<a href="%s" hreflang="%s" lang="%s">%s</a>' % (
                html.escape(path(other, lang), quote=True), lang, lang, label)
        switch = ('<span class="side-tab side-tab--lang" role="group" aria-label="Language">[ %s / %s ]</span>'
                  % (choice("en", "EN"), choice("ja", "JP")))
    return view, edge, nav_top, ('<div class="side-tabs">'
                           '<a class="side-tab side-tab--nav" href="#nav-top">[Navigation]</a>%s</div>' % switch)


LOGO = re.compile(r'<div\s+class="logo">.*?</div>', re.S)
HOME_LINK = re.compile(r'(<a\s[^>]*title="home"[^>]*>)« Home(</a>)')


def meta(kind, key, value):
    if not value:
        return ""
    return '<meta %s="%s" content="%s">' % (kind, key, html.escape(value, quote=True))


# A page's description, for a search result or the text of a share card, is how
# the page opens: the paragraphs its content starts with, before any list,
# callout or subtree. Lines that only say where a page is generated from, and
# the marks left in place of withheld notes, are passed over. A page that opens
# with none is described by its record (a book's authors, publisher and year),
# an author's works, its table of contents, or its first list; it is read from
# the dressed page, so it can say only what the page itself shows.
DESCRIPTION_LENGTH = {False: 120, True: 200}  # by is_english
OPENING = re.compile(r'\s*(?:<div\s+class="portrait">\s*)?<p\b[^>]*>(.*?)</p>', re.S)
PASSED_OVER = re.compile(r'^\[(?:非公開|private)\]$|から自動生成\.?$|^Generated automatically from', re.I)
FIRST_LIST = re.compile(r'<ul\b[^>]*>.*', re.S)


def opening(page):
    article = page[max(page.find("<article"), 0):]
    article = article[:article.find("<footer")] if "<footer" in article else article
    start = MAINMATTER.search(article)
    if not start:
        return "", ""
    at, paragraphs = start.end(), []
    # Home embeds the profile without its heading: its section opens at once.
    embedded = re.compile(r'\s*<section\b[^>]*>(?=\s*(?:<div\s+class="portrait">\s*)?<p\b)').match(article, at)
    at = embedded.end() if embedded else at
    while True:
        paragraph = OPENING.match(article, at)
        if not paragraph:
            break
        words = plain(paragraph.group(1))
        if words and not PASSED_OVER.search(words):
            paragraphs.append(words)
        at = paragraph.end()
    return " ".join(paragraphs), article[at:]


def describe(page, card, english=False):
    words, rest = opening(page)
    # What stands between the page's own heading and its content; a page that
    # embeds a book has that book's record further down.
    start = max(page.find("<article"), 0)
    content = MAINMATTER.search(page, start)
    above = page[start:content.start()] if content else ""
    if not words:
        record = dict(re.findall(r'<span class="book-field">([^<]*)</span><span class="book-value">(.*?)</span></li>', above))
        names = {name for key, *labels in BOOK_FIELDS + RECORD_FIELDS if key in ("author", "venue", "publication-year")
                 for name in labels}
        words = " · ".join(plain(value) for name, value in record.items() if name in names)
    if not words:
        works = re.search(r'<ul class="person-works-list">(.*?)</ul>', above, re.S)
        works = works and [plain(w) for w in re.findall(r'<span class="work-what"><a[^>]*>(.*?)</a>', works.group(1), re.S)]
        words = ("Works: " if english else "著作: ") + ", ".join(works) if works else ""
    if not words:
        words = " · ".join(name for _, name in card.contents)
    if not words:
        items = FIRST_LIST.match(rest.lstrip()) or re.match(r'<blockquote\b[^>]*>.*?(<ul\b.*)', rest.lstrip(), re.S)
        items = re.findall(r"<li\b[^>]*>(.*?)(?=</?li\b|<pre\b)", items.group(0), re.S) if items else []
        words = " · ".join(item for item in (plain(item.replace('<span class="career-what">', " ")) for item in items)
                           if item and not PASSED_OVER.search(item))
    words = words or DESCRIPTION
    limit = DESCRIPTION_LENGTH[english]
    if len(words) > limit:
        words = words[:limit - 1]
        if english:
            words = words.rsplit(" ", 1)[0]
        words = words.rstrip(" ·,、") + "…"
    return words


def share_head(page, canonical, title, share_title, og_type, card, description, entry=None, other=None):
    """What a crawler reads off the head: a share card, a canonical address,
    the icons and the manifest."""
    authors = re.findall(r'<address\s+class="author">([^<]*)</address>', page)[:1]
    dated = re.search(r'class="meta-item">([A-Z][a-z]+ \d{1,2}, \d{4})<', page)
    published = dated and datetime.strptime(dated.group(1), "%B %d, %Y").strftime("%Y-%m-%d")

    image = "%s/%s?v=%s" % (site_url.rstrip("/"), card.name, card.version)

    parts = [
        '<link rel="canonical" href="%s">' % html.escape(canonical, quote=True),
        '<link rel="icon" href="/favicon.ico" sizes="any">',
        '<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32x32.png">',
        '<link rel="icon" type="image/png" sizes="16x16" href="/favicon-16x16.png">',
        '<link rel="apple-touch-icon" href="/apple-touch-icon.png">',
        # Names the 192 and 512 icons, which nothing else points at, so a page
        # kept on a phone's home screen shows the M rather than a screenshot.
        '<link rel="manifest" href="/site.webmanifest">',
        meta("name", "description", description),
        meta("name", "author", ", ".join(authors)),
        meta("property", "og:type", og_type),
        meta("property", "og:site_name", SITE_NAME),
        meta("property", "og:locale", "en_US" if is_english(entry) else "ja_JP"),
        meta("property", "og:locale:alternate", other and ("en_US" if is_english(other) else "ja_JP")),
        # og:title does not carry the site name: og:site_name is already beside
        # it in every card that renders one, and repeating it reads as a stutter.
        meta("property", "og:title", share_title),
        meta("property", "og:description", description),
        meta("property", "og:url", canonical),
        meta("property", "og:image", image),
        meta("property", "og:image:type", "image/png"),
        meta("property", "og:image:width", str(CARD_W)),
        meta("property", "og:image:height", str(CARD_H)),
        meta("property", "og:image:alt", card.alt),
    ]
    if og_type == "article":
        parts.append(meta("property", "article:published_time", published))
        parts += [meta("property", "article:author", author) for author in authors]
    # summary_large_image is the card the image is drawn for; without it the
    # 1200x630 is cropped to a square thumbnail.
    parts += [
        meta("name", "twitter:card", "summary_large_image"),
        meta("name", "twitter:title", share_title),
        meta("name", "twitter:description", description),
        meta("name", "twitter:image", image),
        meta("name", "twitter:image:alt", card.alt),
    ]
    # Each language's address, so a search engine shows the reader's own.
    if other:
        parts += ['<link rel="alternate" hreflang="%s" href="%s">' % (
            "en" if is_english(name) else "ja", html.escape(address(name), quote=True)) for name in (entry, other)]
    # <title> carries the site name because a browser tab and a search result
    # show it alone.
    return "<title>%s</title>" % html.escape(title) + "".join(parts)


def dress(page, *, canonical, title, share_title, og_type, shell, home, card, entry=None, other=None, books=()):
    english = is_english(entry)
    page = mark_taxa(page)  # before side_view copies the backmatter
    page = mark_career(page)
    page = mark_timeline(page, english)
    page = mark_book(page, english)
    page = mark_bookshelf(page, books, english, entry)
    page = mark_person(page, english)
    page = mark_daily(page)
    head = share_head(page, canonical, title, share_title, og_type, card,
                      describe(page, card, english), entry, other) + THEME_HEAD
    body = '<body class="miya-native%s">' % (" miya-home" if home else "")
    end = page.find("</head>")
    page = FORESTER_SHARE.sub("", page[:end]) + page[end:]
    page, titles = re.subn(r"<title>.*?</title>", "", page, count=1, flags=re.S)
    page, heads = re.subn(r"</head>", lambda _: head + "</head>", page, count=1)
    page, bodies = re.subn(r"<body>", lambda _: body, page, count=1)
    calendar = daily_calendar(entry)
    view, edge, nav_top, tabs = side_view(page, shell, other, calendar)
    # Wide screens: [Back to top], back to the site-name line; it shows at the
    # foot of the window once the page is scrolled (added after the side view
    # copies the table of contents).
    page = TOC.sub(lambda m: m.group(0)[:-len("</nav>")]
                   + '<a class="side-tab back-to-top" href="#home-link">[Back to top]</a></nav>', page, count=1)
    page = side_column(page, calendar)
    page = HOME_LINK.sub(lambda m: m.group(1) + "« " + SITE_NAME + m.group(2), page, count=1)
    page, logos = LOGO.subn(lambda m: m.group(0) + tabs, page, count=1)
    # The page and the side view side by side: the page in its own column.
    page, closes = re.subn(r"</main>(?![\s\S]*</main>)", lambda _: "</main></div>" + view, page, count=1)
    if (logos, closes) != (1, 1):
        raise SystemExit("decorate.py: no Forester home link or grid in %s" % canonical)
    shell = edge + '<div class="page-view" id="page-view">' + nav_top
    page, mains = re.subn(r'<div\s+id="main-wrapper">', lambda m: m.group(0) + shell, page, count=1)
    if not english:
        page = japanese(page)
    page, langs = re.subn(r'<html(?:\s+lang="[^"]*")?>', '<html lang="%s">' % ("en" if english else "ja"), page, count=1)
    if (titles, heads, bodies, mains, langs) != (1, 1, 1, 1, 1):
        raise SystemExit("decorate.py: unexpected page structure for %s" % canonical)
    return page


# sitemap.xml lists the pages a search engine should index, by the same
# canonical addresses their heads carry: every tree with a source of its own
# in trees/ (a section inside a tree gets a route from Forester too, but no
# source), except the navigation, which every page shows. A page with a
# translation names both. There is no lastmod: a tree's date is the day it was
# written, not the day it last changed.
def write_sitemap(entries):
    pages = [entry for entry in sorted(entries, key=lambda e: (base(e) != HOME, base(e), is_english(e)))
             if base(entry) != NAVIGATION and os.path.isfile(os.path.join(site_dir, "trees", entry + ".tree"))]
    urls = []
    for entry in pages:
        other = translation(entry, entries)
        links = "".join('<xhtml:link rel="alternate" hreflang="%s" href="%s"/>' % (
            "en" if is_english(name) else "ja", html.escape(address(name), quote=True))
            for name in sorted((entry, other), key=is_english)) if other else ""
        urls.append("<url><loc>%s</loc>%s</url>\n" % (html.escape(address(entry)), links))
    write(os.path.join(output, "sitemap.xml"),
          '<?xml version="1.0" encoding="UTF-8"?>\n'
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
          + "".join(urls) + "</urlset>\n")
    write(os.path.join(output, "robots.txt"),
          "User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % site_url.rstrip("/"))
    return len(pages)


def drop_unshown_media():
    """Remove the pictures of the unwritten records, unless a page still shows them."""
    withheld = set()
    for entry in UNWRITTEN:
        withheld.update(re.findall(r"/media/([0-9a-f]{64}\.jpg)", read(os.path.join(site_dir, "trees", entry + ".tree"))))
    if not withheld:
        return
    for entry in os.listdir(output):
        page = os.path.join(output, entry, "index.html")
        if os.path.isfile(page):
            withheld.difference_update(re.findall(r"/media/([0-9a-f]{64}\.jpg)", read(page)))
    for name in withheld:
        if os.path.isfile(os.path.join(output, "media", name)):
            os.remove(os.path.join(output, "media", name))


def main():
    copy_theme()
    template = read(os.path.join(layout, "navigation.html"))
    links = menu_links()

    # Forester also writes redirect stubs; only rendered trees are dressed.
    entries = {entry for entry in os.listdir(output)
               if os.path.isfile(os.path.join(output, entry, "index.html"))
               and MAIN_WRAPPER.search(read(os.path.join(output, entry, "index.html")))}

    gather_people(entries)  # before the books: their records link the authors
    books = gather_books(entries)
    gather_shelf_orders(entries)
    gather_journal(entries)
    cards = {}
    home_page = None
    for entry in sorted(entries):
        path = os.path.join(output, entry, "index.html")
        page = read(path)
        tree_title = re.search(r"<title>(.*?)</title>", page, re.S)
        tree_title = html.unescape(tree_title.group(1)) if tree_title else entry
        is_home = entry == HOME
        # Home in either language is the site itself, not a page called HOME.
        is_root = base(entry) == HOME
        cards[entry] = Card(entry, page, SITE_NAME, is_english(entry))
        if entry in PORTRAIT_TREES:
            page = mark_portrait(page)
        if is_home:
            home_page = page
        # The Home tree answers at two addresses — its own route and the site
        # root — with one document. Pointing both at the root says which one is
        # meant, so a search engine indexes one page and a share of either
        # shows the same.
        canonical = address(entry)
        write(path, dress(
            page,
            canonical=canonical,
            title=SITE_NAME if is_root else "%s — %s" % (tree_title, SITE_NAME),
            share_title=SITE_NAME if is_root else tree_title,
            og_type="website" if is_root else "article",
            # The menu's links are the shared addresses; the cookie keeps the
            # reader's language.
            shell=navigation(template, links, base(entry)),
            home=is_home,
            card=cards[entry],
            entry=entry,
            other=translation(entry, entries),
            books=books,
        ))

    if home_page is None:
        raise SystemExit("decorate.py: no %s tree; site root not written" % HOME)

    write(os.path.join(output, "index.html"), dress(
        home_page,
        canonical=site_url,
        title=SITE_NAME,
        share_title=SITE_NAME,
        og_type="website",
        shell=navigation(template, links, HOME),
        home=True,
        card=cards[HOME],
        entry=HOME,
        other=translation(HOME, entries),
        books=books,
    ))

    drop_unshown_media()

    missing = read(os.path.join(layout, "not-found.html"))
    write(os.path.join(output, "404.html"), (
        '<!DOCTYPE html>\n<html lang="ja"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1.0">'
        '<meta name="robots" content="noindex"><title>Not found — %s</title>'
        '<link rel="stylesheet" href="/style.css">%s</head>'
        '<body class="miya-native"><div id="main-wrapper">%s<div class="page-view" id="page-view">'
        '%s<header class="header"><nav id="home-link" class="nav"><div class="logo"><a href="/">« %s</a></div></nav></header>'
        '<main id="grid-wrapper"><article>%s</article></main></div>%s</div></body></html>\n'
    ) % ((SITE_NAME, THEME_HEAD) + (lambda v: (v[1], v[2], SITE_NAME, missing, v[0]))(
        side_view("", navigation(template, links, None)))))

    drawn = write_cards(cards.values(), output)
    listed = write_sitemap(entries)
    print("decorate.py: %d trees, %d share cards, the site root, 404.html and a sitemap of %d pages" % (len(cards), drawn, listed))


if __name__ == "__main__":
    main()
