// SPDX-License-Identifier: CC0-1.0
// The site navigation stands above the page. Open the page scrolled past it,
// at once rather than gliding, so the tree comes first; and when scrolling up
// reaches the site-name line, stop there once, briefly, so the navigation
// shows on the next scroll up, or from [Navigation]. [Back to top] shows once
// the page is scrolled down. On narrow screens the
// page scrolls in its own column; on wide ones the window scrolls. After a
// contents link in the narrow-screen side view leads to a tree on this page,
// bring the page back into view.
const HOLD = 300; // ms the stop holds, so momentum alone does not carry past it
// armed: the stop applies (set again on returning below it).
let armed = true, heldUntil = 0, lastY = Infinity;

function scroller() {
  const page = document.getElementById("page-view");
  return page && getComputedStyle(page).overflowY === "auto" && page.scrollHeight > page.clientHeight ? page : null;
}
function y() { const s = scroller(); return s ? s.scrollTop : window.scrollY; }
function scrollToY(top, behavior) { (scroller() || window).scrollTo({ top, behavior }); }
// Where the site-name line starts, in the scroller's coordinates.
function stopY() {
  const nav = document.getElementById("nav-top"), s = scroller();
  if (!nav) return null;
  const header = nav.nextElementSibling.getBoundingClientRect().top;
  return s ? header - s.getBoundingClientRect().top + s.scrollTop : header + window.scrollY;
}

function skipNavigation() {
  const top = stopY();
  if (top === null || location.hash) return;
  scrollToY(top, "instant");
  lastY = y();
}

function onScroll() {
  const top = stopY();
  if (top === null) return;
  const now = y();
  // [Back to top] shows once the page is scrolled well past the site-name line.
  document.body.classList.toggle("is-scrolled", now > top + 200);
  if (now >= top + 1) armed = true; // back on the page: the stop applies again
  else if (lastY >= top - 1 && now < top - 1 && (armed || Date.now() < heldUntil)) {
    scrollToY(top, "instant"); // stop once at the site-name line
    if (armed) heldUntil = Date.now() + HOLD;
    armed = false;
    lastY = top;
    return;
  }
  lastY = now;
}

skipNavigation();
// Again once the fonts are in, which changes the navigation's height.
document.fonts?.ready.then(skipNavigation);
document.addEventListener("htmx:afterSettle", skipNavigation);
window.addEventListener("scroll", onScroll, { passive: true });
document.getElementById("page-view")?.addEventListener("scroll", onScroll, { passive: true });
document.addEventListener("click", (event) => {
  // [Navigation] goes all the way up: no stop on its way.
  if (event.target.closest(".side-tab--nav")) { armed = false; heldUntil = 0; return; }
  if (!event.target.closest(".side-body .link[data-target]")) return;
  setTimeout(() => document.getElementById("main-wrapper")?.scrollTo({ left: 0 }), 0);
});

// Wide screens: Context and Backlinks also stand under the table of contents
// (decorate.py copies them there); once the page's own backmatter comes into
// view at its foot, the copies go, so the two are never in sight together.
let backmatterSeen = null;
function watchBackmatter() {
  backmatterSeen?.disconnect();
  document.body.classList.remove("is-at-backmatter");
  const footer = document.querySelector("#grid-wrapper > article > footer");
  if (!footer || !document.querySelector(".side-backmatter")) return;
  backmatterSeen = new IntersectionObserver(([entry]) => {
    document.body.classList.toggle("is-at-backmatter", entry.isIntersecting || entry.boundingClientRect.top < 0);
  });
  backmatterSeen.observe(footer);
}
watchBackmatter();
document.addEventListener("htmx:afterSettle", watchBackmatter);

// The publications list carries each work's BibTeX as a ```bibtex block (the
// vault's ORCID sync writes it). Hide it behind a [BibTeX] button that copies
// it; if copying is not allowed, show the block so it can be copied by hand.
function bibtexButtons() {
  for (const pre of document.querySelectorAll("pre.language-bibtex:not([data-bib])")) {
    pre.dataset.bib = "";
    pre.hidden = true;
    const button = document.createElement("button");
    button.type = "button";
    button.className = "bib-copy";
    button.textContent = "[BibTeX]";
    button.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(pre.textContent.trim());
        button.textContent = "[Copied]";
        setTimeout(() => { button.textContent = "[BibTeX]"; }, 1500);
      } catch { pre.hidden = false; }
    });
    // At the end of the work's own line, not on a line of its own.
    const line = pre.previousElementSibling;
    line?.tagName === "P" ? line.append(button) : pre.before(button);
  }
}
bibtexButtons();
document.addEventListener("htmx:afterSettle", bibtexButtons);

// A bookshelf (taxon Books) shows its books as covers or as spines; the
// switch above it, [ 表紙 / 背表紙 ], changes the view and remembers it.
// The recent favourites (.is-recent) have no switch and always show sleeves.
const SHELF_VIEW = "miya-bookshelf-view";
function bookshelves() {
  let saved = null;
  try { saved = localStorage.getItem(SHELF_VIEW); } catch {}
  for (const shelf of document.querySelectorAll(".bookshelf:not(.is-switchable):not(.is-recent)")) {
    const buttons = shelf.querySelectorAll(".bookshelf-views button[data-view]");
    const show = (view) => {
      shelf.dataset.view = view;
      for (const button of buttons) button.setAttribute("aria-pressed", String(button.dataset.view === view));
    };
    if (saved === "covers" || saved === "spines") show(saved); else show(shelf.dataset.view);
    for (const button of buttons) button.addEventListener("click", () => {
      show(button.dataset.view);
      try { localStorage.setItem(SHELF_VIEW, button.dataset.view); } catch {}
    });
    shelf.classList.add("is-switchable");
  }
}
bookshelves();
document.addEventListener("htmx:afterSettle", bookshelves);

// The daily notes (taxon Daily) show as a timeline or a calendar; the switch
// above them, [ タイムライン / カレンダー ], changes the view and remembers it.
// The calendar shows one month at a time, the newest first, with a step to the
// month before and after, and frames today.
const DAILY_VIEW = "miya-daily-view";
function dailyNotes() {
  let saved = null;
  try { saved = localStorage.getItem(DAILY_VIEW); } catch {}
  for (const daily of document.querySelectorAll(".daily:not(.is-switchable)")) {
    const buttons = daily.querySelectorAll(".daily-views button[data-view]");
    const show = (view) => {
      daily.dataset.view = view;
      for (const button of buttons) button.setAttribute("aria-pressed", String(button.dataset.view === view));
    };
    show(saved === "timeline" || saved === "calendar" ? saved : daily.dataset.view);
    for (const button of buttons) button.addEventListener("click", () => {
      show(button.dataset.view);
      try { localStorage.setItem(DAILY_VIEW, button.dataset.view); } catch {}
    });
    const now = new Date(), two = (n) => String(n).padStart(2, "0");
    daily.querySelector(`.daily-month time[datetime="${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())}"]`)
      ?.closest("td").classList.add("is-today");
    // Newest first, as decorate.py writes them.
    const calendar = daily.querySelector(".daily-calendar"), months = [...calendar.querySelectorAll(".daily-month")];
    const name = (month) => Number(month.dataset.month.slice(5));
    const english = document.documentElement.lang === "en";
    const label = (month) => english ? month.querySelector("caption .taxon").textContent.slice(0, 3) : `${name(month)}月`;
    months.forEach((month, i) => {
      const steps = document.createElement("span");
      steps.className = "daily-steps";
      const step = (to, text) => {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = to ? text(label(to)) : "";
        button.disabled = !to;
        button.addEventListener("click", () => { month.hidden = true; to.hidden = false; to.querySelector(".daily-steps button:not(:disabled)")?.focus({ preventScroll: true }); });
        return button;
      };
      steps.append(step(months[i + 1], (m) => `« ${m}`), " ", step(months[i - 1], (m) => `${m} »`));
      month.querySelector("caption").prepend(steps);
      month.hidden = i > 0;
    });
    calendar.classList.add("is-stepped");
    daily.classList.add("is-switchable");
  }
}
dailyNotes();
document.addEventListener("htmx:afterSettle", dailyNotes);

// A book's spine on the bookshelf takes the colours its note does not give
// from its cover (decorate.py draws the spine; the plugin's src/spine.ts has
// the same rules): the ground is the commonest colour along the cover's edge,
// the type the colour that stands out from it with the most pixels, saturated
// ones counting more. On a label's spine (data-label) the colour taken is
// that type colour, standing for the author's colour.
const lin = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
const lum = ([r, g, b]) => 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
const contrastOf = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
const hexOf = (c) => "#" + c.map((v) => Math.round(v).toString(16).padStart(2, "0")).join("");
function hsvOf([r, g, b]) {
  const max = Math.max(r, g, b) / 255, min = Math.min(r, g, b) / 255, d = max - min;
  let h = 0;
  if (d) h = max === r / 255 ? ((g - b) / 255 / d) % 6 : max === g / 255 ? (b - r) / 255 / d + 2 : (r - g) / 255 / d + 4;
  return [((h / 6) + 1) % 1, max ? d / max : 0, max];
}
function coverColors(data, width, height) {
  const px = (x, y) => { const i = (y * width + x) * 4; return [data[i], data[i + 1], data[i + 2]]; };
  const add = (map, k, c) => { const e = map.get(k) || { n: 0, sum: [0, 0, 0] }; e.n++; e.sum = e.sum.map((v, i) => v + c[i]); map.set(k, e); };
  const edge = new Map(), m = Math.max(2, Math.round(Math.min(width, height) / 20));
  for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) {
    if (x >= m && x < width - m && y >= m && y < height - m) continue;
    const c = px(x, y);
    add(edge, c.map((v) => Math.floor(v / 24)).join(), c);
  }
  const top = [...edge.values()].sort((a, b) => b.n - a.n)[0];
  const bg = top ? top.sum.map((v) => v / top.n) : [255, 255, 255];
  const buckets = new Map();
  for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) {
    const c = px(x, y);
    if (contrastOf(c, bg) < 3) continue;
    const [h, s, v] = hsvOf(c);
    add(buckets, (s > 0.35 && v > 0.25 ? String(Math.round(h * 12) % 12) : "n") + "/" + Math.round(v * 4), c);
  }
  let ink, best = 0;
  for (const b of buckets.values()) {
    const c = b.sum.map((v) => v / b.n), score = b.n * (0.35 + hsvOf(c)[1]);
    if (score > best) { best = score; ink = c; }
  }
  return { bg: hexOf(bg), ink: hexOf(ink || (lum(bg) > 0.3 ? [17, 17, 17] : [255, 255, 255])) };
}
function spineColors() {
  for (const spine of document.querySelectorAll(".bookshelf:not(.is-music) .shelf-spine:not([data-colored]):not(.has-image)")) {
    spine.dataset.colored = "";
    const label = spine.dataset.label, style = spine.style;
    const needColor = !style.getPropertyValue("--spine-color"), needInk = !label && !style.getPropertyValue("--spine-ink");
    const cover = spine.closest(".shelf-stand")?.querySelector("img.shelf-cover");
    if (!cover || !(needColor || needInk)) continue;
    const img = new Image();
    img.onload = () => {
      try {
        const w = 48, h = Math.max(1, Math.round(48 * img.naturalHeight / Math.max(1, img.naturalWidth)));
        const canvas = document.createElement("canvas");
        canvas.width = w; canvas.height = h;
        const ctx = canvas.getContext("2d", { willReadFrequently: true });
        ctx.drawImage(img, 0, 0, w, h);
        const found = coverColors(ctx.getImageData(0, 0, w, h).data, w, h);
        if (needColor) style.setProperty("--spine-color", label ? found.ink : found.bg);
        if (needInk) style.setProperty("--spine-ink", found.ink);
      } catch {}
    };
    img.src = cover.getAttribute("src");
  }
}
spineColors();
document.addEventListener("htmx:afterSettle", spineColors);
