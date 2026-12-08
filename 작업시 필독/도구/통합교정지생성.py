#!/usr/bin/env python3
"""여러 화를 한 장에 담은 교정지. 지침을 적어 **클로드에게 바로 보낸다.**

교정지생성.py 와 다른 점 둘
  1. 화 탭이 있다 — 1화부터 최신화까지 한 페이지에서 오간다
  2. 「클로드에게 보내기」 버튼이 있다 — 아티팩트 재발행으로 지침이 대화에 도착한다

보내기는 `artifact` 런타임 기능을 쓴다. 페이지가 자기 새 버전을 저장하고,
그 재발행 알림이 클로드 세션에 도착한다. 그래서 복사·붙여넣기가 필요 없다.
발행할 때 `capabilities: {artifact: {}, comments: {}}` 와 `contract: latest` 를 꼭 같이 넘겨야 버튼이 산다.
(comments 는 2026-10-28부터 — 보내기를 누르면 콘솔로 알림이 가는 sendToClaude 용. 빠지면 저장만 된다.)

사용 (작품 루트에서):
    python3 '작업시 필독/도구/통합교정지생성.py' \
        *화*.md --out '<작품> 교정지.html' --title '<작품> 교정지'

비트는 `+***+` 줄로만 나뉜다(없으면 화 하나가 비트 하나). 손으로 정하고 싶은 화는
`--beats 4화=beats4.txt` 처럼 화 번호를 붙여 준다(교정지생성.py 와 같은 형식).

흐름: 원고 → 화(ep) 목록 → 판본 도장 → 틀 채우기 → 표시 심기 → 자기복제 → 쓰기 → 점검.
원고 읽기 · 비트 나누기 동사는 `원고.py` 에 있다(고침확정과 같이 쓴다).
"""
import argparse, glob, hashlib, json, os, re, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from 공통 import BREAK
# 옛 판에서 이 모듈을 불러 쓰던 쪽이 그대로 돌게 이름을 다시 내보낸다.
from 원고 import (BEAT_TABLE, IMG_RE, NOTE_KEY, NOTE_LIMIT, apply_beat_table, auto_beats, notes_arg,  # noqa: F401
                  ep_key, half_tab, manual_beats, nchar, next_tab, note_beats, note_blocks, number,
                  parse_beats_file, read, read_ep, show, show_title, tab_of)


TPL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "통합교정지틀.html")
HIDE_FILE = os.path.join("작업시 필독", "교정지 숨김.txt")


# ── 화(ep) 만들기 ───────────────────────────────────────────
def ep_chars(bs):
    """화 자수. 장면 구분선과 삽화 줄은 세지 않는다. 페이지의 nchar() 와 같은 셈."""
    return sum(nchar(p) for b in bs for p in b["ps"] if p != BREAK and not IMG_RE.match(p))


def manuscript_ep(path, num, letter, title, ps, manual, sums):
    """읽은 원고 하나 → 화. sums 에서 제 요약을 빼 간다."""
    key = ep_key(num, letter)
    bs = number(manual_beats(ps, manual[num]) if num in manual else auto_beats(ps), key)
    apply_beat_table(path, bs)
    # 본문이 있어도 제목에 「다음편」이 있으면 탭은 「(다음편)」 — 번호를 매기기 전에
    # 먼저 써 보는 화. 번호(파일명·제목의 N화)는 열쇠와 순서로만 쓴다.
    tab, ttl = tab_of(title, show(num, letter), show_title(title))
    # 「99화 — 별첨 · 티키타카 분석」처럼 별첨이면 번호를 숨기고 이름만 탭에 띄운다.
    # 본편이 아닌 분석용 화다. 번호는 열쇠와 순서로만 쓴다 (2026-10-15).
    m = re.search(r"별첨\s*·\s*(.+)$", title)
    if m:
        tab = ttl = m.group(1).strip()
    return {"num": num, "key": key, "tab": tab, "extra": bool(m), "src": os.path.relpath(path),
            "title": ttl, "beats": bs, "sum": sums.pop(key, []), "chars": ep_chars(bs)}


def summary_only_ep(n, l, t, ps):
    """본문 없이 요약만 있는 화 — 앞으로 쓸 화의 줄거리. 틀이 「아직 본문이 없다」로 그린다."""
    # 제목이 「9화 이후 — …」면 탭도 「9화 이후」로 — 여러 화를 묶은 앞날 줄거리.
    # 제목에 「다음편」이 있으면 번호 대신 「(다음편)」으로 — 요약이 비어 있어도 탭은 선다.
    tab, title = tab_of(t, show(n, l) + (" 이후" if re.search(r"\d+화\s*이후", t) else ""), show_title(t))
    return {"num": n, "key": ep_key(n, l), "tab": tab, "title": title, "beats": [], "sum": ps, "chars": 0}


def notes_ep(path):
    """설정 메모 → 설정집 탭. 별첨처럼 판본 범위·자수에서 빠지고, 탭은 맨 끝에 선다."""
    bs = number(note_beats(note_blocks(read(path))), NOTE_KEY)
    return {"num": 100000, "key": NOTE_KEY, "tab": "설정집", "extra": True, "notes": True,
            "title": "설정집", "beats": bs, "sum": [],
            "chars": sum(nchar(p) for b in bs for p in b["ps"])}


def build_eps(files, manual, summary, notes, hidden):
    # 요약은 본문과 다른 폴더에서 온다. 파일명이 아니라 **제목의 화 번호**로
    # 짝을 짓는다 — 본문 파일명이 바뀌어도 요약이 따라 떨어지지 않는다.
    summ = [read_ep(f) for f in sorted(glob.glob(os.path.join(summary, "*.md")))] if summary else []
    sums = {ep_key(n, l): ps for n, l, _, ps in summ}
    eps = []
    for f in files:
        num, letter, title, ps = read_ep(f)
        if num in hidden:
            # 숨긴 화는 교정지에 안 싣는다. 원고 md 와 본문·뷰어는 그대로다.
            sums.pop(ep_key(num, letter), None)
            continue
        eps.append(manuscript_ep(f, num, letter, title, ps, manual, sums))
    for n, l, t, ps in summ:
        if ep_key(n, l) in sums and n not in hidden:
            eps.append(summary_only_ep(n, l, t, sums.pop(ep_key(n, l))))
    if notes:
        eps.append(notes_ep(notes))
    eps.sort(key=lambda e: (e["num"], e["key"]))
    return eps


# ── 판본 도장 ───────────────────────────────────────────────
def code_of(eps):
    """판본 도장. 본문이 한 글자라도 달라지면 코드가 달라진다.

    생성 시각이 아니라 **본문 해시**다 — 본문이 그대로면 다시 만들어도 같은 코드가
    나와야 자기복제 검사가 안 깨진다. 비트 id 도 섞는다: 화를 통째로 번호 바꾸면
    (0·1화 → 1·2화) 본문은 그대로인데 id 가 밀려 옛 표시가 **엉뚱한 비트에 얹힌다.**
    요약도 섞는다 — 요약만 확정했을 때 옛 요약 고침이 되살아나지 않게.
    """
    blob = "\u0000".join(
        [x for e in eps for b in e["beats"] for x in (b["id"],) + tuple(b["ps"])] +
        [x for e in eps for x in ("e%s-sum" % e["key"],) + tuple(e.get("sum") or [])])
    return hashlib.sha1(blob.encode()).hexdigest()[:6]


def label_of(eps, code=None):
    code = code or code_of(eps)
    # 다음편은 판본 범위와 자수에서 뺀다 — 아직 번호가 없는 화다(사용자 2026-10-03).
    eps = [e for e in eps if not e["tab"].startswith(("(다음편", "(다음화"))] or eps
    # 별첨(분석용 화)도 판본 범위와 자수에서 뺀다 — 본편이 아니다 (2026-10-15).
    eps = [e for e in eps if not e.get("extra")] or eps
    # 요약만 있는 화(비트 없음)는 판본 범위에 넣지 않는다 — 본문이 있는 화만 센다.
    eps = [e for e in eps if e["beats"]] or eps
    rng = "%d–%d화" % (eps[0]["num"], eps[-1]["num"]) if len(eps) > 1 else "%d화" % eps[0]["num"]
    return "판본 %s · %s" % (code, rng)


def stamp(eps):
    code = code_of(eps)
    return code, label_of(eps, code)


# ── 틀 채우기 ───────────────────────────────────────────────
def collect_imgs(eps, width=960):
    """원고의 「![설명](경로)」 줄을 모아 경로 → data URI 로 만든다.

    경로는 작품 루트 기준이다. 폭을 줄이고 JPEG 로 눌러 박는다 — 틀이 자기 자신을
    한 벌 더 품기 때문에 교정지 안에 그림이 두 번 들어간다."""
    import base64, io
    out = {}
    for p in (p for e in eps for b in e["beats"] for p in b["ps"]):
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
        buf = io.BytesIO(); im.save(buf, "JPEG", quality=80)
        out[path] = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    return out


def parse_hide(spec):
    """「1-4,7」 → {1,2,3,4,7}. 안 주면 HIDE_FILE 을 읽는다. 둘 다 없으면 빈 집합.

    숨김은 **교정지에서만** 뺀다. 원고를 지우는 게 아니다. 파일의 # 뒤는 주석이다."""
    if spec is None:
        if not os.path.exists(HIDE_FILE):
            return set()
        spec = ",".join(l.split("#")[0] for l in open(HIDE_FILE, encoding="utf-8"))
    out = set()
    for part in re.split(r"[,\s]+", spec.strip()):
        if not part:
            continue
        a, _, b = part.partition("-")
        out.update(range(int(a), int(b or a) + 1))
    if out:
        print("교정지에서 숨김: %s화" % ", ".join(map(str, sorted(out))))
    return out


def hidden_eps(files, hidden):
    """교정지에서 숨긴 본편 — 발행 창의 「숨긴 화」 목록 · 「몇 화까지」 에 쓴다 (2026-12-03).
    갈래 · 다음편 · 별첨은 넣지 않는다(발행본에 안 실린다)."""
    out = {}
    for f in files:
        n, l, t, ps = read_ep(f)
        if n in hidden and not l and n not in out and not re.search(r"다음편|다음화|별첨\s*·", t):
            out[n] = re.sub(r"^\s*\d+화\s*(?:[—–-]\s*)?", "", t).strip()
    return [{"num": n, "title": out[n]} for n in sorted(out)]


def guard(tpl):
    """자리표시자가 틀에 **몇 번** 있는지 센다.

    큰 것들은 정확히 하나여야 한다. 두 번 있으면 둘째는 십중팔구 주석에 이름을
    그대로 적은 것이고, 그 자리에 원고가 통째로 박힌다(429KB → 1.19MB 로 부푼 일).
    제목류는 여러 번 나와도 된다 — <title> 과 <h1> 에 같이 쓴다.
    """
    for name, want in (("%EPS%", 1), ("%STYLE%", 1), ("%IMGS%", 1), ("%HIDDEN%", 1),
                       ("__STATE__", 1), ('"__TPL__"', 1)):
        n = tpl.count(name)
        if n != want:
            sys.exit("틀에 자리표시자가 %d 번 있다 (%d 이어야 한다): %s\n"
                     "주석이나 설명에 이름을 그대로 적지 않았는지 본다. "
                     "적으면 그 자리에도 치환이 들어간다." % (n, want, name))


def read_style(path):
    """문체 지침에서 「다음 문체 개선 포인트」 줄과 번호 붙은 포인트들만 싣는다.

    그 뒤의 예시 소설은 싣지 않는다(2026-12-01 사용자 결정 「여기까지만 남기고 예시는 지워줘」).
    포인트는 빈 줄 없이 이어진 「N.」 줄들이다. 그 덩이가 끝나는 첫 빈 줄에서 자른다."""
    if not os.path.exists(path):
        return ""
    s = read(path)
    a = s.find("다음 문체 개선 포인트")
    if a < 0:
        return ""
    keep, seen = [], False
    for line in s[a:].split("\n"):
        if re.match(r"\s*\d+\s*\.", line):
            seen = True
        elif seen and not line.strip():
            break
        keep.append(line)
    return "\n".join(keep).strip()


LV_RE = re.compile(r"const LV = \[null,\n(.*?)\];\n", re.S)


def template_types(tpl):
    """틀에 박힌 기본 문체 타입 정의 [1번, 2번, …]."""
    return json.loads("[" + LV_RE.search(tpl).group(1) + "]")


def read_types(path):
    """「문체 타입.md」 — `## 번호` 절마다 그 타입의 정의 글(교정지 문체 창 · 요청에 그대로 나간다).
    없으면 None (틀의 기본값을 쓴다). 번호는 1 부터 빠짐없이 이어져야 한다."""
    if not path or not os.path.exists(path):
        return None
    parts = re.split(r"^##\s*(\d+)\s*$", read(path), flags=re.M)
    types = {int(n): body.strip() for n, body in zip(parts[1::2], parts[2::2])}
    if not types or sorted(types) != list(range(1, len(types) + 1)) or not all(types.values()):
        sys.exit("문체 타입 문서의 「## 번호」 절이 1 부터 빠짐없이 이어지지 않거나 빈 절이 있다: %s" % path)
    return [types[n] for n in sorted(types)]


def set_types(tpl, types):
    """문서의 타입 정의가 틀의 기본값과 다를 때만 LV 를 갈아 끼운다(같으면 틀 그대로 — 바이트도 같다)."""
    if types is None or types == template_types(tpl):
        return tpl
    body = ",\n".join("  " + js(t) for t in types)
    return LV_RE.sub(lambda m: "const LV = [null,\n" + body + "];\n", tpl, count=1)


def js(o):
    """<script> 안에 넣을 JSON. 원고 · 설정집에 「</script>」 가 있어도 스크립트가 끊기지 않게 「</」 를 「<\\/」 로 (2026-12-07)."""
    return json.dumps(o, ensure_ascii=False).replace("</", "<\\/")


def fill(tpl, title, sub, code, eps, style, hid=()):
    return (tpl.replace("%TITLE%", title)
               .replace("%SUB%", sub)
               .replace("%STAMP%", code)
               .replace("%EPS%", js(eps))
               .replace("%STYLE%", js(read_style(style)))
               .replace("%IMGS%", js(collect_imgs(eps)))
               .replace("%HIDDEN%", js(list(hid))))


def seed_state(path, eps):
    """--state 로 받은 표시 중 **실제로 뭔가 있는 것만** 심는다. 원문과 같은 고침은 거른다
    — 무엇을 손댔는지 폰에서 읽을 수가 없게 되니까(→ 고침심기.py 머리말)."""
    raw = json.load(open(path, encoding="utf-8"))
    body = {b["id"]: "\n\n".join(b["ps"]) for e in eps for b in e["beats"]}
    bad = [k for k in raw if k not in body and not k.startswith("_")]   # 「_지침」 같은 칸은 비트가 아니다
    if bad:
        sys.exit("없는 비트에 표시를 심으려 한다: %s" % ", ".join(bad[:5]))
    keep = {k: v for k, v in raw.items()
            if v.get("cut") or v.get("styl") or isinstance(v.get("bon"), dict) or v.get("memo") or v.get("sug") or v.get("kind")
            or isinstance(v.get("done"), bool) or v.get("ttl")
            or (k.startswith("_") and (v.get("points") or v.get("types")))
            or (v.get("fix", "") and k in body and v["fix"] != body[k])}
    drop = len(raw) - len(keep)
    print("  표시 %d개를 심었다%s — %s"
          % (len(keep), " (원문 그대로인 %d개는 걸렀다)" % drop if drop else "", path))
    return js(keep)


def self_embed(tpl, seed):
    # 순서가 중요하다 — __STATE__ 를 먼저 치우고 나서 원본 틀을 심는다.
    # 반대로 하면 심어둔 틀 안의 __STATE__ 까지 같이 치환돼 자기복제가 깨진다.
    doc = tpl.replace("__STATE__", seed)
    # ensure_ascii=False 로 JS 의 JSON.stringify 와 같은 결과를 낸다.
    # 안 맞추면 페이지가 스스로 만든 문서와 바이트가 달라지고 파일도 두 배가 된다.
    return doc.replace('"__TPL__"', json.dumps(tpl, ensure_ascii=False).replace("</", "<\\/"))


# ── 발행 전 점검 ────────────────────────────────────────────
def check(path):
    """문법만 보지 말고 실제로 굴려 본다 — 여기서 두 번 죽었다.
    생성기에 붙여 둔 이유는 하나다. 따로 떼어 두면 안 돌린다."""
    s = read(path)
    i = s.index("\n<script>\n") + len("\n<script>\n")
    js = s[i:s.rindex("</script>")]
    d = tempfile.mkdtemp()
    jsp = os.path.join(d, "page.js")
    open(jsp, "w", encoding="utf-8").write(js)
    stub = os.path.join(d, "stub.js")
    open(stub, "w", encoding="utf-8").write(STUB)
    clicks = os.path.join(os.path.dirname(os.path.abspath(__file__)), "페이지점검.js")
    for label, cmd in (("문법", ["node", "--check", jsp]), ("실행", ["node", stub]),
                       ("누르기", ["node", clicks, path])):   # 처리기를 전부 불러 본다(2026-12-02)
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            print("점검 실패 (%s):\n%s" % (label, (r.stderr or r.stdout)[:1200]), file=sys.stderr)
            return False
    return True


STUB = """const mk = () => new Proxy(function(){}, {
  get(t,k){ if(k==='length')return 0; if(k==='children'||k==='classList')return mk();
    if(k==='textContent'||k==='innerHTML'||k==='value')return '';
    if(k===Symbol.iterator)return [][Symbol.iterator].bind([]); return mk(); },
  set(){return true}, apply(){return mk()}, has(){return true} });
global.document = { createElement:()=>mk(), querySelector:()=>mk(), querySelectorAll:()=>[],
  getElementById:()=>mk(), addEventListener(){}, body:mk(), readyState:'complete' };
global.window = global;
global.localStorage = {getItem:()=>null,setItem(){},removeItem(){}};
global.claude = { use: async()=>null };
global.requestAnimationFrame = f=>f(0);
require('./page.js');
"""


def main():
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--beats", action="append", default=[],
                    help="화번호=파일 — 손으로 정한 비트 경계")
    ap.add_argument("--title", default="교정지")
    ap.add_argument("--sub", default="")
    ap.add_argument("--out", default="교정지.html")
    ap.add_argument("--style", default="작업시 필독/문체 예시포함.md",
                    help="문체 지침 md — 포인트만 떼어 페이지에 싣는다")
    ap.add_argument("--types", default="작업시 필독/문체 타입.md",
                    help="문체 타입 정의 md(`## 번호` 절). 없으면 틀의 기본값")
    ap.add_argument("--summary", default="",
                    help="요약 md 가 있는 폴더. 화 번호로 본문과 짝지어 "
                         "요약 탭에 싣는다. 본문이 빈 화도 요약만 실을 수 있다")
    ap.add_argument("--state", default="",
                    help="교정지에 미리 심을 표시(JSON). 문체 수정 결과를 "
                         "고침 칸에 돌려줄 때 쓴다")
    ap.add_argument("--notes", default="",
                    help="설정 메모 md. 「설정집」 탭이 맨 끝에 서고, 원고처럼 고쳐 확정한다. "
                         "안 주면 「작업시 필독/설정집.md」 가 있을 때 그것, 「-」 면 싣지 않는다")
    ap.add_argument("--hide", default=None,
                    help="교정지에서 숨길 화 번호 (예: 1-4,7). 원고는 그대로 두고 탭만 뺀다. "
                         "안 주면 「작업시 필독/교정지 숨김.txt」 를 읽는다")
    x = ap.parse_args()
    hidden = parse_hide(x.hide)
    manual = {int(re.search(r"\d+", k).group(0)): parse_beats_file(v)
              for k, v in (spec.split("=", 1) for spec in x.beats)}

    x.notes = notes_arg(x.notes)
    eps = build_eps(x.files, manual, x.summary, x.notes, hidden)
    code, sub = stamp(eps)
    sub = x.sub or sub

    tpl = read(TPL_PATH)
    guard(tpl)
    tpl = set_types(fill(tpl, x.title, sub, code, eps, x.style, hidden_eps(x.files, hidden)), read_types(x.types))
    doc = self_embed(tpl, seed_state(x.state, eps) if x.state else "{}")
    open(x.out, "w", encoding="utf-8").write(doc)

    print("생성: %s" % x.out)
    for e in eps:
        print("  %-4s %-18s 비트 %2d · %5d자" % (e["tab"], e["title"][:18], len(e["beats"]), e["chars"]))
    print("\n  %s" % sub)
    if not check(x.out):
        sys.exit("\n점검을 통과하지 못했다. 발행하지 말 것.")
    print("  점검 통과 — 문법 · 실행")
    print("\n발행할 때 capabilities: {artifact: {}, comments: {}} 와 contract: latest 를 같이 넘길 것. artifact 가 빠지면 보내기 버튼이 죽고, comments 가 빠지면 콘솔 알림이 안 간다.")
    print("본문을 고쳤으면 반드시 다시 만들어 **같은 URL** 로 올린다. 그래야 보낸 표시가 초기화된다(안 보낸 표시는 본문이 그대로면 산다).")


if __name__ == "__main__":
    main()
