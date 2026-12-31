#!/usr/bin/env python3
"""Download the plain-text edition of Project Gutenberg ebook #52323 once."""

import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
URL = "https://www.gutenberg.org/cache/epub/52323/pg52323.txt"
DEST = ROOT / "data" / "source" / "pg52323.txt"
USER_AGENT = "Python-urllib/{}.{}".format(sys.version_info.major, sys.version_info.minor)


def main():
    if DEST.exists():
        print("Already present: {}".format(DEST))
        return

    DEST.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(URL, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        body = response.read()
    DEST.write_bytes(body)
    print("Saved {} bytes to {}".format(len(body), DEST))


if __name__ == "__main__":
    main()
