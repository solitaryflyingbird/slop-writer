#!/usr/bin/env python3
"""확정된 원고로 읽기 전용 **발행본**을 만든다 — 교정지와 따로 된 아티팩트.

    python3 '작업시 필독/도구/발행본생성.py' [--upto N] [--out 발행본/발행본.html]

- 원고 md 는 확정 때만 바뀌므로 루트의 `N화 제목.md` 가 곧 확정본이다. 그것만 읽는다.
- 1화부터 N화까지(안 주면 전부). 갈래(3화a) · 다음편 · 별첨은 빼고, 머리말 · 비트 구분선 ·
  끝표시도 뺀다. 본문 속 장면 전환(`**` 한 줄)은 「* * *」 로 남긴다.
- 표지 정보(제목 · 필명 · 태그 · 소개)는 루트의 `발행 정보.md` 에서 읽는다. 없으면 빈 양식을
  만들어 두고 멈춘다 — 채운 뒤 다시 돌린다.
- 사이트가 작품 카드를 만들 수 있게 `<script type="application/json" id="slop-meta">` 에
  제목 · 필명 · 태그 · 소개 · 화 수 · 첫 문단을 정해진 모양으로 싣는다.

- `--hide`: 실은 화를 교정지에서 숨긴다(`교정지 숨김.txt`, 숨김.py). 발행 창의 체크가 켜져 있으면 쓴다.
- `--refresh`: 지난번과 같은 범위로 다시 만들어, 발행 뒤 바뀐 화가 있을 때만 새로 쓰고 알린다.
  한바퀴가 확정 뒤에 부른다 — 발행한 화를 꺼내 고쳐 확정하면 발행본도 같이 갱신하기 위해서다(2026-12-03 사용자).

**이 스크립트는 발행하지 않는다.** 끝에 발행할 주소(있으면)와 방법을 찍는다.
처음 발행한 뒤 돌아온 주소를 `발행 정보.md` 의 `주소:` 에 적어 두면 다음부터 같은 주소로 간다.
"""
import argparse, glob, hashlib, html as H, json, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from 공통 import BREAK
from 원고 import IMG_RE, ep_order, nchar, read, read_ep

INFO = "발행 정보.md"
TPL_PATH = os.path.join(HERE, "발행본틀.html")
SCENE = "**"                     # 본문 속 장면 전환 한 줄(사용자 규칙 2026-09-28)
RECORD = "기록.json"             # 발행본 폴더 안 — 마지막으로 만든 발행본의 범위 · 화마다 지문(--refresh 가 견준다)

INFO_BLANK = """# 발행 정보

발행본 표지에 실린다. `발행본생성.py` 가 읽는다. 필명 · 주소가 있어 저장소에는 올리지 않는다(.gitignore).

제목:
필명:
태그:
주소:

## 소개

작품 소개를 여기에 적는다. 몇 줄이든 된다.
"""


# ── 발행 정보 ───────────────────────────────────────────────
def read_info(path=INFO):
    """`발행 정보.md` → {title, author, tags[], url, intro}. 제목 · 필명이 비면 멈춘다."""
    if not os.path.exists(path):
        open(path, "w", encoding="utf-8").write(INFO_BLANK)
        sys.exit("「%s」 가 없어서 빈 양식을 만들었어요. 제목 · 필명 · 태그 · 소개를 채운 뒤 다시 돌리세요." % path)
    s = read(path)
    head, _, intro = s.partition("\n## 소개")
    kv = dict((m.group(1), m.group(2).strip()) for m in re.finditer(r"^(제목|필명|태그|주소):[ \t]*(.*)$", head, re.M))
    info = {
        "title": kv.get("제목", ""),
        "author": kv.get("필명", ""),
        "tags": [t.strip().lstrip("#") for t in re.split(r"[,，·]", kv.get("태그", "")) if t.strip().lstrip("#")],
        "url": kv.get("주소", ""),
        "intro": [p.strip() for p in intro.strip().split("\n\n") if p.strip()
                  and p.strip() != "작품 소개를 여기에 적는다. 몇 줄이든 된다."],
    }
    miss = [k for k, v in (("제목", info["title"]), ("필명", info["author"])) if not v]
    if miss:
        sys.exit("「%s」 에 %s을 채운 뒤 다시 돌리세요." % (path, " · ".join(miss)))
    if info["url"] and not re.match(r"^https://claude\.ai/(code/)?artifact/", info["url"]):
        sys.exit("「%s」 의 주소가 아티팩트 링크가 아니에요: %s" % (path, info["url"]))
    return info


# ── 원고 → 화 ───────────────────────────────────────────────
def is_draft(title):
    """다음편(번호 매기기 전에 써 보는 화) · 별첨(분석용 화)은 본편이 아니다. 교정지 판본 범위와 같은 규칙."""
    return bool(re.search(r"다음편|다음화|별첨\s*·", title))


def ep_title(title):
    """「3화 — 첫 싸움」 → 「첫 싸움」. 이름이 없으면 빈 글."""
    return re.sub(r"^\s*\d+화[a-zA-Z]?\s*(?:[—–-]\s*)?", "", title).strip()


def collect(upto):
    """루트 원고에서 본편 1~upto 화. [(번호, 이름, 문단들)] · 뺀 것 목록."""
    eps, skipped = {}, []
    for f in sorted(glob.glob("*화*.md"), key=ep_order):
        if f == INFO:
            continue
        num, letter, title, ps = read_ep(f)
        if letter or is_draft(title):
            skipped.append(f)
            continue
        if upto and num > upto:
            continue
        if num in eps:
            sys.exit("%d화 원고가 둘이에요: %s · %s" % (num, eps[num][3], f))
        ps = [p for p in ps if p != BREAK]          # 비트 구분선은 교정 도구의 것이다
        while ps and ps[0] == SCENE: ps.pop(0)
        while ps and ps[-1] == SCENE: ps.pop()
        if not ps:
            skipped.append(f)
            continue
        eps[num] = (num, ep_title(title), ps, f)
    if not eps:
        sys.exit("발행할 원고가 없어요. 루트에 「1화 제목.md」 꼴의 원고가 있는지 보세요.")
    nums = sorted(eps)
    gaps = [n for n in range(1, nums[-1] + 1) if n not in eps]
    if gaps:
        print("  ! 빠진 화가 있어요: %s화 — 있는 화만 싣습니다." % ", ".join(map(str, gaps)))
    if upto and upto > nums[-1]:
        print("  ! %d화까지라고 했지만 원고는 %d화까지예요." % (upto, nums[-1]))
    return [eps[n][:3] for n in nums], skipped


def collect_imgs(eps, width=960):
    """삽화 줄 「![설명](경로)」 → data URI. 교정지 생성기와 같은 방식(폭을 줄이고 JPEG)."""
    import base64, io
    out = {}
    for p in (p for _, _, ps in eps for p in ps):
        m = IMG_RE.match(p)
        if not m or m.group(2) in out:
            continue
        path = m.group(2)
        if not os.path.exists(path):
            sys.exit("삽화 파일이 없다: %s" % path)
        from PIL import Image   # 삽화가 있을 때만 필요하다
        im = Image.open(path).convert("RGB")
        if im.width > width:
            im = im.resize((width, int(im.height * width / im.width)), Image.LANCZOS)
        buf = io.BytesIO(); im.save(buf, "JPEG", quality=82)
        out[path] = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    return out


def first_text(eps, limit=200):
    """사이트 카드에 쓸 첫 문단(들). 삽화 · 장면 전환은 건너뛴다."""
    out = ""
    for p in eps[0][2]:
        if p == SCENE or IMG_RE.match(p):
            continue
        out = (out + "\n" + p).strip()
        if len(out) >= limit:
            break
    return out[:limit].rstrip() + ("…" if len(out) > limit else "")


# ── 틀 채우기 ───────────────────────────────────────────────
def js_json(v):
    """<script> 안에 박는 JSON. 「<」 를 \\u003c 로 — 본문에 </script> 가 있어도 안 깨진다."""
    return json.dumps(v, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def build(info, eps, imgs):
    meta = {
        "v": 1, "kind": "novel", "maker": "slop-writer",
        "title": info["title"], "author": info["author"], "tags": info["tags"],
        "intro": "\n\n".join(info["intro"]), "episodes": len(eps), "last": eps[-1][0],
        "chars": sum(nchar(p) for _, _, ps in eps for p in ps if p != SCENE and not IMG_RE.match(p)),
        "first": first_text(eps), "updated": time.strftime("%Y-%m-%d"),
    }
    book = {"eps": [{"n": n, "t": t, "ps": ps} for n, t, ps in eps], "imgs": imgs}
    tpl = read(TPL_PATH)
    for k in ("%TITLE%", "%META%", "%BOOK%"):
        if tpl.count(k) != 1:
            sys.exit("발행본틀.html 에 %s 가 %d번 있어요(하나여야 한다)." % (k, tpl.count(k)))
    return (tpl.replace("%TITLE%", H.escape(info["title"]))
               .replace("%META%", js_json(meta))
               .replace("%BOOK%", js_json(book))), meta


def check(path):
    """생성기와 같은 점검 — 문법, 그리고 페이지점검.js 로 처리기를 전부 불러 본다."""
    s = read(path)
    i = s.index("\n<script>\n") + len("\n<script>\n")
    js = s[i:s.rindex("</script>")]
    import tempfile
    d = tempfile.mkdtemp()
    jsp = os.path.join(d, "page.js")
    open(jsp, "w", encoding="utf-8").write(js)
    for label, cmd in (("문법", ["node", "--check", jsp]),
                       ("누르기", ["node", os.path.join(HERE, "페이지점검.js"), path])):
        try:
            r = subprocess.run(cmd, capture_output=True, text=True)
        except FileNotFoundError:
            print("  (node 가 없어 점검을 건너뜁니다)")
            return True
        if r.returncode:
            print("점검 실패 (%s):\n%s" % (label, (r.stderr or r.stdout)[:1200]), file=sys.stderr)
            return False
    return True


def prints(eps):
    """화마다 지문 — 제목과 문단이 한 글자라도 바뀌면 달라진다."""
    return {str(n): hashlib.sha1(json.dumps([t, ps], ensure_ascii=False).encode()).hexdigest()[:10] for n, t, ps in eps}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--upto", type=int, default=0, help="몇 화까지 (안 주면 전부)")
    ap.add_argument("--out", default="발행본/발행본.html")
    ap.add_argument("--hide", action="store_true", help="실은 화를 교정지에서 숨긴다(숨김.py 더하기)")
    ap.add_argument("--refresh", action="store_true",
                    help="지난번 발행본과 같은 범위로 다시 만들고, 바뀐 화가 있을 때만 알린다(한바퀴가 확정 뒤에 부른다)")
    x = ap.parse_args()
    rec_path = os.path.join(os.path.dirname(x.out) or ".", RECORD)

    rec = None
    if x.refresh:
        if not os.path.exists(rec_path):
            return                                  # 발행한 적이 없다 — 할 일 없음
        rec = json.load(open(rec_path, encoding="utf-8"))
        x.upto = rec["upto"]

    info = read_info()
    eps, skipped = collect(x.upto)
    fp = prints(eps)
    changed = []
    if rec is not None:
        changed = sorted(int(k) for k in set(fp) | set(rec.get("eps", {})) if fp.get(k) != rec["eps"].get(k))
        if not changed:
            print("발행본: %d화까지 발행된 화 중 바뀐 화가 없다 — 다시 올리지 않는다." % x.upto)
            return

    doc, meta = build(info, eps, collect_imgs(eps))
    os.makedirs(os.path.dirname(x.out) or ".", exist_ok=True)
    open(x.out, "w", encoding="utf-8").write(doc)

    print("생성: %s — 「%s」 %s · %d화 · %d자 · %dKB"
          % (x.out, meta["title"], meta["author"], len(eps), meta["chars"], len(doc.encode()) // 1024))
    for n, t, ps in eps:
        print("  %3d화 %s%s" % (n, t or "", "   ← 바뀜" if n in changed else ""))
    if skipped:
        print("  뺀 원고(갈래 · 다음편 · 별첨 · 빈 화): %s" % ", ".join(skipped))
    if not check(x.out):
        sys.exit("\n점검을 통과하지 못했다. 발행하지 말 것.")
    print("  점검 통과 — 문법 · 누르기")
    json.dump({"upto": eps[-1][0], "eps": fp, "made": time.strftime("%Y-%m-%d %H:%M")},
              open(rec_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    if x.hide:
        import 숨김
        before, after = 숨김.change(add=[n for n, _, _ in eps])
        if before != after:
            print("\n교정지에서 숨김: %s → %s — 교정지를 다시 만들어(한바퀴.py, 받은 html 없이) 교정지 주소에도 올린다."
                  % (숨김.fmt(before) + "화" if before else "없음", 숨김.fmt(after) + "화"))
    if changed:
        print("\n발행 뒤 바뀐 화: %s — 발행본을 같은 주소로 다시 올린다." % ", ".join("%d화" % n for n in changed))
    if info["url"]:
        print("\n발행: 같은 주소로 — Artifact publish file_path=%s url=%s (capabilities 는 넘기지 않는다)" % (x.out, info["url"]))
    else:
        print("\n발행: 처음이다 — Artifact publish file_path=%s (url 없이). capabilities 는 필요 없다."
              "\n돌아온 주소를 「%s」 의 `주소:` 에 적어 두면 다음부터 같은 주소로 간다." % (x.out, INFO))

if __name__ == "__main__":
    main()
