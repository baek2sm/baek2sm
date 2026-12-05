"""Kaggle 프로필에서 Competitions 순위를 읽어 배지 SVG를 만든다.

Kaggle 공식 API에는 개인 랭킹이 없어서, 프로필 페이지가 쓰는 내부 API를 호출한다.
실패하면 기존 배지를 그대로 두고 0이 아닌 코드로 끝난다.
"""

import http.cookiejar
import json
import math
import sys
import urllib.parse
import urllib.request
from pathlib import Path

USER = "seungbaek"
OUT = Path(__file__).resolve().parent.parent / "assets" / "kaggle-badge.svg"
UA = "Mozilla/5.0 (profile-badge)"


def fetch_profile(user: str) -> dict:
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    opener.addheaders = [("User-Agent", UA)]
    opener.open(f"https://www.kaggle.com/{user}", timeout=30).read()
    xsrf = next((c.value for c in jar if c.name == "XSRF-TOKEN"), "")
    req = urllib.request.Request(
        "https://www.kaggle.com/api/i/users.ProfileService/GetProfile",
        data=json.dumps({"userName": user}).encode(),
        headers={"Content-Type": "application/json", "x-xsrf-token": xsrf},
        method="POST",
    )
    with opener.open(req, timeout=30) as res:
        return json.load(res)


def competitions_summary(profile: dict) -> dict:
    for s in profile.get("achievementSummaries", []):
        if s.get("summaryType") == "USER_ACHIEVEMENT_TYPE_COMPETITIONS":
            return s
    raise ValueError("Competitions summary not found")


def main() -> int:
    s = competitions_summary(fetch_profile(USER))
    top = max(1, math.ceil(float(s["rankPercentage"]) * 100))
    message = f"Top {top}%"
    url = "https://img.shields.io/badge/" + urllib.parse.quote(
        f"Kaggle Rank-{message.replace('-', '--')}-20BEFF"
    ) + "?style=flat-square&logo=kaggle&logoColor=white"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    svg = urllib.request.urlopen(req, timeout=30).read()
    if not svg.lstrip().startswith(b"<svg"):
        raise ValueError("shields.io did not return an SVG")
    OUT.parent.mkdir(exist_ok=True)
    changed = not OUT.exists() or OUT.read_bytes() != svg
    if changed:
        OUT.write_bytes(svg)
    print(f"{message} (rank {s.get('rankCurrent')}/{s.get('rankOutOf')}) {'updated' if changed else 'unchanged'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
