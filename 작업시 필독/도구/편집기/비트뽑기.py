#!/usr/bin/env python3
"""3스타일 HTML → 비트 편집기 HTML 생성.

사용 (작품 루트에서):
    # 1단계 — 문단 목록 확인하고 비트 경계 정하기
    python3 '작업시 필독/도구/편집기/비트뽑기.py' '4화 3스타일.html'

    # 2단계 — 경계표를 넣어 편집기 생성
    python3 '작업시 필독/도구/편집기/비트뽑기.py' '4화 3스타일.html' \
        --num 4 --title '검은 교복' --beats beats.txt

beats.txt 형식 — 한 줄이 비트 하나. 탭 또는 쉼표로 구분.
    비트이름, web시작-web끝, lano시작-lano끝, hard시작-hard끝
끝 번호는 포함하지 않는다(파이썬 슬라이스와 같음). 1단계 출력의 번호를 그대로 쓴다.

    도입 — 큰길로, 0-4, 0-2, 0-1
    인간, 인간, 인간, 4-8, 2-3, 1-2

비트 이름에 쉼표가 있으면 탭으로 구분할 것.
"""
import re, sys, html, json, os, argparse

STYLES = [("web", "a"), ("lano", "b"), ("hard", "c")]
HERE = os.path.dirname(os.path.abspath(__file__))


def extract(path):
    """3스타일 HTML에서 문체별 문단 배열을 뽑는다. 검토용 박스는 버린다."""
    s = open(path, encoding="utf-8").read()
    out = {}
    for key, aid in STYLES:
        m = re.search(r'<article id="%s">(.*?)</article>' % aid, s, re.S)
        if not m:
            sys.exit(f"'{path}' 안에 <article id=\"{aid}\">가 없다.")
        art = m.group(1)
        for pat in [r'<div class="meta">.*?</div>',
                    r'<div class="note">.*?</div>\s*$',
                    r'<div class="end">.*?</div>',
                    r'<h2>.*?</h2>']:
            art = re.sub(pat, "", art, flags=re.S)
        paras = []
        for pm in re.finditer(r'<p[^>]*>(.*?)</p>|<div class="br">\*\*\*</div>', art, re.S):
            if pm.group(1) is None:
                paras.append("***")
            else:
                t = html.unescape(re.sub(r"<[^>]+>", "", pm.group(1))).strip()
                if t:
                    paras.append(t)
        out[key] = paras
    return out


def dump(data):
    """1단계 — 번호 붙인 문단 목록. 이걸 보고 비트 경계를 정한다."""
    for key, _ in STYLES:
        print(f"=== {key} ({len(data[key])}문단) ===")
        for i, p in enumerate(data[key]):
            print(f"{i:3d}  {p[:60]}")
        print()


def parse_beats(path):
    rows = []
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t") if "\t" in line else line.rsplit(",", 3)
        if len(parts) != 4:
            sys.exit(f"칸이 4개가 아니다: {line}")
        title = parts[0].strip()
        rng = []
        for r in parts[1:]:
            a, b = r.strip().split("-")
            rng.append((int(a), int(b)))
        rows.append((title, rng))
    return rows


def build(data, rows, num, title):
    beats = []
    for i, (btitle, rng) in enumerate(rows):
        beats.append({
            "id": f"b{i+1:02d}",
            "title": btitle,
            "v": {key: data[key][rng[j][0]:rng[j][1]] for j, (key, _) in enumerate(STYLES)},
        })

    # 커버리지 검증 — 문단이 하나라도 빠지면 확정본에서 사라진다
    ok = True
    for key, _ in STYLES:
        used = sum(len(b["v"][key]) for b in beats)
        mark = "OK" if used == len(data[key]) else "!!! 누락"
        if used != len(data[key]):
            ok = False
        print(f"{key}: {used}/{len(data[key])} 문단 사용  {mark}")
    if not ok:
        print("\n경계표가 문단을 다 덮지 않는다. 범위를 다시 확인할 것.")

    tpl = open(os.path.join(HERE, "편집기틀.html"), encoding="utf-8").read()
    tpl = tpl.replace("<title>N화 편집기</title>", f"<title>{num}화 편집기 — {title}</title>")
    tpl = tpl.replace("<h1>N화 — 제목</h1>", f"<h1>{num}화 — {title}</h1>")
    tpl = re.sub(r'window\.EP = \{[^}]*\};',
                 f'window.EP = {{ num: {num}, title: "{title}", key: "ep{num}" }};', tpl)
    tpl = re.sub(r'window\.BEATS = \[.*?\n\];',
                 "window.BEATS = " + json.dumps(beats, ensure_ascii=False, indent=1) + ";",
                 tpl, flags=re.S)
    return tpl, len(beats)


def main():
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("src")
    ap.add_argument("--beats")
    ap.add_argument("--num", type=int)
    ap.add_argument("--title", default="")
    ap.add_argument("--out")
    a = ap.parse_args()

    data = extract(a.src)
    if not a.beats:
        dump(data)
        print("비트 경계를 정해 beats.txt로 만든 뒤 --beats 로 다시 실행할 것.")
        return

    rows = parse_beats(a.beats)
    page, n = build(data, rows, a.num, a.title)
    out = a.out or f"{a.num}화 편집기.html"
    open(out, "w", encoding="utf-8").write(page)
    print(f"\n생성: {out}  (비트 {n}개)")
    print("브라우저에서 열 것 — 미리보기 패널은 JS를 차단한다.")


if __name__ == "__main__":
    main()
