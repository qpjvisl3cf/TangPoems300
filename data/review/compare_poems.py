#!/usr/bin/env python3
"""
Clean, accurate comparison of all 320 poems in data/poems.json against:
1. The exact Wikisource pages linked from https://zh.wikisource.org/wiki/唐詩三百首
2. Wikisource 《全唐詩》 pages (from standalone header links + targeted intitle:全唐詩 search)

Properly handles Wikisource templates: {{另}}, {{另2}}, {{另繁}}, {{別}}/{{别}}, {{ul}}, {{SKchar}}, etc.
Outputs:
- data/review/diff_candidates.json
- data/review/diff_candidates.md
- data/review/qts_extra_diffs.md     (diffs where standalone matched ours 100% but 全唐詩 differs!)
- data/review/ignored_variants.json
- data/review/alignment_audit.json
"""

import difflib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[2]
POEMS_JSON = ROOT / "data" / "poems.json"
WS_DIR = ROOT / "data" / "review" / "wikisource"
PAGES_CACHE = WS_DIR / "pages.json"
S2T_MAP_IN = WS_DIR / "mw_s2t_map.json"

DIFF_JSON_OUT = ROOT / "data" / "review" / "diff_candidates.json"
DIFF_MD_OUT = ROOT / "data" / "review" / "diff_candidates.md"
QTS_EXTRA_OUT = ROOT / "data" / "review" / "qts_extra_diffs.md"
IGNORED_OUT = ROOT / "data" / "review" / "ignored_variants.json"
AUDIT_OUT = ROOT / "data" / "review" / "alignment_audit.json"

API_URL = "https://zh.wikisource.org/w/api.php"
USER_AGENT = "TangPoems300TypoAudit/1.0 (https://zh.wikisource.org/; Python-urllib)"
REQUEST_DELAY = 0.45
BATCH_SIZE = 25

CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")

# Strictly pure orthographic/glyph variants (異體字).
# Every filtered occurrence is logged to ignored_variants.json for full audit.
ORTHO_GROUPS = [
    "台臺", "裡裏", "回迴廻", "為爲", "峰峯", "群羣", "煙烟", "窗牕窓窻",
    "溪谿", "游遊", "歎嘆", "暖煖", "著着", "攜携擕", "妝粧", "豔艷艶",
    "卻却", "閒閑", "汙污", "沉沈", "跡迹蹟", "蹤踪", "衛衞", "啟啓",
    "臥卧", "敘敍叙", "脈脉", "腳脚", "館舘", "雞鷄", "鵝鵞", "岳嶽",
    "巖岩巗", "岡崗", "柏栢", "憐怜", "憑凭", "遍徧", "暗闇", "雁鴈",
    "床牀", "涼凉", "淨净", "況况", "決决", "減减", "別别", "鉤鈎",
    "匆怱", "並并竝幷", "真眞", "眾衆", "內内", "戶户戸", "教敎", "既旣",
    "晚晩", "黃黄", "青靑", "黑黒", "吊弔", "唇脣", "夠够", "妒妬",
    "妍姸", "娘孃", "壺壷", "寶寳珤", "島嶋", "強强", "徑逕", "悅悦恱",
    "恆恒", "恥耻", "拋抛", "拔抜", "抬擡", "杯盃桮", "柳栁", "棄弃",
    "罇樽", "歌謌", "步歩", "歲歳嵗", "每毎", "涉渉", "淚泪", "湧涌",
    "濕溼", "燈灯", "照炤", "猿猨", "瑤瑶", "琴琹", "瓶甁缾", "疊叠",
    "疏疎踈", "雙双", "雜雑", "雕彫", "鞍鞌", "飜翻", "飲飮", "虯虬",
    "羗羌", "繡綉", "線綫", "綿緜", "臙胭", "草艸", "蘇蘓", "顏顔",
    "荊荆", "搖摇", "滾滚", "袞衮", "棲栖", "掛挂", "虛虚虗", "羨羡",
    "鬂鬢髩", "髯髥", "慼戚", "酤沽", "覩睹", "嬾懶", "慙慚", "於于",
    "箾簫", "羃冪", "繐穗", "臯皋", "艢檣", "蔾藜", "藴蘊", "褭嫋嬝",
    "覊羈", "觧解", "譛譖", "蹔暫", "逈迥", "醻酬", "閇閉", "隂陰",
    "隤頹", "雝雍", "霣隕", "靣面", "鞱韜", "顦憔", "颷飆", "駞駝",
    "騮驑", "驩歡讙", "鬬鬥闘", "鳧鳬", "鵶鴉", "鸎鶯", "麄粗麤", "麪麵",
    "黙默", "鼔鼓", "齊斉", "齒歯", "龜亀", "龍竜", "朢望", "槩概",
    "欵款", "殽肴", "泝溯", "洿污", "涖蒞", "灔灩", "瓌瑰", "畧略",
    "稺稚", "竚佇", "笾籩", "翺翱", "胷胸", "芲花", "荅答", "莾莽",
    "衘銜", "袌抱", "裠裙", "豋登", "賷賫", "輙輒", "轝輿", "釰劍劎劒",
    "銕鐵", "鍳鑒鑑", "鑪爐", "饍膳", "凢凡", "勌倦", "匊掬", "卛率",
    "厯歷", "叅參", "呑吞", "呌叫", "唫吟", "嗁啼", "圅函", "垕厚",
    "埀垂", "堦階", "塐塑", "壄野", "夣夢", "奩匳", "姧姦", "媿愧",
    "孅纖", "宼寇", "峩峨", "帋紙", "庻庶", "廵巡", "彂發", "徃往",
    "恠怪", "悮誤", "惪德", "愙恪", "抅拘", "挐拿", "捄救", "揑捏",
    "撡操", "昬昏", "柹柿", "棊棋碁", "椶棕", "樷叢", "歗嘯",
    # Additional clearly orthographic variants observed in our first pass:
    "絕絶", "慎愼", "牆墻", "鄰隣", "嘗甞", "幾㡬", "隱隠", "高髙",
    "倏倐", "髮髪", "懷懐", "涵㴠", "楫檝", "灶竈", "鱠膾", "埽掃",
    "筯箸", "嶢嶤", "隄堤", "袴褲", "翫玩", "祇祗秪", "旆斾", "繞遶",
    "鍼針", "絃弦", "棹櫂", "汎泛", "歛斂", "痾疴", "卹恤", "趂趁",
    "宇㝢", "昇升", "鎗槍", "沾霑", "歧岐", "珮佩", "邱丘", "帷幃",
    "蟆蟇", "翦剪", "誇夸", "滿满", "紗纱", "蛾娥", "鼙鞞", "瀰彌",
    "美羙",
]

_parent = {}
def _find(x):
    while _parent.get(x, x) != x:
        _parent[x] = _parent.get(_parent[x], _parent[x])
        x = _parent[x]
    return x

def _union(a, b):
    ra, rb = _find(a), _find(b)
    if ra != rb:
        _parent[rb] = ra

for grp in ORTHO_GROUPS:
    if len(grp) >= 2:
        for ch in grp[1:]:
            _union(grp[0], ch)

AMBIGUOUS_S2T = set("云干发复余里钟后松台卷采须尽游占舍折胜冲丑咸谷历郁范蒙几别面系准斗")


def canonical_char(ch, s2t):
    t = s2t.get(ch, ch) if ch not in AMBIGUOUS_S2T else ch
    return _find(t)


def is_ortho_equivalent(a, b, s2t):
    if a == b:
        return True
    if _find(a) == _find(b):
        return True
    return canonical_char(a, s2t) == canonical_char(b, s2t)


request_count = 0
def api_request(params):
    global request_count
    if request_count > 0:
        time.sleep(REQUEST_DELAY)
    request_count += 1
    base = {"format": "json", "formatversion": "2"}
    base.update(params)
    qs = urllib.parse.urlencode(base)
    req = urllib.request.Request(
        f"{API_URL}?{qs}",
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read().decode("utf-8")
    if "captcha" in raw[:500].lower() or "<html" in raw[:500].lower():
        raise RuntimeError("Blocked/CAPTCHA by Wikisource API")
    return json.loads(raw)


def search_qts(query, limit=4):
    data = api_request({
        "action": "query",
        "list": "search",
        "srsearch": f"{query} prefix:全唐詩/",
        "srnamespace": "0",
        "srlimit": str(limit),
    })
    return [item["title"] for item in data.get("query", {}).get("search", [])]


def fetch_pages_batch(titles, pages, source_group="quantangshi"):
    to_fetch = [t for t in sorted(set(titles)) if t and t not in pages]
    if not to_fetch:
        return 0
    print(f"Fetching {len(to_fetch)} pages in {(len(to_fetch)+BATCH_SIZE-1)//BATCH_SIZE} batch(es)...")
    fetched = 0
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
        rev_aliases = {}
        for orig in chunk:
            cur = norm_map.get(orig, orig)
            seen = set()
            while cur in redir_map and cur not in seen:
                seen.add(cur)
                cur = redir_map[cur]
            if cur != orig:
                rev_aliases.setdefault(cur, []).append(orig)
        for p in q.get("pages", []):
            title = p.get("title", "")
            if not title:
                continue
            if p.get("missing"):
                pages[title] = {"title": title, "missing": True, "source_group": source_group}
                continue
            revs = p.get("revisions", [])
            wt = ""
            revid = None
            if revs:
                revid = revs[0].get("revid")
                slots = revs[0].get("slots", {})
                wt = slots["main"].get("content", "") if "main" in slots else revs[0].get("content", "")
            url = "https://zh.wikisource.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"))
            pages[title] = {
                "title": title,
                "url": url,
                "revid": revid,
                "source_group": source_group,
                "aliases": sorted(set(rev_aliases.get(title, []))),
                "wikitext": wt,
            }
            for al in rev_aliases.get(title, []):
                if al not in pages:
                    pages[al] = {"redirect_to": title}
            fetched += 1
    return fetched


def resolve_page(title, pages):
    seen = set()
    cur = title
    while cur in pages and isinstance(pages[cur], dict) and "redirect_to" in pages[cur]:
        if cur in seen:
            break
        seen.add(cur)
        cur = pages[cur]["redirect_to"]
    entry = pages.get(cur)
    if isinstance(entry, dict) and "wikitext" in entry:
        return entry
    return None


def extract_anthology_linked_pages(pages):
    """Extract the exact standalone pages linked from 唐詩三百首."""
    root = resolve_page("唐詩三百首", pages)
    if not root:
        return {}
    wt = root["wikitext"]
    targets = []
    for m in re.finditer(r"\[\[([^\[\]|#]+)(?:#[^\[\]|]*)?(?:\|[^\[\]]*)?\]\]", wt):
        t = m.group(1).lstrip(":").replace("_", " ").strip()
        if not t or t.lower().startswith("category:") or t == "千家詩":
            continue
        targets.append(t)
    linked = {}
    for t in targets:
        e = resolve_page(t, pages)
        if e:
            linked[e["title"]] = e
            # Also follow direct sub-transclusions inside a standalone page if it is a wrapper
            for tm in re.finditer(r"\{\{:([^{}|#]+)", e["wikitext"]):
                te = resolve_page(tm.group(1).strip().replace("_", " "), pages)
                if te:
                    linked[te["title"]] = te
    return linked


def extract_poem_body_wikitext(wikitext):
    poems = re.findall(r"<poem[^>]*>(.*?)</poem>", wikitext, flags=re.S | re.I)
    if poems:
        return "\n".join(poems)
    oi = re.findall(r"<onlyinclude>(.*?)</onlyinclude>", wikitext, flags=re.S | re.I)
    if oi:
        return "\n".join(oi)
    s = re.sub(r"\{\{\s*(?:header|album header|Other uses|唐詩三百首|唐朝作品|清朝作品|Spoken_Wikisource)[^{}]*\}\}", "", wikitext, flags=re.S | re.I)
    s = re.sub(r"\[\[Category:[^\]]+\]\]", "", s, flags=re.I)
    return s


def clean_ws_line(raw_line, template_counter=None):
    s = raw_line
    variants = []

    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)

    def _ref_sub(m):
        note = m.group(1).strip()
        if note:
            variants.append(f"ref:{note[:120]}")
        return ""
    s = re.sub(r"<ref[^>]*>(.*?)</ref>", _ref_sub, s, flags=re.S | re.I)
    s = re.sub(r"<ref[^>]*/>", "", s, flags=re.I)

    def _mw_conv(m):
        inner = m.group(1)
        m_hant = re.search(r"zh-(?:hant|tw|hk)\s*:\s*([^;]+)", inner, re.I)
        if m_hant:
            return m_hant.group(1).strip()
        if ":" not in inner and ";" not in inner:
            return inner
        return inner.split(";")[0].split(":")[-1].strip()
    s = re.sub(r"-\{([^}]*)\}-", _mw_conv, s)

    def _tpl_sub(m):
        inner = m.group(1)
        parts = inner.split("|")
        name = parts[0].strip()
        args = [p.strip() for p in parts[1:]]
        pos = [a for a in args if "=" not in a]
        if template_counter is not None:
            template_counter[name] += 1

        if name in ("另", "另2", "另繁", "别", "別", "異", "异", "校", "var", "異文", "异文"):
            if len(pos) >= 2:
                variants.append(f"{name}:{pos[0]}|{pos[1]}")
                return pos[0]
            return pos[0] if pos else ""
        if name == "一作":
            if pos:
                variants.append(f"一作:{'/'.join(pos)}")
            return ""
        if name in ("改", "正", "訂"):
            if len(pos) >= 2:
                variants.append(f"{name}:{pos[0]}->{pos[1]}")
                return pos[1]
            return pos[0] if pos else ""
        if name in ("ul", "ruby", "Ruby", "注音", "拼音", "Vtext", "SKchar", "SKchar2"):
            return pos[0] if pos else ""
        if name in ("C", "c", "漢", "汉", "big", "Large", "楷", "楷體", "color", "font"):
            return pos[-1] if pos else ""
        if name in ("注", "註", "小字", "雙行夾注", "双行夹注", "夾注", "夹注", "雙行小字", "双行小字", "s", "small", "*", "補注", "原注", "按", "SK notes", "NoteTag"):
            if pos:
                variants.append(f"{name}:{'|'.join(pos)[:100]}")
            return ""
        return ""

    for _ in range(5):
        new_s = re.sub(r"\{\{([^{}]*)\}\}", _tpl_sub, s)
        if new_s == s:
            break
        s = new_s

    s = re.sub(r"\[\[[^\[\]|]+\|([^\[\]]+)\]\]", r"\1", s)
    s = re.sub(r"\[\[([^\[\]]+)\]\]", r"\1", s)

    def _small_sub(m):
        txt = m.group(1).strip()
        if txt:
            variants.append(f"small:{txt[:100]}")
        return ""
    s = re.sub(r"<small[^>]*>(.*?)</small>", _small_sub, s, flags=re.S | re.I)
    s = re.sub(r"<[^>]+>", "", s)

    def _paren_sub(m):
        txt = m.group(1).strip()
        # Special case: （將）進酒 in 將進酒 — single char that's part of poem, keep note
        if txt:
            variants.append(f"paren:{txt[:80]}")
        return ""
    s = re.sub(r"[（(]([^）)]{1,40})[）)]", _paren_sub, s)

    return s.strip(), variants


def cjk_only(s):
    return "".join(CJK_RE.findall(s))


def extract_qts_links(wikitext):
    links = []
    for m in re.finditer(r"\[\[(全[唐唐][詩诗]/[^\[\]|#]+)", wikitext):
        links.append(m.group(1).strip().replace("_", " "))
    return links


def expand_transclusions(wikitext, pages, depth=0):
    """Expand {{:Page}} transclusions inside a page (e.g., 全唐詩 volumes that transclude poems)."""
    if depth >= 2:
        return wikitext
    def _sub(m):
        t = m.group(1).strip().replace("_", " ")
        e = resolve_page(t, pages)
        if e:
            return "\n" + extract_poem_body_wikitext(e["wikitext"]) + "\n"
        return ""
    return re.sub(r"\{\{:([^{}|#]+)(?:#[^{}|]*)?(?:\|[^{}]*)?\}\}", _sub, wikitext)


def align_poem_to_text(poem_lines, ws_raw_lines, s2t, template_counter=None):
    clean_chars = []
    char_line_idx = []
    line_variants = {}

    for idx, raw_ln in enumerate(ws_raw_lines):
        cln, vars_ = clean_ws_line(raw_ln, template_counter)
        if vars_:
            line_variants[idx] = vars_
        for ch in CJK_RE.findall(cln):
            clean_chars.append(ch)
            char_line_idx.append(idx)

    ws_cjk = "".join(clean_chars)
    our_line_cjks = [cjk_only(ln) for ln in poem_lines]
    our_full = "".join(our_line_cjks)

    if not ws_cjk or not our_full:
        return 0.0, []

    # Canonical strings for robust window location (handles S/T and ortho variants!)
    ws_canon = "".join(canonical_char(c, s2t) for c in ws_cjk)
    our_canon = "".join(canonical_char(c, s2t) for c in our_full)

    win_start = 0
    win_end = len(ws_cjk)
    if len(ws_cjk) > len(our_full) + 10 and len(our_full) >= 6:
        hits = []
        for gram_len in (4, 3):
            step = 2 if gram_len == 4 else 1
            for pos in range(0, max(1, len(our_canon) - gram_len + 1), step):
                gram = our_canon[pos : pos + gram_len]
                if len(gram) < gram_len:
                    continue
                start = 0
                while True:
                    idx = ws_canon.find(gram, start)
                    if idx == -1:
                        break
                    hits.append(idx - pos)
                    start = idx + 1
            if len(hits) >= 3:
                break
        if hits:
            buckets = Counter(h // 15 for h in hits)
            best_bucket, _ = buckets.most_common(1)[0]
            near_hits = sorted(h for h in hits if abs(h // 15 - best_bucket) <= 1)
            med_start = near_hits[len(near_hits) // 2]
            win_start = max(0, med_start - 5)
            win_end = min(len(ws_cjk), med_start + len(our_full) + 8)
        else:
            # No anchor hits in large text -> definitely not in this page
            return 0.0, []

    ws_sub = ws_cjk[win_start:win_end]
    ws_sub_canon = ws_canon[win_start:win_end]
    ws_sub_line_idx = char_line_idx[win_start:win_end]

    # Align on canonical strings so ortho variants never misalign lines!
    sm = difflib.SequenceMatcher(None, our_canon, ws_sub_canon, autojunk=False)
    opcodes = sm.get_opcodes()

    bounds = []
    cur = 0
    for lc in our_line_cjks:
        bounds.append((cur, cur + len(lc)))
        cur += len(lc)

    line_ws_chars = [[] for _ in poem_lines]
    line_ws_raw_indices = [set() for _ in poem_lines]

    def which_line(our_pos):
        for li, (s, e) in enumerate(bounds):
            if s <= our_pos < e:
                return li
        return len(bounds) - 1 if bounds else 0

    for tag, i1, i2, j1, j2 in opcodes:
        if tag == "equal":
            for offset in range(i2 - i1):
                li = which_line(i1 + offset)
                ws_pos = j1 + offset
                line_ws_chars[li].append(ws_sub[ws_pos])
                line_ws_raw_indices[li].add(ws_sub_line_idx[ws_pos])
        elif tag == "replace":
            covered_lines = sorted({which_line(p) for p in range(i1, i2)})
            if len(covered_lines) == 1:
                li = covered_lines[0]
                for ws_pos in range(j1, j2):
                    line_ws_chars[li].append(ws_sub[ws_pos])
                    line_ws_raw_indices[li].add(ws_sub_line_idx[ws_pos])
            else:
                total_our = i2 - i1
                ws_len = j2 - j1
                ws_cursor = j1
                for li in covered_lines:
                    ls, le = bounds[li]
                    part_our = min(i2, le) - max(i1, ls)
                    part_ws = round(ws_len * part_our / total_our)
                    ws_end_p = min(j2, ws_cursor + part_ws) if li != covered_lines[-1] else j2
                    for ws_pos in range(ws_cursor, ws_end_p):
                        line_ws_chars[li].append(ws_sub[ws_pos])
                        line_ws_raw_indices[li].add(ws_sub_line_idx[ws_pos])
                    ws_cursor = ws_end_p
        elif tag == "insert":
            if 0 < i1 < len(our_full):
                li = which_line(i1 - 1)
                for ws_pos in range(j1, j2):
                    line_ws_chars[li].append(ws_sub[ws_pos])
                    line_ws_raw_indices[li].add(ws_sub_line_idx[ws_pos])

    matched_j_start = None
    matched_j_end = None
    for tag, i1, i2, j1, j2 in opcodes:
        if tag in ("equal", "replace"):
            if matched_j_start is None:
                matched_j_start = j1
            matched_j_end = j2
    if matched_j_start is not None and matched_j_end is not None:
        trimmed_ws = ws_sub_canon[matched_j_start:matched_j_end]
        overall_ratio = difflib.SequenceMatcher(None, our_canon, trimmed_ws, autojunk=False).ratio()
    else:
        overall_ratio = 0.0

    results = []
    for li, (our_raw, our_cjk) in enumerate(zip(poem_lines, our_line_cjks)):
        ws_line_cjk = "".join(line_ws_chars[li])
        raw_idxs = sorted(line_ws_raw_indices[li])
        raw_snips = [ws_raw_lines[r].strip() for r in raw_idxs if 0 <= r < len(ws_raw_lines)]
        vars_here = []
        for r in raw_idxs:
            vars_here.extend(line_variants.get(r, []))
        results.append({
            "line_idx": li,
            "our_raw": our_raw,
            "our_cjk": our_cjk,
            "ws_cjk": ws_line_cjk,
            "ws_raw_snips": raw_snips,
            "ws_variants": vars_here,
        })

    return overall_ratio, results


def diff_cjk_lines(our_cjk, ws_cjk, s2t):
    our_canon = "".join(canonical_char(c, s2t) for c in our_cjk)
    ws_canon = "".join(canonical_char(c, s2t) for c in ws_cjk)
    sm = difflib.SequenceMatcher(None, our_canon, ws_canon, autojunk=False)
    real_diffs = []
    ortho_diffs = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                oc, wc = our_cjk[i1 + k], ws_cjk[j1 + k]
                if oc != wc:
                    ortho_diffs.append({"op": "ortho", "our": oc, "ws": wc, "pos": i1 + k})
            continue
        o_seg = our_cjk[i1:i2]
        w_seg = ws_cjk[j1:j2]
        if tag == "replace" and len(o_seg) == len(w_seg):
            for k in range(len(o_seg)):
                oc, wc = o_seg[k], w_seg[k]
                if is_ortho_equivalent(oc, wc, s2t):
                    ortho_diffs.append({"op": "ortho", "our": oc, "ws": wc, "pos": i1 + k})
                else:
                    real_diffs.append({"op": "replace", "our": oc, "ws": wc, "pos": i1 + k})
        else:
            real_diffs.append({"op": tag, "our": o_seg, "ws": w_seg, "pos": i1})
    return real_diffs, ortho_diffs


def find_best_page_for_poem(poem, page_dict, s2t):
    """Fast 3-gram prefilter + exact align_poem_to_text over page_dict."""
    our_full = "".join(cjk_only(ln) for ln in poem["lines"])
    our_canon = "".join(canonical_char(c, s2t) for c in our_full)
    grams = {our_canon[i : i + 3] for i in range(max(0, len(our_canon) - 2))}
    if not grams:
        return None, 0.0, []

    scored = []
    for title, (entry, clean_canon, raw_lines) in page_dict.items():
        hits = sum(1 for g in grams if g in clean_canon)
        sc = hits / len(grams)
        if sc >= 0.30:
            scored.append((sc, title, entry, raw_lines))
    scored.sort(key=lambda x: x[0], reverse=True)

    best_entry, best_ratio, best_lines = None, 0.0, []
    for sc, title, entry, raw_lines in scored[:3]:
        ratio, lres = align_poem_to_text(poem["lines"], raw_lines, s2t, None)
        if ratio > best_ratio:
            best_ratio = ratio
            best_entry = entry
            best_lines = lres
            if best_ratio >= 0.999:
                break
    return best_entry, best_ratio, best_lines


def main():
    with open(POEMS_JSON, "r", encoding="utf-8") as f:
        poems = json.load(f)["poems"]
    with open(PAGES_CACHE, "r", encoding="utf-8") as f:
        pages = json.load(f)
    with open(S2T_MAP_IN, "r", encoding="utf-8") as f:
        s2t = json.load(f)

    # Show any 唐詩三百首 pages in cache
    anth_keys = [k for k in pages if k.startswith("唐詩三百首") or k.startswith("唐诗三百首")]
    print("Anthology keys in cache:", anth_keys)

    # Step 1: Build exact standalone pool from links on zh.wikisource.org/wiki/唐詩三百首
    anth_linked = extract_anthology_linked_pages(pages)
    print(f"Resolved {len(anth_linked)} pages directly linked from 唐詩三百首")

    def build_index(entry_dict, use_body=True):
        idx = {}
        for title, entry in entry_dict.items():
            wt = entry["wikitext"]
            if use_body:
                body = extract_poem_body_wikitext(wt)
            else:
                body = wt
            raw_lines = body.splitlines()
            clean_cjk = "".join(cjk_only(clean_ws_line(ln)[0]) for ln in raw_lines)
            clean_canon = "".join(canonical_char(c, s2t) for c in clean_cjk)
            idx[title] = (entry, clean_canon, raw_lines)
        return idx

    linked_index = build_index(anth_linked, use_body=True)

    # Fallback pool of all other non-QTS non-anthology pages (for any poem not linked directly)
    other_stand = {
        k: v for k, v in pages.items()
        if isinstance(v, dict) and "wikitext" in v
        and not k.startswith("唐詩三百首") and not k.startswith("唐诗三百首")
        and not k.startswith("全唐詩") and not k.startswith("全唐诗")
        and k not in anth_linked
    }
    other_index = build_index(other_stand, use_body=True)

    # Match all 320 poems to their standalone page (preferring 唐詩三百首 linked pages!)
    matched_stand = {}
    template_counter = Counter()
    initial_diff_pids = set()
    for p in poems:
        pid = p["id"]
        entry, ratio, _ = find_best_page_for_poem(p, linked_index, s2t)
        if not entry or ratio < 0.70:
            e2, r2, _ = find_best_page_for_poem(p, other_index, s2t)
            if e2 and r2 > ratio:
                entry, ratio = e2, r2
        if entry:
            body = extract_poem_body_wikitext(entry["wikitext"])
            ratio, lres = align_poem_to_text(p["lines"], body.splitlines(), s2t, template_counter)
            matched_stand[pid] = (entry, ratio, lres)
            for lr in lres:
                rd, _ = diff_cjk_lines(lr["our_cjk"], lr["ws_cjk"], s2t)
                if rd:
                    initial_diff_pids.add(pid)
                    break

    print(f"Matched standalone: {len(matched_stand)}/320; poems with initial non-ortho diffs: {len(initial_diff_pids)}")

    # Print 311 雜詩 standalone raw text immediately for verification
    if "311" in matched_stand:
        e311, r311, _ = matched_stand["311"]
        print(f"DEBUG [311 雜詩] ws={e311['title']} ratio={r311:.4f} body={extract_poem_body_wikitext(e311['wikitext']).strip()!r}")

    # Step 2: Check existing 全唐詩 pages in cache (check if they use {{:...}} transclusions or direct text!)
    qts_entries = {
        k: v for k, v in pages.items()
        if isinstance(v, dict) and "wikitext" in v and (k.startswith("全唐詩") or k.startswith("全唐诗"))
    }
    print(f"Cached 全唐詩 pages: {len(qts_entries)}")
    # Inspect one QTS page snippet to understand its format
    if qts_entries:
        sample_k = next(iter(qts_entries))
        print(f"Sample QTS ({sample_k}) head: {qts_entries[sample_k]['wikitext'][:220]!r}")

    # Build QTS index (expanding any direct text, WITHOUT expanding standalone transclusions so QTS stays independent!)
    qts_index = build_index(qts_entries, use_body=False)

    # Check which poems with diffs (plus 311 雜詩) lack a QTS match in cache, and fetch their QTS pages!
    need_qts_pids = set(initial_diff_pids) | {"311"}
    qts_to_fetch = set()
    qts_already_matched = 0
    searched_count = 0

    for p in poems:
        pid = p["id"]
        if pid not in need_qts_pids:
            continue
        # Try existing QTS cache first
        qe, qr, _ = find_best_page_for_poem(p, qts_index, s2t)
        if qe and qr >= 0.80:
            qts_already_matched += 1
            continue
        # Search zh.wikisource.org for this poem in 全唐詩/
        lines_cjk = [cjk_only(ln) for ln in p["lines"] if cjk_only(ln)]
        # Pick 2 lines (preferring lines 2 and 3 or 1 and 2 to avoid a typo in line 1!)
        if len(lines_cjk) >= 4:
            q_terms = f"{lines_cjk[1]} {lines_cjk[2]}"
        elif len(lines_cjk) >= 2:
            q_terms = f"{lines_cjk[0]} {lines_cjk[1]}"
        else:
            q_terms = p["title"]
        res = search_qts(q_terms, limit=3)
        searched_count += 1
        if not res and len(lines_cjk) >= 2:
            # Try lines 0 and 3 or title + author
            bt = re.sub(r"[（(][^）)]*[）)]", "", p["title"]).strip()
            res = search_qts(f"{bt} {p['author']}", limit=3)
            searched_count += 1
        for r in res:
            if r not in pages:
                qts_to_fetch.add(r)

    print(f"For {len(need_qts_pids)} diff/check poems: {qts_already_matched} already matched in QTS cache; ran {searched_count} QTS searches; found {len(qts_to_fetch)} new QTS volumes to fetch")
    if qts_to_fetch:
        newly = fetch_pages_batch(sorted(qts_to_fetch), pages, source_group="quantangshi")
        if newly > 0:
            with open(PAGES_CACHE, "w", encoding="utf-8") as f:
                json.dump(pages, f, ensure_ascii=False, indent=2)
            print(f"Cached {newly} new QTS pages (total API requests this run: {request_count})")
            for k, v in pages.items():
                if isinstance(v, dict) and "wikitext" in v and (k.startswith("全唐詩") or k.startswith("全唐诗")) and k not in qts_entries:
                    qts_entries[k] = v
            qts_index = build_index(qts_entries, use_body=False)

    # Step 3: Final comparison of all 320 poems against BOTH standalone (唐詩三百首 linked) AND 全唐詩!
    all_candidates = []
    qts_extra_diffs = []
    all_ignored_ortho = []
    alignment_audit = []
    poems_with_diffs = set()
    low_align_poems = []

    for p in poems:
        pid = p["id"]
        st_entry, ratio, line_results = matched_stand.get(pid, (None, 0.0, []))
        if not st_entry:
            alignment_audit.append({"id": pid, "title": p["title"], "author": p["author"], "status": "no_standalone"})
            continue

        # Also check QTS cache (even for poems with 0 standalone diffs, if their QTS volume happens to be cached!)
        qts_entry, qts_ratio, qts_lines = find_best_page_for_poem(p, qts_index, s2t)
        if qts_ratio < 0.75:
            qts_entry, qts_ratio, qts_lines = None, 0.0, None

        poem_real_diffs = 0
        poem_ortho_diffs = 0

        for lr in line_results:
            li = lr["line_idx"]
            real_d, ortho_d = diff_cjk_lines(lr["our_cjk"], lr["ws_cjk"], s2t)
            qts_lr = qts_lines[li] if qts_lines else None
            qts_real_d = None
            if qts_lr:
                qts_real_d, _ = diff_cjk_lines(lr["our_cjk"], qts_lr["ws_cjk"], s2t)

            if ortho_d:
                for od in ortho_d:
                    all_ignored_ortho.append({
                        "id": pid, "title": p["title"], "author": p["author"],
                        "line_idx": li, "our_line": lr["our_raw"],
                        "our": od["our"], "ws": od["ws"],
                    })
                poem_ortho_diffs += len(ortho_d)

            if real_d:
                poems_with_diffs.add(pid)
                poem_real_diffs += len(real_d)
                all_candidates.append({
                    "id": pid,
                    "title": p["title"],
                    "author": p["author"],
                    "line_idx": li,
                    "our_line": lr["our_raw"],
                    "our_cjk": lr["our_cjk"],
                    "ws_cjk": lr["ws_cjk"],
                    "ws_diffs": real_d,
                    "ws_raw_snips": lr["ws_raw_snips"],
                    "ws_variants": lr["ws_variants"],
                    "ws_title": st_entry["title"],
                    "ws_url": st_entry["url"],
                    "qts_cjk": qts_lr["ws_cjk"] if qts_lr else None,
                    "qts_diffs": qts_real_d,
                    "qts_raw_snips": qts_lr["ws_raw_snips"] if qts_lr else None,
                    "qts_variants": qts_lr["ws_variants"] if qts_lr else None,
                    "qts_title": qts_entry["title"] if qts_entry else None,
                    "qts_url": qts_entry["url"] if qts_entry else None,
                })
            elif qts_real_d:
                # Standalone agreed 100% with ours, BUT 全唐詩 differs! (e.g. 雜詩 盡寒食雨 -> 近寒食雨!)
                qts_extra_diffs.append({
                    "id": pid,
                    "title": p["title"],
                    "author": p["author"],
                    "line_idx": li,
                    "our_line": lr["our_raw"],
                    "our_cjk": lr["our_cjk"],
                    "ws_cjk": lr["ws_cjk"],
                    "ws_title": st_entry["title"],
                    "ws_url": st_entry["url"],
                    "qts_cjk": qts_lr["ws_cjk"],
                    "qts_diffs": qts_real_d,
                    "qts_raw_snips": qts_lr["ws_raw_snips"],
                    "qts_variants": qts_lr["ws_variants"],
                    "qts_title": qts_entry["title"],
                    "qts_url": qts_entry["url"],
                })

        audit_rec = {
            "id": pid,
            "title": p["title"],
            "author": p["author"],
            "ws_title": st_entry["title"],
            "ws_ratio": round(ratio, 4),
            "qts_title": qts_entry["title"] if qts_entry else None,
            "qts_ratio": round(qts_ratio, 4) if qts_entry else 0.0,
            "real_diff_count": poem_real_diffs,
            "ortho_diff_count": poem_ortho_diffs,
        }
        alignment_audit.append(audit_rec)
        if ratio < 0.90:
            low_align_poems.append(audit_rec)

    with open(DIFF_JSON_OUT, "w", encoding="utf-8") as f:
        json.dump({
            "total_poems": len(poems),
            "poems_with_real_diffs": len(poems_with_diffs),
            "total_diff_lines": len(all_candidates),
            "qts_extra_diff_lines": len(qts_extra_diffs),
            "total_ignored_ortho": len(all_ignored_ortho),
            "templates_seen_in_poems": template_counter.most_common(50),
            "low_alignment_poems": low_align_poems,
            "candidates": all_candidates,
            "qts_extra_diffs": qts_extra_diffs,
        }, f, ensure_ascii=False, indent=2)

    with open(IGNORED_OUT, "w", encoding="utf-8") as f:
        pair_counts = Counter((x["our"], x["ws"]) for x in all_ignored_ortho)
        json.dump({
            "total": len(all_ignored_ortho),
            "pair_counts": [{"our": k[0], "ws": k[1], "count": v} for k, v in pair_counts.most_common()],
            "items": all_ignored_ortho,
        }, f, ensure_ascii=False, indent=2)

    with open(AUDIT_OUT, "w", encoding="utf-8") as f:
        json.dump(alignment_audit, f, ensure_ascii=False, indent=2)

    # Write compact Markdown
    md_lines = [
        f"# Diff Candidates ({len(all_candidates)} lines across {len(poems_with_diffs)}/{len(poems)} poems)",
        "",
        f"- QTS matched poems (>=0.75): {sum(1 for a in alignment_audit if a.get('qts_title'))}",
        f"- QTS-only extra diffs (standalone==ours, QTS differs): {len(qts_extra_diffs)}",
        f"- Ignored ortho variants: {len(all_ignored_ortho)}",
        f"- Low alignment poems (<0.90): {len(low_align_poems)}",
        "",
    ]
    if low_align_poems:
        md_lines.append("## Low Alignment Poems")
        for la in low_align_poems:
            md_lines.append(f"- `{la['id']}` {la['title']} ({la['author']}): ws={la['ws_title']} ratio={la['ws_ratio']} qts={la['qts_title']} ({la['qts_ratio']})")
        md_lines.append("")

    md_lines.append("## Standalone Diff Lines (ours vs 唐詩三百首 linked page + 全唐詩)")
    for idx, c in enumerate(all_candidates, 1):
        ws_d_str = ", ".join(f"{d['our'] or '∅'}→{d['ws'] or '∅'}" for d in c["ws_diffs"])
        if c["qts_diffs"] is None:
            qts_d_str = "(no QTS)"
        elif c["qts_diffs"] == []:
            qts_d_str = "SAME AS OURS"
        else:
            qts_d_str = ", ".join(f"{d['our'] or '∅'}→{d['ws'] or '∅'}" for d in c["qts_diffs"])
        var_str = f" | notes: {'; '.join(c['ws_variants'][:4])}" if c["ws_variants"] else ""
        qvar_str = f" | qts_notes: {'; '.join(c['qts_variants'][:3])}" if c["qts_variants"] else ""
        md_lines.append(
            f"{idx}. **[{c['id']}] {c['title']}** ({c['author']}) L{c['line_idx']+1}: "
            f"ours=`{c['our_line']}` | ws=`{c['ws_cjk']}` ({ws_d_str}) | qts=`{c['qts_cjk'] or ''}` ({qts_d_str}){var_str}{qvar_str}"
        )

    with open(DIFF_MD_OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines) + "\n")

    qts_md = [f"# QTS-Only Extra Diffs ({len(qts_extra_diffs)} lines where standalone==ours but 全唐詩 differs)", ""]
    for idx, c in enumerate(qts_extra_diffs, 1):
        qts_d_str = ", ".join(f"{d['our'] or '∅'}→{d['ws'] or '∅'}" for d in c["qts_diffs"])
        qvar_str = f" | qts_notes: {'; '.join(c['qts_variants'][:3])}" if c["qts_variants"] else ""
        qts_md.append(
            f"{idx}. **[{c['id']}] {c['title']}** ({c['author']}) L{c['line_idx']+1}: "
            f"ours=ws=`{c['our_line']}` | qts=`{c['qts_cjk']}` ({qts_d_str}) [{c['qts_title']}]{qvar_str}"
        )
    with open(QTS_EXTRA_OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(qts_md) + "\n")

    print("\n=== SUMMARY ===")
    print(f"Total poems: {len(poems)} (matched standalone: {len(matched_stand)})")
    print(f"QTS matched (>=0.75): {sum(1 for a in alignment_audit if a.get('qts_title'))}")
    print(f"Standalone non-ortho diff lines: {len(all_candidates)} across {len(poems_with_diffs)} poems")
    print(f"QTS-only extra diff lines: {len(qts_extra_diffs)}")
    print(f"Ignored ortho diffs: {len(all_ignored_ortho)}")
    print(f"Low alignment (<0.90): {len(low_align_poems)}")
    print(f"API requests this run: {request_count}")


if __name__ == "__main__":
    main()
