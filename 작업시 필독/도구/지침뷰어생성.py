#!/usr/bin/env python3
"""md 여러 개를 탭 하나짜리 읽기용 페이지로 묶는다.
사용: python3 '작업시 필독/도구/지침뷰어생성.py'   (작품 루트에서)

기본은 「작업시 필독」이다. `--src` 로 다른 폴더를 묶을 수도 있다 — 설계·청사진을
폰에서 읽으려면 그쪽을 묶어 아티팩트로 올린다.

    python3 '작업시 필독/도구/지침뷰어생성.py' --src 설계/청사진 \
        --out 설계뷰어.html --kicker "내 작품 · 설계"

md가 원본이고 이 페이지는 읽기 전용 사본이다. 지침을 고칠 때는 md를 고치고
이 스크립트를 다시 돌린다. 설정집 HTML은 건드리지 않는다 — 그쪽은 격자 데이터와
인라인 JS가 들어 있어 손대면 깨질 수 있고, 지침류는 화마다 바뀌기 때문이다.

탭은 CSS-only(라디오+:checked). 미리보기 패널이 인라인 JS를 막으므로."""
import argparse, glob, html as H, os, re, unicodedata

ORDER = ["작업방식", "한 화 플롯", "지침", "템포 끊는 예시", "문체 예시포함", "호칭표", "운영방안"]

def nfc(s):
    """macOS는 파일명을 NFD로 돌려준다. 비교 전에 NFC로 맞춘다."""
    return unicodedata.normalize("NFC", s)

def name(path):
    return nfc(os.path.basename(path)[:-3])

def key(path):
    n = name(path)
    for i, k in enumerate(ORDER):
        if n.startswith(k): return (i, n)
    return (len(ORDER), n)

def inline(t):
    t = H.escape(t)
    t = re.sub(r'`([^`]+)`', r'<code>\1</code>', t)
    t = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', t)
    t = re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)', r'<em>\1</em>', t)
    t = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', t)
    return t

def render(md):
    out, i, lines = [], 0, md.split("\n")
    while i < len(lines):
        l = lines[i]
        if l.startswith("```"):
            buf = []; i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                buf.append(H.escape(lines[i])); i += 1
            out.append("<pre>%s</pre>" % "\n".join(buf)); i += 1; continue
        if re.match(r'^\s*\|', l) and i+1 < len(lines) and re.match(r'^\s*\|[\s:|-]+\|\s*$', lines[i+1]):
            cells = lambda s: [c.strip() for c in s.strip().strip("|").split("|")]
            head = cells(l); i += 2; rows = []
            while i < len(lines) and re.match(r'^\s*\|', lines[i]):
                rows.append(cells(lines[i])); i += 1
            th = "".join("<th>%s</th>" % inline(c) for c in head)
            tb = "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % inline(c) for c in r) for r in rows)
            out.append('<div class="tw"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (th, tb))
            continue
        m = re.match(r'^(#{1,4})\s+(.*)', l)
        if m:
            n = len(m.group(1)); out.append("<h%d>%s</h%d>" % (n+1, inline(m.group(2)), n+1)); i += 1; continue
        if re.match(r'^---+\s*$', l):
            out.append("<hr>"); i += 1; continue
        if re.match(r'^\s*[-*]\s+', l) or re.match(r'^\s*\d+\.\s+', l):
            ordered = bool(re.match(r'^\s*\d+\.', l)); items = []
            while i < len(lines) and (re.match(r'^\s*[-*]\s+', lines[i]) or re.match(r'^\s*\d+\.\s+', lines[i])):
                items.append(inline(re.sub(r'^\s*(?:[-*]|\d+\.)\s+', '', lines[i]))); i += 1
            tag = "ol" if ordered else "ul"
            out.append("<%s>%s</%s>" % (tag, "".join("<li>%s</li>" % x for x in items), tag)); continue
        if l.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].startswith(">"):
                buf.append(inline(lines[i].lstrip("> ").rstrip())); i += 1
            out.append("<blockquote>%s</blockquote>" % "<br>".join(buf)); continue
        if l.strip():
            buf = []
            while i < len(lines) and lines[i].strip() and not re.match(r'^(#{1,4}\s|\s*[-*]\s|\s*\d+\.\s|>|```|---+\s*$|\s*\|)', lines[i]):
                buf.append(lines[i].rstrip()); i += 1
            # 첫 줄이 이미 멈춤 조건에 걸리면 안쪽 while 이 한 번도 안 돌고
            # i 가 그대로여서 **바깥 while 이 영원히 돈다.** 실제로 걸렸다 —
            # 용어표 한가운데에 설명 문단을 끼워 넣었더니 머리 없는 `|` 줄이
            # 남았고, 표 분기도 문단 분기도 그 줄을 못 먹었다.
            # 못 먹는 줄은 그냥 한 줄짜리 문단으로 내보내고 넘어간다.
            if not buf:
                out.append("<p>%s</p>" % inline(l.strip())); i += 1; continue
            out.append("<p>%s</p>" % inline(" ".join(buf)))
            continue
        i += 1
    return "\n".join(out)

def build(docs, kicker, title):
    radios = "\n".join('<input class="tabin" type="radio" name="d" id="d%d"%s>' % (i, " checked" if i == 0 else "")
                       for i in range(len(docs)))
    labels = "\n".join('  <label for="d%d">%s</label>' % (i, H.escape(name(p)))
                       for i, p in enumerate(docs))
    sel_l = ",\n".join('#d%d:checked ~ nav label[for="d%d"]' % (i, i) for i in range(len(docs)))
    sel_a = ",\n".join('#d%d:checked ~ #a%d' % (i, i) for i in range(len(docs)))
    arts = "\n\n".join('<article id="a%d">\n%s\n</article>' % (i, render(open(p, encoding="utf-8").read()))
                       for i, p in enumerate(docs))
    return (PAGE.replace("%SEL_L%", sel_l).replace("%SEL_A%", sel_a)
                .replace("%RADIOS%", radios).replace("%LABELS%", labels).replace("%ARTS%", arts)
                .replace("%KICKER%", kicker).replace("%TITLE%", title))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="작업시 필독", help="묶을 md 가 있는 폴더")
    ap.add_argument("--out", default="", help="내보낼 html. 없으면 <src>/필독 전체보기.html")
    ap.add_argument("--title", default="작업시 필독", help="브라우저 탭 제목")
    ap.add_argument("--kicker", default="AGE OF ROMANCE &middot; 작업시 필독",
                    help="페이지 위에 찍는 한 줄")
    x = ap.parse_args()
    docs = sorted(glob.glob(os.path.join(x.src, "*.md")), key=key)
    if not docs:
        raise SystemExit("작업시 필독/ 에 md가 없다.")
    out = x.out or os.path.join(x.src, "필독 전체보기.html")
    open(out, "w", encoding="utf-8").write(build(docs, x.kicker, x.title))
    print("빌드 완료: %s — %s" % (out, ", ".join(name(p) for p in docs)))


PAGE = """<!DOCTYPE html>
<html lang="ko"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%TITLE%</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@400;600&family=Noto+Sans+KR:wght@400;500;700&display=swap" rel="stylesheet">
<style>
:root{--bg:#f6f3ec;--ink:#23211d;--dim:#6f6a60;--line:#ddd6c8;--accent:#8a3a2e;--box:#efeade}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#16161a;--ink:#e6e2da;--dim:#95908a;--line:#33333c;--accent:#d98570;--box:#1e1e24}}
:root[data-theme="dark"]{--bg:#16161a;--ink:#e6e2da;--dim:#95908a;--line:#33333c;--accent:#d98570;--box:#1e1e24}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:"Noto Sans KR",-apple-system,sans-serif;line-height:1.85;-webkit-font-smoothing:antialiased}
.wrap{max-width:52rem;margin:0 auto;padding:1.75rem 1.25rem 5rem}
.kicker{font-size:.72rem;letter-spacing:.18em;color:var(--dim);margin:0 0 1rem}
.tabin{position:absolute;width:0;height:0;opacity:0;pointer-events:none}
nav{display:flex;gap:.35rem;flex-wrap:wrap;border-bottom:1px solid var(--line);padding-bottom:.85rem;margin-bottom:.5rem}
nav label{font-size:.82rem;font-weight:500;cursor:pointer;user-select:none;padding:.4rem .9rem;border-radius:999px;border:1px solid var(--line);color:var(--dim);transition:all .15s}
nav label:hover{color:var(--ink);border-color:var(--ink)}
%SEL_L%{background:var(--accent);border-color:var(--accent);color:#fff}
article{display:none;padding-top:1.25rem;animation:f .22s ease}
%SEL_A%{display:block}
@keyframes f{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}
h2{font-family:"Noto Serif KR",serif;font-size:1.4rem;margin:0 0 1.1rem;padding-bottom:.55rem;border-bottom:2px solid var(--accent);display:inline-block}
h3{font-family:"Noto Serif KR",serif;font-size:1.12rem;margin:2.4rem 0 .7rem}
h4{font-size:.95rem;margin:1.7rem 0 .5rem;color:var(--dim);letter-spacing:.02em}
p{margin:0 0 1rem;word-break:keep-all}
ul,ol{margin:0 0 1rem;padding-left:1.3rem}
li{margin:0 0 .35rem;word-break:keep-all}
hr{border:0;border-top:1px solid var(--line);margin:2.4rem 0}
blockquote{margin:0 0 1rem;padding:.7rem 1rem;background:var(--box);border-left:3px solid var(--accent);border-radius:0 .25rem .25rem 0;color:var(--dim)}
code{background:var(--box);padding:.08em .35em;border-radius:.2rem;font-size:.88em}
pre{background:var(--box);border:1px solid var(--line);border-radius:.35rem;padding:.85rem 1rem;overflow-x:auto;font-size:.82rem;line-height:1.7;margin:0 0 1rem}
.tw{overflow-x:auto;margin:0 0 1.2rem}
table{border-collapse:collapse;width:100%;font-size:.86rem}
th,td{border:1px solid var(--line);padding:.45rem .65rem;text-align:left;vertical-align:top;word-break:keep-all}
th{background:var(--box);font-weight:500}
strong{font-weight:600}
a{color:var(--accent)}
</style></head><body>
<div class="wrap">
%RADIOS%
<p class="kicker">%KICKER%</p>
<nav>
%LABELS%
</nav>

%ARTS%
</div></body></html>
"""


if __name__ == "__main__":
    main()
