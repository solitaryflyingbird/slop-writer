#!/usr/bin/env python3
"""원고 md → 비트 교정지 HTML. 아티팩트로 올려 비트마다 지침을 적고 한 번에 복사해 온다.

사용 (작품 루트에서):
    python3 '작업시 필독/도구/교정지생성.py' '<원고>.md' --beats beats.txt --out ep4-proof.html

beats.txt — 한 줄이 비트 하나. `제목<TAB>시작 문단 전문`
같은 문단이 여러 번 나오면 뒤에 `#2` 처럼 몇 번째인지 붙인다.

    검문소<TAB>아흐레째에 검문소가 나왔다.
    협곡<TAB>협곡에서 넷이 붙었다.

머리말(인용 블록)과 맨 끝 `**N화 끝**`은 자동으로 빠진다.
로컬 저장 키는 --key 로 준다(화마다 달라야 메모가 안 섞인다).
"""
import argparse, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from 공통 import BREAK
from 원고 import body_of, drop_end, manual_beats, paras as split_paras, parse_beats_file as parse_beats, read


TPL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "교정지틀.html")


def paras(path):
    return drop_end(split_paras(body_of(read(path))))


def beats(ps, rows):
    """구판 비트: 손으로 정한 경계로만 자르고 id 는 b01 … (화 열쇠 없이)."""
    return [{"id": "b%02d" % (j + 1), **b} for j, b in enumerate(manual_beats(ps, rows))]


def main():
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("src")
    ap.add_argument("--beats")
    ap.add_argument("--out")
    ap.add_argument("--key")
    ap.add_argument("--title")
    ap.add_argument("--sub", default="")
    a = ap.parse_args()

    ps = paras(a.src)
    if not a.beats:
        for i, p in enumerate(ps):
            print("%3d  %s" % (i, p[:70]))
        print("\n비트 경계를 정해 beats.txt로 만든 뒤 --beats 로 다시 실행할 것.")
        return

    bs = beats(ps, parse_beats(a.beats))
    name = a.title or os.path.basename(a.src)[:-3]
    key = a.key or re.sub(r"[^0-9A-Za-z가-힣]", "", name) + "-proof-v1"
    tpl = open(TPL_PATH, encoding="utf-8").read()
    tpl = (tpl.replace("%TITLE%", name)
              .replace("%SUB%", a.sub)
              .replace("%KEY%", key)
              .replace("%DATA%", json.dumps(bs, ensure_ascii=False)))
    out = a.out or (name + " 교정지.html")
    open(out, "w", encoding="utf-8").write(tpl)
    total = sum(len(p) for b in bs for p in b["ps"] if p != BREAK)
    print("생성: %s — 비트 %d · %d문단 %d자" % (out, len(bs), len(ps), total))


if __name__ == "__main__":
    main()
