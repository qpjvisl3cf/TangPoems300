#!/usr/bin/env python3
"""產生每首詩內文用的內嵌楷書字型：assets/fonts/<編號>.woff2。

詩文（data/poems.json 的 lines）改字或增刪詩作後，先執行本腳本，再執行 build.py。

需要的套件：
    pip install fonttools==4.69.1 brotli==1.2.1

字型來源：全字庫正楷體 TW-Kai，Version 11512.1（數位發展部）
    網址：https://data.cns11643.gov.tw/opendata/Fonts_Kai.zip
    SHA-256：adabef0b95ea06cc203c6e6a93fe406f6f8992ff8b910b34b7692ea51f5320b9
    授權：SIL Open Font License 1.1（聲明與全文見 assets/fonts/OFL.txt）
原始字型檔很大，不放進本專案，請自行下載。官方更新字型後 SHA-256 會不同，
須先確認新版的授權與字形，再改下面的 SOURCE_SHA256。

用法：
    python make_fonts.py <Fonts_Kai.zip 的路徑>
"""

import hashlib
import io
import json
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

SOURCE_SHA256 = "adabef0b95ea06cc203c6e6a93fe406f6f8992ff8b910b34b7692ea51f5320b9"
SOURCE_MEMBER = "TW-Kai.ttf"

ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / "data" / "poems.json"
FONTS_DIR = ROOT / "assets" / "fonts"
WORKERS = 8

_base_font = None


def subset_font(source, chars, flavor=None):
    """擷取 chars 的字形，保留直排替換與版權欄位；不寫入目前時間，讓結果可重現。"""
    options = subset.Options()
    options.flavor = flavor
    options.layout_features = ["vert", "vrt2"]
    options.name_IDs = ["*"]
    options.name_languages = ["*"]
    options.notdef_outline = True
    options.drop_tables += ["FFTM"]
    font = TTFont(io.BytesIO(source), lazy=True, recalcTimestamp=False)
    subsetter = subset.Subsetter(options)
    subsetter.populate(text=chars)
    subsetter.subset(font)
    font.flavor = flavor
    output = io.BytesIO()
    font.save(output)
    return output.getvalue()


def init_worker(base_font):
    global _base_font
    _base_font = base_font


def make_poem_font(chars):
    return subset_font(_base_font, chars, "woff2")


def main():
    if len(sys.argv) != 2:
        sys.exit("用法：python make_fonts.py <Fonts_Kai.zip 的路徑>")
    archive = Path(sys.argv[1]).read_bytes()
    if hashlib.sha256(archive).hexdigest() != SOURCE_SHA256:
        sys.exit("錯誤：字型壓縮檔的 SHA-256 不符，未產生任何檔案。")
    with zipfile.ZipFile(io.BytesIO(archive)) as bundle:
        source = bundle.read(SOURCE_MEMBER)

    with DATA_FILE.open("r", encoding="utf-8") as handle:
        poems = json.load(handle)["poems"]
    poem_chars = {
        str(poem["id"]): "".join(sorted(set("".join(poem["lines"])))) for poem in poems
    }
    all_chars = "".join(sorted(set("".join(poem_chars.values()))))

    cmap = TTFont(io.BytesIO(source), lazy=True).getBestCmap()
    missing = [char for char in all_chars if ord(char) not in cmap]
    if missing:
        sys.exit("錯誤：字型缺字，未產生任何檔案：" + "".join(missing))

    # 先縮成全書用字的小字型，再逐首擷取，比每次讀取完整字型快很多。
    base_font = subset_font(source, all_chars)
    with ProcessPoolExecutor(
        WORKERS, initializer=init_worker, initargs=(base_font,)
    ) as pool:
        fonts = list(pool.map(make_poem_font, poem_chars.values(), chunksize=8))

    FONTS_DIR.mkdir(parents=True, exist_ok=True)
    for poem_id, font in zip(poem_chars, fonts):
        (FONTS_DIR / (poem_id + ".woff2")).write_bytes(font)
    print("已產生 {} 個字型檔，共 {} bytes".format(len(fonts), sum(map(len, fonts))))


if __name__ == "__main__":
    main()
