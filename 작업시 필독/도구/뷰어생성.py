#!/usr/bin/env python3
"""루트의 작업본 *.md 를 화별 탭 뷰어(전체보기.html)로 빌드한다.

`본문/` 은 산출물 칸이 됐다 — 확정 본문이 `01.txt`~ 로만 들어간다.
머리말(시점·문체·아크)이 필요한 도구는 루트의 md 를 읽는다.
사용: python3 '작업시 필독/도구/뷰어생성.py'  (작품 루트에서)

구조 메모: 미리보기 패널이 인라인 JS를 차단하므로 탭은 CSS-only(라디오+:checked).
헤더·상단 탭은 고정, 각 화(article)가 자체 스크롤 영역 — display:none이 스크롤
위치를 버리는 성질 덕에, 하단 탭으로 전환해도 새 화는 항상 맨 위부터 보인다.
하단 탭은 각 화 본문 끝에 포함(자기 화는 강조 표시)."""
import glob, html as H, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from 공통 import BREAK
from 원고 import EP_NUM, drop_end, ep_order, paras, read


def read_eps():
    """루트 원고들 → [(번호, 제목, 머리말 줄들, 문단들)]. 「5화b」 같은 갈래는 본편 뒤.

    머리말은 `---` 한 줄로 가른다(생성기의 빈 줄 둘 구분선과 다르다 — 옛 판 그대로).
    끝표시는 drop_end(맨 끝 것만)로 뗀다."""
    eps = []
    for f in sorted(glob.glob("*화*.md"), key=ep_order):
        t = read(f)
        title = t.strip().split("\n")[0].lstrip("# ").strip()
        m = EP_NUM.search(title) or EP_NUM.search(os.path.basename(f))
        if not m:
            continue
        num = m.group(1) + m.group(2).lower()      # 갈래(3화a · 3화b)는 따로 탭 — id 가 겹치면 둘째 탭이 안 열린다
        head = [l.lstrip("> ").strip() for l in t.split("\n") if l.startswith(">")]
        parts = re.split(r"^---$", t, flags=re.M)
        body = parts[1] if len(parts) >= 2 else t
        ps = drop_end(paras(body))
        eps.append((num, title, head, ps))
    return eps


def render(paras):
    return "\n\n".join('<div class="br">* * *</div>' if p == BREAK else "<p>%s</p>" % H.escape(p) for p in paras)


def bottom_nav(eps, cur):
    rows = ['  <label for="e%s"%s>%s화</label>' % (n, ' class="cur"' if n == cur else "", n) for n, *_ in eps]
    return '<nav class="bottom">\n%s\n</nav>' % "\n".join(rows)


def build(eps):
    radios = "\n".join('<input class="tabin" type="radio" name="ep" id="e%s"%s>' % (n, " checked" if i == 0 else "") for i, (n, *_) in enumerate(eps))
    labels = "\n".join('  <label for="e%s">%s화</label>' % (n, n) for n, *_ in eps)
    sel_lab = ",\n  ".join('#e%s:checked ~ .top nav label[for="e%s"]' % (n, n) for n, *_ in eps)
    sel_art = ",\n  ".join('#e%s:checked ~ #ep%s' % (n, n) for n, *_ in eps)
    articles = "\n\n".join(
        '<article id="ep%s">\n<h2>%s</h2>\n<p class="head">%s</p>\n\n%s\n\n<div class="end">%s화 끝</div>\n\n%s\n</article>'
        % (n, H.escape(title), " · ".join(H.escape(h) for h in head[1:]), render(paras), n, bottom_nav(eps, n))
        for n, title, head, paras in eps)
    page = PAGE.replace("%SEL_LAB%", sel_lab).replace("%SEL_ART%", sel_art)
    return page.replace("%RADIOS%", radios).replace("%LABELS%", labels).replace("%ARTICLES%", articles)


def main():
    eps = read_eps()
    open("전체보기.html", "w", encoding="utf-8").write(build(eps))
    print("빌드 완료: 전체보기.html —", ", ".join(t for _, t, *_ in eps))


PAGE = """<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>본문 — 전체보기</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@400;600&family=Noto+Sans+KR:wght@400;500;700&display=swap" rel="stylesheet">
<style>
  :root{
    --bg:#f6f3ec; --ink:#23211d; --dim:#6f6a60;
    --line:#ddd6c8; --accent:#8a3a2e;
  }
  @media (prefers-color-scheme: dark){
    :root:not([data-theme="light"]){
      --bg:#16161a; --ink:#e6e2da; --dim:#95908a;
      --line:#33333c; --accent:#d98570;
    }
  }
  :root[data-theme="dark"]{
    --bg:#16161a; --ink:#e6e2da; --dim:#95908a;
    --line:#33333c; --accent:#d98570;
  }
  *{box-sizing:border-box}
  html,body{height:100%}
  body{
    margin:0; background:var(--bg); color:var(--ink);
    font-family:"Noto Sans KR", -apple-system, BlinkMacSystemFont, sans-serif;
    line-height:1.9; -webkit-font-smoothing:antialiased;
    overflow:hidden;
  }
  .wrap{
    max-width:44rem; margin:0 auto; height:100vh; height:100dvh;
    display:flex; flex-direction:column; padding:0 1.25rem;
  }
  .top{flex:none; padding-top:1.75rem}
  .kicker{font-size:.72rem; letter-spacing:.18em; color:var(--dim); margin:0 0 .35rem}
  h1{font-family:"Noto Serif KR",serif; font-size:1.45rem; margin:0}
  .tabin{position:absolute; width:0; height:0; opacity:0; pointer-events:none}
  nav{display:flex; gap:.4rem; flex-wrap:wrap}
  .top nav{margin:1.1rem 0 0; border-bottom:1px solid var(--line); padding-bottom:.9rem}
  nav label{
    font-size:.85rem; font-weight:500; cursor:pointer; user-select:none;
    padding:.45rem 1.05rem; border-radius:999px; border:1px solid var(--line);
    color:var(--dim); transition:all .15s; display:inline-block;
  }
  nav label:hover{color:var(--ink); border-color:var(--ink)}
  %SEL_LAB%{background:var(--accent); border-color:var(--accent); color:#fff}
  article{
    display:none; flex:1 1 auto; min-height:0; overflow-y:auto;
    padding:1.75rem .25rem 3rem; animation:fade .25s ease;
  }
  %SEL_ART%{display:block}
  @keyframes fade{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}
  h2{font-family:"Noto Serif KR",serif; font-size:1.35rem; margin:0 0 .4rem; padding-bottom:.6rem; border-bottom:2px solid var(--accent); display:inline-block}
  .head{color:var(--dim); font-size:.8rem; margin:0 0 2.25rem}
  p{margin:0 0 1.15rem; font-size:1.02rem; word-break:keep-all}
  .br{text-align:center; color:var(--dim); letter-spacing:.6em; margin:2.5rem 0; font-size:.9rem; user-select:none}
  .end{margin-top:3.5rem; padding-top:1.5rem; border-top:1px solid var(--line); color:var(--dim); font-size:.8rem; text-align:center; letter-spacing:.1em}
  nav.bottom{margin-top:1.5rem; justify-content:center}
  nav.bottom label.cur{background:var(--accent); border-color:var(--accent); color:#fff; cursor:default}
</style>
<div class="wrap">

%RADIOS%

<div class="top">
<p class="kicker">전체보기</p>
<h1>본문 — 확정본</h1>
<nav>
%LABELS%
</nav>
</div>

%ARTICLES%

</div>
"""


if __name__ == "__main__":
    main()
