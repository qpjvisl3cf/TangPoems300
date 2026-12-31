#!/usr/bin/env python3
"""
Fetch Chinese Wikisource pages for 《唐詩三百首》, linked standalone poem pages,
and 《全唐詩》 pages for verification against data/poems.json.

Polite MediaWiki API usage:
- Standard tool User-Agent, no browser spoofing, no personal data.
- Batched API queries (25 titles per request) with sleep interval.
- Stops immediately if blocked (403/429/CAPTCHA).
- Caches results in data/review/wikisource/pages.json.
"""

import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[2]
POEMS_JSON = ROOT / "data" / "poems.json"
OUT_DIR = ROOT / "data" / "review" / "wikisource"
PAGES_CACHE = OUT_DIR / "pages.json"
SUMMARY_OUT = OUT_DIR / "fetch_summary.json"
S2T_MAP_OUT = OUT_DIR / "mw_s2t_map.json"

API_URL = "https://zh.wikisource.org/w/api.php"
USER_AGENT = "TangPoems300TypoAudit/1.0 (https://zh.wikisource.org/; Python-urllib)"
REQUEST_DELAY = 0.5  # seconds between API requests
BATCH_SIZE = 25

SKIP_NAMESPACES = (
    "Author:", "作者:", "Category:", "分類:", "分类:", "File:", "Image:", "圖像:", "图像:",
    "Template:", "模板:", "Help:", "幫助:", "帮助:", "Wikisource:", "維基文庫:", "维基文库:",
    "Portal:", "Special:", "特殊:", "Index:", "索引:", "Page:", "頁面:", "页面:",
    "User:", "用戶:", "用户:", "Talk:", "討論:", "讨论:", "Module:", "模組:", "模块:",
    "MediaWiki:", "Translations:", "翻譯:", "翻译:", "s:", "w:", "zh:", "en:", "ja:",
    "wikipedia:", "wiktionary:", "commons:",
)

CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")

request_count = 0


class BlockedError(RuntimeError):
    pass


def api_request(params, post=False):
    """Perform a polite MediaWiki API request."""
    global request_count
    if request_count > 0:
        time.sleep(REQUEST_DELAY)
    request_count += 1

    base_params = {"format": "json", "formatversion": "2"}
    base_params.update(params)

    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    }

    if post:
        data = urllib.parse.urlencode(base_params).encode("utf-8")
        req = urllib.request.Request(API_URL, data=data, headers=headers, method="POST")
    else:
        qs = urllib.parse.urlencode(base_params)
        req = urllib.request.Request(f"{API_URL}?{qs}", headers=headers, method="GET")

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        if e.code in (403, 429):
            raise BlockedError(f"HTTP {e.code} from Wikisource API: {e.reason}")
        raise
    except urllib.error.URLError as e:
        raise RuntimeError(f"Network error contacting Wikisource API: {e}")

    lower_head = raw[:500].lower()
    if "captcha" in lower_head or "<html" in lower_head:
        raise BlockedError("Unexpected HTML or CAPTCHA response from Wikisource API")

    data = json.loads(raw)
    if "error" in data:
        code = data["error"].get("code", "")
        if code in ("ratelimited", "readapidenied", "blocked"):
            raise BlockedError(f"MediaWiki API error: {data['error']}")
    return data


def get_allpages(prefix):
    """List all pages in main namespace starting with prefix."""
    titles = []
    params = {
        "action": "query",
        "list": "allpages",
        "apprefix": prefix,
        "apnamespace": "0",
        "aplimit": "max",
    }
    while True:
        data = api_request(params)
        for p in data.get("query", {}).get("allpages", []):
            titles.append(p["title"])
        cont = data.get("continue")
        if not cont:
            break
        params.update(cont)
    return titles


def fetch_pages_batch(titles, pages_store, source_group="other"):
    """Fetch wikitext for titles not yet in pages_store. Follows redirects."""
    to_fetch = []
    seen = set()
    for t in titles:
        t = t.strip().replace("_", " ")
        if not t or t in seen:
            continue
        if any(t.lower().startswith(ns.lower()) for ns in SKIP_NAMESPACES):
            continue
        # Skip if already fetched (either directly or as redirect alias)
        if t in pages_store:
            continue
        seen.add(t)
        to_fetch.append(t)

    fetched_titles = []
    for i in range(0, len(to_fetch), BATCH_SIZE):
        chunk = to_fetch[i : i + BATCH_SIZE]
        data = api_request({
            "action": "query",
            "titles": "|".join(chunk),
            "prop": "revisions",
            "rvprop": "content|ids",
            "rvslots": "main",
            "redirects": "1",
        })
        q = data.get("query", {})
        norm_map = {n["from"]: n["to"] for n in q.get("normalized", [])}
        redir_map = {r["from"]: r["to"] for r in q.get("redirects", [])}

        # Map original requested title -> final canonical title
        rev_aliases = {}
        for orig in chunk:
            cur = norm_map.get(orig, orig)
            visited = set()
            while cur in redir_map and cur not in visited:
                visited.add(cur)
                cur = redir_map[cur]
            if cur != orig:
                rev_aliases.setdefault(cur, []).append(orig)

        for p in q.get("pages", []):
            title = p.get("title", "")
            if not title:
                continue
            if p.get("missing"):
                pages_store[title] = {
                    "title": title,
                    "missing": True,
                    "source_group": source_group,
                }
                continue
            revs = p.get("revisions", [])
            wikitext = ""
            revid = None
            if revs:
                revid = revs[0].get("revid")
                slots = revs[0].get("slots", {})
                if "main" in slots:
                    wikitext = slots["main"].get("content", "")
                else:
                    wikitext = revs[0].get("content", "")

            url = "https://zh.wikisource.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"))
            entry = {
                "title": title,
                "url": url,
                "revid": revid,
                "source_group": source_group,
                "aliases": sorted(set(rev_aliases.get(title, []))),
                "wikitext": wikitext,
            }
            if title in pages_store and not pages_store[title].get("missing"):
                # Merge aliases
                old_aliases = set(pages_store[title].get("aliases", []))
                entry["aliases"] = sorted(old_aliases | set(entry["aliases"]))
            pages_store[title] = entry
            fetched_titles.append(title)

            # Also record redirect aliases pointing to canonical title
            for alias in entry["aliases"]:
                if alias not in pages_store:
                    pages_store[alias] = {"redirect_to": title}

    return fetched_titles


def extract_links_and_transclusions(wikitext, base_title=""):
    """Extract wikilinks and transcluded pages from wikitext."""
    targets = []
    # Wikilinks [[Target|Label]] or [[Target]]
    for m in re.finditer(r"\[\[([^\[\]|#]+)(?:#[^\[\]|]*)?(?:\|[^\[\]]*)?\]\]", wikitext):
        t = m.group(1).strip()
        if not t:
            continue
        if t.startswith("/"):
            t = base_title + t
        elif t.startswith("../"):
            parent = base_title.rsplit("/", 1)[0] if "/" in base_title else ""
            t = (parent + "/" + t[3:]) if parent else t[3:]
        targets.append(t)

    # Transclusions {{:Page}} or {{:Page|...}}
    for m in re.finditer(r"\{\{:([^{}|#]+)(?:#[^{}|]*)?(?:\|[^{}]*)?\}\}", wikitext):
        t = m.group(1).strip()
        if t:
            targets.append(t)

    # Labeled Section Transclusion {{#lst:Page|sec}} / {{#lsth:Page|sec}} / {{#section:Page|sec}}
    for m in re.finditer(r"\{\{#(?:lst|lsth|lstx|section|section-h):([^{}|]+)\|", wikitext, re.IGNORECASE):
        t = m.group(1).strip()
        if t:
            targets.append(t)

    # Subpage transclusion {{/Subpage}}
    for m in re.finditer(r"\{\{(/[^|{}]+)(?:\|[^{}]*)?\}\}", wikitext):
        t = base_title + m.group(1).strip()
        targets.append(t)

    # Clean and deduplicate
    out = []
    seen = set()
    for t in targets:
        t = t.lstrip(":").replace("_", " ").strip()
        if not t or t in seen:
            continue
        if any(t.lower().startswith(ns.lower()) for ns in SKIP_NAMESPACES):
            continue
        seen.add(t)
        out.append(t)
    return out


def strip_wikitext_for_matching(text):
    """Quick wikitext cleaner for n-gram poem matching."""
    # Remove HTML comments
    s = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    # Remove <ref>...</ref> and self-closing <ref .../>
    s = re.sub(r"<ref[^>]*>.*?</ref>", "", s, flags=re.S | re.I)
    s = re.sub(r"<ref[^>]*/>", "", s, flags=re.I)
    # Remove {{header ...}} and other templates (non-nested heuristic, iterative)
    # Keep display text of [[a|b]] -> b, [[a]] -> a
    s = re.sub(r"\[\[[^\[\]|]+\|([^\[\]]+)\]\]", r"\1", s)
    s = re.sub(r"\[\[([^\[\]]+)\]\]", r"\1", s)
    # Handle MediaWiki -{...}- conversion tags lightly: keep content
    s = re.sub(r"-\{([^}]*)\}-", r"\1", s)
    # Remove simple templates that are metadata/annotations
    for _ in range(3):
        s = re.sub(r"\{\{[^{}]*\}\}", "", s)
    # Remove HTML tags
    s = re.sub(r"<[^>]+>", "", s)
    return "".join(CJK_RE.findall(s))


def get_ngrams(cjk_str, n=3):
    if len(cjk_str) < n:
        return {cjk_str} if cjk_str else set()
    return {cjk_str[i : i + n] for i in range(len(cjk_str) - n + 1)}


def build_mw_s2t_map(chars):
    """Use MediaWiki's own parse API (variant=zh-hant) once to build a char-level S->T map."""
    chars = sorted(set(chars))
    if not chars:
        return {}
    mapping = {}
    # Chunk into ~1500 chars per call so URL/POST stays tiny
    chunk_size = 1500
    for i in range(0, len(chars), chunk_size):
        chunk = chars[i : i + chunk_size]
        payload = "\n".join(f"X{idx}X{ch}Y" for idx, ch in enumerate(chunk))
        data = api_request({
            "action": "parse",
            "text": payload,
            "contentmodel": "wikitext",
            "variant": "zh-hant",
            "prop": "text",
            "disablelimitreport": "1",
            "disableeditsection": "1",
        }, post=True)
        html = data.get("parse", {}).get("text", "")
        for m in re.finditer(r"X(\d+)X(.)Y", html):
            idx = int(m.group(1))
            conv = m.group(2)
            orig = chunk[idx]
            if orig != conv:
                mapping[orig] = conv
    return mapping


def search_wikisource(query, limit=6):
    """Run MediaWiki search API and return list of page titles."""
    data = api_request({
        "action": "query",
        "list": "search",
        "srsearch": query,
        "srnamespace": "0",
        "srlimit": str(limit),
    })
    return [item["title"] for item in data.get("query", {}).get("search", [])]


def base_title(title):
    """Strip parenthetical suffixes like （四首之一）."""
    t = re.sub(r"[（(][^）)]*[）)]", "", title).strip()
    return t or title


def is_disambig(wikitext):
    if re.search(r"\{\{\s*(?:disambig|dab|消歧義|消歧义|同名|同題|同题)", wikitext, re.I):
        return True
    cjk = strip_wikitext_for_matching(wikitext)
    if len(cjk) < 60 and len(re.findall(r"\[\[", wikitext)) >= 2:
        return True
    return False


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    with open(POEMS_JSON, "r", encoding="utf-8") as f:
        poems = json.load(f)["poems"]
    print(f"Loaded {len(poems)} poems from {POEMS_JSON}")

    if PAGES_CACHE.exists():
        with open(PAGES_CACHE, "r", encoding="utf-8") as f:
            pages = json.load(f)
        print(f"Loaded {len(pages)} cached entries from {PAGES_CACHE}")
    else:
        pages = {}

    def save_cache():
        with open(PAGES_CACHE, "w", encoding="utf-8") as f:
            json.dump(pages, f, ensure_ascii=False, indent=2)

    try:
        # Step 1: Discover and fetch 唐詩三百首 and all its subpages
        print("Step 1: Discovering 唐詩三百首 pages...")
        anthology_titles = ["唐詩三百首"] + get_allpages("唐詩三百首")
        # Also check simplified prefix just in case
        anthology_titles += get_allpages("唐诗三百首")
        anthology_titles = sorted(set(anthology_titles))
        print(f"Found {len(anthology_titles)} anthology titles: {anthology_titles[:15]}{'...' if len(anthology_titles) > 15 else ''}")

        fetch_pages_batch(anthology_titles, pages, source_group="anthology")
        save_cache()

        # Step 2: Extract links & transclusions from anthology pages
        print("Step 2: Extracting links & transclusions from anthology pages...")
        linked_titles = []
        for t in anthology_titles:
            entry = pages.get(t, {})
            if "redirect_to" in entry:
                entry = pages.get(entry["redirect_to"], {})
            wt = entry.get("wikitext", "")
            if wt:
                linked_titles.extend(extract_links_and_transclusions(wt, entry.get("title", t)))
        linked_titles = sorted(set(linked_titles))
        print(f"Found {len(linked_titles)} linked/transcluded targets from anthology pages")

        fetch_pages_batch(linked_titles, pages, source_group="standalone")
        save_cache()

        # Step 2b: Follow disambiguation pages and transclusions 1 hop
        print("Step 2b: Following disambiguation pages and transclusions...")
        extra_targets = []
        for t, entry in list(pages.items()):
            if not isinstance(entry, dict) or "wikitext" not in entry:
                continue
            wt = entry["wikitext"]
            # Always follow explicit transclusions
            for m in re.finditer(r"\{\{:([^{}|#]+)(?:#[^{}|]*)?(?:\|[^{}]*)?\}\}", wt):
                extra_targets.append(m.group(1).strip())
            for m in re.finditer(r"\{\{#(?:lst|lsth|lstx|section|section-h):([^{}|]+)\|", wt, re.I):
                extra_targets.append(m.group(1).strip())
            for m in re.finditer(r"\{\{(/[^|{}]+)(?:\|[^{}]*)?\}\}", wt):
                extra_targets.append(entry["title"] + m.group(1).strip())
            if is_disambig(wt):
                extra_targets.extend(extract_links_and_transclusions(wt, entry["title"]))
        extra_targets = [t for t in sorted(set(extra_targets)) if t not in pages]
        print(f"Found {len(extra_targets)} extra targets from disambig/transclusions")
        if extra_targets:
            fetch_pages_batch(extra_targets[:300], pages, source_group="standalone")
            save_cache()

        # Step 3: Build char-level S->T map for matching
        print("Step 3: Building MediaWiki S->T map for fetched pages...")
        all_cjk = set()
        for entry in pages.values():
            if isinstance(entry, dict) and "wikitext" in entry:
                all_cjk.update(CJK_RE.findall(entry["wikitext"]))
        s2t = build_mw_s2t_map(all_cjk)
        with open(S2T_MAP_OUT, "w", encoding="utf-8") as f:
            json.dump(s2t, f, ensure_ascii=False, indent=2)
        print(f"Built S->T map with {len(s2t)} character mappings")

        def to_hant(s):
            return "".join(s2t.get(c, c) for c in s)

        # Index fetched pages into anthology / standalone / quantangshi
        anth_texts = {}
        stand_texts = {}
        qts_texts = {}
        for title, entry in pages.items():
            if not isinstance(entry, dict) or "wikitext" not in entry:
                continue
            clean = to_hant(strip_wikitext_for_matching(entry["wikitext"]))
            if not clean:
                continue
            if title.startswith("唐詩三百首") or title.startswith("唐诗三百首"):
                anth_texts[title] = clean
            elif title.startswith("全唐詩") or title.startswith("全唐诗"):
                qts_texts[title] = clean
            else:
                stand_texts[title] = clean

        print(f"Indexed texts: {len(anth_texts)} anthology, {len(stand_texts)} standalone, {len(qts_texts)} 全唐詩")

        def find_best_match(poem, corpus_dict):
            poem_cjk = "".join(CJK_RE.findall("".join(poem["lines"])))
            ngrams = get_ngrams(poem_cjk, 3)
            if not ngrams:
                return None, 0.0, False
            # Fast check: exact substring of whole poem
            best_title = None
            best_score = 0.0
            exact_all = False
            poem_lines_cjk = ["".join(CJK_RE.findall(ln)) for ln in poem["lines"] if CJK_RE.findall(ln)]

            for t, txt in corpus_dict.items():
                # Quick pre-filter: check at least one of first 3 lines' 3-char slice
                hits = sum(1 for ng in ngrams if ng in txt)
                score = hits / len(ngrams)
                if score > best_score:
                    best_score = score
                    best_title = t
                    if score >= 0.99:
                        # Check if every line appears verbatim
                        exact_all = all(lc in txt for lc in poem_lines_cjk)
            if best_score >= 0.35:
                if best_title and not exact_all:
                    txt = corpus_dict[best_title]
                    exact_all = all(lc in txt for lc in poem_lines_cjk)
                return best_title, best_score, exact_all
            return None, best_score, False

        # Check all 320 poems against what we already have
        poem_matches = []
        initial_stats = {"anth_hit": 0, "stand_hit": 0, "anth_exact": 0, "stand_exact": 0, "has_diff": 0}
        for p in poems:
            a_t, a_s, a_ex = find_best_match(p, anth_texts)
            s_t, s_s, s_ex = find_best_match(p, stand_texts)
            if a_t:
                initial_stats["anth_hit"] += 1
                if a_ex:
                    initial_stats["anth_exact"] += 1
            if s_t:
                initial_stats["stand_hit"] += 1
                if s_ex:
                    initial_stats["stand_exact"] += 1
            if (a_t and not a_ex) or (s_t and not s_ex):
                initial_stats["has_diff"] += 1
            poem_matches.append((p, a_t, a_ex, s_t, s_ex))

        anth_has_inline_text = initial_stats["anth_hit"] >= 10
        need_search = []
        for (p, a_t, a_ex, s_t, s_ex) in poem_matches:
            missing_stand = not s_t
            missing_anth = anth_has_inline_text and (not a_t)
            has_diff = (a_t and not a_ex) or (s_t and not s_ex)
            if missing_stand or missing_anth or has_diff:
                need_search.append((p, a_t, a_ex, s_t, s_ex, missing_stand, missing_anth, has_diff))

        print(f"Initial match stats: {initial_stats}; anth_has_inline_text={anth_has_inline_text}; poems needing search/QTS check: {len(need_search)}")

        # Step 4: Targeted search for missing witnesses & 全唐詩 verification
        discovered_stand = set()
        discovered_qts = set()
        discovered_anth = set()

        for idx, (p, a_t, a_ex, s_t, s_ex, missing_stand, missing_anth, has_diff) in enumerate(need_search):
            bt = base_title(p["title"])
            author = p["author"]
            lines_cjk = ["".join(CJK_RE.findall(ln)) for ln in p["lines"] if CJK_RE.findall(ln)]

            # If missing standalone (or missing anthology when anthology has inline text), search by title + author
            if missing_stand or missing_anth:
                q1 = f"{bt} {author}"
                res = search_wikisource(q1, limit=8)
                for r in res:
                    if r.startswith("唐詩三百首") or r.startswith("唐诗三百首"):
                        discovered_anth.add(r)
                    elif r.startswith("全唐詩") or r.startswith("全唐诗"):
                        discovered_qts.add(r)
                    else:
                        discovered_stand.add(r)
                # If no standalone hit, also search using first two lines (unquoted so 1 typo won't break it)
                if not any((not r.startswith("全唐詩") and not r.startswith("全唐诗") and not r.startswith("唐詩三百首")) for r in res) and len(lines_cjk) >= 2:
                    q2 = f"{lines_cjk[0]} {lines_cjk[1]}"
                    res2 = search_wikisource(q2, limit=6)
                    for r in res2:
                        if r.startswith("唐詩三百首") or r.startswith("唐诗三百首"):
                            discovered_anth.add(r)
                        elif r.startswith("全唐詩") or r.startswith("全唐诗"):
                            discovered_qts.add(r)
                        else:
                            discovered_stand.add(r)

            # Also search 全唐詩 for any poem with a diff OR missing standalone
            if has_diff or missing_stand:
                line_sample = " ".join(lines_cjk[:2]) if len(lines_cjk) >= 2 else (lines_cjk[0] if lines_cjk else bt)
                q_qts = f"prefix:全唐詩/ {line_sample}"
                res_qts = search_wikisource(q_qts, limit=4)
                if not res_qts:
                    res_qts = search_wikisource(f"prefix:全唐詩/ {bt} {author}", limit=4)
                for r in res_qts:
                    discovered_qts.add(r)

            if (idx + 1) % 25 == 0:
                print(f"  Searched {idx + 1}/{len(need_search)} poems (requests so far: {request_count})")

        print(f"Discovered via search: {len(discovered_anth)} anthology, {len(discovered_stand)} standalone, {len(discovered_qts)} 全唐詩")

        if discovered_anth:
            fetch_pages_batch(sorted(discovered_anth), pages, source_group="anthology")
        if discovered_stand:
            fetch_pages_batch(sorted(discovered_stand), pages, source_group="standalone")
        if discovered_qts:
            fetch_pages_batch(sorted(discovered_qts), pages, source_group="quantangshi")
        save_cache()

        # Refresh S->T map with any new characters
        new_cjk = set()
        for entry in pages.values():
            if isinstance(entry, dict) and "wikitext" in entry:
                new_cjk.update(CJK_RE.findall(entry["wikitext"]))
        missing_chars = new_cjk - all_cjk
        if missing_chars:
            s2t.update(build_mw_s2t_map(missing_chars))
            with open(S2T_MAP_OUT, "w", encoding="utf-8") as f:
                json.dump(s2t, f, ensure_ascii=False, indent=2)

        # Final match summary
        anth_texts, stand_texts, qts_texts = {}, {}, {}
        for title, entry in pages.items():
            if not isinstance(entry, dict) or "wikitext" not in entry:
                continue
            clean = to_hant(strip_wikitext_for_matching(entry["wikitext"]))
            if not clean:
                continue
            if title.startswith("唐詩三百首") or title.startswith("唐诗三百首"):
                anth_texts[title] = clean
            elif title.startswith("全唐詩") or title.startswith("全唐诗"):
                qts_texts[title] = clean
            else:
                stand_texts[title] = clean

        summary_items = []
        counts = {"total": len(poems), "anth_matched": 0, "stand_matched": 0, "qts_matched": 0, "any_matched": 0, "unmatched": 0}
        for p in poems:
            a_t, a_s, a_ex = find_best_match(p, anth_texts)
            s_t, s_s, s_ex = find_best_match(p, stand_texts)
            q_t, q_s, q_ex = find_best_match(p, qts_texts)
            if a_t:
                counts["anth_matched"] += 1
            if s_t:
                counts["stand_matched"] += 1
            if q_t:
                counts["qts_matched"] += 1
            if a_t or s_t or q_t:
                counts["any_matched"] += 1
            else:
                counts["unmatched"] += 1
            summary_items.append({
                "id": p["id"],
                "title": p["title"],
                "author": p["author"],
                "anthology": {"title": a_t, "score": round(a_s, 3), "exact": a_ex} if a_t else None,
                "standalone": {"title": s_t, "score": round(s_s, 3), "exact": s_ex} if s_t else None,
                "quantangshi": {"title": q_t, "score": round(q_s, 3), "exact": q_ex} if q_t else None,
            })

        summary = {
            "total_api_requests": request_count,
            "total_pages_cached": len(pages),
            "counts": counts,
            "poems": summary_items,
        }
        with open(SUMMARY_OUT, "w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)

        print("DONE!")
        print(json.dumps(counts, ensure_ascii=False, indent=2))
        print(f"Total API requests: {request_count}")
        print(f"Saved pages to {PAGES_CACHE} and summary to {SUMMARY_OUT}")

    except BlockedError as e:
        save_cache()
        print(f"BLOCKED BY WIKISOURCE: {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
