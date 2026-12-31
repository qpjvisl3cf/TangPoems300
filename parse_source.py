#!/usr/bin/env python3
"""Parse data/source/pg52323.txt into data/poems.json and report self-checks."""

import difflib
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "data" / "source" / "pg52323.txt"
POEMS_FILE = ROOT / "data" / "poems.json"
AUTHORS_FILE = ROOT / "data" / "authors.json"
CORRECTIONS_FILE = ROOT / "data" / "corrections.json"
BACKUP_DIR = ROOT / "data" / "backup"
SOURCE_URL = "https://www.gutenberg.org/ebooks/52323"
START_MARK = "*** START OF THE PROJECT GUTENBERG EBOOK"
END_MARK = "*** END OF THE PROJECT GUTENBERG EBOOK"

# Section boundaries of the original 320-poem book (volume / genre headings are
# not present in Gutenberg's plain text, so they follow the standard edition).
FORM_RANGES = (
    (1, 35, "五言古詩"),
    (36, 45, "樂府"),
    (46, 71, "七言古詩"),
    (72, 89, "樂府"),
    (90, 169, "五言律詩"),
    (170, 223, "七言律詩"),
    (224, 252, "五言絕句"),
    (253, 260, "樂府"),
    (261, 311, "七言絕句"),
    (312, 320, "樂府"),
)


def form_for(number):
    for low, high, name in FORM_RANGES:
        if low <= number <= high:
            return name
    raise ValueError("Poem number out of range: {}".format(number))


def parse_text(text):
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith(START_MARK))
    end = next(i for i, line in enumerate(lines) if line.startswith(END_MARK))
    markers = [(int(line.strip()), i) for i, line in enumerate(lines)
               if start < i < end and re.fullmatch(r"\d{3}", line.strip())]

    poems = []
    anomalies = []
    for pos, (number, idx) in enumerate(markers):
        stop = markers[pos + 1][1] if pos + 1 < len(markers) else end
        raw = lines[idx + 1:stop]
        blank_positions = [i for i, line in enumerate(raw) if not line.strip()]
        body = [line.strip() for line in raw if line.strip()]
        author_positions = [i for i, line in enumerate(body) if line.startswith("作者：")]
        if len(author_positions) != 1 or author_positions[0] == 0:
            raise ValueError("Cannot locate author line for {:03d}".format(number))
        a_pos = author_positions[0]

        # Hard-wrapped titles/preambles appear before the 作者 line; join verbatim.
        title = "".join(body[:a_pos])
        author = body[a_pos][len("作者："):]
        verse = body[a_pos + 1:]

        if a_pos > 1:
            anomalies.append(("{:03d}".format(number), "題目跨 {} 行，依原字序接合".format(a_pos), title))
        if blank_positions:
            anomalies.append(("{:03d}".format(number), "詩句間有 {} 個空白行（已略過，不計入詩句）".format(len(blank_positions)), ""))
        for verse_line in verse:
            if not re.search(r"[，。；？！、：]$", verse_line):
                anomalies.append(("{:03d}".format(number), "詩句結尾無標點", verse_line))
            if "□" in verse_line or "?" in verse_line:
                anomalies.append(("{:03d}".format(number), "來源原文含缺字符號 □（照錄未修）", verse_line))

        poems.append({
            "id": "{:03d}".format(number),
            "title": title,
            "author": author,
            "form": form_for(number),
            "lines": verse,
            "source": SOURCE_URL,
        })
    return poems, anomalies


def apply_corrections(poems, anomalies):
    """Apply the documented single-character corrections after parsing.

    Each entry replaces exactly one character in an exact matching verse line
    (or in the poem title / author, when "field" is "title" / "author"):
    either the single '□' of a missing character, or one confirmed typo.
    All other characters in the source text are left untouched.
    """
    if not CORRECTIONS_FILE.exists():
        return set()
    with CORRECTIONS_FILE.open("r", encoding="utf-8") as handle:
        entries = json.load(handle)["corrections"]
    by_id = {p["id"]: p for p in poems}
    corrected_ids = set()
    for entry in entries:
        pid = str(entry["id"])
        original = str(entry["original"])
        corrected = str(entry["corrected"])
        if len(original) != len(corrected) or original.count("□") > 1 or "□" in corrected:
            raise ValueError("Invalid correction shape for {:03d}".format(int(pid)))
        diffs = [(a, b) for a, b in zip(original, corrected) if a != b]
        if len(diffs) != 1:
            raise ValueError("Correction must replace exactly one character: {:03d}".format(int(pid)))
        if "□" in original and diffs[0][0] != "□":
            raise ValueError("Correction must only replace '□': {:03d}".format(int(pid)))
        poem = by_id.get(pid)
        if poem is None:
            raise ValueError("Unknown poem id in corrections: {}".format(pid))
        field = entry.get("field", "lines")
        if field in ("title", "author"):
            if poem[field] != original:
                raise ValueError("Field {} does not match in {:03d}".format(field, int(pid)))
            poem[field] = corrected
            corrected_ids.add(pid)
            continue
        if field != "lines":
            raise ValueError("Unknown correction field in {:03d}: {}".format(int(pid), field))
        hits = [i for i, line in enumerate(poem["lines"]) if line == original]
        if len(hits) != 1:
            raise ValueError("Expected one exact line match in {:03d}, found {}".format(int(pid), len(hits)))
        poem["lines"][hits[0]] = corrected
        corrected_ids.add(pid)
    updated = []
    for pid, reason, detail in anomalies:
        if pid in corrected_ids and "□" in reason:
            reason = "來源原文含缺字符號 □（已依 data/corrections.json 補）"
        updated.append((pid, reason, detail))
    anomalies[:] = updated
    return corrected_ids


def move_authors():
    if AUTHORS_FILE.exists():
        with AUTHORS_FILE.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    with POEMS_FILE.open("r", encoding="utf-8") as handle:
        old = json.load(handle)
    authors = {"authors": old["authors"]}
    AUTHORS_FILE.write_text(json.dumps(authors, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return authors


def backup_poem(title):
    """Find a poem in the latest sample backup by title (ids were renumbered)."""
    if not BACKUP_DIR.exists():
        return None
    backups = sorted(BACKUP_DIR.glob("poems-sample-*.json"))
    if not backups:
        return None
    with backups[-1].open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    for poem in data.get("poems", []):
        if poem.get("title") == title:
            return poem
    return None


def compare_lines(poem, old):
    if old is None:
        return "備份中找不到"
    if poem["lines"] == old["lines"]:
        return "完全相同（{} 句）".format(len(poem["lines"]))
    return "不同：新 {} 句／備份 {} 句".format(len(poem["lines"]), len(old["lines"]))


def print_diff(poem, old):
    if old is None:
        print("  備份中找不到此詩")
        return
    if poem["lines"] == old["lines"]:
        print("  完全相同")
        return
    for line in difflib.unified_diff(old["lines"], poem["lines"],
                                     fromfile="backup", tofile="source", lineterm="", n=1):
        print("  " + line)
    for i, (a, b) in enumerate(zip(old["lines"], poem["lines"]), start=1):
        if a != b:
            print("  第 {} 句逐字：備份「{}」→ 來源「{}」".format(i, a, b))
    if len(old["lines"]) != len(poem["lines"]):
        print("  句數不同：備份 {} 句，來源 {} 句".format(len(old["lines"]), len(poem["lines"])))


def main():
    text = SOURCE.read_text(encoding="utf-8-sig")
    poems, anomalies = parse_text(text)
    corrected_ids = apply_corrections(poems, anomalies)
    authors = move_authors()

    POEMS_FILE.write_text(
        json.dumps({"poems": poems}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print("總首數：{}".format(len(poems)))
    forms = Counter(p["form"] for p in poems)
    print("各體裁首數：")
    seen = []
    for p in poems:
        if p["form"] not in seen:
            seen.append(p["form"])
    for form in seen:
        print("  {}：{}".format(form, forms[form]))
    writer_names = []
    for p in poems:
        if p["author"] not in writer_names:
            writer_names.append(p["author"])
    print("作者人數：{}".format(len(writer_names)))
    print("作者名單（首次出現順序）：" + "、".join(writer_names))
    print("簡介作者：{}".format("、".join(a["name"] for a in authors["authors"])))

    by_title = {p["title"]: p for p in poems}
    for pid, title in (("071", "長恨歌"), ("186", "登高")):
        old = backup_poem(title)
        print("比對 {} {}：{}".format(pid, title, compare_lines(by_title.get(title), old)))
        if by_title.get(title) and old and by_title[title]["lines"] != old["lines"]:
            print_diff(by_title[title], old)

    print("比對 236 登鸛雀樓（來源 id 236，備份 id 001）：")
    old = backup_poem("登鸛雀樓")
    print_diff(by_title.get("登鸛雀樓"), old)

    grouped = [(p["id"], p["title"]) for p in poems if "首之" in p["title"]]
    print("一題多首（依來源各自編號，题名保留「幾首之幾」）：{} 首".format(len(grouped)))
    print("  首例：" + "、".join("{} {}".format(i, t) for i, t in grouped[:8]) + " …")

    print("已套用更正（補缺字與改錯字）：{} 首（{}）".format(
        len(corrected_ids), "、".join(sorted(corrected_ids)) or "無"))
    print("解析時不確定或格式異常的詩：{} 筆".format(len(anomalies)))
    for pid, reason, detail in anomalies:
        print("  {}：{}{}".format(pid, reason, "「{}」".format(detail) if detail else ""))


if __name__ == "__main__":
    main()
