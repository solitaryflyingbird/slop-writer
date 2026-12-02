#!/usr/bin/env python3
"""루트의 작업본 *.md 에서 본문만 뽑아 `본문/NN.txt` 로 쓴다.

`본문/` 은 산출물 칸이다. 손으로 고치지 않는다 — 루트 md 를 고치고 다시 뽑는다.
머리말(확정본·시점·문체·아크)과 맨 끝 「N화 끝」 표시는 뺀다. 본문만 남긴다.

사용 (작품 루트에서):
    python3 '작업시 필독/도구/본문추출.py'
"""
import glob, os, sys, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from 공통 import BREAK
from 원고 import body_of, drop_end, ep_order, nchar, paras, read


def extract(f):
    """원고 하나 → (본문 파일 이름, 문단들). 끝표시는 교정지와 같이 맨 끝 것만 뗀다."""
    num, sub = ep_order(f)
    # 머리말은 첫 `---` 앞까지다. 없으면 통째로 본문으로 본다.
    ps = drop_end(paras(body_of(read(f), rest=True)))
    return "본문/%02d%s.txt" % (num, sub), ps


def main():
    os.makedirs("본문", exist_ok=True)
    # 「5화b」 같은 갈래는 번호 뒤 글자까지 파일 이름에 넣는다. 안 그러면 05.txt 를 덮는다.
    files = sorted(glob.glob("*화*.md"), key=ep_order)
    if not files:
        raise SystemExit("루트에 *화*.md 가 없다.")
    for f in files:
        out, ps = extract(f)
        open(out, "w", encoding="utf-8").write("\n\n".join(ps) + "\n")
        chars = sum(nchar(p) for p in ps if p != BREAK)
        print("  %s   %3d문단 %5d자   ← %s"
              % (out, len(ps), chars, unicodedata.normalize("NFC", f)))


if __name__ == "__main__":
    main()
