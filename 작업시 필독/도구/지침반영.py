#!/usr/bin/env python3
"""교정지에서 고친 문체 지침을 문서에 쓴다.

교정지 문체 창의 「지침 고치기」 로 고친 것은 STATE 의 「_지침」 칸에 실려 온다.
    { points: 문체 포인트 전체 글(고쳤을 때만), types: { "번호": 정의 글 } }

    python3 '작업시 필독/도구/지침반영.py' <받은 html> [--dry]

- points → 「문체 예시포함.md」 의 「다음 문체 개선 포인트」 줄부터 번호 포인트 덩이 끝까지를 갈아 끼운다
  (교정지가 싣는 바로 그 자리 — 통합교정지생성.read_style 과 같은 경계). 그 뒤의 글은 그대로다.
- types → 「문체 타입.md」 의 `## 번호` 절을 갈아 끼운다(없는 번호면 새 절). 파일이 없으면 틀의 기본값으로 만든 뒤 고친다.
- 쓰기 전에 고치기 전 문서를 `쓰레기통/` 에 한 벌 남긴다. 고친 것이 없으면 아무것도 안 쓴다.
- 한바퀴.py 는 받은 html 이 있으면 확정 전에 이걸 먼저 돌린다. 수정 바퀴에서는 클로드가 직접 돌린다.
"""
import argparse, json, os, re, shutil, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from 원고 import read, dig

HERE = os.path.dirname(os.path.abspath(__file__))
GK = "_지침"


def style_span(s):
    """read_style 이 싣는 자리 [a, b) — 「다음 문체 개선 포인트」 줄 머리부터 번호 포인트 덩이 끝까지."""
    a = s.find("다음 문체 개선 포인트")
    if a < 0:
        return None
    a = s.rfind("\n", 0, a) + 1
    pos, seen = a, False
    for line in s[a:].split("\n"):
        if re.match(r"\s*\d+\s*\.", line):
            seen = True
        elif seen and not line.strip():
            break
        pos += len(line) + 1
    return a, min(pos, len(s))


def default_types():
    tpl = read(os.path.join(HERE, "통합교정지틀.html"))
    return json.loads("[" + re.search(r"const LV = \[null,\n(.*?)\];\n", tpl, re.S).group(1) + "]")


def write_types(path, types, head):
    out = head + [""]
    for n in sorted(types):
        out += ["## %d" % n, "", types[n].strip(), ""]
    return "\n".join(out)


def backup(path, trash, stamp):
    if os.path.exists(path):
        os.makedirs(trash, exist_ok=True)
        shutil.copy2(path, os.path.join(trash, "%s.bak-지침전-%s" % (os.path.basename(path), stamp)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html", help="교정지에서 보내 온 html")
    ap.add_argument("--style", default="작업시 필독/문체 예시포함.md")
    ap.add_argument("--types", default="작업시 필독/문체 타입.md")
    ap.add_argument("--trash", default="쓰레기통")
    ap.add_argument("--dry", action="store_true", help="쓰지 않고 무엇이 바뀔지만 찍는다")
    ap.add_argument("--quiet", action="store_true", help="고친 지침이 없으면 아무것도 찍지 않는다(한바퀴용)")
    x = ap.parse_args()

    st = dig(read(x.html), 'let STATE = {', "{")
    g = st.get(GK) or {}
    points = g.get("points")
    types = {int(k): v for k, v in (g.get("types") or {}).items() if str(v).strip()}
    if not isinstance(points, str) and not types:
        if not x.quiet:
            print("교정지에서 고친 문체 지침이 없다.")
        return
    print("\n── 문체 지침 반영 ─────────────────────────────", flush=True)
    stamp = time.strftime("%m%d-%H%M%S")

    if isinstance(points, str) and points.strip():
        s = read(x.style) if os.path.exists(x.style) else ""
        span = style_span(s)
        new = points.strip()
        if "다음 문체 개선 포인트" not in new:
            sys.exit("고친 포인트에 「다음 문체 개선 포인트」 줄이 없다 — 교정지가 다음에 못 읽는다. 아무것도 안 썼다.")
        s2 = (s[:span[0]] + new + s[span[1]:]) if span else (s.rstrip("\n") + "\n\n" + new + "\n")
        print("포인트: %s — %d자 → %d자" % (x.style, len(s[span[0]:span[1]]) if span else 0, len(new)))
        if not x.dry:
            backup(x.style, x.trash, stamp)
            os.makedirs(os.path.dirname(x.style) or ".", exist_ok=True)
            open(x.style, "w", encoding="utf-8").write(s2)

    if types:
        if os.path.exists(x.types):
            s = read(x.types)
            parts = re.split(r"^##\s*(\d+)\s*$", s, flags=re.M)
            head = parts[0].rstrip("\n").split("\n")
            cur = {int(n): body.strip() for n, body in zip(parts[1::2], parts[2::2])}
        else:
            head = ["# 문체 타입", "", "> 교정지 「문체 수정」 창의 타입 정의. `## 번호` 절 하나가 타입 하나다."]
            cur = {i: t for i, t in enumerate(default_types(), 1)}
        for n, t in sorted(types.items()):
            print("타입 %d: %s" % (n, "새로" if n not in cur else "고침"))
            cur[n] = t.strip()
        if sorted(cur) != list(range(1, len(cur) + 1)):
            sys.exit("타입 번호가 1 부터 빠짐없이 이어지지 않는다: %s. 아무것도 안 썼다." % sorted(cur))
        if not x.dry:
            backup(x.types, x.trash, stamp)
            open(x.types, "w", encoding="utf-8").write(write_types(x.types, cur, head))

    print("(보기만 했다)" if x.dry else "문서에 썼다. 교정지를 다시 만들면 새 지침이 실린다.")


if __name__ == "__main__":
    main()
