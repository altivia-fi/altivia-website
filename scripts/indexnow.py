#!/usr/bin/env python3
"""Tell Bing, Yandex, Seznam, Naver and other IndexNow search engines which pages changed.

Run it after a push has gone live, with the pages that are new or changed:

    python3 scripts/indexnow.py https://altivia.fi/blog/some-post/ https://altivia.fi/blog/
    python3 scripts/indexnow.py --all     # every page in sitemap.xml

The key file at the site root (df35f5f50079ac4ce716d12f15427bd2.txt) proves the site is ours; keep it there.
Google doesn't use IndexNow: it reads sitemap.xml (submit that once in Search Console).
"""

import json
import pathlib
import re
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
KEY = "df35f5f50079ac4ce716d12f15427bd2"
HOST = "altivia.fi"


def main():
    if "--all" in sys.argv:
        urls = re.findall(r"<loc>(.*?)</loc>", (ROOT / "sitemap.xml").read_text(encoding="utf-8"))
    else:
        urls = [a for a in sys.argv[1:] if a.startswith("https://" + HOST)]
    if not urls:
        sys.exit(__doc__)
    body = json.dumps(
        {"host": HOST, "key": KEY, "keyLocation": f"https://{HOST}/{KEY}.txt", "urlList": urls}
    ).encode()
    request = urllib.request.Request(
        "https://api.indexnow.org/indexnow",
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    with urllib.request.urlopen(request) as response:
        print(response.status, f"submitted {len(urls)} URLs")


if __name__ == "__main__":
    main()
