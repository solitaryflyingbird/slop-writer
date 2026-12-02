#!/usr/bin/env python3
"""문체 6 · 티 빼기 검사 (2026-10-31).

원고 md 의 칸마다 번역투·쇠맛 패턴에 걸린 줄과 리듬 지표를 뽑는다.
패턴은 **통합교정지틀.html 의 T6 배열을 그대로 읽는다.** 여기서 따로 정의하지
않는다. 편집기 문체 창 6번이 보여 주는 숫자와 같아야 하기 때문이다.

    python3 "작업시 필독/도구/티검사.py" "초고 세 안/46화i 속도형 3천.md"
    python3 "작업시 필독/도구/티검사.py" 원고.md --cells 6,7      # 칸 번호(1부터)
    python3 "작업시 필독/도구/티검사.py" 원고.md --quiet          # 칸별 걸린 줄 없이 지표만

기준선은 프로젝트 맨 위의 정식 원고(「N화 제목.md」) 전체 평균이다.
걸렸다고 다 틀린 문장은 아니다. 사람이 볼 줄을 고르는 그물이다.
"""
import argparse
import glob
import json
import os
import re
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from 공통 import BREAK

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TPL = os.path.join(HERE, "통합교정지틀.html")

FRAG = re.compile(r"[^다요나지네까]\.$")
SENT = re.compile(r"[^.?!]*[.?!]+")


def rnd(v, d=0):
    """JS Math.round 와 같은 반올림. 파이썬 round 는 .5 를 짝수로 보내서 화면 숫자와 어긋난다."""
    k = 10 ** d
    return int(v * k + 0.5) / k if d else int(v + 0.5)


def load_t6():
    s = open(TPL, encoding="utf-8").read()
    a = "const T6 = "
    if s.count(a) != 1:
        sys.exit("통합교정지틀.html 에서 T6 배열을 못 찾았다")
    arr, _ = json.JSONDecoder().raw_decode(s[s.index(a) + len(a):])
    lim = re.search(r"const T6LIM = \{ frag: (\d+), comma: (\d+) \}", s)
    return [(k, n, re.compile(p)) for k, n, p in arr], (int(lim.group(1)), int(lim.group(2)))


def cells_of(path):
    """칸(비트)마다 문단들. 머리말은 `---` 한 줄로 가른다(생성기와 다른 옛 규칙 그대로).
    인용 · 제목 · 삽화 줄은 문체 셈에서 뺀다."""
    t = open(path, encoding="utf-8").read()
    body = t.split("\n---\n", 1)[1] if "\n---\n" in t else t
    out = []
    for c in body.split(BREAK):
        ps = [p.strip() for p in c.strip().split("\n\n") if p.strip()]
        ps = [p for p in ps if not p.startswith(">") and not p.startswith("#") and not p.startswith("![")]
        out.append(ps)
    return out


def scan(ps, T6):
    """편집기 t6scan 과 같은 계산."""
    hits, sents = [], []
    last, run = "", 1
    for p in ps:
        talk = p[:1] in "\"'"
        for k, n, rx in T6:
            if (k == "번역" or not talk) and rx.search(p):
                hits.append((k, n, p))
        if talk:
            last, run = "", 1
            continue
        for x in (SENT.findall(p) or [p]):
            x = x.strip()
            if x:
                sents.append(x)
        end = p.split()[-1] if p.split() else ""
        if end and end == last:
            run += 1
            if run == 3:
                hits.append(("쇠맛", "셋씩 나열", p))
        else:
            run = 1
        last = end
    n = len(sents) or 1
    L = [len(x) for x in sents] or [0]
    return {
        "hits": hits,
        "sents": len(sents),
        "frag": rnd(sum(1 for x in sents if FRAG.search(x)) / n * 100),
        "comma": rnd(sum(1 for x in sents if "," in x) / n * 100),
        "sd": rnd(statistics.pstdev(L), 1),
        "geot": round(sum(p.count("것") for p in ps if p[:1] not in "\"'") /
                      max(1, sum(len(p) for p in ps if p[:1] not in "\"'")) * 1000, 1),
    }


def baseline(T6, skip):
    rows = []
    for f in sorted(glob.glob(os.path.join(ROOT, "*화 *.md"))):
        if os.path.abspath(f) == os.path.abspath(skip):
            continue
        if not re.match(r"\d+화 ", os.path.basename(f)):
            continue
        ps = [p for c in cells_of(f) for p in c]
        if len(ps) < 30:
            continue
        rows.append(scan(ps, T6))
    if not rows:
        return None
    return {k: round(statistics.mean(r[k] for r in rows), 1) for k in ("frag", "comma", "sd", "geot")} | {"n": len(rows)}


def line(r):
    tr = sum(1 for h in r["hits"] if h[0] == "번역")
    return ("번역투 %d · 쇠맛 %d · 조각문 %d%% · 쉼표 문장 %d%% · 길이 편차 %.1f · 것 %.1f/천자"
            % (tr, len(r["hits"]) - tr, r["frag"], r["comma"], r["sd"], r["geot"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("md")
    ap.add_argument("--cells", default="")
    ap.add_argument("--quiet", action="store_true")
    x = ap.parse_args()
    T6, (lf, lc) = load_t6()
    cells = cells_of(x.md)
    want = {int(v) for v in x.cells.split(",") if v.strip()} or set(range(1, len(cells) + 1))
    allps = [p for i, c in enumerate(cells, 1) if i in want for p in c]
    tot = scan(allps, T6)
    print("== %s (칸 %s)" % (os.path.basename(x.md), ",".join(map(str, sorted(want)))))
    print("  전체  " + line(tot))
    warn = []
    if tot["frag"] > lf:
        warn.append("조각문 %d%% > 경고선 %d%%" % (tot["frag"], lf))
    if tot["comma"] > lc:
        warn.append("쉼표 문장 %d%% > 경고선 %d%%" % (tot["comma"], lc))
    b = baseline(T6, x.md)
    if b:
        print("  기준  조각문 %.1f%% · 쉼표 문장 %.1f%% · 길이 편차 %.1f · 것 %.1f/천자  (정식 원고 %d화 평균)"
              % (b["frag"], b["comma"], b["sd"], b["geot"], b["n"]))
        if tot["sd"] < b["sd"] - 2:
            warn.append("문장 길이 편차 %.1f < 기준 %.1f - 2 (길이가 고르다)" % (tot["sd"], b["sd"]))
    for w in warn:
        print("  경고  " + w)
    for i, c in enumerate(cells, 1):
        if i not in want:
            continue
        r = scan(c, T6)
        if not r["hits"]:
            continue
        print("\n  [%d칸] %s" % (i, line(r)))
        if x.quiet:
            continue
        for k, n, p in r["hits"]:
            print("    %s · %-10s %s" % (k, n, p if len(p) <= 70 else p[:70] + "…"))


if __name__ == "__main__":
    main()
