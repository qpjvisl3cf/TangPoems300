#!/usr/bin/env python3
r"""
Generate and validate data/review/typos.json
(UTF-8 without BOM) from data/poems.json and data/review/diff_candidates.json.
"""

import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[2]
POEMS_JSON = ROOT / "data" / "poems.json"
DIFF_JSON = ROOT / "data" / "review" / "diff_candidates.json"
TYPOS_OUT = ROOT / "data" / "review" / "typos.json"

# 18 confirmed typos (including all 8 known cases + 10 newly discovered typos).
# Each tuple: (id, line_idx_0based, wrong, right, fixed_line, source_url_override_or_None, reason)
CONFIRMED_TYPOS = [
    (
        "009", 17, "梁", "粱", "新炊間黃粱。", None,
        "「黃粱」指小米（新炊飯雜以黃粱），「梁」字形音近而誤；維基文庫單篇頁與全唐詩卷216皆作「黃粱」。",
    ),
    (
        "050", 18, "珠", "孫", "烏孫部落家鄉遠，", None,
        "典出漢代公主遠嫁西域「烏孫」國（與下句「邏娑」對舉），「烏珠」為誤字；維基文庫單篇頁與全唐詩卷133皆作「烏孫」。",
    ),
    (
        "068", 16, "紛", "粉", "粉牆丹柱動光彩，", None,
        "描寫廟宇白牆紅柱（「粉牆」對「丹柱」），「紛牆」形音近而誤、文義不通；維基文庫單篇頁與全唐詩卷338皆作「粉牆／粉墻」。",
    ),
    (
        "069", 1, "識", "試", "勸我試作石鼓歌。", None,
        "「識」與「試」形音相近而誤，「勸我識作」讀不通；維基文庫單篇頁與全唐詩卷340皆作「勸我試作石鼓歌」。",
    ),
    (
        "074", 17, "筋", "箸", "玉箸應啼別離後；", None,
        "「玉箸」（異體作「玉筯」）喻女子雙行淚水，「筋」與「筯」形近而誤、「玉筋應啼」不通；維基文庫單篇頁作「玉筯」、全唐詩卷019作「玉箸」。",
    ),
    (
        "088", 0, "生", "聲", "少陵野老吞聲哭，", None,
        "「生」為「聲」之同音誤字，「吞生哭」文義不通；維基文庫單篇頁與全唐詩皆作「吞聲哭」。",
    ),
    (
        "089", 12, "龍", "隆", "高帝子孫盡隆準，", None,
        "典出《史記·高祖本紀》「隆準而龍顏」（高鼻梁），「龍準」為同音及涉下句「龍種」而誤；維基文庫單篇頁與全唐詩卷216皆作「盡隆準」。",
    ),
    (
        "111", 6, "將", "江", "江村獨歸處，", None,
        "「將」與「江」形音相近而誤，「將村」不通；維基文庫單篇頁與全唐詩卷227皆作「江村獨歸處」。",
    ),
    (
        "123", 2, "美", "每", "興來每獨往，", None,
        "「美」為「每」之同音誤字，「興來美獨往」語法不通；維基文庫單篇頁與全唐詩皆作「興來每獨往」。",
    ),
    (
        "169", 6, "到", "道", "報道山中去，", None,
        "「報道」意為鄰家報告、告知（道＝說），「報到」為同音誤字、文義不通；維基文庫單篇頁與全唐詩皆作「報道山中去」。",
    ),
    (
        "174", 6, "竟", "近", "且欲近尋彭澤宰，", None,
        "意為尋仙不遇、姑且就近尋訪如陶潛般的劉明府，「竟」與「近」音近而誤；維基文庫單篇頁與全唐詩卷155皆作「且欲近尋彭澤宰」。",
    ),
    (
        "175", 4, "山", "天", "三山半落青天外，", None,
        "句首已有「三山」，復作「青山」於律詩重字且文理不合，實為涉上「山」字而誤；維基文庫單篇頁與全唐詩皆作「三山半落青天外」。",
    ),
    (
        "187", 4, "庭", "廷", "北極朝廷終不改，", None,
        "指唐室中央政權「朝廷」，「庭」為音形相近誤字；維基文庫單篇頁與全唐詩卷228皆作「北極朝廷終不改」。",
    ),
    (
        "201", 6, "天", "元", "為問元戎竇車騎，", None,
        "「元戎」指主帥（竇憲），「天」與「元」字形極近而誤、「天戎」不通；維基文庫單篇頁與全唐詩卷250皆作「為問元戎竇車騎」。",
    ),
    (
        "275", 3, "沙", "紗", "蟲聲新透綠窗紗。", None,
        "「綠窗紗」指綠色窗紗，「沙」為同音誤字、「綠窗沙」不通；維基文庫單篇頁作「綠窗纱」、全唐詩皆作「綠窗紗」。",
    ),
    (
        "290", 3, "銷", "鎖", "銅雀春深鎖二喬。", None,
        "「銷」與「鎖」字形相近而誤、「銷二喬」不通；維基文庫單篇頁與全唐詩卷523皆作「銅雀春深鎖二喬」。",
    ),
    (
        "299", 1, "筆", "書", "雙鯉迢迢一紙書。", None,
        "「一紙書」指書信且押魚韻（與下句「居」叶韻），「一紙筆」不合文理且失韻；維基文庫單篇頁與全唐詩卷539皆作「雙鯉迢迢一紙書」。",
    ),
    (
        "311", 0, "盡", "近", "近寒食雨草萋萋，",
        "https://zh.wikisource.org/wiki/%E5%85%A8%E5%94%90%E8%A9%A9/%E5%8D%B7785",
        "意為「臨近寒食節的細雨」（與下句「著麥苗風」對舉），「盡寒食雨」音近而誤；維基文庫全唐詩卷785作「近寒食雨草萋萋」（註：維基文庫單篇頁《雜詩 (無名氏)》本身亦沿襲作「盡寒食雨」）。",
    ),
]

# Pure orthographic/glyph/S-T pairs (異體字/古今通寫) to exclude from variants list
SKIP_ORTHO_PAIRS = {
    ("惟", "唯"), ("唯", "惟"),
    ("採", "采"), ("采", "採"),
    ("淡", "澹"), ("澹", "淡"),
    ("淩", "凌"), ("凌", "淩"),
    ("彩", "綵"), ("綵", "彩"),
    ("捲", "卷"), ("卷", "捲"),
    ("然", "燃"), ("燃", "然"),
    ("薰", "熏"), ("熏", "薰"),
    ("飢", "饑"), ("饑", "飢"),
    ("才", "纔"), ("纔", "才"),
    ("旁", "傍"), ("傍", "旁"),
    ("幸", "倖"), ("倖", "幸"),
    ("豆", "荳"), ("荳", "豆"),
    ("凰", "皇"), ("皇", "凰"),
    ("胡", "蝴"), ("蝴", "胡"),
    ("璅", "鎖"), ("鎖", "璅"),
    ("戲", "嚱"), ("嚱", "戲"),
    ("嵋", "眉"), ("眉", "嵋"),
    ("雲", "云"), ("云", "雲"),
    ("盤", "盌"), ("盌", "盤"),
    ("霍", "㸌"), ("㸌", "霍"),
    ("崖", "厓"), ("厓", "崖"),
    ("梔", "支"), ("支", "梔"),
    ("樽", "尊"), ("尊", "樽"),
    ("鐘", "鍾"), ("鍾", "鐘"),
    ("係", "繫"), ("繫", "係"),
    ("返", "反"), ("反", "返"),
    ("消", "銷"), ("銷", "消"),
    ("度", "渡"), ("渡", "度"),
    ("以", "已"), ("已", "以"),
    ("元", "原"), ("原", "元"),
    ("漱", "嗽"), ("嗽", "漱"),
    ("蹉", "磋"), ("磋", "蹉"),
    ("障", "嶂"), ("嶂", "障"),
    ("宴", "燕"), ("燕", "宴"),
    ("嘗", "常"), ("常", "嘗"),
    ("槌", "捶"), ("捶", "槌"),
    ("踞", "據"), ("據", "踞"),
    ("僮", "童"), ("童", "僮"),
    ("強", "疆"), ("疆", "強"),
    ("曈", "瞳"), ("曨", "朧"),
    ("閒", "間"),
    ("饈", "羞"), ("值", "直"),
    ("葡", "蒲"), ("萄", "桃"),
    ("父", "甫"),
    ("鸞", "鑾"),
    ("黲", "慘"),
    ("淩", "陵"),
}

# Special multi-char / structural lines to handle cleanly rather than raw SequenceMatcher fragments
SPECIAL_VARIANTS = {
    ("011", 6): None,  # Handled in combined note at line 11 below
    ("011", 7): None,
    ("011", 11): (
        "魂返關山黑；", "關山（且第7-8句在前）", "關塞（且「君今在羅網，何以有羽翼」置於此句後）",
        "版本句次與用字差異，維基文庫單篇頁與全唐詩皆置於「魂返關塞黑」之後，兩者皆可通。",
    ),
    ("014", 8): (
        "置酒長安道，", "長安道", "臨長道",
        "傳統異文，維基文庫單篇頁亦註「一作長安道，一作長亭送」。",
    ),
    ("018", 3): (
        "心隨雁飛滅。", "心隨雁飛滅", "心飛逐鳥滅",
        "傳統異文，維基文庫單篇頁註「另：心飛逐鳥滅／心隨雁飛滅」。",
    ),
    ("028", 4): (
        "今朝為此別，", "為此", "此爲",
        "版本詞序差異，原句「今朝為此別」文意通順。",
    ),
    ("036", 2): (
        "出塞復入塞，", "復入塞", "入塞寒",
        "傳統異文，維基文庫單篇頁註「另：入塞寒／復入塞」。",
    ),
    ("036", 5): (
        "皆向沙場老。", "向沙場", "共塵沙",
        "傳統異文，維基文庫單篇頁註「另：共塵沙／向沙場」。",
    ),
    ("044", 5): (
        "妾心井中水。", "井中水", "古井水",
        "版本異文，兩者文意皆通。",
    ),
    ("052", 0): (
        "山寺鐘鳴晝已昏，", "鐘鳴", "鳴鐘",
        "版本詞序差異，原句「山寺鐘鳴」通順。",
    ),
    ("063", 3): (
        "黛色參天二千尺。", "（第7-8句置於後）", "（雲來氣接兩句移前）",
        "維基文庫單篇頁句次異動，全唐詩本句次與本書一致。",
    ),
    ("063", 6): None,
    ("063", 7): None,
    ("064", 18): (
        "梨園子弟散如煙，", "子弟", "弟子",
        "版本異文，全唐詩卷222亦作「梨園子弟」，與本書一致。",
    ),
    ("067", 17): (
        "滌瑕蕩垢清朝班。", "清朝班", "朝清班",
        "傳統異文，維基文庫註記「朝清或作清朝」，且全唐詩卷338與本書同作「清朝班」。",
    ),
    ("071", 64): (
        "梨園子弟白髮新，", "子弟", "弟子",
        "傳統異文，「梨園子弟」與「梨園弟子」通行各本皆見。",
    ),
    ("071", 93): (
        "珠箔銀屏迤邐開。", "迤邐", "邐迤",
        "傳統異文，維基文庫單篇頁註「另：邐迤／迤邐」。",
    ),
    ("072", 21): (
        "初為霓裳後六么。", "六么", "綠腰",
        "傳統異文，維基文庫單篇頁註明馬本、汪本等作「六幺」。",
    ),
    ("072", 27): (
        "幽咽泉流水下灘。", "水下灘", "冰下難",
        "著名版本異文，維基文庫單篇頁註明《全唐詩》、馬本、汪本等皆作「水下灘」。",
    ),
    ("077", 27): (
        "恥令越甲鳴吾君。", "吾君", "吳軍",
        "傳統異文，維基文庫單篇頁註「另：吳軍／吾君」。",
    ),
    ("079", 13): (
        "黃鶴之飛尚不得，", "不得", "不得過",
        "傳統異文，維基文庫單篇頁註「一作不得」，且全唐詩卷020與本書同作「尚不得」。",
    ),
    ("082", 5): (
        "將登太行雪暗天。", "暗天", "滿山",
        "傳統異文，維基文庫單篇頁註「另：滿山／暗天」，且全唐詩卷025與本書同作「雪暗天」。",
    ),
    ("085", 12): (
        "將進酒，", "將進酒", "（將）進酒",
        "維基文庫單篇頁將「將」字括注，全唐詩卷017與本書同作「將進酒」。",
    ),
    ("088", 19): (
        "欲往城南望城北。", "望城北", "忘南北",
        "傳統異文，維基文庫單篇頁註「另：忘南／望城」。",
    ),
    ("109", 0): None,  # Handled in L1 below
    ("109", 1): (
        "秋邊一雁聲。", "秋邊", "邊秋",
        "版本詞序異文，全唐詩卷225與本書同作「秋邊一雁聲」。",
    ),
    ("133", 3): (
        "雲峰隔水深。", "隔水", "水隔",
        "傳統異文，維基文庫單篇頁註「另：水隔／隔水」。",
    ),
    ("155", 7): (
        "自覺老煙波。", "老煙波", "洞庭波",
        "版本異文，全唐詩卷528與本書同作「自覺老煙波」。",
    ),
    ("188", 5): (
        "關塞蕭條行路難。", "路", "陸",
        "全唐詩與通行本皆作「行路難」，本書正確，係維基文庫單篇頁誤植作「行陸難」。",
    ),
    ("195", 6): (
        "今日龍鐘人共老，", "老", "棄",
        "版本異文，「人共老」與「人共棄」皆通。",
    ),
    ("198", 5): (
        "霄漢長懷捧日心。", "心", "新",
        "通行本皆作「捧日心」，本書正確，係維基文庫單篇頁誤植作「捧日新」。",
    ),
    ("204", 6): (
        "從今四海為家日，", "從今", "今逢",
        "版本異文，兩者文意皆通。",
    ),
    ("205", 1): (
        "自嫁黔婁百事乖。", "自嫁", "嫁與",
        "傳統異文，維基文庫單篇頁註「另：嫁與／自嫁」。",
    ),
    ("278", 3): (
        "水晶簾捲近秋河。", "秋", "銀",
        "傳統異文，維基文庫單篇頁註「另：銀／秋」（捲／卷為異體）。",
    ),
}

# Custom notes for notable variants
CUSTOM_VARIANT_REASONS = {
    ("047", 6): "版本異文，諸本並見「白雲飛」與「白雪飛」，原句可通。",
    ("068", 20): "版本異文，維基文庫單篇頁引註「令或作內」。",
    ("073", 50): "版本異文，歷代注本於封禪「七十有二代／七十有三代」兩說並存。",
    ("079", 6): "版本異文，通行本多作「始與」，敦煌卷與他本作「不與／乃與」。",
    ("086", 13): "版本異文，「邊亭」與「邊庭」於唐詩皆通。",
    ("099", 1): "唐代中書省稱紫微省，亦因省中植紫薇花而常通用作「紫薇」，屬版本通寫／異文。",
    ("108", 2): "版本異文，全唐詩卷225與本書同作「至今殘破膽」。",
    ("148", 7): "版本異文，通行各本並見「霍家親」與「蔡家親」。",
    ("184", 0): "著名版本異文，杜甫詩各本並見「三城戍」與「三奇戍」。",
    ("197", 5): "版本異文，古本並見「獨戍臨江」與「獨樹臨江」，皆可通。",
    ("222", 4): "版本異文，《唐詩三百首》通行本多作「誇針巧／誇鍼巧」，他本作「誇偏巧／誇纖巧」。",
    ("223", 0): "著名版本異文，明李攀龍《唐詩選》即註「堂一作香」，化用梁武帝「鬱金蘇合香」典故。",
    ("250", 1): "版本異文，流傳本並見「經冬復立春」與「經冬復歷春」，皆可讀通。",
    ("286", 3): "版本異文，全唐詩本與本書同作「瓜州」，維基文庫單篇頁作「瓜洲」。",
}


def main():
    with open(POEMS_JSON, "r", encoding="utf-8") as f:
        poems = json.load(f)["poems"]
    poems_by_id = {p["id"]: p for p in poems}

    with open(DIFF_JSON, "r", encoding="utf-8") as f:
        diff_data = json.load(f)
    candidates = diff_data["candidates"]

    # Index candidate ws_url by (id, line_idx)
    cand_by_key = {(c["id"], c["line_idx"]): c for c in candidates}
    typo_keys = {(t[0], t[1]) for t in CONFIRMED_TYPOS}

    # Build typos array
    typos_list = []
    for pid, line_idx, wrong, right, fixed_line, url_override, reason in CONFIRMED_TYPOS:
        poem = poems_by_id[pid]
        actual_line = poem["lines"][line_idx]
        assert wrong in actual_line, f"Mismatch in {pid} L{line_idx+1}: {wrong!r} not in {actual_line!r}"
        assert fixed_line != actual_line, f"No change in {pid} L{line_idx+1}"
        cand = cand_by_key.get((pid, line_idx))
        source_url = url_override or (cand["ws_url"] if cand else "")
        assert source_url.startswith("https://zh.wikisource.org/"), f"Bad URL for {pid}: {source_url}"
        typos_list.append({
            "id": pid,
            "title": poem["title"],
            "line": actual_line,
            "wrong": wrong,
            "right": right,
            "fixed_line": fixed_line,
            "source_url": source_url,
            "reason": reason,
        })

    # Build variants array from remaining candidates
    variants_list = []
    skipped_ortho_count = 0

    for c in candidates:
        key = (c["id"], c["line_idx"])
        if key in typo_keys:
            continue

        if key in SPECIAL_VARIANTS:
            spec = SPECIAL_VARIANTS[key]
            if spec is None:
                continue
            expected_line, wrong_s, right_s, reason_s = spec
            poem = poems_by_id[c["id"]]
            actual_line = poem["lines"][c["line_idx"]]
            assert actual_line == expected_line, f"Special line mismatch {key}: {actual_line!r} != {expected_line!r}"
            variants_list.append({
                "id": c["id"],
                "title": poem["title"],
                "line": actual_line,
                "wrong": wrong_s,
                "right": right_s,
                "source_url": c["ws_url"],
                "reason": reason_s,
            })
            continue

        # Filter out diffs where EVERY diff op is a pure ortho/ancient-variant pair
        non_ortho_ops = []
        for d in c["ws_diffs"]:
            pair = (d["our"], d["ws"])
            if pair in SKIP_ORTHO_PAIRS:
                continue
            non_ortho_ops.append(d)

        if not non_ortho_ops:
            skipped_ortho_count += 1
            continue

        poem = poems_by_id[c["id"]]
        actual_line = poem["lines"][c["line_idx"]]
        wrong_s = "／".join(d["our"] for d in non_ortho_ops if d["our"])
        right_s = "／".join(d["ws"] for d in non_ortho_ops if d["ws"])

        # Determine concise reason
        if key in CUSTOM_VARIANT_REASONS:
            reason_s = CUSTOM_VARIANT_REASONS[key]
        elif c.get("qts_diffs") == []:
            reason_s = f"版本異文，維基文庫全唐詩本（{c['qts_title']}）與本書一致，原句可通。"
        elif any(v.startswith(("另:", "另2:", "ref:")) for v in c.get("ws_variants", [])):
            reason_s = "傳統版本異文，維基文庫單篇頁亦併錄異文，原句文意通順。"
        else:
            reason_s = "版本異文，原句文意通順，不建議改動。"

        variants_list.append({
            "id": c["id"],
            "title": poem["title"],
            "line": actual_line,
            "wrong": wrong_s,
            "right": right_s,
            "source_url": c["ws_url"],
            "reason": reason_s,
        })

    output = {
        "typos": typos_list,
        "variants": variants_list,
    }

    # Write UTF-8 without BOM
    with open(TYPOS_OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
        f.write("\n")

    # Verify UTF-8 without BOM and schema integrity
    raw_bytes = TYPOS_OUT.read_bytes()
    assert not raw_bytes.startswith(b"\xef\xbb\xbf"), "File has UTF-8 BOM!"
    reloaded = json.loads(raw_bytes.decode("utf-8"))
    for t in reloaded["typos"]:
        assert set(t.keys()) == {"id", "title", "line", "wrong", "right", "fixed_line", "source_url", "reason"}
    for v in reloaded["variants"]:
        assert set(v.keys()) == {"id", "title", "line", "wrong", "right", "source_url", "reason"}

    print(f"SUCCESS! Wrote {TYPOS_OUT}")
    print(f"  typos:    {len(typos_list)}")
    print(f"  variants: {len(variants_list)}")
    print(f"  additional ortho/ancient-equivalent lines excluded: {skipped_ortho_count}")
    print("\n=== ALL 18 TYPOS ===")
    for i, t in enumerate(typos_list, 1):
        print(f"  {i:2d}. [{t['id']}] {t['title']}: {t['line']} -> {t['fixed_line']} ({t['wrong']}->{t['right']})")


if __name__ == "__main__":
    main()
