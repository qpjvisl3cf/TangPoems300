#!/usr/bin/env python3
"""Generate the offline static Tang poems site from data/poems.json and data/authors.json."""

import hashlib
import html
import json
import math
import random
from pathlib import Path
from urllib.parse import urlsplit

SITE_URL = "https://qpjvisl3cf.github.io/TangPoems300/"
SITE_NAME = "唐詩三百首"
SITE_PATH = urlsplit(SITE_URL).path
GUTENBERG_URL = "https://www.gutenberg.org/ebooks/52323"
WIKISOURCE_URL = "https://zh.wikisource.org/wiki/唐詩三百首"

ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / "data" / "poems.json"
AUTHORS_FILE = ROOT / "data" / "authors.json"
SCENES_FILE = ROOT / "data" / "scenes.json"
TRANSLATIONS_DIR = ROOT / "data" / "translations"
NOTES_DIR = ROOT / "data" / "notes"
NOTES_TWO_COLUMN_MIN = 12
ENGLISH_DIR = ROOT / "data" / "english"
FONTS_DIR = ROOT / "assets" / "fonts"
ENGLISH_STANZA_LINES = 4
ENGLISH_STANZA_MIN = 24
ENGLISH_LICENSE_URL = "https://creativecommons.org/licenses/by-nc-sa/3.0/"
ENGLISH_SITE_URL = "https://28utscprojects.wordpress.com/tang320/"
ENGLISH_TRANSLATOR = "曾培慈（Betty Tseng）"
ENGLISH_ANCHOR = "english-credit"

CSS = """\
:root {
  --paper: #f6f1e4;
  --paper-light: #fcf9f0;
  --paper-deep: #ece4d0;
  --ink: #2a241d;
  --ink-soft: #5d5346;
  --ink-faint: #8d8272;
  --vermilion: #a8332a;
  --line: #cbbfa8;
  --font: "Kaiti TC", "DFKai-SB", "BiauKai", "標楷體", "Noto Serif TC", "PMingLiU", "PMingLiU-ExtB", "MingLiU-ExtB", "Microsoft JhengHei", "Noto Serif CJK TC", serif;
}

* { box-sizing: border-box; }

html {
  min-height: 100%;
  max-width: 100%;
  overflow-x: hidden;
}

body {
  margin: 0;
  max-width: 100%;
  overflow-x: hidden;
  background-color: var(--paper);
  background-image:
    radial-gradient(rgba(120, 100, 70, 0.045) 1px, transparent 1px),
    linear-gradient(180deg, rgba(255, 255, 255, 0.28), rgba(160, 140, 100, 0.06));
  background-size: 18px 18px, 100% 100%;
  color: var(--ink);
  font-family: var(--font);
  line-height: 1.7;
  -webkit-text-size-adjust: 100%;
}

a { color: inherit; text-decoration: none; }
a:hover, a:focus-visible { color: var(--vermilion); }
a:focus-visible, button:focus-visible {
  outline: 2px solid var(--vermilion);
  outline-offset: 3px;
}

.page {
  width: 100%;
  max-width: 920px;
  margin: 0 auto;
  padding: 24px 16px 48px;
}

/* Thread-bound book cover (portrait, bound on the right) */
.cover {
  position: relative;
  width: min(420px, 100%);
  aspect-ratio: 7 / 10;
  margin: 0 auto;
  padding: 28px 56px 28px 28px;
  border: 2px solid var(--ink);
  outline: 1px solid var(--line);
  outline-offset: 4px;
  background: linear-gradient(135deg, #e9dfc8 0%, #f2ead7 45%, #e6dbc2 100%);
  box-shadow: 0 8px 24px rgba(60, 45, 25, 0.12), inset 0 0 0 6px rgba(255, 255, 255, 0.18);
}

.binding {
  position: absolute;
  top: 0;
  bottom: 0;
  right: 0;
  width: 38px;
  padding: 24px 0;
  border-left: 1px solid rgba(42, 36, 29, 0.35);
  background: rgba(60, 48, 34, 0.06);
  display: flex;
  flex-direction: column;
  justify-content: space-evenly;
  align-items: center;
}

.binding i {
  display: block;
  width: 18px;
  height: 2px;
  background: var(--ink);
  box-shadow: 0 1px 0 rgba(255, 255, 255, 0.5);
  transform: rotate(6deg);
}

.cover-face {
  height: 100%;
  padding: 22px 24px;
  border: 1px solid rgba(42, 36, 29, 0.3);
  display: flex;
  flex-direction: column;
  justify-content: flex-start;
  align-items: flex-start;
}

.cover-title-row {
  display: flex;
  flex-direction: row;
  align-items: flex-start;
  gap: 16px;
}

.title-slip {
  writing-mode: vertical-rl;
  padding: 18px 12px;
  background: var(--paper-light);
  border: 2px solid var(--vermilion);
  box-shadow: inset 0 0 0 2px var(--paper-light), inset 0 0 0 3px rgba(168, 51, 42, 0.45);
}

.title-slip h1 {
  margin: 0;
  font-size: 2.3rem;
  font-weight: 600;
  letter-spacing: 0.2em;
  line-height: 1.15;
  color: var(--ink);
}

.cover-editor {
  writing-mode: vertical-rl;
  margin: 6px 0 0;
  font-size: 0.95rem;
  letter-spacing: 0.25em;
  color: var(--ink-soft);
}

.seal {
  margin-top: auto;
  align-self: flex-start;
  padding: 6px 4px;
  writing-mode: vertical-rl;
  font-size: 0.9rem;
  line-height: 1.1;
  letter-spacing: 0.1em;
  color: var(--vermilion);
  border: 2px solid var(--vermilion);
  border-radius: 2px;
}

/* Contents / two index arrangements */
.contents { margin-top: 32px; }

.contents-head {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
  padding-bottom: 10px;
  border-bottom: 2px solid var(--ink);
}

.contents-head h2 {
  margin: 0;
  font-size: 1.5rem;
  font-weight: 600;
  letter-spacing: 0.2em;
}

.view-tabs { display: none; gap: 8px; }
html.js .view-tabs { display: flex; }

.tab {
  font-family: inherit;
  font-size: 0.95rem;
  letter-spacing: 0.12em;
  color: var(--ink-soft);
  background: transparent;
  border: 1px solid var(--line);
  padding: 4px 14px;
  cursor: pointer;
}

.tab.is-active {
  color: var(--paper-light);
  background: var(--vermilion);
  border-color: var(--vermilion);
}

html.js .index-view { display: none; }
html.js .index-view.is-active { display: block; }

.index-view { margin-top: 20px; }
.group { margin-bottom: 26px; }

.group h3 {
  margin: 0 0 10px;
  padding-left: 10px;
  font-size: 1.12rem;
  font-weight: 600;
  letter-spacing: 0.15em;
  color: var(--vermilion);
  border-left: 3px solid var(--vermilion);
}

.group-count {
  margin-left: 8px;
  font-size: 0.85rem;
  font-weight: 400;
  letter-spacing: 0.08em;
  color: var(--ink-faint);
}

.poem-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 8px 18px;
}

.poem-list li {
  display: flex;
  align-items: baseline;
  gap: 10px;
  padding: 4px 2px;
  border-bottom: 1px dashed var(--line);
}

.poem-list a { font-size: 1.08rem; }
.entry-author {
  margin-left: auto;
  font-size: 0.88rem;
  color: var(--ink-faint);
  white-space: nowrap;
}

/* Poem page */
.poem-head {
  margin-bottom: 22px;
  padding-bottom: 16px;
  text-align: center;
  border-bottom: 1px solid var(--line);
}

.series {
  margin: 0 0 6px;
  font-size: 0.85rem;
  letter-spacing: 0.35em;
  color: var(--vermilion);
}

.site-logo {
  display: block;
  width: fit-content;
  max-width: 100%;
  margin: 0 auto 14px;
}

.site-logo img {
  display: block;
  width: 332.5px;
  max-width: 100%;
  height: auto;
}

/* 詩頁頁首：與 .page 同寬同邊距，回目錄、上一首／下一首因此對齊水墨畫外框兩緣 */
.poem-top {
  position: relative;
  max-width: 920px;
  margin: 0 auto;
  padding: 24px 16px 0;
}

.poem-top + .page { padding-top: 0; }

.page-index {
  position: absolute;
  top: 16px;
  left: 16px;
  display: inline-flex;
  align-items: center;
  min-height: 44px;
  letter-spacing: 0.1em;
  color: var(--vermilion);
}

.poem-top .poem-head {
  padding-bottom: 0;
  border-bottom: 0;
}

.poem-top .poem-head::after {
  content: "";
  display: block;
  margin-top: 16px;
  border-bottom: 1px solid var(--line);
}

/* 左右兩欄恆等寬，標題因此永遠在頁面正中央 */
.title-row {
  --side: 160px;
  display: grid;
  grid-template-columns: minmax(0, 1fr) fit-content(calc(100% - 2 * var(--side))) minmax(0, 1fr);
  align-items: center;
}

.title-row h1 {
  grid-column: 2;
  grid-row: 1;
  padding-left: 0.14em; /* 抵銷末字字距，讓字面置中 */
  line-height: 1.4;
  text-wrap: balance;
  overflow-wrap: anywhere;
}

.title-row h1.is-long { font-size: 1.6rem; }
.title-part { display: inline-block; }

.turn {
  grid-row: 1;
  display: flex;
  flex-direction: column;
  justify-content: center;
  min-height: 44px;
  max-width: min(100%, 22em);
  font-size: 0.96rem;
  line-height: 1.5;
}

.turn-prev {
  grid-column: 1;
  justify-self: start;
  padding-right: 16px;
  text-align: left;
}

.turn-next {
  grid-column: 3;
  justify-self: end;
  padding-left: 16px;
  text-align: right;
}

.turn-label { white-space: nowrap; color: var(--ink-soft); }
.turn:hover .turn-label, .turn:focus-visible .turn-label { color: inherit; }

.turn-title {
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  overflow: hidden;
  text-wrap: balance;
}

/* 句尾全形括號右半是空白，整個詩名右移半字讓筆畫對齊右緣 */
.turn-next .ends-paren { position: relative; left: 0.45em; }

.poem-head h1 {
  margin: 0;
  font-size: 2rem;
  font-weight: 600;
  letter-spacing: 0.14em;
}

.meta {
  margin: 8px 0 0;
  font-size: 0.98rem;
  letter-spacing: 0.1em;
  color: var(--ink-soft);
}

.meta .dot {
  margin: 0 8px;
  color: var(--vermilion);
}

/* direction: rtl puts the scroll origin at the right edge, so vertical-rl
   columns begin with the first line visible on the right. */
.poem-scroll {
  direction: rtl;
  overflow-x: auto;
  overflow-y: hidden;
  max-width: 100%;
  min-height: 250px;
  padding: 18px 24px;
  background: var(--paper-light);
  border: 1px solid var(--line);
  box-shadow: inset 0 0 0 4px var(--paper-light), inset 0 0 0 5px rgba(203, 191, 168, 0.45);
  -webkit-overflow-scrolling: touch;
}

.poem-text {
  direction: ltr;
  writing-mode: vertical-rl;
  width: max-content;
  margin: 0;
}

.poem-line {
  margin: 0;
  padding: 0 0.2em;
  font-family: "Tang Kai", var(--font);
  font-size: 1.4rem;
  line-height: 1.55;
  letter-spacing: 0.1em;
  white-space: nowrap;
  color: var(--ink);
}

.author-bio {
  margin-top: 26px;
  padding: 16px 20px;
  background: rgba(255, 255, 255, 0.35);
  border-left: 3px solid var(--vermilion);
}

.author-bio h2 {
  margin: 0 0 8px;
  font-size: 1.02rem;
  font-weight: 600;
  letter-spacing: 0.18em;
  color: var(--vermilion);
}

.author-bio p {
  margin: 0;
  font-size: 0.98rem;
  color: var(--ink-soft);
  text-align: justify;
}

.translation {
  margin-top: 26px;
  padding: 16px 20px;
  background: rgba(255, 255, 255, 0.35);
  border-left: 3px solid var(--vermilion);
}

.translation h2 {
  margin: 0 0 8px;
  font-size: 1.02rem;
  font-weight: 600;
  letter-spacing: 0.18em;
  color: var(--vermilion);
}

.translation p {
  margin: 0;
  font-size: 1.05rem;
  line-height: 1.9;
  color: var(--ink);
  text-align: justify;
  overflow-wrap: anywhere;
}

.translation p + p { margin-top: 0.7em; }

.english {
  margin-top: 26px;
  padding: 16px 20px;
  background: rgba(255, 255, 255, 0.35);
  border-left: 3px solid var(--vermilion);
}

.english h2 {
  margin: 0 0 8px;
  font-size: 1.02rem;
  font-weight: 600;
  letter-spacing: 0.18em;
  color: var(--vermilion);
}

.english-text {
  font-family: Georgia, Cambria, "Times New Roman", Times, serif;
  color: var(--ink);
  overflow-wrap: anywhere;
}

.english-text p { margin: 0; }
.english-title { font-size: 1.1rem; font-weight: 600; line-height: 1.5; }
.english-text .english-author {
  margin: 2px 0 12px;
  font-size: 0.95rem;
  font-style: italic;
  color: var(--ink-soft);
}

/* Hanging indent: wrapped parts of a long line start further in. */
.english-line {
  padding-left: 1.6em;
  text-indent: -1.6em;
  font-size: 1rem;
  line-height: 1.75;
}

.english-stanza + .english-stanza { margin-top: 0.9em; }

.english-credit { margin: 10px 0 0; font-size: 0.8rem; line-height: 1.5; }
.english-credit a { display: inline-block; padding: 4px 0; color: #766b5c; border-bottom: 1px solid var(--line); }
.english-credit a:hover, .english-credit a:focus-visible { color: var(--vermilion); border-bottom-color: var(--vermilion); }

.notes {
  margin-top: 26px;
  padding: 16px 20px;
  background: rgba(255, 255, 255, 0.35);
  border-left: 3px solid var(--vermilion);
}

.notes h2 {
  margin: 0 0 8px;
  font-size: 1.02rem;
  font-weight: 600;
  letter-spacing: 0.18em;
  color: var(--vermilion);
}

.notes dl { margin: 0; }
.notes-long dl { columns: 2; column-gap: 32px; }

.note {
  padding-bottom: 0.45em;
  font-size: 1rem;
  line-height: 1.8;
  color: var(--ink);
  overflow-wrap: anywhere;
  break-inside: avoid;
}

.note dt, .note dd { display: inline; margin: 0; }
.note dt { margin-right: 0.6em; }
.note-term { font-weight: 600; color: var(--vermilion); }

/* Kai fonts may lack bopomofo, so use sans faces that carry it. */
.zhuyin {
  margin-left: 0.45em;
  font-family: "Microsoft JhengHei", "PingFang TC", "Noto Sans TC", "Noto Sans CJK TC", sans-serif;
  font-size: 0.78em;
  color: var(--ink-soft);
  word-break: keep-all;
}

.about {
  margin-top: 36px;
  padding: 14px 2px 0;
  border-top: 1px solid var(--line);
  color: var(--ink-soft);
  font-size: 0.9rem;
  line-height: 1.85;
}
.about h2 {
  margin: 0 0 6px;
  font-size: 0.98rem;
  font-weight: 600;
  letter-spacing: 0.18em;
  color: var(--vermilion);
}
.about p { margin: 0; }
.about h3 {
  margin: 14px 0 4px;
  font-size: 0.92rem;
  font-weight: 600;
  letter-spacing: 0.12em;
  color: var(--vermilion);
}
.about a { color: var(--ink); border-bottom: 1px solid var(--line); }
.about a:hover, .about a:focus-visible { color: var(--vermilion); border-bottom-color: var(--vermilion); }

.poem-nav {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 10px 16px;
  margin-top: 28px;
  padding-top: 16px;
  border-top: 1px solid var(--line);
  font-size: 0.96rem;
}

.poem-nav a { padding-bottom: 2px; border-bottom: 1px solid transparent; }
.poem-nav a:hover { border-bottom-color: var(--vermilion); }
.nav-index { color: var(--vermilion); }

/* Mounted ink-wash handscroll */
.scene { margin: 0 0 22px; }
.scene-frame {
  width: 100%;
  padding: 6px;
  background: #fbf8ef;
  border: 1px solid var(--line);
  box-shadow: inset 0 0 0 3px #fbf8ef, inset 0 0 0 4px rgba(203, 191, 168, 0.5);
}
.scene-frame svg {
  display: block;
  width: 100%;
  height: auto;
}

@media (max-width: 600px) {
  .page { padding: 14px 12px 36px; }

  .cover { padding: 16px 44px 16px 16px; }
  .binding { width: 28px; }
  .binding i { width: 14px; }
  .cover-face { padding: 12px; }
  .cover-title-row { gap: 12px; }
  .title-slip { padding: 12px 8px; }
  .title-slip h1 { font-size: 1.9rem; letter-spacing: 0.18em; }
  .cover-editor { font-size: 0.82rem; letter-spacing: 0.15em; }
  .seal { font-size: 0.78rem; }

  .contents { margin-top: 24px; }
  .contents-head h2 { font-size: 1.3rem; }
  .poem-list { grid-template-columns: 1fr; }

  .poem-head h1 { font-size: 1.65rem; }
  .poem-top { padding: 4px 12px 0; }
  .page-index { position: static; }
  .title-row { --side: 72px; }
  .title-row h1.is-long { font-size: 1.15rem; text-wrap: pretty; }
  .turn { font-size: 0.9rem; }
  .turn-prev { padding-right: 6px; }
  .turn-next { padding-left: 6px; }
  .turn-title { display: none; }
  .scene { margin-bottom: 16px; }
  .scene-frame { padding: 4px; }
  .poem-scroll { min-height: 210px; padding: 14px 12px; }
  .poem-line { font-size: 1.2rem; line-height: 1.5; }
  .author-bio { padding: 12px 14px; }
  .translation { padding: 12px 14px; }
  .translation p { font-size: 1rem; line-height: 1.85; }
  .english { padding: 12px 14px; }
  .notes { padding: 12px 14px; }
  .notes-long dl { columns: auto; }
  .poem-nav { font-size: 0.9rem; }
}
"""

INDEX_SCRIPT = """\
(function () {
  var tabs = document.querySelectorAll('.tab');
  var views = document.querySelectorAll('.index-view');
  for (var i = 0; i < tabs.length; i++) {
    tabs[i].addEventListener('click', function () {
      var target = this.getAttribute('data-view');
      for (var j = 0; j < tabs.length; j++) {
        var active = tabs[j].getAttribute('data-view') === target;
        tabs[j].classList.toggle('is-active', active);
        tabs[j].setAttribute('aria-pressed', active ? 'true' : 'false');
      }
      for (var k = 0; k < views.length; k++) {
        views[k].classList.toggle('is-active', views[k].id === 'view-' + target);
      }
    });
  }
})();
"""


def esc(value):
    return html.escape(str(value), quote=True)


def safe_id(poem_id):
    value = str(poem_id)
    if not value or "/" in value or "\\" in value or value in (".", ".."):
        raise ValueError("Unsafe poem id: {!r}".format(value))
    return value


def icon_head_lines(assets_href):
    """分頁小圖與加到主畫面用的圖示；assets_href 為該頁到 assets/ 的相對路徑。"""
    return [
        '<link rel="icon" href="{}favicon.ico" sizes="32x32">'.format(assets_href),
        '<link rel="icon" href="{}favicon.svg" type="image/svg+xml">'.format(assets_href),
        '<link rel="apple-touch-icon" href="{}apple-touch-icon.png">'.format(assets_href),
    ]


def check_poem_fonts(poems):
    """每首詩都要有內嵌字型檔，缺檔就中止，避免頁面悄悄退回系統字型。"""
    missing = [
        pid
        for pid in (safe_id(poem["id"]) for poem in poems)
        if not (FONTS_DIR / (pid + ".woff2")).is_file()
    ]
    if missing:
        raise FileNotFoundError(
            "assets/fonts/ 缺少字型檔，請先執行 make_fonts.py：" + "、".join(missing)
        )


def poem_font_head_lines(pid):
    """詩的內文用的內嵌楷書；每首一檔，只含該首用字。"""
    return [
        "<style>",
        '@font-face {{ font-family: "Tang Kai"; src: url("../assets/fonts/{}.woff2") '
        'format("woff2"); font-weight: 400; font-style: normal; font-display: swap; }}'.format(pid),
        "</style>",
    ]


def write_text(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(content)


def warn(message):
    text = "警告：" + message
    try:
        print(text)
    except UnicodeEncodeError:
        print(text.encode("ascii", "backslashreplace").decode("ascii"))


def poem_url(poem):
    return SITE_URL + "poems/" + safe_id(poem["id"]) + ".html"


def json_ld_script(data):
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    payload = (
        payload.replace("</", "<\\/")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )
    return '<script type="application/ld+json">{}</script>'.format(payload)


def meta_head_lines(title, description, canonical, og_type):
    return [
        '<title>{}</title>'.format(esc(title)),
        '<meta name="description" content="{}">'.format(esc(description)),
        '<link rel="canonical" href="{}">'.format(esc(canonical)),
        '<meta property="og:type" content="{}">'.format(esc(og_type)),
        '<meta property="og:title" content="{}">'.format(esc(title)),
        '<meta property="og:description" content="{}">'.format(esc(description)),
        '<meta property="og:url" content="{}">'.format(esc(canonical)),
        '<meta property="og:site_name" content="{}">'.format(esc(SITE_NAME)),
        '<meta property="og:locale" content="zh_TW">',
        '<meta name="twitter:card" content="summary">',
    ]


def make_description(poem, translation):
    title = str(poem["title"])
    author = str(poem["author"])
    form = str(poem["form"])
    first_two = "".join(str(line) for line in poem.get("lines", [])[:2])
    trans = " ".join(str(translation or "").split())
    if not trans:
        trans = "本詩白話譯文尚待補齊。"
    prefix = "《{}》{}｜{}·{}｜原文：{}白話譯文：".format(
        title, author, SITE_NAME, form, first_two
    )
    budget = 150 - len(prefix)
    if budget < 1:
        prefix = "《{}》{}：".format(title, author)
        budget = 150 - len(prefix)
    if len(trans) <= budget:
        desc = prefix + trans
    else:
        take = trans[: budget - 1]
        cut = max(take.rfind(ch) for ch in "。！？；")
        if cut >= len(take) * 0.55:
            desc = prefix + take[: cut + 1]
        else:
            desc = prefix + take.rstrip("，、；： ") + "…"
    if len(desc) < 80:
        desc += "唐詩三百首線上免費閱讀，附英譯、注釋、作者簡介與體裁。"
    if len(desc) > 150:
        desc = desc[:149] + "…"
    return desc


def statement_text(poems):
    author_count = len({str(poem["author"]) for poem in poems})
    return (
        "本站收錄《唐詩三百首》{} 首、{} 位作者，每首一頁，含原文、白話譯文、英譯、"
        "注釋、作者簡介與體裁；原文據 Project Gutenberg 電子書 #52323，"
        "並參照中文維基文庫等校改 22 處錯字；白話譯文、注釋與作者簡介由 AI 輔助撰寫，"
        "僅供參考；英譯出自{}，採 CC BY-NC-SA 3.0 授權，由 AI 輔助校正；免費閱讀。"
    ).format(len(poems), author_count, ENGLISH_TRANSLATOR)


def english_credit_text():
    return (
        "英譯者為{}（{}），採 CC BY-NC-SA 3.0 授權（{}）。"
        "本站由 AI 輔助校正過誤譯、文法、拼字與譯名，不代表譯者認可這些修改；"
        "本站英譯以同一授權釋出，僅供非營利使用。"
    ).format(ENGLISH_TRANSLATOR, ENGLISH_SITE_URL, ENGLISH_LICENSE_URL)


def english_credit_html():
    return (
        '英譯者為<a href="{}">{}</a>，採 '
        '<a rel="license" href="{}">CC BY-NC-SA 3.0</a> 授權。'
        "本站由 AI 輔助校正過誤譯、文法、拼字與譯名，不代表譯者認可這些修改；"
        "本站英譯以同一授權釋出，僅供非營利使用。"
    ).format(esc(ENGLISH_SITE_URL), esc(ENGLISH_TRANSLATOR), esc(ENGLISH_LICENSE_URL))


def statement_html(poems):
    author_count = len({str(poem["author"]) for poem in poems})
    return (
        "本站收錄《唐詩三百首》{} 首、{} 位作者，每首一頁，含原文、白話譯文、英譯、"
        "注釋、作者簡介與體裁；原文據 "
        '<a href="{}">Project Gutenberg 電子書 #52323</a>，並參照'
        '<a href="{}">中文維基文庫</a>等校改 22 處錯字；'
        "白話譯文、注釋與作者簡介由 AI 輔助撰寫，僅供參考；免費閱讀。"
    ).format(len(poems), author_count, GUTENBERG_URL, WIKISOURCE_URL)


def load_translations(directory=None):
    """Merge data/translations/part*.json into {poem id: translation text}.

    Never raises: a missing folder yields {}, unreadable or malformed files
    are skipped with a warning, and the first file wins on duplicate ids.
    """
    directory = TRANSLATIONS_DIR if directory is None else directory
    merged = {}
    try:
        if not directory.is_dir():
            return merged
        files = sorted(
            (p for p in directory.glob("part*.json") if p.is_file()),
            key=lambda p: p.name,
        )
    except OSError as error:
        warn("無法讀取譯文資料夾，略過全部譯文（{}）".format(error))
        return merged

    for path in files:
        try:
            with path.open("r", encoding="utf-8-sig") as handle:
                data = json.load(handle)
        except (OSError, ValueError, RecursionError) as error:
            warn("譯文檔 {} 無法解析，已略過（{}）".format(path.name, error))
            continue
        entries = data.get("translations") if isinstance(data, dict) else None
        if not isinstance(entries, dict):
            warn("譯文檔 {} 格式不符（缺少 translations 物件），已略過".format(path.name))
            continue
        for key, value in entries.items():
            pid = str(key)
            if not isinstance(value, str):
                warn("譯文檔 {} 的 {} 不是文字，已略過".format(path.name, pid))
                continue
            if not value.strip():
                continue
            if pid in merged:
                warn("譯文 {} 重複出現於 {}，沿用先讀到的版本".format(pid, path.name))
                continue
            merged[pid] = value
    return merged


def clean_note(entry):
    """Return (note dict, problem); the note is None when it must be skipped."""
    if not isinstance(entry, dict):
        return None, "不是物件，已略過"
    for field in ("term", "where", "note"):
        value = entry.get(field)
        if not isinstance(value, str) or not value.strip():
            return None, "缺少 {} 或不是文字，已略過".format(field)
    if entry["where"].strip() not in ("title", "line"):
        return None, "的 where 不是 title 或 line，已略過"
    zhuyin = entry.get("zhuyin")
    problem = ""
    if zhuyin is not None and not isinstance(zhuyin, str):
        zhuyin = None
        problem = "的 zhuyin 不是文字，已省略注音"
    return {
        "term": entry["term"].strip(),
        "zhuyin": (zhuyin or "").strip(),
        "note": entry["note"].strip(),
    }, problem


def load_notes(directory=None):
    """Merge data/notes/*.json into {poem id: [note, ...]}.

    Never raises, like load_translations. part*.json files are read before
    any other file, so they win on duplicate ids.
    """
    directory = NOTES_DIR if directory is None else directory
    merged = {}
    try:
        if not directory.is_dir():
            return merged
        files = sorted(
            (p for p in directory.glob("*.json") if p.is_file()),
            key=lambda p: (not p.name.startswith("part"), p.name),
        )
    except OSError as error:
        warn("無法讀取注釋資料夾，略過全部注釋（{}）".format(error))
        return merged

    for path in files:
        try:
            with path.open("r", encoding="utf-8-sig") as handle:
                data = json.load(handle)
        except (OSError, ValueError, RecursionError) as error:
            warn("注釋檔 {} 無法解析，已略過（{}）".format(path.name, error))
            continue
        poems = data.get("notes") if isinstance(data, dict) else None
        if not isinstance(poems, dict):
            warn("注釋檔 {} 格式不符（缺少 notes 物件），已略過".format(path.name))
            continue
        for pid, entries in poems.items():
            if not isinstance(entries, list):
                warn("注釋檔 {} 的 {} 不是陣列，已略過".format(path.name, pid))
                continue
            if pid in merged:
                warn("注釋 {} 重複出現於 {}，沿用先讀到的版本".format(pid, path.name))
                continue
            notes = []
            for number, entry in enumerate(entries, 1):
                note, problem = clean_note(entry)
                if problem:
                    warn("注釋檔 {} 的 {} 第 {} 條{}".format(path.name, pid, number, problem))
                if note is not None:
                    notes.append(note)
            if notes:
                merged[pid] = notes
    return merged


def render_notes(notes):
    if not notes:
        return ""
    items = []
    for note in notes:
        zhuyin = ""
        if note["zhuyin"]:
            zhuyin = '<span class="zhuyin">{}</span>'.format(esc(note["zhuyin"]))
        items.append(
            '      <div class="note"><dt><span class="note-term">{term}</span>{zhuyin}</dt>'
            "<dd>{note}</dd></div>".format(
                term=esc(note["term"]), zhuyin=zhuyin, note=esc(note["note"])
            )
        )
    return (
        '  <section class="{cls}">\n'
        "    <h2>注釋</h2>\n"
        "    <dl>\n"
        "{items}\n"
        "    </dl>\n"
        "  </section>\n"
    ).format(
        cls="notes notes-long" if len(notes) >= NOTES_TWO_COLUMN_MIN else "notes",
        items="\n".join(items),
    )


def clean_english(entry):
    """Return (english dict or None, problem text or None) for one poem."""
    if not isinstance(entry, dict):
        return None, "不是物件，已略過"
    values = {}
    for key in ("title", "author", "source"):
        value = entry.get(key)
        if not isinstance(value, str) or not value.strip():
            return None, "缺少 {}，已略過".format(key)
        values[key] = value.strip()
    if not values["source"].startswith(("https://", "http://")):
        return None, "的 source 不是網址，已略過"
    lines = entry.get("lines")
    if (
        not isinstance(lines, list)
        or not lines
        or not all(isinstance(line, str) and line.strip() for line in lines)
    ):
        return None, "的 lines 有缺漏或空行，已略過"
    values["lines"] = [line.strip() for line in lines]
    return values, None


def load_english(directory=None):
    """Merge data/english/*.json into {poem id: english dict}.

    Never raises, like load_notes. part*.json files are read before any
    other file, so they win on duplicate ids.
    """
    directory = ENGLISH_DIR if directory is None else directory
    merged = {}
    try:
        if not directory.is_dir():
            return merged
        files = sorted(
            (p for p in directory.glob("*.json") if p.is_file()),
            key=lambda p: (not p.name.startswith("part"), p.name),
        )
    except OSError as error:
        warn("無法讀取英譯資料夾，略過全部英譯（{}）".format(error))
        return merged

    for path in files:
        try:
            with path.open("r", encoding="utf-8-sig") as handle:
                data = json.load(handle)
        except (OSError, ValueError, RecursionError) as error:
            warn("英譯檔 {} 無法解析，已略過（{}）".format(path.name, error))
            continue
        poems = data.get("english") if isinstance(data, dict) else None
        if not isinstance(poems, dict):
            warn("英譯檔 {} 格式不符（缺少 english 物件），已略過".format(path.name))
            continue
        for pid, entry in poems.items():
            if pid in merged:
                warn("英譯 {} 重複出現於 {}，沿用先讀到的版本".format(pid, path.name))
                continue
            english, problem = clean_english(entry)
            if problem:
                warn("英譯檔 {} 的 {} {}".format(path.name, pid, problem))
            if english is not None:
                merged[pid] = english
    return merged


def render_english(english):
    if not english:
        return ""
    lines = [
        '<p class="english-line">{}</p>'.format(esc(line)) for line in english["lines"]
    ]
    size = ENGLISH_STANZA_LINES if len(lines) >= ENGLISH_STANZA_MIN else len(lines)
    stanzas = "\n".join(
        '      <div class="english-stanza">\n        {}\n      </div>'.format(
            "\n        ".join(lines[start:start + size])
        )
        for start in range(0, len(lines), size)
    )
    return (
        '  <section class="english">\n'
        "    <h2>英譯</h2>\n"
        '    <div class="english-text" lang="en">\n'
        '      <p class="english-title">{title}</p>\n'
        '      <p class="english-author">{author}</p>\n'
        "{stanzas}\n"
        "    </div>\n"
        '    <p class="english-credit"><a href="../index.html#{anchor}">英譯出處</a></p>\n'
        "  </section>\n"
    ).format(
        title=esc(english["title"]),
        author=esc(english["author"]),
        stanzas=stanzas,
        anchor=ENGLISH_ANCHOR,
    )


def render_index(poems):
    by_form = {}
    by_author = {}
    for poem in poems:
        by_form.setdefault(str(poem["form"]), []).append(poem)
        by_author.setdefault(str(poem["author"]), []).append(poem)

    # Both indexes follow the order in which their keys first appear in the book.
    form_keys = list(by_form)
    author_keys = list(by_author)

    def entry(poem):
        pid = safe_id(poem["id"])
        return (
            '<li><a href="poems/{pid}.html">{title}</a>'
            '<span class="entry-author">{author}</span></li>'
        ).format(
            pid=esc(pid),
            title=esc(poem["title"]),
            author=esc(poem["author"]),
        )

    def group(name, items):
        return (
            '<section class="group">\n'
            '      <h3>{name}<span class="group-count">（{count} 首）</span></h3>\n'
            '      <ul class="poem-list">\n'
            '        {items}\n'
            '      </ul>\n'
            '    </section>'
        ).format(name=esc(name), count=len(items), items="\n        ".join(entry(p) for p in items))

    form_groups = "\n    ".join(group(f, by_form[f]) for f in form_keys)
    author_groups = "\n    ".join(group(a, by_author[a]) for a in author_keys)

    author_count = len(author_keys)
    title = "唐詩三百首｜原文、白話譯文、英譯、注釋與作者簡介"
    description = (
        "《唐詩三百首》免費線上閱讀：收錄 {} 首唐詩、{} 位作者，"
        "每首一頁，附原文、白話譯文、英譯、注釋、作者簡介與體裁；"
        "原文據 Project Gutenberg 電子書 #52323，並參照中文維基文庫等校改 22 處錯字。"
    ).format(len(poems), author_count)

    item_list = {
        "@type": "ItemList",
        "numberOfItems": len(poems),
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": index,
                "name": str(poem["title"]),
                "url": poem_url(poem),
            }
            for index, poem in enumerate(poems, 1)
        ],
    }
    json_ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "name": SITE_NAME,
                "url": SITE_URL,
                "inLanguage": "zh-Hant",
                "description": description,
            },
            {
                "@type": "Book",
                "name": SITE_NAME,
                "editor": {"@type": "Person", "name": "蘅塘退士"},
                "inLanguage": "zh-Hant",
                "url": SITE_URL,
                "description": description,
            },
            item_list,
        ],
    }
    head_lines = [
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
    ]
    head_lines.extend(meta_head_lines(title, description, SITE_URL, "website"))
    head_lines.append(json_ld_script(json_ld))
    head_lines.extend(icon_head_lines("assets/"))
    head_lines.append('<link rel="stylesheet" href="assets/style.css">')
    head_lines.append("<script>document.documentElement.classList.add('js');</script>")
    head_html = "\n".join(head_lines)
    about_html = statement_html(poems)

    return """\
<!DOCTYPE html>
<html lang="zh-Hant">
<head>
{head_html}
</head>
<body>
<div class="page">
  <header class="cover">
    <div class="binding" aria-hidden="true"><i></i><i></i><i></i><i></i></div>
    <div class="cover-face">
      <div class="cover-title-row">
        <div class="title-slip"><h1>唐詩三百首</h1></div>
        <p class="cover-editor">蘅塘退士 編</p>
      </div>
      <div class="seal" aria-hidden="true">唐詩</div>
    </div>
  </header>
  <main class="contents">
    <div class="contents-head">
      <h2>書目</h2>
      <div class="view-tabs" role="group" aria-label="索引排法">
        <button type="button" class="tab is-active" data-view="form" aria-pressed="true">按體裁</button>
        <button type="button" class="tab" data-view="author" aria-pressed="false">按作者</button>
      </div>
    </div>
    <div class="index-view is-active" id="view-form">
    {form_groups}
    </div>
    <div class="index-view" id="view-author">
    {author_groups}
    </div>
    <section class="about">
      <h2>關於本站</h2>
      <p>{about_html}</p>
      <h3 id="{english_anchor}">英譯出處</h3>
      <p>{english_credit}</p>
    </section>
  </main>
</div>
<script>
{script}</script>
</body>
</html>
""".format(
        head_html=head_html,
        form_groups=form_groups,
        author_groups=author_groups,
        about_html=about_html,
        english_anchor=ENGLISH_ANCHOR,
        english_credit=english_credit_html(),
        script=INDEX_SCRIPT,
    )


# ---------------------------------------------------------------------------
# Ink-wash SVG motif library. Every motif is a standalone function returning
# SVG fragments; compositions are driven solely by data/scenes.json and a seed
# derived from the poem id, so new poems need no code changes.
# ---------------------------------------------------------------------------

VIEW_W = 900
VIEW_H = 300
INK = "#2b2721"
PAPER = "#fbf8ef"
VERMILION = "#a8332a"


def _rng(poem_id, tag):
    digest = hashlib.sha256((str(poem_id) + "|" + tag).encode("utf-8")).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))


def _n(value):
    return "{:.1f}".format(value)


def _svg_defs(pid, seed, has_sun=False):
    t1 = seed % 97 + 1
    t2 = (seed // 97) % 97 + 1
    sun_defs = f"""\
    <radialGradient id="sun-glow-{pid}">
      <stop offset="0" stop-color="{VERMILION}" stop-opacity="0.9"/>
      <stop offset="0.68" stop-color="{VERMILION}" stop-opacity="0.62"/>
      <stop offset="1" stop-color="{VERMILION}" stop-opacity="0"/>
    </radialGradient>
""" if has_sun else ""
    return f"""\
  <defs>
    <linearGradient id="ink-fade-{pid}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#28251f" stop-opacity="0.72"/>
      <stop offset="0.55" stop-color="#3d3932" stop-opacity="0.32"/>
      <stop offset="1" stop-color="#4a463e" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="ink-rock-{pid}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#2b2721" stop-opacity="0.85"/>
      <stop offset="0.72" stop-color="#2b2721" stop-opacity="0.34"/>
      <stop offset="1" stop-color="#2b2721" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="ink-near-{pid}" gradientUnits="userSpaceOnUse" x1="0" y1="238" x2="0" y2="{VIEW_H}">
      <stop offset="0" stop-color="#2b2721" stop-opacity="0.34"/>
      <stop offset="0.45" stop-color="#2b2721" stop-opacity="0.68"/>
      <stop offset="1" stop-color="#2b2721" stop-opacity="0.9"/>
    </linearGradient>
    <linearGradient id="edge-fade-{pid}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#ffffff" stop-opacity="0"/>
      <stop offset="0.09" stop-color="#ffffff" stop-opacity="0.3"/>
      <stop offset="0.2" stop-color="#ffffff" stop-opacity="1"/>
      <stop offset="0.8" stop-color="#ffffff" stop-opacity="1"/>
      <stop offset="0.91" stop-color="#ffffff" stop-opacity="0.3"/>
      <stop offset="1" stop-color="#ffffff" stop-opacity="0"/>
    </linearGradient>
    <mask id="edge-{pid}" maskUnits="userSpaceOnUse" x="0" y="0" width="{VIEW_W}" height="{VIEW_H}">
      <rect width="{VIEW_W}" height="{VIEW_H}" fill="url(#edge-fade-{pid})"/>
    </mask>
    <linearGradient id="ink-water-{pid}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#33302a" stop-opacity="0"/>
      <stop offset="0.45" stop-color="#33302a" stop-opacity="0.26"/>
      <stop offset="1" stop-color="#2b2823" stop-opacity="0.06"/>
    </linearGradient>
    {sun_defs}    <radialGradient id="moon-glow-{pid}">
      <stop offset="0" stop-color="#fcf9f0" stop-opacity="1"/>
      <stop offset="0.72" stop-color="#fcf9f0" stop-opacity="0.82"/>
      <stop offset="1" stop-color="#fcf9f0" stop-opacity="0"/>
    </radialGradient>
    <filter id="wash-{pid}" x="-20%" y="-25%" width="140%" height="150%">
      <feTurbulence type="fractalNoise" baseFrequency="0.024 0.05" numOctaves="3" seed="{t1}" result="n"/>
      <feDisplacementMap in="SourceGraphic" in2="n" scale="8" xChannelSelector="R" yChannelSelector="G" result="d"/>
      <feGaussianBlur in="d" stdDeviation="1.2"/>
    </filter>
    <filter id="dry-{pid}" x="-15%" y="-15%" width="130%" height="130%">
      <feTurbulence type="fractalNoise" baseFrequency="0.07" numOctaves="2" seed="{t2}" result="n"/>
      <feDisplacementMap in="SourceGraphic" in2="n" scale="3" xChannelSelector="R" yChannelSelector="G"/>
    </filter>
    <filter id="mist-{pid}" x="-25%" y="-60%" width="150%" height="220%">
      <feGaussianBlur stdDeviation="7"/>
    </filter>
  </defs>
"""


def _ridge(rng, cx, base_y, width, height, peaks=4):
    """Ridge whose height tapers to zero at both ends, with a soft wash-faded base."""
    left = cx - width / 2
    step = width / peaks
    cmds = [f"M {_n(left)} {_n(base_y)}"]
    for i in range(peaks):
        px = left + step * (i + 0.5) + rng.uniform(-step * 0.12, step * 0.12)
        mid_taper = math.sin(math.pi * (i + 0.5) / peaks) ** 0.75
        py = base_y - height * mid_taper * rng.uniform(0.55, 1.0)
        ex = left + step * (i + 1)
        end_taper = math.sin(math.pi * (i + 1) / peaks) ** 0.9 if i < peaks - 1 else 0.0
        ey = base_y - height * end_taper * rng.uniform(0.04, 0.2)
        cmds.append(f"Q {_n(px)} {_n(py)} {_n(ex)} {_n(ey)}")
    cmds.append(f"Q {_n(cx)} {_n(base_y + 28 * height / 84)} {_n(left)} {_n(base_y)} Z")
    return " ".join(cmds)


def _roof(cx, top_y, width, height):
    left = cx - width / 2
    right = cx + width / 2
    return (
        f"M {_n(left - 4)} {_n(top_y + height)} "
        f"Q {_n(left + width * 0.18)} {_n(top_y + height * 0.45)} {_n(cx)} {_n(top_y)} "
        f"Q {_n(right - width * 0.18)} {_n(top_y + height * 0.45)} {_n(right + 4)} {_n(top_y + height)} "
        f"Q {_n(right - width * 0.05)} {_n(top_y + height * 0.8)} {_n(right - width * 0.12)} {_n(top_y + height + 4)} "
        f"L {_n(left + width * 0.12)} {_n(top_y + height + 4)} "
        f"Q {_n(left + width * 0.05)} {_n(top_y + height * 0.8)} {_n(left - 4)} {_n(top_y + height)} Z"
    )


def _blossom(cx, cy, r, alpha):
    parts = []
    for k in range(5):
        ang = 2 * math.pi * k / 5
        px = cx + math.cos(ang) * r * 0.72
        py = cy + math.sin(ang) * r * 0.72
        parts.append(
            f'<circle cx="{_n(px)}" cy="{_n(py)}" r="{_n(r * 0.52)}" fill="#fcf9f0" '
            f'stroke="{INK}" stroke-width="0.45" stroke-opacity="{_n(0.32 * alpha)}"/>'
        )
    parts.append(f'<circle cx="{_n(cx)}" cy="{_n(cy)}" r="{_n(r * 0.22)}" fill="{INK}" opacity="{_n(0.45 * alpha)}"/>')
    return "".join(parts)


def _ground_bank(rng, pid, x, y, s, alpha, span=120, depth=11, side=0):
    """Ink bank / shore stroke that gives a motif a firm footing."""
    w = span * s
    d = depth * s
    left, right = x - w / 2, x + w / 2
    out = [
        f'<path d="M {_n(left)} {_n(y + d * 0.4)} '
        f'Q {_n(x - w * 0.22)} {_n(y - d * (0.55 if side <= 0 else 0.2))} {_n(x)} {_n(y)} '
        f'Q {_n(x + w * 0.24)} {_n(y - d * (0.2 if side <= 0 else 0.55))} {_n(right)} {_n(y + d * 0.45)} '
        f'Q {_n(x)} {_n(y + d * 1.25)} {_n(left)} {_n(y + d * 0.4)} Z" '
        f'fill="url(#ink-rock-{pid})" opacity="{_n(0.72 * alpha)}" filter="url(#wash-{pid})"/>',
        f'<path d="M {_n(left - 6 * s)} {_n(y + d * 0.45)} '
        f'Q {_n(x)} {_n(y - d * 0.32)} {_n(right + 6 * s)} {_n(y + d * 0.5)}" '
        f'fill="none" stroke="{INK}" stroke-width="{_n(1.5 * s)}" '
        f'stroke-opacity="{_n(0.68 * alpha)}" stroke-linecap="round" filter="url(#dry-{pid})"/>',
    ]
    for _ in range(3):
        sx = x + rng.uniform(-w * 0.38, w * 0.32)
        sy = y + rng.uniform(1, d * 0.7) * s
        out.append(
            f'<path d="M {_n(sx)} {_n(sy)} q {_n(rng.uniform(10, 26) * s)} '
            f'{_n(rng.uniform(-3, 4) * s)} {_n(rng.uniform(24, 46) * s)} {_n(rng.uniform(-1, 3) * s)}" '
            f'fill="none" stroke="{INK}" stroke-width="{_n(rng.uniform(0.9, 1.5) * s)}" '
            f'stroke-opacity="{_n(0.42 * alpha)}" filter="url(#dry-{pid})"/>'
        )
    return out


def _ground_line(rng, pid, x, y, s, alpha, span=90, op=0.55):
    """Light ground / water-contact line for small still-life and water motifs."""
    w = span * s
    return [
        f'<path d="M {_n(x - w / 2)} {_n(y + 1 * s)} '
        f'Q {_n(x)} {_n(y - 2 * s)} {_n(x + w / 2)} {_n(y + 1 * s)}" '
        f'fill="none" stroke="{INK}" stroke-width="{_n(1.3 * s)}" '
        f'stroke-opacity="{_n(op * alpha)}" stroke-linecap="round" filter="url(#dry-{pid})"/>',
        f'<path d="M {_n(x - w * 0.34)} {_n(y + 5 * s)} '
        f'Q {_n(x)} {_n(y + 3 * s)} {_n(x + w * 0.32)} {_n(y + 5 * s)}" '
        f'fill="none" stroke="{INK}" stroke-width="{_n(0.8 * s)}" '
        f'stroke-opacity="{_n(op * 0.45 * alpha)}"/>',
    ]


def motif_far_mountain(rng, pid, x, y, s, alpha):
    w, h = 680 * s, 84 * s
    back = _ridge(rng, x + rng.uniform(-30, 30), y - 6, w * 0.92, h * 0.72, 4)
    front = _ridge(rng, x, y + 4, w, h, 5)
    return [
        f'<g mask="url(#edge-{pid})">'
        f'<path d="{back}" fill="url(#ink-fade-{pid})" opacity="{_n(alpha * 0.55)}" filter="url(#wash-{pid})"/>'
        f'<path d="{front}" fill="url(#ink-fade-{pid})" opacity="{_n(alpha)}" filter="url(#wash-{pid})"/>'
        f'</g>',
    ]


def motif_near_mountain(rng, pid, x, y, s, alpha):
    w, h = 360 * s, 86 * s
    ridge = _ridge(rng, x, y, w, h, 3)
    out = [f'<path d="{ridge}" fill="url(#ink-rock-{pid})" opacity="{_n(alpha)}" filter="url(#wash-{pid})"/>']
    for _ in range(4):
        sx = x - w * 0.3 + rng.uniform(0, w * 0.6)
        sy = y - h * rng.uniform(0.2, 0.6)
        ex = sx + rng.uniform(18, 55)
        ey = sy + rng.uniform(8, 24)
        out.append(
            f'<path d="M {_n(sx)} {_n(sy)} Q {_n((sx + ex) / 2)} {_n(sy + 4)} {_n(ex)} {_n(ey)}" '
            f'fill="none" stroke="{INK}" stroke-width="{_n(rng.uniform(1.1, 1.8))}" '
            f'stroke-opacity="{_n(alpha * 0.65)}" filter="url(#dry-{pid})"/>'
        )
    return [f'<g mask="url(#edge-{pid})">{"".join(out)}</g>']


def motif_sun(rng, pid, x, y, s, alpha):
    r = 26 * s
    return [
        f'<circle cx="{_n(x)}" cy="{_n(y)}" r="{_n(r * 2.0)}" fill="url(#sun-glow-{pid})" opacity="0.25" filter="url(#mist-{pid})"/>',
        f'<circle cx="{_n(x)}" cy="{_n(y)}" r="{_n(r)}" fill="url(#sun-glow-{pid})" opacity="{_n(0.85 * alpha)}" filter="url(#wash-{pid})"/>',
    ]


def motif_moon(rng, pid, x, y, s, alpha):
    r = 23 * s
    return [
        f'<circle cx="{_n(x)}" cy="{_n(y)}" r="{_n(r * 2.1)}" fill="#9c968a" opacity="0.12" filter="url(#mist-{pid})"/>',
        f'<circle cx="{_n(x)}" cy="{_n(y)}" r="{_n(r)}" fill="url(#moon-glow-{pid})"/>',
        f'<circle cx="{_n(x)}" cy="{_n(y)}" r="{_n(r)}" fill="none" stroke="{INK}" stroke-width="1.1" stroke-opacity="0.2"/>',
    ]


def motif_river(rng, pid, x, y, s, alpha):
    h = 56 * s
    d = (
        f"M 0 {_n(y)} C {_n(VIEW_W * 0.28)} {_n(y - 8 * s)} {_n(VIEW_W * 0.62)} {_n(y + 6 * s)} {VIEW_W} {_n(y - 3 * s)} "
        f"L {VIEW_W} {_n(y + h)} C {_n(VIEW_W * 0.7)} {_n(y + h - 4 * s)} {_n(VIEW_W * 0.3)} {_n(y + h + 3 * s)} 0 {_n(y + h - 2 * s)} Z"
    )
    out = [f'<path d="{d}" fill="url(#ink-water-{pid})" opacity="{_n(alpha)}" filter="url(#wash-{pid})"/>']
    for _ in range(13):
        rx = rng.uniform(20, 830)
        ry = y + rng.uniform(6, h - 3)
        span = rng.uniform(45, 165)
        out.append(
            f'<path d="M {_n(rx)} {_n(ry)} q {_n(span * 0.35)} {_n(rng.uniform(-3, 3))} {_n(span * 0.6)} 0 '
            f't {_n(span * 0.4)} {_n(rng.uniform(-2, 2))}" fill="none" stroke="{INK}" '
            f'stroke-width="{_n(rng.uniform(0.9, 1.6))}" stroke-opacity="{_n(alpha * rng.uniform(0.28, 0.58))}" '
            f'filter="url(#dry-{pid})"/>'
        )
    return out


def motif_boat(rng, pid, x, y, s, alpha):
    w = 42 * s
    hull = (
        f"M {_n(x - w / 2)} {_n(y)} Q {_n(x)} {_n(y + 9 * s)} {_n(x + w / 2)} {_n(y - 2 * s)} "
        f"Q {_n(x + w * 0.3)} {_n(y + 3 * s)} {_n(x - w * 0.45)} {_n(y + 3 * s)} Z"
    )
    return [
        f'<path d="{hull}" fill="{INK}" opacity="{_n(0.55 * alpha)}" filter="url(#dry-{pid})"/>',
        f'<path d="M {_n(x - 4 * s)} {_n(y - 1 * s)} q {_n(3 * s)} {_n(-11 * s)} {_n(6 * s)} {_n(-2 * s)}" '
        f'fill="none" stroke="{INK}" stroke-width="1" stroke-opacity="{_n(0.5 * alpha)}"/>',
        f'<path d="M {_n(x - w * 0.6)} {_n(y + 9 * s)} q {_n(w * 0.5)} 2 {_n(w)} -1" '
        f'fill="none" stroke="{INK}" stroke-width="0.7" stroke-opacity="{_n(0.25 * alpha)}"/>',
    ]


def motif_pavilion(rng, pid, x, y, s, alpha):
    """Three-storey riverside tower with heavy layered eaves on a dark bank."""
    w = 96 * s
    out = []
    bank = (
        f"M {_n(x - w * 1.55)} {_n(y + 48 * s)} "
        f"Q {_n(x - w * 1.0)} {_n(y + 14 * s)} {_n(x - w * 0.68)} {_n(y + 1 * s)} "
        f"L {_n(x + w * 0.72)} {_n(y)} "
        f"Q {_n(x + w * 1.1)} {_n(y + 18 * s)} {_n(x + w * 1.65)} {_n(y + 48 * s)} "
        f"Q {_n(x)} {_n(y + 36 * s)} {_n(x - w * 1.55)} {_n(y + 48 * s)} Z"
    )
    out.append(f'<path d="{bank}" fill="url(#ink-rock-{pid})" opacity="{_n(0.95 * alpha)}" filter="url(#wash-{pid})"/>')
    out.append(
        f'<path d="M {_n(x - w * 0.82)} {_n(y + 2 * s)} L {_n(x + w * 0.85)} {_n(y + 1 * s)} '
        f'L {_n(x + w * 0.78)} {_n(y + 7 * s)} L {_n(x - w * 0.76)} {_n(y + 8 * s)} Z" '
        f'fill="{INK}" opacity="{_n(0.6 * alpha)}" filter="url(#dry-{pid})"/>'
    )
    for _ in range(3):
        bx = x + rng.uniform(-w * 1.1, w * 1.1)
        by = y + rng.uniform(8, 32) * s
        out.append(
            f'<path d="M {_n(bx)} {_n(by)} q {_n(rng.uniform(10, 24) * s)} {_n(rng.uniform(3, 9) * s)} {_n(rng.uniform(28, 52) * s)} {_n(rng.uniform(4, 11) * s)}" '
            f'fill="none" stroke="{INK}" stroke-width="{_n(rng.uniform(1.2, 2.0))}" '
            f'stroke-opacity="{_n(0.55 * alpha)}" filter="url(#dry-{pid})"/>'
        )

    tiers = (
        (y - 2 * s, 34 * s, w * 0.84, w * 1.34, 17 * s, 4),
        (y - 54 * s, 30 * s, w * 0.68, w * 1.08, 15 * s, 4),
        (y - 100 * s, 24 * s, w * 0.52, w * 0.84, 14 * s, 3),
    )
    for base, body_h, body_w, roof_w, roof_h, cols in tiers:
        top = base - body_h
        out.append(
            f'<path d="M {_n(x - body_w / 2)} {_n(top)} L {_n(x + body_w / 2)} {_n(top)} '
            f'L {_n(x + body_w / 2)} {_n(base)} L {_n(x - body_w / 2)} {_n(base)} Z" '
            f'fill="{INK}" opacity="{_n(0.2 * alpha)}" filter="url(#wash-{pid})"/>'
        )
        for k in range(cols):
            cx = x - body_w / 2 + body_w * (k + 0.5) / cols
            out.append(
                f'<path d="M {_n(cx)} {_n(top)} L {_n(cx)} {_n(base)}" '
                f'stroke="{INK}" stroke-width="1.6" stroke-opacity="{_n(0.72 * alpha)}"/>'
            )
        out.append(
            f'<path d="M {_n(x - body_w * 0.56)} {_n(base - body_h * 0.24)} L {_n(x + body_w * 0.56)} {_n(base - body_h * 0.24)}" '
            f'stroke="{INK}" stroke-width="1.3" stroke-opacity="{_n(0.6 * alpha)}"/>'
        )
        roof_top = top - roof_h
        out.append(f'<path d="{_roof(x, roof_top, roof_w, roof_h)}" fill="{INK}" opacity="{_n(0.8 * alpha)}" filter="url(#dry-{pid})"/>')
        out.append(
            f'<path d="M {_n(x - roof_w * 0.56)} {_n(roof_top + roof_h)} '
            f'Q {_n(x)} {_n(roof_top + roof_h + 3 * s)} {_n(x + roof_w * 0.56)} {_n(roof_top + roof_h)}" '
            f'fill="none" stroke="{INK}" stroke-width="2" stroke-opacity="{_n(0.7 * alpha)}" filter="url(#dry-{pid})"/>'
        )
    spire_base = y - 138 * s
    out.append(f'<path d="M {_n(x)} {_n(spire_base)} L {_n(x)} {_n(spire_base - 15 * s)}" stroke="{INK}" stroke-width="1.8" stroke-opacity="{_n(0.75 * alpha)}"/>')
    out.append(f'<circle cx="{_n(x)}" cy="{_n(spire_base - 17 * s)}" r="{_n(2.5 * s)}" fill="{INK}" opacity="{_n(0.75 * alpha)}"/>')
    return out


def motif_palace(rng, pid, x, y, s, alpha):
    w = 190 * s
    out = [
        f'<path d="M {_n(x - w * 0.75)} {_n(y)} L {_n(x + w * 0.75)} {_n(y)} '
        f'L {_n(x + w * 0.7)} {_n(y + 7 * s)} L {_n(x - w * 0.7)} {_n(y + 7 * s)} Z" '
        f'fill="{INK}" opacity="{_n(0.32 * alpha)}" filter="url(#wash-{pid})"/>'
    ]
    for side in (-1, 1):
        cx = x + side * w * 0.32
        out.append(f'<path d="{_roof(cx, y - 34 * s, w * 0.38, 13 * s)}" fill="{INK}" opacity="{_n(0.55 * alpha)}" filter="url(#dry-{pid})"/>')
        out.append(
            f'<path d="M {_n(cx - w * 0.14)} {_n(y - 22 * s)} L {_n(cx - w * 0.14)} {_n(y)} '
            f'M {_n(cx + w * 0.14)} {_n(y - 22 * s)} L {_n(cx + w * 0.14)} {_n(y)}" '
            f'stroke="{INK}" stroke-width="1.3" stroke-opacity="{_n(0.58 * alpha)}"/>'
        )
    out.append(f'<path d="{_roof(x, y - 62 * s, w * 0.58, 19 * s)}" fill="{INK}" opacity="{_n(0.74 * alpha)}" filter="url(#dry-{pid})"/>')
    out.append(f'<path d="{_roof(x, y - 38 * s, w * 0.74, 14 * s)}" fill="{INK}" opacity="{_n(0.68 * alpha)}" filter="url(#dry-{pid})"/>')
    for dx in (-0.3, -0.1, 0.1, 0.3):
        out.append(f'<path d="M {_n(x + w * 0.3 * dx)} {_n(y - 26 * s)} L {_n(x + w * 0.3 * dx)} {_n(y)}" stroke="{INK}" stroke-width="1.4" stroke-opacity="{_n(0.65 * alpha)}"/>')
    return out


def motif_terrace(rng, pid, x, y, s, alpha):
    """High earthen terrace rooted in a rocky bluff, with brush-drawn balustrade."""
    w, h = 126 * s, 44 * s
    bluff = (
        f"M {_n(x - w * 1.15)} {_n(y + 16 * s)} "
        f"Q {_n(x - w * 0.72)} {_n(y - 12 * s)} {_n(x - w * 0.5)} {_n(y)} "
        f"L {_n(x + w * 0.52)} {_n(y - 2 * s)} "
        f"Q {_n(x + w * 0.82)} {_n(y + 2 * s)} {_n(x + w * 1.25)} {_n(y + 18 * s)} "
        f"Q {_n(x)} {_n(y + 30 * s)} {_n(x - w * 1.15)} {_n(y + 16 * s)} Z"
    )
    out = [
        f'<path d="{bluff}" fill="url(#ink-rock-{pid})" opacity="{_n(0.88 * alpha)}" filter="url(#wash-{pid})"/>',
        f'<path d="M {_n(x - w * 0.5)} {_n(y)} L {_n(x - w * 0.42)} {_n(y - h)} '
        f'Q {_n(x)} {_n(y - h - 3 * s)} {_n(x + w * 0.42)} {_n(y - h)} '
        f'L {_n(x + w * 0.5)} {_n(y - 2 * s)} Z" '
        f'fill="{INK}" opacity="{_n(0.38 * alpha)}" filter="url(#wash-{pid})"/>',
        f'<path d="M {_n(x - w * 0.44)} {_n(y - h)} Q {_n(x)} {_n(y - h - 3 * s)} '
        f'{_n(x + w * 0.44)} {_n(y - h)}" fill="none" stroke="{INK}" '
        f'stroke-width="{_n(2.1 * s)}" stroke-opacity="{_n(0.85 * alpha)}" filter="url(#dry-{pid})"/>',
        f'<path d="M {_n(x - w * 0.42)} {_n(y - h + 7 * s)} Q {_n(x)} {_n(y - h + 4 * s)} '
        f'{_n(x + w * 0.42)} {_n(y - h + 7 * s)}" fill="none" stroke="{INK}" '
        f'stroke-width="{_n(1.1 * s)}" stroke-opacity="{_n(0.52 * alpha)}"/>',
    ]
    for i in range(7):
        px = x - w * 0.4 + (w * 0.8) * i / 6
        out.append(f'<path d="M {_n(px)} {_n(y - h)} L {_n(px)} {_n(y - h - 12 * s)}" stroke="{INK}" stroke-width="{_n(1.4 * s)}" stroke-opacity="{_n(0.7 * alpha)}"/>')
    out.append(f'<path d="M {_n(x - w * 0.42)} {_n(y - h - 12 * s)} Q {_n(x)} {_n(y - h - 14 * s)} {_n(x + w * 0.42)} {_n(y - h - 12 * s)}" fill="none" stroke="{INK}" stroke-width="{_n(1.4 * s)}" stroke-opacity="{_n(0.66 * alpha)}" filter="url(#dry-{pid})"/>')
    for i in range(5):
        px = x + rng.uniform(-w * 0.9, w * 0.9)
        py = y + rng.uniform(2, 16) * s
        out.append(
            f'<path d="M {_n(px)} {_n(py)} q {_n(rng.uniform(8, 20) * s)} {_n(rng.uniform(-5, 2) * s)} '
            f'{_n(rng.uniform(20, 38) * s)} {_n(rng.uniform(1, 5) * s)}" fill="none" stroke="{INK}" '
            f'stroke-width="{_n(rng.uniform(1, 1.8) * s)}" stroke-opacity="{_n(0.52 * alpha)}" filter="url(#dry-{pid})"/>'
        )
    out.extend(_ground_line(rng, pid, x, y + 18 * s, s, alpha, span=w * 2.6, op=0.55))
    return out


def motif_willow(rng, pid, x, y, s, alpha):
    out = [
        f'<path d="M {_n(x)} {_n(y)} Q {_n(x + 8 * s)} {_n(y - 45 * s)} {_n(x + 2 * s)} {_n(y - 95 * s)}" '
        f'fill="none" stroke="{INK}" stroke-width="{_n(3.2 * s)}" stroke-opacity="{_n(0.55 * alpha)}" '
        f'stroke-linecap="round" filter="url(#dry-{pid})"/>'
    ]
    for _ in range(6):
        bx = x + rng.uniform(-30, 34) * s
        by = y - 95 * s + rng.uniform(-8, 15) * s
        endx = bx + rng.uniform(-26, 26) * s
        endy = y - rng.uniform(22, 62) * s
        out.append(
            f'<path d="M {_n(bx)} {_n(by)} Q {_n((bx + endx) / 2 + rng.uniform(-8, 8) * s)} {_n((by + endy) / 2)} '
            f'{_n(endx)} {_n(endy)}" fill="none" stroke="{INK}" stroke-width="1.2" stroke-opacity="{_n(0.42 * alpha)}"/>'
        )
        for _ in range(3):
            t = rng.uniform(0.25, 0.85)
            lx = bx + (endx - bx) * t + rng.uniform(-4, 4) * s
            ly = by + (endy - by) * t
            out.append(f'<path d="M {_n(lx)} {_n(ly)} l {_n(rng.uniform(-5, 5) * s)} {_n(rng.uniform(4, 9) * s)}" stroke="{INK}" stroke-width="1.1" stroke-opacity="{_n(0.35 * alpha)}"/>')
    return out


def motif_tree(rng, pid, x, y, s, alpha):
    top_y = y - 105 * s
    trunk = (
        f"M {_n(x - 6 * s)} {_n(y)} Q {_n(x - 2 * s)} {_n(y - 45 * s)} {_n(x + 3 * s)} {_n(y - 80 * s)} "
        f"Q {_n(x + 8 * s)} {_n(y - 98 * s)} {_n(x + 2 * s)} {_n(top_y)}"
    )
    out = [f'<path d="{trunk}" fill="none" stroke="{INK}" stroke-width="{_n(4.4 * s)}" stroke-opacity="{_n(0.86 * alpha)}" stroke-linecap="round" filter="url(#dry-{pid})"/>']
    for i in range(5):
        bx = x + rng.uniform(-8, 8) * s
        by = y - rng.uniform(55, 95) * s
        ex = bx + (1 if i % 2 else -1) * rng.uniform(22, 52) * s
        ey = by - rng.uniform(12, 30) * s
        out.append(f'<path d="M {_n(bx)} {_n(by)} Q {_n((bx + ex) / 2)} {_n(by - 8 * s)} {_n(ex)} {_n(ey)}" fill="none" stroke="{INK}" stroke-width="{_n(2.1 * s)}" stroke-opacity="{_n(0.72 * alpha)}" filter="url(#dry-{pid})"/>')
        for _ in range(3):
            fx = ex + rng.uniform(-16, 16) * s
            fy = ey + rng.uniform(-12, 10) * s
            out.append(f'<ellipse cx="{_n(fx)}" cy="{_n(fy)}" rx="{_n(rng.uniform(5, 11) * s)}" ry="{_n(rng.uniform(2.5, 5) * s)}" fill="{INK}" opacity="{_n(rng.uniform(0.35, 0.6) * alpha)}" filter="url(#wash-{pid})"/>')
    return out


def motif_leaves(rng, pid, x, y, s, alpha):
    out = []
    for _ in range(18):
        lx = x + rng.uniform(-240, 240) * s
        ly = y + rng.uniform(-90, 55) * s
        rot = rng.uniform(-70, 70)
        sz = rng.uniform(6, 10.5) * s
        out.append(
            f'<g transform="translate({_n(lx)} {_n(ly)}) rotate({_n(rot)})">'
            f'<path d="M 0 0 Q {_n(sz)} {_n(-sz * 0.6)} {_n(sz * 2)} 0 Q {_n(sz)} {_n(sz * 0.6)} 0 0 Z" '
            f'fill="{INK}" opacity="{_n(rng.uniform(0.55, 0.9) * alpha)}" filter="url(#dry-{pid})"/></g>'
        )
    return out


def motif_birds(rng, pid, x, y, s, alpha):
    out = []
    for _ in range(7):
        bx = x + rng.uniform(-110, 150) * s
        by = y + rng.uniform(-35, 40) * s
        span = rng.uniform(9, 16) * s
        out.append(
            f'<path d="M {_n(bx - span)} {_n(by)} Q {_n(bx - span * 0.4)} {_n(by - span * 0.65)} {_n(bx)} {_n(by + span * 0.1)} '
            f'Q {_n(bx + span * 0.4)} {_n(by - span * 0.65)} {_n(bx + span)} {_n(by)}" fill="none" '
            f'stroke="{INK}" stroke-width="{_n(rng.uniform(1.8, 2.6))}" '
            f'stroke-opacity="{_n(rng.uniform(0.75, 1.0) * alpha)}" stroke-linecap="round" filter="url(#dry-{pid})"/>'
        )
    return out


def motif_pair_birds(rng, pid, x, y, s, alpha):
    out = []
    for i, dx in enumerate((-18 * s, 18 * s)):
        bx = x + dx + rng.uniform(-4, 4)
        by = y + i * 8 * s + rng.uniform(-4, 4)
        span = 15 * s
        out.append(
            f'<path d="M {_n(bx - span)} {_n(by)} Q {_n(bx - span * 0.45)} {_n(by - span * 0.7)} {_n(bx)} {_n(by + span * 0.1)} '
            f'Q {_n(bx + span * 0.45)} {_n(by - span * 0.7)} {_n(bx + span)} {_n(by)}" fill="none" '
            f'stroke="{INK}" stroke-width="1.2" stroke-opacity="{_n(0.62 * alpha)}" stroke-linecap="round" '
            f'filter="url(#dry-{pid})"/>'
        )
    return out


def motif_clouds(rng, pid, x, y, s, alpha):
    """Id-specific drifting mist ribbons: count, band, tilt and curl all vary."""
    crng = _rng(pid, "clouds")
    out = []
    count = crng.randint(2, 4)
    tilt = crng.uniform(-0.22, 0.22)
    band = crng.uniform(10, 26) * s
    direction = crng.choice((-1, 1))
    for i in range(count):
        cx = x + crng.uniform(-230, 230) * s + i * direction * crng.uniform(12, 34) * s
        cy = y + (i - (count - 1) / 2) * band + crng.uniform(-10, 10) * s
        length = crng.uniform(120, 260) * s
        lift = crng.uniform(8, 22) * s
        curl = crng.uniform(-12, 12) * s
        x0, x1 = cx - length / 2, cx + length / 2
        y0 = cy + tilt * length * 0.35
        y1 = cy - tilt * length * 0.35
        mid_y = (y0 + y1) / 2 - lift
        d = (
            f"M {_n(x0)} {_n(y0)} "
            f"Q {_n(cx - length * 0.22)} {_n(mid_y + curl)} {_n(cx)} {_n(mid_y)} "
            f"Q {_n(cx + length * 0.25)} {_n(mid_y - curl * 0.5)} {_n(x1)} {_n(y1)} "
            f"Q {_n(cx + length * 0.2)} {_n(mid_y + crng.uniform(9, 20) * s)} {_n(cx - length * 0.05)} {_n(mid_y + crng.uniform(11, 22) * s)} "
            f"Q {_n(cx - length * 0.3)} {_n(mid_y + crng.uniform(7, 16) * s)} {_n(x0)} {_n(y0)} Z"
        )
        out.append(f'<path d="{d}" fill="{PAPER}" opacity="{_n(crng.uniform(0.65, 0.9) * alpha)}" filter="url(#mist-{pid})"/>')
        edge = (
            f"M {_n(x0)} {_n(y0)} Q {_n(cx - length * 0.22)} {_n(mid_y + curl)} "
            f"{_n(cx)} {_n(mid_y)} Q {_n(cx + length * 0.25)} {_n(mid_y - curl * 0.5)} {_n(x1)} {_n(y1)}"
        )
        out.append(f'<path d="{edge}" fill="none" stroke="{INK}" stroke-width="{_n(crng.uniform(0.8, 1.5) * s)}" stroke-opacity="{_n(crng.uniform(0.12, 0.24) * alpha)}" filter="url(#mist-{pid})"/>')
        if crng.random() < 0.55:
            tx = cx + crng.uniform(-length * 0.3, length * 0.3)
            out.append(
                f'<path d="M {_n(tx)} {_n(mid_y + 6 * s)} q {_n(crng.uniform(18, 40) * s)} '
                f'{_n(crng.uniform(-6, 3) * s)} {_n(crng.uniform(42, 78) * s)} {_n(crng.uniform(-2, 4) * s)}" '
                f'fill="none" stroke="{INK}" stroke-width="{_n(0.9 * s)}" '
                f'stroke-opacity="{_n(0.15 * alpha)}" filter="url(#mist-{pid})"/>'
            )
    return out


def motif_pear_blossom(rng, pid, x, y, s, alpha):
    end_x = x + rng.uniform(-40, 40) * s
    end_y = y - 125 * s
    out = [
        f'<path d="M {_n(x)} {_n(y)} Q {_n(x + rng.uniform(-18, 18) * s)} {_n(y - 60 * s)} {_n(end_x)} {_n(end_y)}" '
        f'fill="none" stroke="{INK}" stroke-width="{_n(2.6 * s)}" stroke-opacity="{_n(0.55 * alpha)}" '
        f'stroke-linecap="round" filter="url(#dry-{pid})"/>'
    ]
    for i in range(4):
        t = (i + 1) / 5
        bx = x + (end_x - x) * t
        by = y + (end_y - y) * t
        ex = bx + (1 if i % 2 else -1) * rng.uniform(20, 44) * s
        ey = by - rng.uniform(12, 30) * s
        out.append(f'<path d="M {_n(bx)} {_n(by)} Q {_n((bx + ex) / 2)} {_n(by - 6 * s)} {_n(ex)} {_n(ey)}" fill="none" stroke="{INK}" stroke-width="{_n(1.2 * s)}" stroke-opacity="{_n(0.45 * alpha)}" filter="url(#dry-{pid})"/>')
        out.append(_blossom(ex, ey, rng.uniform(4.5, 6.5) * s, alpha))
        out.append(_blossom((bx + ex) / 2, (by + ey) / 2 - 3 * s, rng.uniform(3.8, 5.5) * s, alpha))
    out.append(_blossom(end_x, end_y, 5.5 * s, alpha))
    return out


def motif_flower_branch(rng, pid, x, y, s, alpha):
    end_x = x + rng.uniform(-35, 35) * s
    end_y = y - 115 * s
    out = [
        f'<path d="M {_n(x)} {_n(y)} Q {_n(x + rng.uniform(-16, 16) * s)} {_n(y - 55 * s)} {_n(end_x)} {_n(end_y)}" '
        f'fill="none" stroke="{INK}" stroke-width="{_n(2.4 * s)}" stroke-opacity="{_n(0.58 * alpha)}" '
        f'stroke-linecap="round" filter="url(#dry-{pid})"/>'
    ]
    for i in range(4):
        t = (i + 1) / 5
        bx = x + (end_x - x) * t
        by = y + (end_y - y) * t
        ex = bx + (1 if i % 2 else -1) * rng.uniform(18, 40) * s
        ey = by - rng.uniform(10, 26) * s
        out.append(f'<path d="M {_n(bx)} {_n(by)} L {_n(ex)} {_n(ey)}" stroke="{INK}" stroke-width="1" stroke-opacity="{_n(0.45 * alpha)}" filter="url(#dry-{pid})"/>')
        out.append(f'<ellipse cx="{_n(ex)}" cy="{_n(ey)}" rx="{_n(5 * s)}" ry="{_n(3 * s)}" fill="{INK}" opacity="{_n(0.26 * alpha)}" filter="url(#wash-{pid})"/>')
    return out


def _tapered_branch(p0, p1, p2, p3, w0, w1, alpha, pid, steps=16):
    """Cubic centerline rendered as a curved, gradually tapering ink-filled branch."""
    left_edge = []
    right_edge = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1 - t
        px = mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0]
        py = mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1]
        dx = 3 * mt**2 * (p1[0] - p0[0]) + 6 * mt * t * (p2[0] - p1[0]) + 3 * t**2 * (p3[0] - p2[0])
        dy = 3 * mt**2 * (p1[1] - p0[1]) + 6 * mt * t * (p2[1] - p1[1]) + 3 * t**2 * (p3[1] - p2[1])
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length, dx / length
        half = (w0 + (w1 - w0) * t) / 2
        left_edge.append((px + nx * half, py + ny * half))
        right_edge.append((px - nx * half, py - ny * half))
    outline = " L ".join(f"{_n(a)} {_n(b)}" for a, b in left_edge + list(reversed(right_edge)))
    return f'<path d="M {outline} Z" fill="{INK}" opacity="{_n(alpha)}" filter="url(#dry-{pid})"/>'


def motif_joined_branches(rng, pid, x, y, s, alpha):
    """Two separate trees rising from below whose branches weave and join above."""
    s = s * 1.1
    out = []
    trunks = (
        ((x - 54 * s, y + 10 * s), (x - 84 * s, y - 52 * s), (x + 42 * s, y - 96 * s), (x - 10 * s, y - 140 * s)),
        ((x + 54 * s, y + 10 * s), (x + 86 * s, y - 48 * s), (x - 44 * s, y - 102 * s), (x + 14 * s, y - 144 * s)),
    )
    for p0, p1, p2, p3 in trunks:
        out.append(_tapered_branch(p0, p1, p2, p3, 11 * s, 2.4 * s, 0.82 * alpha, pid))
        # side shoots growing from each trunk
        for t, side in ((0.35, -1), (0.62, 1), (0.82, -1)):
            mt = 1 - t
            bx = mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0]
            by = mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1]
            ex = bx + side * rng.uniform(22, 42) * s
            ey = by - rng.uniform(14, 30) * s
            out.append(_tapered_branch((bx, by), (bx + side * 12 * s, by - 12 * s),
                                       (ex - side * 6 * s, ey + 6 * s), (ex, ey),
                                       3.4 * s, 1.0 * s, 0.7 * alpha, pid, steps=8))
            out.append(f'<ellipse cx="{_n(ex)}" cy="{_n(ey)}" rx="{_n(4.5 * s)}" ry="{_n(2.4 * s)}" '
                       f'fill="{INK}" opacity="{_n(0.45 * alpha)}" filter="url(#wash-{pid})"/>')
    # finer intertwined tendrils binding the two trunks near the top
    out.append(_tapered_branch((x - 38 * s, y - 88 * s), (x - 6 * s, y - 126 * s),
                               (x + 34 * s, y - 82 * s), (x + 6 * s, y - 118 * s),
                               3.2 * s, 1.0 * s, 0.68 * alpha, pid, steps=14))
    out.append(_tapered_branch((x + 38 * s, y - 86 * s), (x + 8 * s, y - 130 * s),
                               (x - 34 * s, y - 90 * s), (x - 4 * s, y - 122 * s),
                               3.2 * s, 1.0 * s, 0.68 * alpha, pid, steps=14))
    return out


def motif_desert(rng, pid, x, y, s, alpha):
    """Low sweeping desert dunes fading into the paper margin."""
    w, h = 760 * s, 44 * s
    d = (
        f"M {_n(x - w / 2)} {_n(y)} "
        f"Q {_n(x - w * 0.26)} {_n(y - h * rng.uniform(0.65, 1.0))} {_n(x)} {_n(y - h * 0.35)} "
        f"Q {_n(x + w * 0.24)} {_n(y - h * rng.uniform(0.7, 1.1))} {_n(x + w / 2)} {_n(y - h * 0.15)} "
        f"L {_n(x + w / 2)} {_n(y + 24 * s)} L {_n(x - w / 2)} {_n(y + 24 * s)} Z"
    )
    out = [f'<path d="{d}" fill="url(#ink-fade-{pid})" opacity="{_n(0.55 * alpha)}" filter="url(#wash-{pid})"/>']
    for _ in range(9):
        sx = x + rng.uniform(-w * 0.42, w * 0.42)
        sy = y + rng.uniform(-h * 0.45, 10 * s)
        span = rng.uniform(44, 90) * s
        out.append(
            f'<path d="M {_n(sx)} {_n(sy)} q {_n(span * 0.5)} {_n(rng.uniform(-4, 4) * s)} '
            f'{_n(span)} {_n(rng.uniform(-2, 3) * s)}" fill="none" stroke="{INK}" '
            f'stroke-width="0.9" stroke-opacity="{_n(0.26 * alpha)}" filter="url(#dry-{pid})"/>'
        )
    return [f'<g mask="url(#edge-{pid})">{"".join(out)}</g>']


def motif_beacon(rng, pid, x, y, s, alpha):
    """Tapered frontier beacon tower with a thin plume of smoke."""
    w, h = 34 * s, 78 * s
    out = [
        f'<path d="M {_n(x - w / 2)} {_n(y)} L {_n(x - w * 0.36)} {_n(y - h)} '
        f'L {_n(x + w * 0.36)} {_n(y - h)} L {_n(x + w / 2)} {_n(y)} Z" '
        f'fill="url(#ink-rock-{pid})" opacity="{_n(0.9 * alpha)}" filter="url(#wash-{pid})"/>',
        f'<path d="M {_n(x - w * 0.5)} {_n(y - h)} L {_n(x + w * 0.5)} {_n(y - h)} '
        f'L {_n(x + w * 0.5)} {_n(y - h + 9 * s)} L {_n(x - w * 0.5)} {_n(y - h + 9 * s)} Z" '
        f'fill="{INK}" opacity="{_n(0.7 * alpha)}" filter="url(#dry-{pid})"/>',
    ]
    for i in range(4):
        cx = x - w * 0.4 + i * w * 0.26
        out.append(
            f'<rect x="{_n(cx - 2.2 * s)}" y="{_n(y - h - 6 * s)}" width="{_n(4.4 * s)}" '
            f'height="{_n(6 * s)}" fill="{INK}" opacity="{_n(0.68 * alpha)}"/>'
        )
    for i in range(2):
        sy = y - h * (0.4 + i * 0.28)
        out.append(
            f'<path d="M {_n(x - 2.2 * s)} {_n(sy)} L {_n(x + 2.2 * s)} {_n(sy)}" '
            f'stroke="{PAPER}" stroke-width="{_n(1.4 * s)}" stroke-opacity="{_n(0.4 * alpha)}"/>'
        )
    for i in range(3):
        sx = x + rng.uniform(-7, 7) * s
        sy = y - h - 8 * s - i * 18 * s
        out.append(
            f'<path d="M {_n(sx)} {_n(sy)} q {_n(rng.uniform(-16, 18) * s)} {_n(-10 * s)} '
            f'{_n(rng.uniform(-8, 14) * s)} {_n(-22 * s)}" fill="none" stroke="{INK}" '
            f'stroke-width="{_n(rng.uniform(1.4, 2.6) * s)}" stroke-opacity="{_n((0.3 - i * 0.07) * alpha)}" '
            f'filter="url(#mist-{pid})"/>'
        )
    return out


def motif_walled_city(rng, pid, x, y, s, alpha):
    """Lone frontier town: crenellated wall, arched gate and corner towers."""
    w, h = 156 * s, 48 * s
    out = [
        f'<path d="M {_n(x - w / 2)} {_n(y)} L {_n(x - w / 2)} {_n(y - h)} '
        f'L {_n(x + w / 2)} {_n(y - h)} L {_n(x + w / 2)} {_n(y)} Z" '
        f'fill="url(#ink-rock-{pid})" opacity="{_n(0.88 * alpha)}" filter="url(#wash-{pid})"/>',
        f'<path d="M {_n(x - 12 * s)} {_n(y)} L {_n(x - 12 * s)} {_n(y - 22 * s)} '
        f'Q {_n(x)} {_n(y - 34 * s)} {_n(x + 12 * s)} {_n(y - 22 * s)} '
        f'L {_n(x + 12 * s)} {_n(y)} Z" fill="{PAPER}" opacity="{_n(0.82 * alpha)}"/>',
    ]
    for i in range(11):
        cx = x - w / 2 + i * w / 10
        out.append(
            f'<rect x="{_n(cx - 3 * s)}" y="{_n(y - h - 5 * s)}" width="{_n(6 * s)}" '
            f'height="{_n(5 * s)}" fill="{INK}" opacity="{_n(0.7 * alpha)}"/>'
        )
    for side in (-1, 1):
        tx = x + side * w * 0.36
        out.append(f'<path d="{_roof(tx, y - h - 19 * s, 34 * s, 11 * s)}" fill="{INK}" opacity="{_n(0.76 * alpha)}" filter="url(#dry-{pid})"/>')
        out.append(
            f'<path d="M {_n(tx - 13 * s)} {_n(y - h - 8 * s)} L {_n(tx + 13 * s)} {_n(y - h - 8 * s)} '
            f'L {_n(tx + 13 * s)} {_n(y - h)} L {_n(tx - 13 * s)} {_n(y - h)} Z" '
            f'fill="{INK}" opacity="{_n(0.25 * alpha)}"/>'
        )
    return out


def motif_pass(rng, pid, x, y, s, alpha):
    """Mountain pass: two steep flanking cliffs with a narrow gate between."""
    gap = 52 * s
    left = (
        f"M {_n(x - gap / 2 - 110 * s)} {_n(y)} "
        f"Q {_n(x - gap / 2 - 60 * s)} {_n(y - 82 * s)} {_n(x - gap / 2)} {_n(y - 96 * s)} "
        f"L {_n(x - gap / 2)} {_n(y)} Z"
    )
    right = (
        f"M {_n(x + gap / 2)} {_n(y)} "
        f"L {_n(x + gap / 2)} {_n(y - 92 * s)} "
        f"Q {_n(x + gap / 2 + 58 * s)} {_n(y - 76 * s)} {_n(x + gap / 2 + 110 * s)} {_n(y)} Z"
    )
    out = [
        f'<path d="{left}" fill="url(#ink-rock-{pid})" opacity="{_n(alpha)}" filter="url(#wash-{pid})"/>',
        f'<path d="{right}" fill="url(#ink-rock-{pid})" opacity="{_n(0.92 * alpha)}" filter="url(#wash-{pid})"/>',
        f'<path d="M {_n(x - gap / 2)} {_n(y)} L {_n(x - gap / 2)} {_n(y - 34 * s)} '
        f'L {_n(x + gap / 2)} {_n(y - 34 * s)} L {_n(x + gap / 2)} {_n(y)} Z" '
        f'fill="{INK}" opacity="{_n(0.42 * alpha)}" filter="url(#dry-{pid})"/>',
        f'<path d="M {_n(x - gap / 2 - 3 * s)} {_n(y - 34 * s)} L {_n(x + gap / 2 + 3 * s)} {_n(y - 34 * s)}" '
        f'stroke="{INK}" stroke-width="{_n(2 * s)}" stroke-opacity="{_n(0.8 * alpha)}"/>',
        f'<path d="M {_n(x - 11 * s)} {_n(y)} L {_n(x - 11 * s)} {_n(y - 20 * s)} '
        f'Q {_n(x)} {_n(y - 28 * s)} {_n(x + 11 * s)} {_n(y - 20 * s)} L {_n(x + 11 * s)} {_n(y)} Z" '
        f'fill="{PAPER}" opacity="{_n(0.85 * alpha)}"/>',
    ]
    for i in range(4):
        sx = x + rng.uniform(-gap * 0.3, gap * 0.3)
        sy = y - 36 * s - rng.uniform(0, 8 * s)
        out.append(
            f'<rect x="{_n(sx - 2.5 * s)}" y="{_n(sy - 4 * s)}" width="{_n(5 * s)}" '
            f'height="{_n(4 * s)}" fill="{INK}" opacity="{_n(0.65 * alpha)}"/>'
        )
    return out


def motif_snow(rng, pid, x, y, s, alpha):
    """Quiet falling snow flecks across the whole scroll."""
    out = []
    for i in range(52):
        sx = rng.uniform(24, VIEW_W - 24)
        sy = rng.uniform(14, VIEW_H - 12)
        r = rng.uniform(1.1, 2.8) * s
        fill = PAPER if i % 3 == 0 else "#8a857b"
        op = (0.9 if i % 3 == 0 else 0.42) * alpha
        out.append(
            f'<circle cx="{_n(sx)}" cy="{_n(sy)}" r="{_n(r)}" fill="{fill}" '
            f'opacity="{_n(op)}" stroke="{INK}" stroke-width="0.3" stroke-opacity="{_n(0.16 * alpha)}"/>'
        )
    return out


def motif_rain(rng, pid, x, y, s, alpha):
    """Slanting fine rain strokes in a soft ink wash."""
    out = [
        f'<path d="M 0 0 L {VIEW_W} 0 L {VIEW_W} {_n(96 * s)} Q {_n(VIEW_W / 2)} {_n(132 * s)} 0 {_n(86 * s)} Z" '
        f'fill="url(#ink-fade-{pid})" opacity="{_n(0.22 * alpha)}" filter="url(#wash-{pid})"/>'
    ]
    for _ in range(54):
        sx = rng.uniform(20, VIEW_W - 10)
        sy = rng.uniform(6, VIEW_H - 48)
        length = rng.uniform(14, 36) * s
        dx = -length * rng.uniform(0.24, 0.38)
        out.append(
            f'<path d="M {_n(sx)} {_n(sy)} l {_n(dx)} {_n(length)}" fill="none" '
            f'stroke="{INK}" stroke-width="{_n(rng.uniform(0.6, 1.1))}" '
            f'stroke-opacity="{_n(rng.uniform(0.22, 0.48) * alpha)}"/>'
        )
    return out


def motif_pine(rng, pid, x, y, s, alpha):
    """Gnarled pine with layered horizontal needle pads."""
    top = y - 132 * s
    out = [
        f'<path d="M {_n(x - 4 * s)} {_n(y)} Q {_n(x + 10 * s)} {_n(y - 54 * s)} {_n(x - 7 * s)} {_n(y - 96 * s)} '
        f'Q {_n(x - 15 * s)} {_n(y - 118 * s)} {_n(x + 4 * s)} {_n(top)}" fill="none" '
        f'stroke="{INK}" stroke-width="{_n(5.6 * s)}" stroke-opacity="{_n(0.88 * alpha)}" '
        f'stroke-linecap="round" filter="url(#dry-{pid})"/>'
    ]
    for i in range(5):
        py = y - (48 + i * 19) * s
        side = -1 if i % 2 else 1
        bx = x + side * rng.uniform(22, 48) * s
        out.append(
            f'<path d="M {_n(x)} {_n(py + 8 * s)} Q {_n((x + bx) / 2)} {_n(py - 4 * s)} {_n(bx)} {_n(py)}" '
            f'fill="none" stroke="{INK}" stroke-width="{_n(2.2 * s)}" stroke-opacity="{_n(0.78 * alpha)}"/>'
        )
        for k in range(4):
            nx = bx + rng.uniform(-20, 20) * s
            ny = py + rng.uniform(-6, 4) * s
            out.append(
                f'<ellipse cx="{_n(nx)}" cy="{_n(ny)}" rx="{_n(rng.uniform(11, 20) * s)}" '
                f'ry="{_n(rng.uniform(2.5, 4.5) * s)}" fill="{INK}" '
                f'opacity="{_n(rng.uniform(0.42, 0.72) * alpha)}" filter="url(#dry-{pid})"/>'
            )
    return out


def motif_bamboo(rng, pid, x, y, s, alpha):
    """Slender jointed bamboo stalks with sharp ink leaves."""
    out = []
    for stalk in range(3):
        bx = x + (stalk - 1) * rng.uniform(18, 30) * s
        top = y - rng.uniform(115, 150) * s
        out.append(
            f'<path d="M {_n(bx)} {_n(y)} Q {_n(bx + rng.uniform(-8, 8) * s)} {_n((y + top) / 2)} '
            f'{_n(bx + rng.uniform(-12, 12) * s)} {_n(top)}" fill="none" stroke="{INK}" '
            f'stroke-width="{_n(rng.uniform(2.2, 3.2) * s)}" stroke-opacity="{_n(0.72 * alpha)}" '
            f'stroke-linecap="round" filter="url(#dry-{pid})"/>'
        )
        for j in range(4):
            t = (j + 1) / 5
            jy = y + (top - y) * t
            out.append(
                f'<path d="M {_n(bx - 3.5 * s)} {_n(jy)} L {_n(bx + 3.5 * s)} {_n(jy)}" '
                f'stroke="{INK}" stroke-width="{_n(1.4 * s)}" stroke-opacity="{_n(0.7 * alpha)}"/>'
            )
            for _ in range(2):
                side = rng.choice((-1, 1))
                lx = bx + side * rng.uniform(14, 30) * s
                ly = jy - rng.uniform(8, 20) * s
                out.append(
                    f'<path d="M {_n(bx)} {_n(jy)} Q {_n((bx + lx) / 2)} {_n(ly - 5 * s)} '
                    f'{_n(lx)} {_n(ly)} Q {_n((bx + lx) / 2)} {_n(ly + 3 * s)} {_n(bx)} {_n(jy)} Z" '
                    f'fill="{INK}" opacity="{_n(rng.uniform(0.42, 0.68) * alpha)}" filter="url(#dry-{pid})"/>'
                )
    return out


def motif_geese(rng, pid, x, y, s, alpha):
    """Small geese flying in a loose formation, distinct from scattered birds."""
    out = []
    for i in range(6):
        dx = (i - 2.5) * 19 * s + rng.uniform(-5, 5) * s
        dy = abs(i - 2.5) * 7 * s + rng.uniform(-4, 4) * s
        gx, gy = x + dx, y + dy
        span = rng.uniform(5.5, 8.5) * s
        out.append(
            f'<path d="M {_n(gx - span)} {_n(gy)} L {_n(gx - span * 0.35)} {_n(gy - span * 0.45)} '
            f'L {_n(gx)} {_n(gy + span * 0.2)} L {_n(gx + span * 0.35)} {_n(gy - span * 0.45)} '
            f'L {_n(gx + span)} {_n(gy)}" fill="none" stroke="{INK}" '
            f'stroke-width="{_n(1.5 * s)}" stroke-opacity="{_n(rng.uniform(0.6, 0.9) * alpha)}" '
            f'stroke-linecap="round" filter="url(#dry-{pid})"/>'
        )
    return out


def motif_lone_angler(rng, pid, x, y, s, alpha):
    """Cloaked angler in a conical hat fishing alone from a small boat."""
    w = 46 * s
    hull = (
        f"M {_n(x - w / 2)} {_n(y)} Q {_n(x)} {_n(y + 9 * s)} {_n(x + w / 2)} {_n(y - 2 * s)} "
        f"Q {_n(x + w * 0.3)} {_n(y + 3 * s)} {_n(x - w * 0.45)} {_n(y + 3 * s)} Z"
    )
    fx = x - 5 * s
    return [
        f'<path d="{hull}" fill="{INK}" opacity="{_n(0.62 * alpha)}" filter="url(#dry-{pid})"/>',
        f'<path d="M {_n(fx - 9 * s)} {_n(y)} Q {_n(fx - 9 * s)} {_n(y - 14 * s)} {_n(fx)} {_n(y - 17 * s)} '
        f'Q {_n(fx + 9 * s)} {_n(y - 14 * s)} {_n(fx + 9 * s)} {_n(y)} Z" '
        f'fill="{INK}" opacity="{_n(0.85 * alpha)}" filter="url(#dry-{pid})"/>',
        f'<path d="M {_n(fx - 13 * s)} {_n(y - 16 * s)} Q {_n(fx)} {_n(y - 27 * s)} '
        f'{_n(fx + 13 * s)} {_n(y - 16 * s)} Z" fill="{INK}" opacity="{_n(0.8 * alpha)}"/>',
        f'<path d="M {_n(fx + 4 * s)} {_n(y - 12 * s)} L {_n(x + 34 * s)} {_n(y - 34 * s)}" '
        f'stroke="{INK}" stroke-width="{_n(1.1 * s)}" stroke-opacity="{_n(0.75 * alpha)}"/>',
        f'<path d="M {_n(x + 34 * s)} {_n(y - 34 * s)} L {_n(x + 44 * s)} {_n(y + 8 * s)}" '
        f'stroke="{INK}" stroke-width="0.6" stroke-opacity="{_n(0.45 * alpha)}"/>',
        f'<path d="M {_n(x + 34 * s)} {_n(y + 10 * s)} q {_n(8 * s)} 2 {_n(18 * s)} 0" '
        f'fill="none" stroke="{INK}" stroke-width="0.7" stroke-opacity="{_n(0.28 * alpha)}"/>',
    ]


def motif_temple(rng, pid, x, y, s, alpha):
    """Old temple compound with courtyard wall and broad curved eaves."""
    w = 128 * s
    out = [
        f'<path d="M {_n(x - w * 0.78)} {_n(y)} L {_n(x - w * 0.78)} {_n(y - 16 * s)} '
        f'L {_n(x + w * 0.78)} {_n(y - 16 * s)} L {_n(x + w * 0.78)} {_n(y)} Z" '
        f'fill="{INK}" opacity="{_n(0.26 * alpha)}" filter="url(#wash-{pid})"/>',
        f'<path d="{_roof(x, y - 56 * s, w * 0.78, 20 * s)}" fill="{INK}" '
        f'opacity="{_n(0.78 * alpha)}" filter="url(#dry-{pid})"/>',
        f'<path d="M {_n(x - w * 0.3)} {_n(y - 36 * s)} L {_n(x + w * 0.3)} {_n(y - 36 * s)} '
        f'L {_n(x + w * 0.3)} {_n(y - 14 * s)} L {_n(x - w * 0.3)} {_n(y - 14 * s)} Z" '
        f'fill="{INK}" opacity="{_n(0.18 * alpha)}"/>',
    ]
    for dx in (-0.2, 0, 0.2):
        cx = x + w * dx
        out.append(
            f'<path d="M {_n(cx)} {_n(y - 36 * s)} L {_n(cx)} {_n(y - 14 * s)}" '
            f'stroke="{INK}" stroke-width="{_n(1.5 * s)}" stroke-opacity="{_n(0.58 * alpha)}"/>'
        )
    for side in (-1, 1):
        cx = x + side * w * 0.62
        out.append(f'<path d="{_roof(cx, y - 34 * s, w * 0.32, 11 * s)}" fill="{INK}" opacity="{_n(0.62 * alpha)}" filter="url(#dry-{pid})"/>')
    out.append(
        f'<path d="M {_n(x - 10 * s)} {_n(y - 16 * s)} L {_n(x - 10 * s)} {_n(y - 4 * s)} '
        f'Q {_n(x)} {_n(y - 12 * s)} {_n(x + 10 * s)} {_n(y - 4 * s)} L {_n(x + 10 * s)} {_n(y - 16 * s)} Z" '
        f'fill="{PAPER}" opacity="{_n(0.8 * alpha)}"/>'
    )
    return out


def motif_pagoda(rng, pid, x, y, s, alpha):
    """Tall multi-tiered pagoda with upturned eaves."""
    out = []
    tiers = 5
    for i in range(tiers):
        base = y - i * 26 * s
        w = (56 - i * 7) * s
        out.append(
            f'<path d="M {_n(x - w / 2)} {_n(base - 19 * s)} L {_n(x + w / 2)} {_n(base - 19 * s)} '
            f'L {_n(x + w / 2)} {_n(base)} L {_n(x - w / 2)} {_n(base)} Z" '
            f'fill="{INK}" opacity="{_n(0.18 * alpha)}"/>'
        )
        out.append(f'<path d="{_roof(x, base - 19 * s - 9 * s, w * 1.5, 9 * s)}" fill="{INK}" opacity="{_n(0.78 * alpha)}" filter="url(#dry-{pid})"/>')
        out.append(
            f'<path d="M {_n(x - 3 * s)} {_n(base - 14 * s)} L {_n(x - 3 * s)} {_n(base - 3 * s)} '
            f'M {_n(x + 3 * s)} {_n(base - 14 * s)} L {_n(x + 3 * s)} {_n(base - 3 * s)}" '
            f'stroke="{INK}" stroke-width="1" stroke-opacity="{_n(0.55 * alpha)}"/>'
        )
    top = y - tiers * 26 * s - 9 * s
    out.append(f'<path d="M {_n(x)} {_n(top)} L {_n(x)} {_n(top - 18 * s)}" stroke="{INK}" stroke-width="{_n(1.8 * s)}" stroke-opacity="{_n(0.72 * alpha)}"/>')
    out.append(f'<circle cx="{_n(x)}" cy="{_n(top - 20 * s)}" r="{_n(2.4 * s)}" fill="{INK}" opacity="{_n(0.72 * alpha)}"/>')
    return out


def motif_bell(rng, pid, x, y, s, alpha):
    """Temple bell hung from an eaved bell-frame standing on the ground."""
    top = y - 54 * s
    out = [
        f'<path d="{_roof(x, top - 22 * s, 76 * s, 15 * s)}" fill="{INK}" '
        f'opacity="{_n(0.72 * alpha)}" filter="url(#dry-{pid})"/>',
        f'<path d="M {_n(x - 28 * s)} {_n(top)} L {_n(x - 28 * s)} {_n(y)} '
        f'M {_n(x + 28 * s)} {_n(top)} L {_n(x + 28 * s)} {_n(y)}" '
        f'fill="none" stroke="{INK}" stroke-width="{_n(2.6 * s)}" '
        f'stroke-opacity="{_n(0.7 * alpha)}" filter="url(#dry-{pid})"/>',
        f'<path d="M {_n(x - 24 * s)} {_n(top)} L {_n(x + 24 * s)} {_n(top)}" '
        f'stroke="{INK}" stroke-width="{_n(3 * s)}" stroke-opacity="{_n(0.65 * alpha)}"/>',
        f'<path d="M {_n(x)} {_n(top)} L {_n(x)} {_n(top + 10 * s)}" '
        f'stroke="{INK}" stroke-width="{_n(2 * s)}" stroke-opacity="{_n(0.7 * alpha)}"/>',
        f'<path d="M {_n(x - 11 * s)} {_n(top + 10 * s)} '
        f'Q {_n(x - 14 * s)} {_n(top + 28 * s)} {_n(x - 18 * s)} {_n(top + 44 * s)} '
        f'L {_n(x + 18 * s)} {_n(top + 44 * s)} '
        f'Q {_n(x + 14 * s)} {_n(top + 28 * s)} {_n(x + 11 * s)} {_n(top + 10 * s)} Z" '
        f'fill="{INK}" opacity="{_n(0.68 * alpha)}" filter="url(#dry-{pid})"/>',
        f'<path d="M {_n(x - 19 * s)} {_n(top + 44 * s)} Q {_n(x)} {_n(top + 49 * s)} '
        f'{_n(x + 19 * s)} {_n(top + 44 * s)}" fill="none" stroke="{INK}" '
        f'stroke-width="{_n(1.8 * s)}" stroke-opacity="{_n(0.75 * alpha)}"/>',
    ]
    for side in (-1, 1):
        out.append(
            f'<path d="M {_n(x + side * 26 * s)} {_n(top + 20 * s)} '
            f'Q {_n(x + side * 36 * s)} {_n(top + 32 * s)} {_n(x + side * 28 * s)} {_n(top + 46 * s)}" '
            f'fill="none" stroke="{INK}" stroke-width="0.9" stroke-opacity="{_n(0.28 * alpha)}" '
            f'filter="url(#mist-{pid})"/>'
        )
    out.extend(_ground_bank(rng, pid, x, y, s, alpha, span=88, depth=8))
    return out


def motif_qin(rng, pid, x, y, s, alpha):
    """A seven-stringed guqin resting on a low table."""
    w = 118 * s
    out = [
        f'<path d="M {_n(x - w * 0.62)} {_n(y)} L {_n(x + w * 0.62)} {_n(y)} '
        f'L {_n(x + w * 0.56)} {_n(y - 5 * s)} L {_n(x - w * 0.56)} {_n(y - 5 * s)} Z" '
        f'fill="{INK}" opacity="{_n(0.28 * alpha)}"/>',
        f'<path d="M {_n(x - w * 0.48)} {_n(y - 5 * s)} L {_n(x - w * 0.48)} {_n(y + 10 * s)} '
        f'M {_n(x + w * 0.48)} {_n(y - 5 * s)} L {_n(x + w * 0.48)} {_n(y + 10 * s)}" '
        f'stroke="{INK}" stroke-width="{_n(2 * s)}" stroke-opacity="{_n(0.55 * alpha)}"/>',
        f'<path d="M {_n(x - w / 2)} {_n(y - 9 * s)} Q {_n(x - w * 0.25)} {_n(y - 15 * s)} '
        f'{_n(x)} {_n(y - 12 * s)} Q {_n(x + w * 0.25)} {_n(y - 9 * s)} {_n(x + w / 2)} {_n(y - 13 * s)} '
        f'L {_n(x + w / 2)} {_n(y - 6 * s)} Q {_n(x)} {_n(y - 4 * s)} {_n(x - w / 2)} {_n(y - 6 * s)} Z" '
        f'fill="{INK}" opacity="{_n(0.62 * alpha)}" filter="url(#dry-{pid})"/>',
    ]
    for i in range(7):
        sy = y - 11.5 * s + i * 0.95 * s
        out.append(
            f'<path d="M {_n(x - w * 0.44)} {_n(sy)} L {_n(x + w * 0.44)} {_n(sy)}" '
            f'stroke="{PAPER}" stroke-width="0.5" stroke-opacity="{_n(0.5 * alpha)}"/>'
        )
    return out


def motif_wine(rng, pid, x, y, s, alpha):
    """Earthenware wine jar with two small cups."""
    out = [
        f'<path d="M {_n(x - 14 * s)} {_n(y)} Q {_n(x - 24 * s)} {_n(y - 16 * s)} {_n(x - 16 * s)} {_n(y - 30 * s)} '
        f'L {_n(x - 9 * s)} {_n(y - 34 * s)} L {_n(x + 9 * s)} {_n(y - 34 * s)} '
        f'L {_n(x + 16 * s)} {_n(y - 30 * s)} Q {_n(x + 24 * s)} {_n(y - 16 * s)} {_n(x + 14 * s)} {_n(y)} Z" '
        f'fill="{INK}" opacity="{_n(0.62 * alpha)}" filter="url(#dry-{pid})"/>',
        f'<path d="M {_n(x - 11 * s)} {_n(y - 34 * s)} Q {_n(x)} {_n(y - 39 * s)} {_n(x + 11 * s)} {_n(y - 34 * s)}" '
        f'fill="{PAPER}" stroke="{INK}" stroke-width="{_n(1.2 * s)}" stroke-opacity="{_n(0.6 * alpha)}"/>',
    ]
    for dx in (26, 42):
        cx = x + dx * s
        out.append(
            f'<path d="M {_n(cx - 6 * s)} {_n(y - 7 * s)} L {_n(cx + 6 * s)} {_n(y - 7 * s)} '
            f'L {_n(cx + 4 * s)} {_n(y)} L {_n(cx - 4 * s)} {_n(y)} Z" '
            f'fill="{INK}" opacity="{_n(0.48 * alpha)}"/>'
        )
    return out


def motif_candle(rng, pid, x, y, s, alpha):
    """Single tall candle with an ink-outlined flame and wax drip."""
    out = [
        f'<path d="M {_n(x - 11 * s)} {_n(y)} L {_n(x + 11 * s)} {_n(y)} '
        f'L {_n(x + 7 * s)} {_n(y - 4 * s)} L {_n(x - 7 * s)} {_n(y - 4 * s)} Z" '
        f'fill="{INK}" opacity="{_n(0.6 * alpha)}"/>',
        f'<path d="M {_n(x - 4 * s)} {_n(y - 4 * s)} L {_n(x + 4 * s)} {_n(y - 4 * s)} '
        f'L {_n(x + 4 * s)} {_n(y - 34 * s)} L {_n(x - 4 * s)} {_n(y - 34 * s)} Z" '
        f'fill="{PAPER}" stroke="{INK}" stroke-width="{_n(1.1 * s)}" stroke-opacity="{_n(0.6 * alpha)}"/>',
        f'<path d="M {_n(x + 4 * s)} {_n(y - 12 * s)} q {_n(3 * s)} {_n(5 * s)} 0 {_n(9 * s)}" '
        f'fill="none" stroke="{INK}" stroke-width="0.9" stroke-opacity="{_n(0.45 * alpha)}"/>',
        f'<path d="M {_n(x)} {_n(y - 35 * s)} Q {_n(x + 7 * s)} {_n(y - 44 * s)} {_n(x)} {_n(y - 52 * s)} '
        f'Q {_n(x - 7 * s)} {_n(y - 44 * s)} {_n(x)} {_n(y - 35 * s)} Z" '
        f'fill="{PAPER}" stroke="{INK}" stroke-width="{_n(1.1 * s)}" stroke-opacity="{_n(0.72 * alpha)}"/>',
        f'<circle cx="{_n(x)}" cy="{_n(y - 44 * s)}" r="{_n(16 * s)}" fill="{PAPER}" opacity="{_n(0.34 * alpha)}" filter="url(#mist-{pid})"/>',
    ]
    return out


def _ink_rider(rng, pid, x, y, s, alpha):
    """Half-size calligraphic rider seated on horseback, all contour strokes."""
    out = [
        f'<path d="M {_n(x - 4 * s)} {_n(y - 27 * s)} Q {_n(x)} {_n(y - 32 * s)} {_n(x + 4 * s)} {_n(y - 27 * s)}" '
        f'fill="{PAPER}" stroke="{INK}" stroke-width="{_n(1.9 * s)}" stroke-opacity="{_n(0.9 * alpha)}"/>',
        f'<path d="M {_n(x - 10 * s)} {_n(y - 28 * s)} Q {_n(x)} {_n(y - 39 * s)} {_n(x + 10 * s)} {_n(y - 28 * s)}" '
        f'fill="{INK}" fill-opacity="{_n(0.24 * alpha)}" stroke="{INK}" stroke-width="{_n(2.1 * s)}" '
        f'stroke-opacity="{_n(0.9 * alpha)}" filter="url(#dry-{pid})"/>',
        f'<path d="M {_n(x - 6 * s)} {_n(y - 24 * s)} Q {_n(x - 11 * s)} {_n(y - 14 * s)} {_n(x - 9 * s)} {_n(y - 3 * s)} '
        f'L {_n(x + 5 * s)} {_n(y)} M {_n(x + 5 * s)} {_n(y - 24 * s)} '
        f'Q {_n(x + 10 * s)} {_n(y - 14 * s)} {_n(x + 8 * s)} {_n(y - 2 * s)}" '
        f'fill="none" stroke="{INK}" stroke-width="{_n(2.4 * s)}" stroke-opacity="{_n(0.88 * alpha)}" filter="url(#dry-{pid})"/>',
        f'<path d="M {_n(x + 6 * s)} {_n(y - 19 * s)} Q {_n(x + 13 * s)} {_n(y - 14 * s)} {_n(x + 16 * s)} {_n(y - 9 * s)}" '
        f'fill="none" stroke="{INK}" stroke-width="{_n(1.2 * s)}" stroke-opacity="{_n(0.6 * alpha)}"/>',
    ]
    return out


def motif_horse(rng, pid, x, y, s, alpha, rider=False):
    """Calligraphic ink-line horse with legs planted on the ground; optional rider."""
    body = (
        f"M {_n(x - 25 * s)} {_n(y - 28 * s)} "
        f"Q {_n(x - 6 * s)} {_n(y - 36 * s)} {_n(x + 14 * s)} {_n(y - 29 * s)} "
        f"Q {_n(x + 22 * s)} {_n(y - 44 * s)} {_n(x + 30 * s)} {_n(y - 52 * s)} "
        f"Q {_n(x + 36 * s)} {_n(y - 57 * s)} {_n(x + 44 * s)} {_n(y - 52 * s)} "
        f"L {_n(x + 47 * s)} {_n(y - 46 * s)} L {_n(x + 41 * s)} {_n(y - 43 * s)} "
        f"Q {_n(x + 30 * s)} {_n(y - 40 * s)} {_n(x + 23 * s)} {_n(y - 22 * s)} "
        f"Q {_n(x + 4 * s)} {_n(y - 16 * s)} {_n(x - 22 * s)} {_n(y - 20 * s)} Z"
    )
    out = [
        f'<path d="{body}" fill="{PAPER}" opacity="{_n(0.9 * alpha)}"/>',
        f'<path d="{body}" fill="{INK}" opacity="{_n(0.3 * alpha)}" filter="url(#wash-{pid})"/>',
        f'<path d="M {_n(x - 25 * s)} {_n(y - 28 * s)} Q {_n(x - 6 * s)} {_n(y - 36 * s)} {_n(x + 14 * s)} {_n(y - 29 * s)} '
        f'Q {_n(x + 22 * s)} {_n(y - 44 * s)} {_n(x + 30 * s)} {_n(y - 52 * s)} L {_n(x + 44 * s)} {_n(y - 52 * s)} '
        f'L {_n(x + 41 * s)} {_n(y - 43 * s)} Q {_n(x + 30 * s)} {_n(y - 40 * s)} {_n(x + 23 * s)} {_n(y - 22 * s)} '
        f'Q {_n(x + 4 * s)} {_n(y - 16 * s)} {_n(x - 22 * s)} {_n(y - 20 * s)}" '
        f'fill="none" stroke="{INK}" stroke-width="{_n(2.8 * s)}" stroke-opacity="{_n(0.92 * alpha)}" '
        f'stroke-linecap="round" filter="url(#dry-{pid})"/>',
        f'<path d="M {_n(x + 30 * s)} {_n(y - 52 * s)} l {_n(2 * s)} {_n(-6 * s)} '
        f'M {_n(x + 35 * s)} {_n(y - 54 * s)} l {_n(2 * s)} {_n(-5 * s)}" '
        f'stroke="{INK}" stroke-width="{_n(1.3 * s)}" stroke-opacity="{_n(0.75 * alpha)}"/>',
        f'<path d="M {_n(x + 16 * s)} {_n(y - 31 * s)} Q {_n(x + 24 * s)} {_n(y - 40 * s)} {_n(x + 30 * s)} {_n(y - 49 * s)}" '
        f'fill="none" stroke="{INK}" stroke-width="{_n(2.6 * s)}" stroke-opacity="{_n(0.58 * alpha)}" filter="url(#dry-{pid})"/>',
    ]
    for dx, dx2 in ((-19, -23), (-8, -4), (12, 16), (20, 24)):
        lx = x + dx * s
        out.append(
            f'<path d="M {_n(lx)} {_n(y - 21 * s)} Q {_n(lx + (dx2 - dx) * 0.4 * s)} {_n(y - 10 * s)} '
            f'{_n(x + dx2 * s)} {_n(y)}" fill="none" stroke="{INK}" '
            f'stroke-width="{_n(3.0 * s)}" stroke-opacity="{_n(0.88 * alpha)}" '
            f'stroke-linecap="round" filter="url(#dry-{pid})"/>'
        )
    out.extend([
        f'<path d="M {_n(x - 25 * s)} {_n(y - 28 * s)} Q {_n(x - 40 * s)} {_n(y - 26 * s)} '
        f'{_n(x - 46 * s)} {_n(y - 7 * s)}" fill="none" stroke="{INK}" '
        f'stroke-width="{_n(3.4 * s)}" stroke-opacity="{_n(0.76 * alpha)}" filter="url(#dry-{pid})"/>',
        f'<path d="M {_n(x - 27 * s)} {_n(y - 27 * s)} Q {_n(x - 38 * s)} {_n(y - 20 * s)} '
        f'{_n(x - 41 * s)} {_n(y - 12 * s)}" fill="none" stroke="{INK}" '
        f'stroke-width="{_n(1.2 * s)}" stroke-opacity="{_n(0.45 * alpha)}"/>',
    ])
    if rider:
        out.extend(_ink_rider(rng, pid, x - 8 * s, y - 31 * s, s, alpha))
    out.extend(_ground_line(rng, pid, x, y + 1 * s, s, alpha, span=118, op=0.6))
    return out


def motif_sail(rng, pid, x, y, s, alpha):
    """Lone battened sail skimming the water."""
    mast = y - 78 * s
    return [
        f'<path d="M {_n(x)} {_n(y - 2 * s)} L {_n(x)} {_n(mast)}" '
        f'stroke="{INK}" stroke-width="{_n(2 * s)}" stroke-opacity="{_n(0.74 * alpha)}"/>',
        f'<path d="M {_n(x - 2 * s)} {_n(mast + 2 * s)} Q {_n(x + 30 * s)} {_n(mast + 24 * s)} '
        f'{_n(x + 32 * s)} {_n(y - 12 * s)} L {_n(x - 2 * s)} {_n(y - 12 * s)} Z" '
        f'fill="{PAPER}" stroke="{INK}" stroke-width="{_n(1.4 * s)}" stroke-opacity="{_n(0.66 * alpha)}" '
        f'filter="url(#dry-{pid})"/>',
        f'<path d="M {_n(x - 22 * s)} {_n(y - 2 * s)} Q {_n(x)} {_n(y + 6 * s)} {_n(x + 30 * s)} {_n(y - 4 * s)} '
        f'Q {_n(x + 18 * s)} {_n(y + 3 * s)} {_n(x - 20 * s)} {_n(y + 3 * s)} Z" '
        f'fill="{INK}" opacity="{_n(0.6 * alpha)}"/>',
    ] + [
        f'<path d="M {_n(x - 3 * s)} {_n(mast + 15 * s + i * 14 * s)} '
        f'L {_n(x + (28 - i * 2) * s)} {_n(mast + 15 * s + i * 14 * s)}" '
        f'stroke="{INK}" stroke-width="0.8" stroke-opacity="{_n(0.32 * alpha)}"/>'
        for i in range(3)
    ]


def motif_bridge(rng, pid, x, y, s, alpha):
    """Arched stone bridge with parapet posts and a faint reflection."""
    w, arch = 128 * s, 34 * s
    out = [
        f'<path d="M {_n(x - w / 2)} {_n(y)} Q {_n(x)} {_n(y - arch * 2)} {_n(x + w / 2)} {_n(y)} '
        f'L {_n(x + w / 2)} {_n(y + 8 * s)} Q {_n(x)} {_n(y - arch * 1.3)} {_n(x - w / 2)} {_n(y + 8 * s)} Z" '
        f'fill="{INK}" opacity="{_n(0.58 * alpha)}" filter="url(#dry-{pid})"/>',
        f'<path d="M {_n(x - w / 2)} {_n(y - 7 * s)} Q {_n(x)} {_n(y - arch * 2 - 7 * s)} '
        f'{_n(x + w / 2)} {_n(y - 7 * s)}" fill="none" stroke="{INK}" '
        f'stroke-width="{_n(1.4 * s)}" stroke-opacity="{_n(0.72 * alpha)}"/>',
    ]
    for i in range(7):
        t = i / 6
        px = x - w / 2 + w * t
        py = y - 7 * s - 4 * arch * t * (1 - t)
        out.append(
            f'<path d="M {_n(px)} {_n(py)} L {_n(px)} {_n(py - 7 * s)}" '
            f'stroke="{INK}" stroke-width="{_n(1.2 * s)}" stroke-opacity="{_n(0.58 * alpha)}"/>'
        )
    out.append(
        f'<path d="M {_n(x - w * 0.32)} {_n(y + 14 * s)} Q {_n(x)} {_n(y + 5 * s)} '
        f'{_n(x + w * 0.32)} {_n(y + 14 * s)}" fill="none" stroke="{INK}" '
        f'stroke-width="0.9" stroke-opacity="{_n(0.24 * alpha)}"/>'
    )
    return out


def motif_hut(rng, pid, x, y, s, alpha):
    """Thatched cottage with a thick rounded roof and low wicker fence."""
    w = 86 * s
    out = [
        f'<path d="M {_n(x - w * 0.36)} {_n(y)} L {_n(x - w * 0.36)} {_n(y - 26 * s)} '
        f'L {_n(x + w * 0.36)} {_n(y - 26 * s)} L {_n(x + w * 0.36)} {_n(y)} Z" '
        f'fill="{INK}" opacity="{_n(0.18 * alpha)}" filter="url(#wash-{pid})"/>',
        f'<path d="M {_n(x - w * 0.56)} {_n(y - 22 * s)} Q {_n(x - w * 0.24)} {_n(y - 58 * s)} '
        f'{_n(x)} {_n(y - 58 * s)} Q {_n(x + w * 0.24)} {_n(y - 58 * s)} {_n(x + w * 0.56)} {_n(y - 22 * s)} '
        f'Q {_n(x)} {_n(y - 30 * s)} {_n(x - w * 0.56)} {_n(y - 22 * s)} Z" '
        f'fill="{INK}" opacity="{_n(0.72 * alpha)}" filter="url(#dry-{pid})"/>',
        f'<path d="M {_n(x - 8 * s)} {_n(y)} L {_n(x - 8 * s)} {_n(y - 17 * s)} '
        f'L {_n(x + 8 * s)} {_n(y - 17 * s)} L {_n(x + 8 * s)} {_n(y)} Z" '
        f'fill="{PAPER}" opacity="{_n(0.82 * alpha)}"/>',
    ]
    for _ in range(7):
        sx = x + rng.uniform(-w * 0.45, w * 0.45)
        sy = y - rng.uniform(28, 48) * s
        out.append(
            f'<path d="M {_n(sx)} {_n(sy)} l {_n(rng.uniform(-5, 5) * s)} {_n(rng.uniform(6, 12) * s)}" '
            f'stroke="{PAPER}" stroke-width="0.7" stroke-opacity="{_n(0.32 * alpha)}"/>'
        )
    for side in (-1, 1):
        fx = x + side * w * (0.56 + rng.uniform(0.05, 0.2))
        out.append(
            f'<path d="M {_n(fx - 18 * s)} {_n(y - 8 * s)} L {_n(fx + 18 * s)} {_n(y - 8 * s)} '
            f'M {_n(fx - 16 * s)} {_n(y - 3 * s)} L {_n(fx + 16 * s)} {_n(y - 3 * s)}" '
            f'stroke="{INK}" stroke-width="0.9" stroke-opacity="{_n(0.4 * alpha)}"/>'
        )
    return out


def motif_figure_back(rng, pid, x, y, s, alpha, pose="立"):
    """Half-size freehand ink figure: contour robe, hat or bun, three postures."""
    hat = rng.random() < 0.55
    dark = 0.9 * alpha
    mid = 0.62 * alpha
    out = []

    if pose == "坐":
        # Seated on a low rock, folded knees, shorter silhouette (~25*s tall).
        out.append(
            f'<path d="M {_n(x - 11 * s)} {_n(y)} Q {_n(x - 14 * s)} {_n(y - 7 * s)} '
            f'{_n(x - 6 * s)} {_n(y - 8 * s)} L {_n(x + 9 * s)} {_n(y - 7 * s)} '
            f'Q {_n(x + 14 * s)} {_n(y - 4 * s)} {_n(x + 12 * s)} {_n(y)} Z" '
            f'fill="url(#ink-rock-{pid})" opacity="{_n(0.62 * alpha)}" filter="url(#wash-{pid})"/>'
        )
        out.append(
            f'<path d="M {_n(x - 5 * s)} {_n(y - 18 * s)} Q {_n(x - 11 * s)} {_n(y - 12 * s)} '
            f'{_n(x - 10 * s)} {_n(y - 2 * s)} L {_n(x + 4 * s)} {_n(y - 2 * s)} '
            f'Q {_n(x + 10 * s)} {_n(y - 9 * s)} {_n(x + 4 * s)} {_n(y - 18 * s)} Z" '
            f'fill="{PAPER}" opacity="{_n(0.95 * alpha)}"/>'
        )
        out.append(
            f'<path d="M {_n(x - 5 * s)} {_n(y - 18 * s)} Q {_n(x - 11 * s)} {_n(y - 12 * s)} '
            f'{_n(x - 10 * s)} {_n(y - 2 * s)} L {_n(x + 4 * s)} {_n(y - 2 * s)} '
            f'Q {_n(x + 10 * s)} {_n(y - 9 * s)} {_n(x + 4 * s)} {_n(y - 18 * s)} Z" '
            f'fill="{INK}" opacity="{_n(0.26 * alpha)}" filter="url(#wash-{pid})"/>'
        )
        out.append(
            f'<path d="M {_n(x - 5 * s)} {_n(y - 18 * s)} Q {_n(x - 11 * s)} {_n(y - 12 * s)} '
            f'{_n(x - 10 * s)} {_n(y - 2 * s)} L {_n(x + 4 * s)} {_n(y - 2 * s)} '
            f'Q {_n(x + 10 * s)} {_n(y - 9 * s)} {_n(x + 4 * s)} {_n(y - 18 * s)}" '
            f'fill="none" stroke="{INK}" stroke-width="{_n(2.3 * s)}" '
            f'stroke-opacity="{_n(dark)}" stroke-linecap="round" filter="url(#dry-{pid})"/>'
        )
        out.append(
            f'<path d="M {_n(x - 3 * s)} {_n(y - 15 * s)} Q {_n(x + 1 * s)} {_n(y - 8 * s)} '
            f'{_n(x - 1 * s)} {_n(y - 2 * s)}" fill="none" stroke="{INK}" '
            f'stroke-width="{_n(0.9 * s)}" stroke-opacity="{_n(mid)}" filter="url(#dry-{pid})"/>'
        )
        hy = y - 23 * s
        head_r = 3.2 * s
    else:
        # Standing / staff-leaning figure (~37*s tall, about half the old height).
        out.append(
            f'<path d="M {_n(x - 4 * s)} {_n(y - 30 * s)} '
            f'Q {_n(x - 10 * s)} {_n(y - 26 * s)} {_n(x - 9 * s)} {_n(y - 13 * s)} '
            f'L {_n(x - 11 * s)} {_n(y)} Q {_n(x)} {_n(y - 1.5 * s)} {_n(x + 10 * s)} {_n(y)} '
            f'L {_n(x + 8 * s)} {_n(y - 14 * s)} '
            f'Q {_n(x + 10 * s)} {_n(y - 26 * s)} {_n(x + 4 * s)} {_n(y - 30 * s)} Z" '
            f'fill="{PAPER}" opacity="{_n(0.95 * alpha)}"/>'
        )
        out.append(
            f'<path d="M {_n(x - 4 * s)} {_n(y - 30 * s)} '
            f'Q {_n(x - 10 * s)} {_n(y - 26 * s)} {_n(x - 9 * s)} {_n(y - 13 * s)} '
            f'L {_n(x - 11 * s)} {_n(y)} Q {_n(x)} {_n(y - 1.5 * s)} {_n(x + 10 * s)} {_n(y)} '
            f'L {_n(x + 8 * s)} {_n(y - 14 * s)} '
            f'Q {_n(x + 10 * s)} {_n(y - 26 * s)} {_n(x + 4 * s)} {_n(y - 30 * s)} Z" '
            f'fill="{INK}" opacity="{_n(0.26 * alpha)}" filter="url(#wash-{pid})"/>'
        )
        out.append(
            f'<path d="M {_n(x - 4 * s)} {_n(y - 30 * s)} '
            f'Q {_n(x - 10 * s)} {_n(y - 26 * s)} {_n(x - 9 * s)} {_n(y - 13 * s)} '
            f'L {_n(x - 11 * s)} {_n(y)} M {_n(x + 4 * s)} {_n(y - 30 * s)} '
            f'Q {_n(x + 10 * s)} {_n(y - 26 * s)} {_n(x + 8 * s)} {_n(y - 14 * s)} '
            f'L {_n(x + 10 * s)} {_n(y)}" '
            f'fill="none" stroke="{INK}" stroke-width="{_n(2.5 * s)}" '
            f'stroke-opacity="{_n(dark)}" stroke-linecap="round" filter="url(#dry-{pid})"/>'
        )
        out.append(
            f'<path d="M {_n(x - 6 * s)} {_n(y - 27 * s)} Q {_n(x)} {_n(y - 24 * s)} {_n(x + 6 * s)} {_n(y - 27 * s)}" '
            f'fill="none" stroke="{INK}" stroke-width="{_n(1.2 * s)}" stroke-opacity="{_n(mid)}" filter="url(#dry-{pid})"/>'
        )
        for k in range(2):
            fx = x + (-3.5 + k * 6) * s
            out.append(
                f'<path d="M {_n(fx)} {_n(y - 21 * s)} Q {_n(fx + rng.uniform(-2, 2) * s)} {_n(y - 11 * s)} '
                f'{_n(fx + rng.uniform(-2, 2) * s)} {_n(y - 2 * s)}" fill="none" stroke="{INK}" '
                f'stroke-width="{_n(0.9 * s)}" stroke-opacity="{_n(mid * (0.9 - k * 0.2))}" filter="url(#dry-{pid})"/>'
            )
        if pose == "拄杖":
            out.append(
                f'<path d="M {_n(x + 7 * s)} {_n(y - 20 * s)} L {_n(x + 15 * s)} {_n(y + 1 * s)}" '
                f'fill="none" stroke="{INK}" stroke-width="{_n(1.4 * s)}" '
                f'stroke-opacity="{_n(0.76 * alpha)}" stroke-linecap="round" filter="url(#dry-{pid})"/>'
            )
            out.append(
                f'<path d="M {_n(x + 4 * s)} {_n(y - 22 * s)} Q {_n(x + 8 * s)} {_n(y - 18 * s)} '
                f'{_n(x + 9 * s)} {_n(y - 19 * s)}" fill="none" stroke="{INK}" '
                f'stroke-width="{_n(1.1 * s)}" stroke-opacity="{_n(mid)}"/>'
            )
        hy = y - 34 * s
        head_r = 3.1 * s

    if hat:
        out.append(
            f'<path d="M {_n(x - 9 * s)} {_n(hy + 1 * s)} Q {_n(x)} {_n(hy - 7 * s)} '
            f'{_n(x + 9 * s)} {_n(hy + 1 * s)} Q {_n(x)} {_n(hy - 1 * s)} {_n(x - 9 * s)} {_n(hy + 1 * s)} Z" '
            f'fill="{INK}" fill-opacity="{_n(0.22 * alpha)}" stroke="{INK}" stroke-width="{_n(1.9 * s)}" '
            f'stroke-opacity="{_n(dark)}" filter="url(#dry-{pid})"/>'
        )
    else:
        out.append(
            f'<circle cx="{_n(x)}" cy="{_n(hy)}" r="{_n(head_r)}" fill="{INK}" fill-opacity="{_n(0.28 * alpha)}" '
            f'stroke="{INK}" stroke-width="{_n(1.9 * s)}" stroke-opacity="{_n(dark)}"/>'
        )
        out.append(
            f'<path d="M {_n(x - 2 * s)} {_n(hy - head_r)} Q {_n(x)} {_n(hy - head_r - 4 * s)} '
            f'{_n(x + 2.5 * s)} {_n(hy - head_r)}" fill="none" stroke="{INK}" '
            f'stroke-width="{_n(1.3 * s)}" stroke-opacity="{_n(dark)}"/>'
        )
    out.extend(_ground_line(rng, pid, x, y + 1 * s, s, alpha, span=44, op=0.6))
    return out


def motif_reeds(rng, pid, x, y, s, alpha):
    """Swaying waterside reeds with feathery plumes."""
    out = []
    for _ in range(9):
        bx = x + rng.uniform(-42, 42) * s
        top = y - rng.uniform(52, 96) * s
        bend = rng.uniform(-18, 18) * s
        out.append(
            f'<path d="M {_n(bx)} {_n(y)} Q {_n(bx + bend * 0.4)} {_n((y + top) / 2)} '
            f'{_n(bx + bend)} {_n(top)}" fill="none" stroke="{INK}" '
            f'stroke-width="{_n(rng.uniform(0.9, 1.5) * s)}" stroke-opacity="{_n(0.62 * alpha)}"/>'
        )
        out.append(
            f'<ellipse cx="{_n(bx + bend)}" cy="{_n(top - 5 * s)}" rx="{_n(2.6 * s)}" ry="{_n(9 * s)}" '
            f'fill="{INK}" opacity="{_n(0.42 * alpha)}" filter="url(#dry-{pid})"/>'
        )
        for k in (0.45, 0.7):
            ly = y + (top - y) * k
            lx = bx + bend * k
            out.append(
                f'<path d="M {_n(lx)} {_n(ly)} Q {_n(lx + rng.choice((-1, 1)) * 14 * s)} {_n(ly - 8 * s)} '
                f'{_n(lx + rng.choice((-1, 1)) * 22 * s)} {_n(ly - 4 * s)}" '
                f'fill="none" stroke="{INK}" stroke-width="0.8" stroke-opacity="{_n(0.36 * alpha)}"/>'
            )
    return out


def motif_maple(rng, pid, x, y, s, alpha):
    """Autumn maple with lobed leaf clusters."""
    top = y - 110 * s
    out = [
        f'<path d="M {_n(x - 4 * s)} {_n(y)} Q {_n(x + 4 * s)} {_n(y - 50 * s)} {_n(x)} {_n(top)}" '
        f'fill="none" stroke="{INK}" stroke-width="{_n(4.2 * s)}" stroke-opacity="{_n(0.8 * alpha)}" '
        f'stroke-linecap="round" filter="url(#dry-{pid})"/>'
    ]
    for i in range(5):
        bx = x + rng.uniform(-6, 6) * s
        by = y - rng.uniform(55, 100) * s
        ex = bx + (1 if i % 2 else -1) * rng.uniform(20, 46) * s
        ey = by - rng.uniform(10, 26) * s
        out.append(f'<path d="M {_n(bx)} {_n(by)} Q {_n((bx + ex) / 2)} {_n(by - 6 * s)} {_n(ex)} {_n(ey)}" fill="none" stroke="{INK}" stroke-width="{_n(1.7 * s)}" stroke-opacity="{_n(0.68 * alpha)}"/>')
        for _ in range(3):
            lx = ex + rng.uniform(-14, 14) * s
            ly = ey + rng.uniform(-10, 10) * s
            r = rng.uniform(3.5, 5.5) * s
            pts = " ".join(
                f"{_n(lx + math.cos(2 * math.pi * k / 5) * r)} {_n(ly + math.sin(2 * math.pi * k / 5) * r)}"
                for k in range(5)
            )
            out.append(f'<polygon points="{pts}" fill="{INK}" opacity="{_n(rng.uniform(0.4, 0.68) * alpha)}" filter="url(#dry-{pid})"/>')
    return out


def motif_lotus(rng, pid, x, y, s, alpha):
    """Broad lotus leaves and a bud rising above still water."""
    out = [
        f'<path d="M {_n(x - 95 * s)} {_n(y + 2 * s)} q {_n(95 * s)} 3 {_n(190 * s)} -1" '
        f'fill="none" stroke="{INK}" stroke-width="0.8" stroke-opacity="{_n(0.24 * alpha)}"/>'
    ]
    for dx, lift in ((-48, 26), (12, 44), (62, 20)):
        lx = x + dx * s
        ly = y - lift * s
        out.append(
            f'<path d="M {_n(lx)} {_n(y + 2 * s)} Q {_n(lx + 4 * s)} {_n(ly + 12 * s)} {_n(lx)} {_n(ly)}" '
            f'fill="none" stroke="{INK}" stroke-width="{_n(1.2 * s)}" stroke-opacity="{_n(0.55 * alpha)}"/>'
        )
        out.append(
            f'<ellipse cx="{_n(lx)}" cy="{_n(ly)}" rx="{_n(rng.uniform(16, 23) * s)}" '
            f'ry="{_n(rng.uniform(5, 8) * s)}" fill="{INK}" opacity="{_n(0.46 * alpha)}" filter="url(#dry-{pid})"/>'
        )
        out.append(
            f'<path d="M {_n(lx)} {_n(ly)} L {_n(lx + 12 * s)} {_n(ly - 4 * s)}" '
            f'stroke="{PAPER}" stroke-width="1" stroke-opacity="{_n(0.45 * alpha)}"/>'
        )
    bx = x + 36 * s
    by = y - 62 * s
    out.append(f'<path d="M {_n(bx)} {_n(y + 2 * s)} Q {_n(bx + 6 * s)} {_n(by + 20 * s)} {_n(bx)} {_n(by + 8 * s)}" fill="none" stroke="{INK}" stroke-width="{_n(1.2 * s)}" stroke-opacity="{_n(0.6 * alpha)}"/>')
    out.append(f'<path d="M {_n(bx)} {_n(by + 10 * s)} Q {_n(bx - 7 * s)} {_n(by - 2 * s)} {_n(bx)} {_n(by - 12 * s)} Q {_n(bx + 7 * s)} {_n(by - 2 * s)} {_n(bx)} {_n(by + 10 * s)} Z" fill="{PAPER}" stroke="{INK}" stroke-width="{_n(1.2 * s)}" stroke-opacity="{_n(0.65 * alpha)}"/>')
    return out


def motif_waterfall(rng, pid, x, y, s, alpha):
    """Pale falling water between dark cliffs, dissolving into spray."""
    out = [
        f'<path d="M {_n(x - 42 * s)} {_n(y - 100 * s)} L {_n(x - 16 * s)} {_n(y - 100 * s)} '
        f'L {_n(x - 22 * s)} {_n(y + 6 * s)} L {_n(x - 56 * s)} {_n(y + 6 * s)} Z" '
        f'fill="url(#ink-rock-{pid})" opacity="{_n(0.9 * alpha)}" filter="url(#wash-{pid})"/>',
        f'<path d="M {_n(x + 16 * s)} {_n(y - 100 * s)} L {_n(x + 42 * s)} {_n(y - 100 * s)} '
        f'L {_n(x + 56 * s)} {_n(y + 6 * s)} L {_n(x + 22 * s)} {_n(y + 6 * s)} Z" '
        f'fill="url(#ink-rock-{pid})" opacity="{_n(0.85 * alpha)}" filter="url(#wash-{pid})"/>',
        f'<path d="M {_n(x - 14 * s)} {_n(y - 98 * s)} L {_n(x + 14 * s)} {_n(y - 98 * s)} '
        f'L {_n(x + 20 * s)} {_n(y + 4 * s)} L {_n(x - 20 * s)} {_n(y + 4 * s)} Z" '
        f'fill="{PAPER}" opacity="{_n(0.92 * alpha)}"/>',
    ]
    for i in range(5):
        sx = x + rng.uniform(-11, 11) * s
        out.append(
            f'<path d="M {_n(sx)} {_n(y - 96 * s)} q {_n(rng.uniform(-3, 3) * s)} {_n(48 * s)} '
            f'{_n(rng.uniform(-4, 4) * s)} {_n(96 * s)}" fill="none" stroke="{INK}" '
            f'stroke-width="0.8" stroke-opacity="{_n(0.28 * alpha)}"/>'
        )
    out.append(f'<ellipse cx="{_n(x)}" cy="{_n(y + 6 * s)}" rx="{_n(40 * s)}" ry="{_n(12 * s)}" fill="{PAPER}" opacity="{_n(0.8 * alpha)}" filter="url(#mist-{pid})"/>')
    return out


def motif_spring(rng, pid, x, y, s, alpha):
    """Winding mountain spring running over dark stones."""
    out = [
        f'<path d="M {_n(x - 70 * s)} {_n(y - 20 * s)} Q {_n(x - 20 * s)} {_n(y - 4 * s)} '
        f'{_n(x + 10 * s)} {_n(y + 6 * s)} T {_n(x + 90 * s)} {_n(y + 14 * s)}" '
        f'fill="none" stroke="{PAPER}" stroke-width="{_n(11 * s)}" stroke-opacity="{_n(0.95 * alpha)}" '
        f'stroke-linecap="round"/>',
        f'<path d="M {_n(x - 70 * s)} {_n(y - 20 * s)} Q {_n(x - 20 * s)} {_n(y - 4 * s)} '
        f'{_n(x + 10 * s)} {_n(y + 6 * s)} T {_n(x + 90 * s)} {_n(y + 14 * s)}" '
        f'fill="none" stroke="{INK}" stroke-width="{_n(1.1 * s)}" stroke-opacity="{_n(0.45 * alpha)}"/>',
    ]
    for _ in range(7):
        sx = x + rng.uniform(-65, 85) * s
        sy = y + rng.uniform(-18, 16) * s
        out.append(
            f'<ellipse cx="{_n(sx)}" cy="{_n(sy)}" rx="{_n(rng.uniform(5, 11) * s)}" '
            f'ry="{_n(rng.uniform(2.5, 5) * s)}" fill="{INK}" '
            f'opacity="{_n(rng.uniform(0.35, 0.62) * alpha)}" filter="url(#dry-{pid})"/>'
        )
    return out


def motif_fishing_light(rng, pid, x, y, s, alpha):
    """A distant fishing lantern reflected on dark water."""
    return [
        f'<circle cx="{_n(x)}" cy="{_n(y)}" r="{_n(18 * s)}" fill="{PAPER}" opacity="{_n(0.75 * alpha)}" filter="url(#mist-{pid})"/>',
        f'<circle cx="{_n(x)}" cy="{_n(y)}" r="{_n(3.2 * s)}" fill="{PAPER}" stroke="{INK}" '
        f'stroke-width="{_n(0.9 * s)}" stroke-opacity="{_n(0.7 * alpha)}"/>',
        f'<path d="M {_n(x - 14 * s)} {_n(y + 8 * s)} q {_n(14 * s)} 2 {_n(28 * s)} 0 '
        f'M {_n(x - 9 * s)} {_n(y + 14 * s)} q {_n(9 * s)} 2 {_n(18 * s)} 0" '
        f'fill="none" stroke="{INK}" stroke-width="0.8" stroke-opacity="{_n(0.34 * alpha)}"/>',
    ]


def motif_chrysanthemum(rng, pid, x, y, s, alpha):
    """Slender autumn chrysanthemum with radiating narrow petals."""
    out = []
    for i, dx in enumerate((-22, 8, 34)):
        bx = x + dx * s
        top = y - rng.uniform(34, 58) * s
        out.append(
            f'<path d="M {_n(bx)} {_n(y)} Q {_n(bx + 4 * s)} {_n((y + top) / 2)} {_n(bx)} {_n(top)}" '
            f'fill="none" stroke="{INK}" stroke-width="{_n(1.1 * s)}" stroke-opacity="{_n(0.6 * alpha)}"/>'
        )
        cy = top - 5 * s
        for k in range(10):
            ang = 2 * math.pi * k / 10
            ex = bx + math.cos(ang) * 9 * s
            ey = cy + math.sin(ang) * 7 * s
            out.append(
                f'<path d="M {_n(bx)} {_n(cy)} Q {_n((bx + ex) / 2)} {_n((cy + ey) / 2 - 2 * s)} '
                f'{_n(ex)} {_n(ey)}" fill="none" stroke="{INK}" '
                f'stroke-width="{_n(1.2 * s)}" stroke-opacity="{_n(0.55 * alpha)}"/>'
            )
        out.append(f'<circle cx="{_n(bx)}" cy="{_n(cy)}" r="{_n(2.2 * s)}" fill="{INK}" opacity="{_n(0.65 * alpha)}"/>')
    return out


def motif_plum(rng, pid, x, y, s, alpha):
    """Angular winter-plum branches dotted with small pale blossoms."""
    out = [
        f'<path d="M {_n(x)} {_n(y)} L {_n(x - 12 * s)} {_n(y - 48 * s)} '
        f'L {_n(x + 18 * s)} {_n(y - 92 * s)} L {_n(x + 6 * s)} {_n(y - 128 * s)}" '
        f'fill="none" stroke="{INK}" stroke-width="{_n(3.4 * s)}" stroke-opacity="{_n(0.78 * alpha)}" '
        f'stroke-linecap="round" filter="url(#dry-{pid})"/>'
    ]
    for i in range(5):
        t = (i + 1) / 6
        bx = x - 12 * s * (1 - t) + 22 * s * t
        by = y - 128 * s * t
        side = -1 if i % 2 else 1
        ex = bx + side * rng.uniform(24, 44) * s
        ey = by - rng.uniform(8, 22) * s
        out.append(f'<path d="M {_n(bx)} {_n(by)} L {_n(ex)} {_n(ey)}" stroke="{INK}" stroke-width="{_n(1.6 * s)}" stroke-opacity="{_n(0.68 * alpha)}" filter="url(#dry-{pid})"/>')
        out.append(_blossom(ex, ey, rng.uniform(4, 5.5) * s, alpha))
        out.append(_blossom((bx + ex) / 2, (by + ey) / 2 - 3 * s, 3.6 * s, alpha))
    return out


def motif_curtain(rng, pid, x, y, s, alpha):
    """Bamboo / bead curtain hung inside a window frame beneath an eave."""
    w = 112 * s
    lintel = y + 14 * s
    sill = y + 106 * s
    left, right = x - w / 2, x + w / 2
    out = [
        f'<path d="{_roof(x, y - 6 * s, w * 1.42, 20 * s)}" fill="{INK}" '
        f'opacity="{_n(0.76 * alpha)}" filter="url(#dry-{pid})"/>',
        f'<path d="M {_n(left - 6 * s)} {_n(y + 12 * s)} L {_n(right + 6 * s)} {_n(y + 12 * s)} '
        f'L {_n(right + 6 * s)} {_n(y + 18 * s)} L {_n(left - 6 * s)} {_n(y + 18 * s)} Z" '
        f'fill="{INK}" opacity="{_n(0.62 * alpha)}" filter="url(#dry-{pid})"/>',
        f'<path d="M {_n(left)} {_n(lintel)} L {_n(left)} {_n(sill)} '
        f'M {_n(right)} {_n(lintel)} L {_n(right)} {_n(sill)} '
        f'M {_n(left - 8 * s)} {_n(sill)} L {_n(right + 8 * s)} {_n(sill)}" '
        f'fill="none" stroke="{INK}" stroke-width="{_n(2.4 * s)}" '
        f'stroke-opacity="{_n(0.72 * alpha)}" stroke-linecap="round" filter="url(#dry-{pid})"/>',
        f'<rect x="{_n(left)}" y="{_n(lintel)}" width="{_n(w)}" height="{_n(sill - lintel)}" '
        f'fill="{PAPER}" opacity="{_n(0.55 * alpha)}"/>',
    ]
    beads = rng.random() < 0.45
    for i in range(12):
        cx = left + w * (i + 0.5) / 12
        length = (68 + 10 * math.sin(i * 0.85)) * s
        if beads:
            out.append(
                f'<path d="M {_n(cx)} {_n(lintel + 2 * s)} L {_n(cx + rng.uniform(-2, 2) * s)} {_n(lintel + length)}" '
                f'stroke="{INK}" stroke-width="{_n(0.8 * s)}" stroke-opacity="{_n(0.42 * alpha)}"/>'
            )
            for k in range(3):
                by = lintel + length * (k + 1) / 3.5
                out.append(f'<circle cx="{_n(cx)}" cy="{_n(by)}" r="{_n(1.5 * s)}" fill="{INK}" opacity="{_n(0.45 * alpha)}"/>')
        else:
            out.append(
                f'<path d="M {_n(cx)} {_n(lintel + 2 * s)} Q {_n(cx + rng.uniform(-2, 2) * s)} {_n(lintel + length * 0.55)} '
                f'{_n(cx + rng.uniform(-3, 3) * s)} {_n(lintel + length)}" fill="none" stroke="{INK}" '
                f'stroke-width="{_n(1.1 * s)}" stroke-opacity="{_n(0.48 * alpha)}" filter="url(#dry-{pid})"/>'
            )
    out.append(
        f'<path d="M {_n(left)} {_n(lintel + 52 * s)} Q {_n(x)} {_n(lintel + 58 * s)} '
        f'{_n(right)} {_n(lintel + 50 * s)}" fill="none" stroke="{INK}" '
        f'stroke-width="{_n(1.2 * s)}" stroke-opacity="{_n(0.5 * alpha)}"/>'
    )
    # Plaster wall and timber posts continue below the sill so the curtain hangs on a building.
    base = y + 232 * s
    out.append(
        f'<path d="M {_n(left - 10 * s)} {_n(sill)} L {_n(right + 10 * s)} {_n(sill)} '
        f'L {_n(right + 14 * s)} {_n(base)} L {_n(left - 14 * s)} {_n(base)} Z" '
        f'fill="{PAPER}" opacity="{_n(0.72 * alpha)}"/>'
    )
    out.append(
        f'<path d="M {_n(left - 10 * s)} {_n(sill)} L {_n(right + 10 * s)} {_n(sill)} '
        f'L {_n(right + 14 * s)} {_n(base)} L {_n(left - 14 * s)} {_n(base)} Z" '
        f'fill="url(#ink-fade-{pid})" opacity="{_n(0.22 * alpha)}" filter="url(#wash-{pid})"/>'
    )
    for px in (left - 6 * s, right + 6 * s):
        out.append(
            f'<path d="M {_n(px)} {_n(lintel)} L {_n(px)} {_n(base)}" '
            f'fill="none" stroke="{INK}" stroke-width="{_n(2.8 * s)}" '
            f'stroke-opacity="{_n(0.72 * alpha)}" filter="url(#dry-{pid})"/>'
        )
    out.append(
        f'<path d="M {_n(left - 10 * s)} {_n(y + 176 * s)} L {_n(right + 10 * s)} {_n(y + 176 * s)}" '
        f'fill="none" stroke="{INK}" stroke-width="{_n(1.8 * s)}" '
        f'stroke-opacity="{_n(0.58 * alpha)}" filter="url(#dry-{pid})"/>'
    )
    out.append(
        f'<path d="M {_n(left - 20 * s)} {_n(base)} Q {_n(x)} {_n(base + 5 * s)} '
        f'{_n(right + 20 * s)} {_n(base)}" fill="none" stroke="{INK}" '
        f'stroke-width="{_n(2.6 * s)}" stroke-opacity="{_n(0.74 * alpha)}" filter="url(#dry-{pid})"/>'
    )
    out.extend(_ground_bank(_rng(pid, "ground-curtain"), pid, x, base + 2 * s, s, alpha * 0.85,
                            span=150, depth=7))
    return out


def motif_fields(rng, pid, x, y, s, alpha):
    """Patchwork of terraced field ridges receding into the distance."""
    out = []
    for i in range(7):
        yy = y + i * 8 * s
        span = (120 + i * 26) * s
        out.append(
            f'<path d="M {_n(x - span)} {_n(yy)} Q {_n(x)} {_n(yy - 7 * s + i * 1.5 * s)} '
            f'{_n(x + span)} {_n(yy + 2 * s)}" fill="none" stroke="{INK}" '
            f'stroke-width="{_n(1.2 * s)}" stroke-opacity="{_n((0.45 - i * 0.04) * alpha)}" '
            f'filter="url(#dry-{pid})"/>'
        )
    for _ in range(6):
        fx = x + rng.uniform(-150, 150) * s
        fy = y + rng.uniform(0, 42) * s
        out.append(
            f'<path d="M {_n(fx)} {_n(fy)} L {_n(fx + rng.uniform(-8, 8) * s)} {_n(fy + 22 * s)}" '
            f'stroke="{INK}" stroke-width="0.8" stroke-opacity="{_n(0.3 * alpha)}"/>'
        )
    return out


def motif_tomb(rng, pid, x, y, s, alpha):
    """Solitary rounded grave mound with a small stele and grass tufts."""
    w = 96 * s
    out = [
        f'<path d="M {_n(x - w / 2)} {_n(y)} Q {_n(x)} {_n(y - 46 * s)} {_n(x + w / 2)} {_n(y)} Z" '
        f'fill="url(#ink-rock-{pid})" opacity="{_n(0.8 * alpha)}" filter="url(#wash-{pid})"/>',
        f'<path d="M {_n(x - 7 * s)} {_n(y - 42 * s)} L {_n(x + 7 * s)} {_n(y - 42 * s)} '
        f'L {_n(x + 6 * s)} {_n(y - 62 * s)} Q {_n(x)} {_n(y - 68 * s)} {_n(x - 6 * s)} {_n(y - 62 * s)} Z" '
        f'fill="{INK}" opacity="{_n(0.72 * alpha)}" filter="url(#dry-{pid})"/>',
    ]
    for _ in range(8):
        gx = x + rng.uniform(-w * 0.55, w * 0.55)
        gy = y + rng.uniform(-4, 4) * s
        out.append(
            f'<path d="M {_n(gx)} {_n(gy)} q {_n(rng.uniform(-4, 4) * s)} {_n(-8 * s)} '
            f'{_n(rng.uniform(-6, 6) * s)} {_n(-13 * s)}" fill="none" stroke="{INK}" '
            f'stroke-width="1" stroke-opacity="{_n(0.45 * alpha)}"/>'
        )
    return out


def motif_banner(rng, pid, x, y, s, alpha):
    """Tall war banner streaming in the frontier wind."""
    top = y - 98 * s
    return [
        f'<path d="M {_n(x)} {_n(y)} L {_n(x)} {_n(top)}" '
        f'stroke="{INK}" stroke-width="{_n(2.2 * s)}" stroke-opacity="{_n(0.76 * alpha)}"/>',
        f'<path d="M {_n(x)} {_n(top + 4 * s)} Q {_n(x + 24 * s)} {_n(top - 6 * s)} '
        f'{_n(x + 52 * s)} {_n(top + 6 * s)} L {_n(x + 44 * s)} {_n(top + 17 * s)} '
        f'L {_n(x + 52 * s)} {_n(top + 28 * s)} Q {_n(x + 24 * s)} {_n(top + 20 * s)} '
        f'{_n(x)} {_n(top + 30 * s)} Z" fill="{INK}" opacity="{_n(0.68 * alpha)}" filter="url(#dry-{pid})"/>',
        f'<circle cx="{_n(x)}" cy="{_n(top - 3 * s)}" r="{_n(2.6 * s)}" fill="{INK}" opacity="{_n(0.72 * alpha)}"/>',
    ]


MOTIFS = {
    "遠山": motif_far_mountain,
    "近山": motif_near_mountain,
    "落日": motif_sun,
    "月": motif_moon,
    "大河": motif_river,
    "江水": motif_river,
    "大漠": motif_desert,
    "雪": motif_snow,
    "雨": motif_rain,
    "松": motif_pine,
    "竹": motif_bamboo,
    "雁": motif_geese,
    "孤舟釣者": motif_lone_angler,
    "古寺": motif_temple,
    "塔": motif_pagoda,
    "鐘": motif_bell,
    "琴": motif_qin,
    "酒": motif_wine,
    "燭": motif_candle,
    "馬": motif_horse,
    "帆": motif_sail,
    "橋": motif_bridge,
    "茅屋": motif_hut,
    "人物背影": motif_figure_back,
    "蘆葦": motif_reeds,
    "楓樹": motif_maple,
    "荷": motif_lotus,
    "瀑布": motif_waterfall,
    "清泉": motif_spring,
    "漁火": motif_fishing_light,
    "菊": motif_chrysanthemum,
    "梅": motif_plum,
    "簾": motif_curtain,
    "田疇": motif_fields,
    "墳": motif_tomb,
    "烽火臺": motif_beacon,
    "孤城": motif_walled_city,
    "關隘": motif_pass,
    "戰旗": motif_banner,
    "舟": motif_boat,
    "樓閣": motif_pavilion,
    "宮闕": motif_palace,
    "高臺": motif_terrace,
    "柳": motif_willow,
    "樹": motif_tree,
    "落葉": motif_leaves,
    "飛鳥": motif_birds,
    "比翼鳥": motif_pair_birds,
    "雲霧": motif_clouds,
    "梨花": motif_pear_blossom,
    "花枝": motif_flower_branch,
    "連理枝": motif_joined_branches,
}

GROUPS = {
    "celestial": ("落日", "月"),
    "far": ("遠山", "大漠"),
    "mist": ("雲霧",),
    "water": ("大河", "江水"),
    "mid": ("樓閣", "宮闕", "高臺", "古寺", "塔", "烽火臺", "孤城", "關隘", "茅屋", "墳"),
    "bridge": ("橋",),
    "water_detail": ("帆", "舟", "孤舟釣者", "漁火"),
    "water_plant": ("荷", "蘆葦"),
    "near_rock": ("近山",),
    "tall_plant": ("柳", "樹", "松", "竹", "楓樹", "梅", "梨花", "花枝", "連理枝"),
    "low_plant": ("菊", "田疇", "清泉"),
    "figure": ("人物背影",),
    "still_life": ("琴", "酒", "燭"),
    "banner": ("戰旗",),
    "bell": ("鐘",),
    "waterfall": ("瀑布",),
    "curtain": ("簾",),
    "horse": ("馬",),
    "bird": ("飛鳥", "比翼鳥", "雁"),
    "leaves": ("落葉",),
    "weather": ("雪", "雨"),
}


BANK_GROUNDED = {
    "近山", "柳", "樹", "松", "竹", "楓樹", "梅", "梨花", "花枝", "連理枝",
    "菊", "田疇", "清泉", "茅屋", "古寺", "塔", "宮闕", "墳", "烽火臺",
    "孤城", "關隘", "橋", "戰旗", "瀑布",
}
LINE_GROUNDED = {"琴", "酒", "燭", "舟", "帆", "孤舟釣者", "漁火", "荷", "蘆葦"}
GROUND_SPAN = {
    "近山": 360, "田疇": 270, "宮闕": 230, "樓閣": 200, "古寺": 170,
    "孤城": 200, "關隘": 260, "戰旗": 80, "瀑布": 110, "橋": 160,
    "茅屋": 140, "烽火臺": 80, "墳": 130, "塔": 90, "清泉": 190,
    "琴": 145, "酒": 90, "燭": 54, "舟": 66, "帆": 66,
    "孤舟釣者": 66, "漁火": 56, "荷": 200, "蘆葦": 110,
}


def _mid_slope(rng, pid, y, s, alpha):
    """Medium-ink shore / slope connecting the horizon to the foreground."""
    d = (
        f"M 0 {_n(y + 22 * s)} "
        f"Q {_n(VIEW_W * 0.24)} {_n(y - 8 * s)} {_n(VIEW_W * 0.5)} {_n(y + 2 * s)} "
        f"Q {_n(VIEW_W * 0.76)} {_n(y + 12 * s)} {VIEW_W} {_n(y - 6 * s)} "
        f"L {VIEW_W} {_n(y + 54 * s)} Q {_n(VIEW_W * 0.5)} {_n(y + 38 * s)} 0 {_n(y + 52 * s)} Z"
    )
    out = [f'<path d="{d}" fill="url(#ink-rock-{pid})" opacity="{_n(0.44 * alpha)}" filter="url(#wash-{pid})"/>']
    for _ in range(5):
        sx = rng.uniform(10, VIEW_W - 160)
        sy = y + rng.uniform(-4, 26) * s
        span = rng.uniform(70, 150) * s
        out.append(
            f'<path d="M {_n(sx)} {_n(sy)} q {_n(span * 0.5)} {_n(rng.uniform(-7, 3) * s)} '
            f'{_n(span)} {_n(rng.uniform(-2, 5) * s)}" fill="none" stroke="{INK}" '
            f'stroke-width="{_n(rng.uniform(1, 1.8) * s)}" stroke-opacity="{_n(rng.uniform(0.32, 0.58) * alpha)}" '
            f'filter="url(#dry-{pid})"/>'
        )
    return out


def _foreground_bank(rng, pid, side, y, s, alpha):
    """Dark near-plane bank on one side, with dry-brush rock and grass texture."""
    y0 = min(VIEW_H - 26, y - 42 * s)
    tip = 450 + side * rng.uniform(130, 200)
    knee = 450 + side * rng.uniform(-70, 10)
    far = VIEW_W if side > 0 else 0
    edge_ctrl = tip + side * 70
    d = (
        f"M {_n(tip)} {_n(y0 - 6 * s)} "
        f"Q {_n(tip - side * 36 * s)} {_n(y0 + 28 * s)} {_n(knee)} {VIEW_H} "
        f"L {far} {VIEW_H} L {far} {_n(y0 + 14 * s)} "
        f"Q {_n(edge_ctrl)} {_n(y0 + 2 * s)} {_n(tip)} {_n(y0 - 6 * s)} Z"
    )
    slope = (
        f"M {_n(tip)} {_n(y0 - 6 * s)} "
        f"Q {_n(tip - side * 36 * s)} {_n(y0 + 28 * s)} {_n(knee)} {VIEW_H}"
    )
    out = [
        f'<path d="{d}" fill="url(#ink-near-{pid})" opacity="{_n(alpha)}" filter="url(#wash-{pid})"/>',
        f'<path d="{slope}" fill="none" stroke="{INK}" stroke-width="{_n(2.1 * s)}" '
        f'stroke-opacity="{_n(0.72 * alpha)}" stroke-linecap="round" filter="url(#dry-{pid})"/>',
    ]
    for _ in range(7):
        bx = 450 + side * rng.uniform(60, 360)
        if bx < 10 or bx > VIEW_W - 10:
            bx = 450 + side * 220
        by = min(VIEW_H - 4, y0 + rng.uniform(6, 36) * s)
        out.append(
            f'<path d="M {_n(bx)} {_n(by)} q {_n(side * rng.uniform(10, 26) * s)} {_n(rng.uniform(-7, 2) * s)} '
            f'{_n(side * rng.uniform(30, 58) * s)} {_n(rng.uniform(-2, 4) * s)}" fill="none" stroke="{INK}" '
            f'stroke-width="{_n(rng.uniform(1.4, 2.4) * s)}" stroke-opacity="{_n(rng.uniform(0.52, 0.82) * alpha)}" '
            f'filter="url(#dry-{pid})"/>'
        )
    for _ in range(5):
        gx = 450 + side * rng.uniform(30, 330)
        gy = min(VIEW_H - 3, y0 + rng.uniform(4, 30) * s)
        out.append(
            f'<path d="M {_n(gx)} {_n(gy)} q {_n(rng.uniform(-5, 5) * s)} {_n(-8 * s)} '
            f'{_n(rng.uniform(-8, 8) * s)} {_n(-15 * s)}" fill="none" stroke="{INK}" '
            f'stroke-width="{_n(1.0 * s)}" stroke-opacity="{_n(0.58 * alpha)}"/>'
        )
    return out


def _figure_pose(scene, valid):
    note = str(scene.get("note", ""))
    if "馬" in valid:
        return "騎馬"
    if "倚杖" in note or "拄杖" in note or "杖" in note:
        return "拄杖"
    if any(k in note for k in ("坐", "臥", "倚", "憑", "縫", "深閨", "梳妝")):
        return "坐"
    return "立"


def render_scene(pid, scene):
    """Three-layer ink composition: pale distance, anchored middle, dark near plane."""
    if not isinstance(scene, dict):
        return ""
    wanted = scene.get("motifs", [])
    if not isinstance(wanted, list):
        return ""
    valid = [str(m) for m in wanted if str(m) in MOTIFS]
    if not valid:
        return ""

    rng = _rng(pid, "composition")
    layout = _rng(pid, "layout")
    seed = int.from_bytes(hashlib.sha256((str(pid) + "|composition").encode("utf-8")).digest()[:4], "big")
    note = esc(scene.get("note", ""))

    mirror = layout.choice((-1, 1))
    focal_x = 450 + mirror * layout.uniform(18, 72)
    near_side = -mirror if layout.random() < 0.62 else mirror
    horizon = 184 + layout.uniform(-10, 14)
    far_y = 156 + layout.uniform(-8, 10)
    ground_y = 302 + layout.uniform(-6, 8)
    global_scale = layout.uniform(0.92, 1.08)
    has_water = any(m in GROUPS["water"] for m in valid)
    pose = _figure_pose(scene, valid)

    parts = [
        f'<svg viewBox="0 0 {VIEW_W} {VIEW_H}" role="img" aria-label="{note}" xmlns="http://www.w3.org/2000/svg">',
        _svg_defs(pid, seed, has_sun="落日" in valid),
        f'<rect width="{VIEW_W}" height="{VIEW_H}" fill="{PAPER}"/>',
    ]

    def emit(name, x, y, s, alpha, **kwargs):
        sc = s * global_scale
        parts.extend(MOTIFS[name](_rng(pid, name), pid, x, y, sc, alpha, **kwargs))
        if name in BANK_GROUNDED:
            gy = y + (7 * sc if name == "瀑布" else 1 * sc)
            parts.extend(_ground_bank(_rng(pid, "ground-" + name), pid, x, gy, sc, alpha * 0.85,
                                      span=GROUND_SPAN.get(name, 96), depth=8))
        elif name in LINE_GROUNDED:
            parts.extend(_ground_line(_rng(pid, "ground-" + name), pid, x, y + 2 * sc, sc, alpha,
                                      span=GROUND_SPAN.get(name, 76), op=0.55))

    # ---- Layer 1: distant sky and mountain / desert ----
    for i, name in enumerate([m for m in valid if m in GROUPS["celestial"]]):
        cx = focal_x + mirror * rng.uniform(75, 155) + i * 70
        cy = (102 if name == "落日" else 58) + rng.uniform(-10, 12)
        emit(name, cx, cy, rng.uniform(0.88, 1.06), 0.85)

    far_names = [m for m in valid if m in GROUPS["far"]]
    for name in far_names:
        emit(name, focal_x + mirror * rng.uniform(-30, 40), far_y + rng.uniform(-5, 6),
             rng.uniform(0.92, 1.06), 0.4 if name == "遠山" else 0.36)
    if not far_names:
        emit("遠山", focal_x + mirror * rng.uniform(-30, 40), far_y, 0.94, 0.22)

    for name in valid:
        if name in GROUPS["mist"]:
            emit(name, focal_x + mirror * rng.uniform(-90, 90), far_y - 36 + rng.uniform(-12, 16),
                 rng.uniform(0.88, 1.12), 0.9)

    for name in valid:
        if name in GROUPS["bird"]:
            bx = focal_x + mirror * rng.uniform(30, 140)
            by = (72 if name == "飛鳥" else 86 if name == "比翼鳥" else 80) + rng.uniform(-10, 22)
            emit(name, bx, by, rng.uniform(0.9, 1.08), 0.9)

    # ---- Layer 2: middle ground (water or sloped shore + focal architecture) ----
    if not has_water:
        parts.extend(_mid_slope(_rng(pid, "mid-slope"), pid, horizon + 10, global_scale, 0.9))
    for name in valid:
        if name in GROUPS["water"]:
            emit(name, 450, horizon + rng.uniform(-4, 6), rng.uniform(0.92, 1.08), 0.8)

    for name in valid:
        if name in GROUPS["waterfall"]:
            emit(name, focal_x + mirror * rng.uniform(80, 160), horizon - 48,
                 rng.uniform(0.88, 1.04), 0.9)

    mid_names = [m for m in valid if m in GROUPS["mid"]]
    for i, name in enumerate(mid_names):
        offset = 0 if i == 0 else (-mirror if i % 2 else mirror) * (72 + i * 24) + rng.uniform(-14, 14)
        s = rng.uniform(0.86, 1.02)
        emit(name, focal_x + offset, horizon + 20 + rng.uniform(-3, 5), s, 0.92)

    for name in valid:
        if name in GROUPS["bridge"]:
            emit(name, focal_x - mirror * rng.uniform(60, 130), horizon + 30, rng.uniform(0.9, 1.06), 0.92)
    for name in valid:
        if name in GROUPS["bell"]:
            emit(name, focal_x + mirror * rng.uniform(90, 155), horizon + 20, rng.uniform(0.85, 1.02), 0.86)
    for name in valid:
        if name in GROUPS["banner"]:
            emit(name, focal_x - mirror * rng.uniform(85, 150), horizon + 16, rng.uniform(0.88, 1.06), 0.9)
    for i, name in enumerate([m for m in valid if m in GROUPS["water_detail"]]):
        wx = focal_x + (-mirror if i % 2 else mirror) * rng.uniform(55, 165)
        wy = (horizon + 6 if name == "帆" else horizon + 46) + rng.uniform(-4, 5)
        emit(name, wx, wy, rng.uniform(0.88, 1.08), 0.9)
    for name in valid:
        if name in GROUPS["curtain"]:
            emit(name, 450 - near_side * rng.uniform(245, 305), -6,
                 rng.uniform(0.9, 1.06), 0.92)

    # ---- Layer 3: near plane (dark bank, cluster of close subjects) ----
    parts.extend(_foreground_bank(_rng(pid, "foreground"), pid, near_side, ground_y,
                                  global_scale, 0.95))

    for name in valid:
        if name in GROUPS["near_rock"]:
            emit(name, 450 + near_side * rng.uniform(195, 275), ground_y + 16,
                 rng.uniform(0.92, 1.12), 1.0)

    tall = [m for m in valid if m in GROUPS["tall_plant"]]
    for i, name in enumerate(tall):
        side = near_side if i == 0 else -near_side
        dist = (175 + i * 44) if side == near_side else (240 + i * 30)
        if name == "連理枝":
            dist = 160
        emit(name, 450 + side * rng.uniform(dist - 20, dist + 30), ground_y + 4,
             rng.uniform(0.86, 1.04), 1.0)

    for i, name in enumerate([m for m in valid if m in GROUPS["water_plant"]]):
        emit(name, focal_x + (-near_side if i == 0 else near_side) * rng.uniform(70, 160),
             ground_y - 12, rng.uniform(0.9, 1.08), 0.95)

    for i, name in enumerate([m for m in valid if m in GROUPS["low_plant"]]):
        emit(name, focal_x - near_side * rng.uniform(45, 140) + i * 62,
             ground_y - 18 + rng.uniform(-4, 8), rng.uniform(0.88, 1.06), 0.92)

    if "馬" in valid:
        for name in GROUPS["horse"]:
            emit(name, focal_x - near_side * rng.uniform(45, 115), ground_y - 6,
                 rng.uniform(0.9, 1.06), 0.96, rider=(pose == "騎馬"))
        fig_names = [m for m in valid if m in GROUPS["figure"] and pose != "騎馬"]
    else:
        fig_names = [m for m in valid if m in GROUPS["figure"]]
    for name in fig_names:
        emit(name, focal_x - near_side * rng.uniform(35, 105), ground_y - 6,
             rng.uniform(0.92, 1.08), 0.98, pose=pose)

    for i, name in enumerate([m for m in valid if m in GROUPS["still_life"]]):
        emit(name, focal_x - near_side * rng.uniform(65, 150) + i * 62,
             ground_y - 14, rng.uniform(0.88, 1.04), 0.92)

    for name in valid:
        if name in GROUPS["leaves"]:
            emit(name, focal_x + rng.uniform(-50, 50), 180 + rng.uniform(-18, 18),
                 rng.uniform(0.9, 1.08), 0.9)

    # Weather is layered last so snow and rain pass across the ink scene.
    for name in valid:
        if name in GROUPS["weather"]:
            emit(name, 450, 150, rng.uniform(0.9, 1.1), 0.9)

    parts.append("</svg>")
    return "\n      ".join(parts)


LONG_TITLE = 20  # 標題達此字數時縮小字級，避免窄螢幕換成過多行


def title_markup(title):
    """標題末尾的「（四首之一）」包成一段，換行時不從括號中間斷開。"""
    head, mark, tail = title.rpartition("（")
    if head and tail.endswith("）"):
        return '{}<span class="title-part">{}</span>'.format(esc(head), esc(mark + tail))
    return esc(title)


def turn_link(poem, direction):
    """標題左右兩側的上一首／下一首；沒有該首時回傳空字串，標題仍由格線置中。"""
    if poem is None:
        return ""
    name, label = {
        "prev": ("上一首", "← 上一首"),
        "next": ("下一首", "下一首 →"),
    }[direction]
    title = esc(poem["title"])
    title_class = "turn-title ends-paren" if direction == "next" and title.endswith("）") else "turn-title"
    return (
        '      <a class="turn turn-{d}" rel="{d}" href="{pid}.html" '
        'aria-label="{name}：{title}" title="{title}">'
        '<span class="turn-label">{label}</span>'
        '<span class="{title_class}">{title}</span></a>\n'
    ).format(d=direction, pid=esc(safe_id(poem["id"])), name=name, label=label, title=title,
        title_class=title_class)


def render_poem(
    poem, bio, prev_poem, next_poem, scene=None, translation=None, notes=None,
    english=None
):
    pid = safe_id(poem["id"])
    lines = "\n".join(
        '        <p class="poem-line">{line}</p>'.format(line=esc(line))
        for line in poem["lines"]
    )

    scene_svg = render_scene(pid, scene)
    scene_html = ""
    if scene_svg:
        scene_html = (
            '  <figure class="scene">\n'
            '    <div class="scene-frame">\n'
            '      {svg}\n'
            '    </div>\n'
            '  </figure>\n'
        ).format(svg=scene_svg)

    translation_html = ""
    paragraphs = [
        part.strip() for part in str(translation or "").splitlines() if part.strip()
    ]
    if paragraphs:
        translation_html = (
            '  <section class="translation">\n'
            '    <h2>譯文</h2>\n'
            '{paragraphs}\n'
            '  </section>\n'
        ).format(
            paragraphs="\n".join(
                "    <p>{}</p>".format(esc(part)) for part in paragraphs
            )
        )

    bio_html = ""
    if bio:
        bio_html = (
            '  <section class="author-bio">\n'
            '    <h2>作者簡介</h2>\n'
            '    <p>{bio}</p>\n'
            '  </section>\n'
        ).format(bio=esc(bio))

    prev_html = turn_link(prev_poem, "prev")
    next_html = turn_link(next_poem, "next")
    title_class = ' class="is-long"' if len(poem["title"]) >= LONG_TITLE else ""

    url = poem_url(poem)
    title_text = "《{}》原文、白話譯文、英譯與注釋｜{}｜{}".format(
        poem["title"], poem["author"], SITE_NAME
    )
    description = make_description(poem, translation)
    head_lines = [
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
    ]
    head_lines.extend(meta_head_lines(title_text, description, url, "article"))
    if prev_poem is not None:
        head_lines.append(
            '<link rel="prev" href="{}">'.format(esc(poem_url(prev_poem)))
        )
    if next_poem is not None:
        head_lines.append(
            '<link rel="next" href="{}">'.format(esc(poem_url(next_poem)))
        )
    creative_work = {
        "@context": "https://schema.org",
        "@type": "CreativeWork",
        "name": str(poem["title"]),
        "author": {"@type": "Person", "name": str(poem["author"])},
        "genre": str(poem["form"]),
        "inLanguage": "zh-Hant",
        "text": "\n".join(str(line) for line in poem["lines"]),
        "abstract": str(translation or ""),
        "isPartOf": {
            "@type": "Book",
            "name": SITE_NAME,
            "editor": {"@type": "Person", "name": "蘅塘退士"},
            "url": SITE_URL,
        },
        "url": url,
    }
    if english:
        creative_work["workTranslation"] = {
            "@type": "CreativeWork",
            "name": english["title"],
            "inLanguage": "en",
            "translator": {
                "@type": "Person",
                "name": ENGLISH_TRANSLATOR,
                "url": ENGLISH_SITE_URL,
            },
            "license": ENGLISH_LICENSE_URL,
            "isBasedOn": english["source"],
        }
    breadcrumb = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": 1,
                "name": SITE_NAME,
                "item": SITE_URL,
            },
            {
                "@type": "ListItem",
                "position": 2,
                "name": str(poem["form"]),
                "item": SITE_URL + "#view-form",
            },
            {
                "@type": "ListItem",
                "position": 3,
                "name": str(poem["title"]),
                "item": url,
            },
        ],
    }
    head_lines.append(json_ld_script(creative_work))
    head_lines.append(json_ld_script(breadcrumb))
    head_lines.extend(icon_head_lines("../assets/"))
    head_lines.append('<link rel="stylesheet" href="../assets/style.css">')
    head_lines.extend(poem_font_head_lines(pid))
    head_html = "\n".join(head_lines)

    return """\
<!DOCTYPE html>
<html lang="zh-Hant">
<head>
{head_html}
</head>
<body class="poem-page">
<div class="poem-top">
  <a class="page-index" href="../index.html">回目錄</a>
  <header class="poem-head">
    <a class="site-logo" href="../index.html"><img src="../assets/logo-wide.svg" width="333" height="64" alt="唐詩三百首"></a>
    <div class="title-row">
{prev_html}      <h1{title_class}>{title_html}</h1>
{next_html}    </div>
    <p class="meta"><span>{author}</span><span class="dot">·</span><span>{form}</span></p>
  </header>
</div>
<div class="page">
{scene_html}  <section class="poem-scroll" aria-label="詩文">
    <div class="poem-text">
{lines}
    </div>
  </section>
{translation_html}{english_html}{notes_html}{bio_html}</div>
</body>
</html>
""".format(
        head_html=head_html,
        author=esc(poem["author"]),
        form=esc(poem["form"]),
        scene_html=scene_html,
        lines=lines,
        translation_html=translation_html,
        english_html=render_english(english),
        notes_html=render_notes(notes),
        bio_html=bio_html,
        prev_html=prev_html,
        next_html=next_html,
        title_class=title_class,
        title_html=title_markup(poem["title"]),
    )


AI_CRAWLERS = (
    "GPTBot",
    "OAI-SearchBot",
    "ChatGPT-User",
    "ClaudeBot",
    "Claude-User",
    "anthropic-ai",
    "PerplexityBot",
    "Perplexity-User",
    "Google-Extended",
    "Applebot-Extended",
    "CCBot",
    "Bytespider",
    "Amazonbot",
    "meta-externalagent",
    "cohere-ai",
    "DuckAssistBot",
    "YouBot",
)


def render_sitemap(poems):
    urls = [SITE_URL] + [poem_url(poem) for poem in poems]
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for url in urls:
        lines.append("  <url>")
        lines.append("    <loc>{}</loc>".format(esc(url)))
        lines.append("  </url>")
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def render_robots():
    lines = ["User-agent: *", "Allow: /", ""]
    for agent in AI_CRAWLERS:
        lines.extend(["User-agent: " + agent, "Allow: /", ""])
    lines.append("Sitemap: " + SITE_URL + "sitemap.xml")
    return "\n".join(lines) + "\n"


def render_llms_txt(poems):
    by_form = {}
    for poem in poems:
        by_form.setdefault(str(poem["form"]), []).append(poem)
    statement = statement_text(poems)
    lines = [
        "# 唐詩三百首",
        "",
        "> " + statement,
        "",
        "## 網站簡介",
        "",
        "本站是《唐詩三百首》的免費靜態閱讀網站：{}".format(SITE_URL),
        "首頁提供按體裁與按作者兩種書目索引，每首詩各有獨立頁面，",
        "收錄原文、白話譯文、英譯、注釋、作者簡介與體裁。",
        "",
        "## 內容結構",
        "",
        "- 首頁（書目）：{}".format(SITE_URL),
        "- 詩作頁：{}poems/001.html 至 {}poems/{}.html，共 {} 頁。".format(
            SITE_URL, SITE_URL, len(poems), len(poems)
        ),
        "- 網站地圖：{}sitemap.xml".format(SITE_URL),
        "- 爬蟲規範：{}robots.txt".format(SITE_URL),
        "",
        "## 資料來源",
        "",
        "- 原文：Project Gutenberg 電子書 #52323（{}），並參照中文維基文庫（{}）等校改 22 處錯字。".format(
            GUTENBERG_URL, WIKISOURCE_URL
        ),
        "- 白話譯文、注釋與作者簡介：由 AI 輔助撰寫，僅供參考。",
        "- 英譯：" + english_credit_text(),
        "",
        "## 聲明",
        "",
        statement,
        "",
        "## 詩作一覽（依體裁）",
        "",
    ]
    for form, items in by_form.items():
        lines.append("### {}（{} 首）".format(form, len(items)))
        lines.append("")
        for poem in items:
            lines.append(
                "- [{}]({}) — {}".format(poem["title"], poem_url(poem), poem["author"])
            )
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_404():
    css_href = SITE_PATH + "assets/style.css"
    return """\
<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>找不到頁面｜{site_name}</title>
<meta name="robots" content="noindex">
{icon_links}
<link rel="stylesheet" href="{css_href}">
</head>
<body class="poem-page">
<div class="page">
  <header class="poem-head">
    <a class="site-logo" href="{site_path}"><img src="{site_path}assets/logo-wide.svg" width="333" height="64" alt="{site_name}"></a>
    <h1>找不到此頁</h1>
    <p class="meta">此頁不存在，或網址已經更動。</p>
  </header>
  <nav class="poem-nav" aria-label="頁面導覽">
    <a class="nav-index" href="{home}">回首頁</a>
  </nav>
</div>
</body>
</html>
""".format(
        site_name=esc(SITE_NAME),
        css_href=esc(css_href),
        site_path=esc(SITE_PATH),
        icon_links="\n".join(icon_head_lines(esc(SITE_PATH) + "assets/")),
        home=esc(SITE_URL),
    )


def render_readme(poems):
    author_count = len({str(poem["author"]) for poem in poems})
    statement = statement_text(poems)
    return """\
# 唐詩三百首

《唐詩三百首》免費線上閱讀網站，收錄 {poem_count} 首詩作與 {author_count} 位作者，每首詩一頁，附原文、白話譯文、英譯、注釋、作者簡介與體裁。

## 線上網址

{site_url}

## 內容

- 首頁：按體裁與按作者兩種書目索引，並有「關於本站」說明。
- 詩作頁：每首一頁，含原文、白話譯文、英譯、注釋、作者簡介與體裁，以及上一首／下一首導覽。
- 站點檔案：sitemap.xml、robots.txt、llms.txt、404.html。

## 重建

本專案為純靜態網站，所有頁面與站點檔案（index.html、poems/、assets/style.css、sitemap.xml、robots.txt、llms.txt、.nojekyll、404.html、README.md）皆由 build.py 產生，只使用 Python 標準函式庫：

    python build.py

詩文內文的字型檔（assets/fonts/，每首一檔）由 make_fonts.py 另外產生；詩文改字後須先重跑它，所需套件與字型下載網址見該檔開頭。

## 資料來源

- 原文：Project Gutenberg 電子書 #52323（{gutenberg}）
- 校改參考：中文維基文庫（{wikisource}）
- 白話譯文、注釋與作者簡介：由 AI 輔助撰寫，僅供參考
- 英譯：{english_credit}

## 聲明

{statement}

詩文內文字型：全字庫正楷體（數位發展部，CNS11643 中文標準交換碼全字庫網站，https://www.cns11643.gov.tw），採 SIL Open Font License 1.1 授權，擷取用字並轉檔；聲明與授權全文見 assets/fonts/OFL.txt。
""".format(
        poem_count=len(poems),
        author_count=author_count,
        site_url=SITE_URL,
        gutenberg=GUTENBERG_URL,
        wikisource=WIKISOURCE_URL,
        english_credit=english_credit_text(),
        statement=statement,
    )


def main():
    with DATA_FILE.open("r", encoding="utf-8") as handle:
        data = json.load(handle)

    poems = data["poems"]
    check_poem_fonts(poems)
    with AUTHORS_FILE.open("r", encoding="utf-8") as handle:
        authors_data = json.load(handle)
    bios = {str(a["name"]): str(a["bio"]) for a in authors_data["authors"]}
    if SCENES_FILE.exists():
        with SCENES_FILE.open("r", encoding="utf-8") as handle:
            scenes = json.load(handle)
        if not isinstance(scenes, dict):
            scenes = {}
    else:
        scenes = {}
    translations = load_translations()
    notes = load_notes()
    english = load_english()

    write_text(ROOT / "assets" / "style.css", CSS)
    write_text(ROOT / "index.html", render_index(poems))

    for index, poem in enumerate(poems):
        pid = safe_id(poem["id"])
        prev_poem = poems[index - 1] if index > 0 else None
        next_poem = poems[index + 1] if index + 1 < len(poems) else None
        content = render_poem(
            poem,
            bios.get(str(poem["author"]), ""),
            prev_poem,
            next_poem,
            scenes.get(pid),
            translations.get(pid),
            notes.get(pid),
            english.get(pid),
        )
        write_text(ROOT / "poems" / (pid + ".html"), content)

    write_text(ROOT / "sitemap.xml", render_sitemap(poems))
    write_text(ROOT / "robots.txt", render_robots())
    write_text(ROOT / "llms.txt", render_llms_txt(poems))
    write_text(ROOT / ".nojekyll", "")
    write_text(ROOT / "404.html", render_404())
    write_text(ROOT / "README.md", render_readme(poems))


if __name__ == "__main__":
    main()
