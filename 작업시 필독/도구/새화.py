#!/usr/bin/env python3
"""새화 — 빈 화 원고 하나를 만든다 (2026-12-05).

    python3 '작업시 필독/도구/새화.py' 1 "마왕군 인사팀"     → 1화 마왕군 인사팀.md

머리말 구분선까지 맞춘 빈 원고다. 교정지에 실으면 「아직 본문이 없다」 화면과
본문화 단추가 뜬다. 같은 번호 원고가 이미 있으면 만들지 않는다.
「작업시 필독/설정집.md」 가 없으면 빈 틀도 같이 만든다(2026-12-07) — 교정지에 설정집 탭이 늘 선다.
"""
import argparse, glob, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from 원고 import EP_NUM, NOTES_PATH, SEP, make_notes


def main():
    ap = argparse.ArgumentParser(description="빈 화 원고를 만든다.")
    ap.add_argument("num", type=int, help="화 번호")
    ap.add_argument("title", help="제목")
    ap.add_argument("--memo", default="", help="머리말 메모 한 줄 (교정지에 안 실린다)")
    x = ap.parse_args()

    title = re.sub(r'[\\/:*?"<>|]', " ", x.title).strip()
    if not title:
        sys.exit("제목이 비었다.")
    for f in glob.glob("*.md"):
        m = EP_NUM.match(os.path.basename(f))
        if m and int(m.group(1)) == x.num and not m.group(2):
            sys.exit("%d화 원고가 이미 있다: %s" % (x.num, f))
    path = "%d화 %s.md" % (x.num, title)
    head = "# %d화 — %s\n\n> %s" % (x.num, title, x.memo.strip() or "메모 — 교정지에 실리지 않는다.")
    open(path, "w", encoding="utf-8").write(head + SEP)
    print("새 화: %s" % path)
    if make_notes():
        print("설정집 틀: %s — 교정지 「설정집」 탭에서 항목을 더한다" % NOTES_PATH)


if __name__ == "__main__":
    main()
