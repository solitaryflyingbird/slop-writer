#!/usr/bin/env python3
"""원고를 읽고 비트로 나누는 기저 동사들. 도구들이 이것만 합성한다.

옛 판에서는 같은 일이 스크립트마다 복사돼 있었다 — 자수 셈 여섯 벌, 머리말 떼기
다섯 벌, 비트 경계 파일 읽기 두 벌, `dig` 두 벌. 고침확정은 이걸 쓰려고 생성기를
`SourceFileLoader` 로 통째로 불러왔다. 이제 원본은 여기 하나다.

끝표시 떼기는 drop_end 하나로 합쳤다(2026-12-01 사용자 결정 — 시험/리팩토링 기록.md 「합친 규칙」).
머리말 가르기는 옛 판 그대로 스크립트마다 조금 다르다. 지금 원고에서는 결과가 같다.
"""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from 공통 import BREAK

SEP = "\n\n---\n\n"                          # 머리말과 본문을 가르는 줄
END = re.compile(r"\*\*.*?끝\*\*")           # 「**N화 끝**」「**1부 끝**」 같은 끝표시
SKIP = re.compile(r"[\s.,!?'\"‘’“”]")        # 자수에서 빼는 글자 (작성 양식 §3.5)
EP_NUM = re.compile(r"(\d+)화([a-zA-Z]?)")   # 「12화」「1화a」 — 번호와 갈래 글자
IMG_RE = re.compile(r"^!\[(.*?)\]\((.+?)\)$")
BEAT_TABLE = "비트표.json"


# ── 글 · 문단 ───────────────────────────────────────────────
def read(path):
    return open(path, encoding="utf-8-sig").read()


def body_of(text, rest=False):
    """머리말 뒤 본문. 구분선이 없으면 통째로.

    rest=False: 첫 구분선과 둘째 구분선 **사이**(생성기 · 대조본 · 구판 교정지)
    rest=True : 첫 구분선 **뒤 전부**(본문추출)
    구분선이 둘 이상일 때만 갈린다. 고침확정은 그런 원고를 아예 받지 않는다."""
    if SEP not in text:
        return text
    return text.split(SEP, 1)[1] if rest else text.split(SEP)[1]


def paras(body):
    """빈 줄로 끊고 앞뒤 공백을 뗀 문단들. 빈 문단은 버린다."""
    return [p.strip() for p in body.split("\n\n") if p.strip()]


def is_end(p):
    return bool(END.fullmatch(p))


def drop_end(ps):
    """끝표시 떼기 — 맨 끝 문단이 `**…끝**` 꼴이면 그 하나만 뗀다. 모든 도구가 이 규칙 하나를 쓴다.

    본문 중간의 「**1부 끝**」은 원고 문단이다. 교정지에 보이고, 확정 때 원고로 그대로 돌아가고,
    본문추출 · 대조본 · 뷰어에도 남는다. 어디서는 보이고 어디서는 빠지는 일이 없다."""
    return ps[:-1] if ps and is_end(ps[-1]) else ps


def nchar(p):
    """자수 — 공백과 . , ! ? ' " 를 뺀 글자 수. 틀의 nchar() 와 같은 셈이어야 한다."""
    return len(SKIP.sub("", p))


def ep_order(name):
    """파일 이름 정렬 열쇠: 번호, 그다음 갈래 글자 — 「5화b」는 「5화」 뒤."""
    m = EP_NUM.search(name)
    return int(m.group(1)), m.group(2)


def dig(s, anchor, opener):
    """틀 안에 박힌 **이스케이프된 복사본**을 피해 살아 있는 쪽을 판다.

    그냥 `STATE = {` 로 찾으면 자기복제용 틀 문자열이 먼저 걸려 파싱이 깨진다.
    실제로 걸렸다. 그래서 앵커에 따옴표까지 붙여 잡는다.
    """
    i = s.find(anchor)
    if i < 0:
        sys.exit("html 에서 %r 를 못 찾았다. 교정지가 맞는지 본다." % anchor)
    return json.JSONDecoder().raw_decode(s[s.find(opener, i):])[0]


# ── 화 이름 ─────────────────────────────────────────────────
def ep_key(num, letter):
    """화를 가리키는 **유일한 열쇠**. 비트 id 와 탭 고르기가 이걸로 돈다.

    번호만으로는 같은 화를 둘 둘 수 없다. 「1화a」와 「1화b」는 번호가 같다.
    """
    return "%d%s" % (num, letter)


def show(num, letter):
    """탭에 보일 이름. 갈래 글자는 「12-1화」처럼 번호로 보인다 — 열쇠(12a)는 그대로."""
    return "%d-%d화" % (num, ord(letter.lower()) - 96) if letter else "%d화" % num


def show_title(t):
    return re.sub(r"(\d+)화([a-zA-Z])", lambda m: show(int(m.group(1)), m.group(2)), t, count=1)


def next_tab(t):
    """제목에 「다음편」이 있는 화의 탭과 제목. 번호를 매기기 전에 먼저 써 보는 화다.

    「14화 — 다음편」          → 탭 「(다음편)」,   제목 「다음편」
    「15화 — 다음편 2 · 일흔」  → 탭 「(다음편 2)」, 제목 「다음편 2 · 일흔」
    「18화 — 다음편 2-1」       → 탭 「(다음편 2-1)」 — 가지 번호도 탭에 붙는다
    「20화a — 다음화 안1 · 금」 → 탭 「(다음화 안1)」 — 줄거리 여러 안을 나란히 (2026-10-09)
    여러 화를 한 번에 쓸 때 탭이 하나로 뭉치지 않게 뒤의 번호를 탭에 붙인다.
    파일명·제목의 N화는 열쇠와 순서로만 쓴다."""
    m = re.search(r"(다음편|다음화)(?:\s*(안?\d+(?:-\d+)?|[상중하]+))?", t)  # 「다음화 상」 탭도 받는다 (2026-10-18) · 「하하」처럼 겹쳐도 받는다
    w = m.group(1)
    tab = "(%s %s)" % (w, m.group(2)) if m.group(2) else "(%s)" % w
    ttl = re.sub(r"^\s*\d+화[a-zA-Z]?\s*—\s*", "", t).strip() or w
    return tab, ttl


def half_tab(t):
    """제목이 「26화 — 26상 · …」처럼 상·중·하편 이름을 달고 있으면 탭을 「26상」으로.
    「26-1」「26-2」처럼 붙임표 번호도 받는다 (2026-10-13).
    파일명·제목의 N화는 열쇠와 순서로만 쓴다. 맞지 않으면 None (2026-10-12)."""
    m = re.search(r"—\s*(\d+(?:[상중하]|-\d+))\b", t)
    if not m:
        return None
    return m.group(1), re.sub(r"^\s*\d+화[a-zA-Z]?\s*—\s*", "", t).strip()


def tab_of(title, tab, ttl):
    """「다음편」 · 상하편 이름이 있으면 탭과 제목을 바꾼다. 없으면 받은 그대로."""
    if "다음편" in title or "다음화" in title:
        tab, ttl = next_tab(title)
    if half_tab(title):
        tab, ttl = half_tab(title)
    return tab, ttl


def read_ep(path):
    """원고 하나 → (번호, 갈래 글자, 제목, 문단들). 끝표시는 drop_end 로 뗀다."""
    s = read(path)
    if s.count(SEP) > 1:
        # 둘째 구분선 뒤 글이 말없이 빠지던 자리. 고침확정과 같은 말로 멈춘다(본문 속 장면 전환은 `+***+`).
        raise SystemExit("%s — 머리말 구분선이 하나가 아니다." % path)
    m = re.search(r"^#\s*(.+)$", s, re.M)
    title = m.group(1).strip() if m else os.path.basename(path)[:-3]
    title = re.sub(r"\s*\(.*?\)\s*$", "", title)
    # 「1화a」처럼 번호 뒤에 글자가 붙으면 **같은 화의 다른 갈래**로 본다.
    # 청사진 두 판을 나란히 놓거나 외전을 끼울 때 쓴다. 없으면 빈 문자열이다.
    m = EP_NUM.search(title)
    num, letter = int(m.group(1)), m.group(2)
    return num, letter, title, drop_end(paras(body_of(s)))


# ── 비트 ────────────────────────────────────────────────────
def auto_beats(ps):
    """`+***+` 로만 끊는다. 제목은 첫 줄에서 따온다.

    예전에는 문단 수(MAX_BEAT)로 더 끊었다. 2026-10-17 사용자 지시로 없앴다.
    비트 경계는 원고가 정한다. 길이로 쪼개면 사용자가 합친 비트가 도로 갈라졌다.
    """
    chunks, cur = [], []
    for p in ps:
        if p == BREAK:
            if cur: chunks.append(cur); cur = []
            continue
        cur.append(p)
    if cur: chunks.append(cur)

    beats = []
    for part in chunks:
        first = next((p for p in part if p != "**"), part[0])  # 장면 전환 ** 는 제목이 못 된다
        head = re.sub(r'^["\'“]', "", first)
        head = re.sub(r"[.!?\"'”]+$", "", head)
        beats.append({"title": head[:20], "ps": part})
    return beats


def parse_beats_file(path):
    """손으로 정한 비트 경계 — 한 줄에 `제목<TAB>시작 문단 전문` (탭이 없으면 공백 둘)."""
    rows = []
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t") if "\t" in line else line.split("  ", 1)
        if len(parts) != 2:
            sys.exit("칸이 2개가 아니다: %s" % line[:50])
        rows.append((parts[0].strip(), parts[1].strip()))
    return rows


def manual_beats(ps, rows):
    """경계 줄들로 문단을 자른다. 같은 문단이 여럿이면 `#2` 처럼 몇 번째인지 붙인다."""
    idx = []
    for title, anchor in rows:
        a, n = (anchor.split("#") + ["1"])[:2]
        hits = [i for i, p in enumerate(ps) if p == a]
        if len(hits) < int(n):
            sys.exit("경계를 못 찾았다: %s / %s" % (title, a[:40]))
        idx.append((title, hits[int(n) - 1]))
    idx.sort(key=lambda x: x[1])
    return [{"title": t, "ps": ps[st: idx[j + 1][1] if j + 1 < len(idx) else len(ps)]}
            for j, (t, st) in enumerate(idx)]


def beat_table_path(md_path):
    return os.path.join(os.path.dirname(os.path.abspath(md_path)), BEAT_TABLE)


def apply_beat_table(path, bs):
    """원고 옆 비트표.json 의 완성 체크·고친 제목을 비트에 붙인다 (2026-11-01).

    {"48화s 초고 불.md": {"01": {"done": true, "title": "라인배틀"}}}
    교정지에서 바꾼 체크·제목은 STATE 라 새 판에서 사라진다. 그래서 받아서
    비트표심기.py 로 여기 옮겨 적고, 빌드가 b.done·b.title 로 다시 싣는다.
    비트 번호로 짝짓는다. 원고에서 비트를 빼면 고침확정이 번호를 같이 당긴다.
    """
    tp = beat_table_path(path)
    if not os.path.exists(tp):
        return
    row = json.load(open(tp, encoding="utf-8")).get(os.path.basename(path), {})
    for k, meta in row.items():
        i = int(k) - 1
        if not 0 <= i < len(bs):
            print("  ! 비트표: %s %s번 비트가 없다 (비트 %d개)" % (os.path.basename(path), k, len(bs)))
            continue
        if meta.get("done"):
            bs[i]["done"] = True
        if meta.get("title"):
            bs[i]["title"] = meta["title"]


# ── 설정 메모(설정집 탭) ─────────────────────────────────────
NOTE_KEY = "set"        # 설정 탭의 열쇠. 비트 id 는 eset-b01 처럼 나온다
NOTE_LIMIT = 1800       # 한 칸이 이보다 길면 빈 줄 경계에서 나눈다
NOTES_PATH = "작업시 필독/설정집.md"   # 이 파일이 있으면 --notes 를 안 줘도 설정집 탭이 선다 (2026-12-07)
NOTES_TEMPLATE = """# 설정집

> 이 작품의 인물 · 장소 · 용어. 교정지 「설정집」 탭 맨 아래 「＋ 항목 추가」로 넣고, 확정하면 여기에 적힌다.
> 클로드는 고치는 비트 근처에 키워드가 나오는 항목과 「항상: 예」 항목을 챙겨 읽는다.
"""


def notes_arg(given):
    """--notes 값. 안 줬으면 설정집.md 가 있을 때 그것, 「-」 면 끈다 (2026-12-07)."""
    if given == "-":
        return ""
    if given:
        return given
    return NOTES_PATH if os.path.exists(NOTES_PATH) else ""


def make_notes():
    """설정집.md 틀 — 없거나 비었을 때만 만든다. 만들었으면 True.
    빈 파일이면 칸이 하나도 안 서서 「＋ 항목 추가」가 붙을 칸이 없다."""
    if os.path.exists(NOTES_PATH) and open(NOTES_PATH, encoding="utf-8").read().strip():
        return False
    os.makedirs(os.path.dirname(NOTES_PATH), exist_ok=True)
    with open(NOTES_PATH, "w", encoding="utf-8") as f:
        f.write(NOTES_TEMPLATE)
    return True


def note_blocks(text):
    """설정 메모를 빈 줄로 끊은 덩이들. 확정이 이걸 그대로 다시 잇는다.

    원고와 달리 덩이 안의 줄바꿈(목록 한 줄 한 줄)을 살린다. 덩이를 \\n\\n 으로
    이으면 원래 파일이 그대로 나와야 한다 (확정이 그걸 확인한다).
    """
    return [b.strip("\n").rstrip() for b in text.split("\n\n") if b.strip()]


def note_beats(blocks):
    """제목(#)마다 한 칸. 제목만 있는 칸은 다음 칸에 붙이고, 긴 칸은 나눈다 (2026-10-19)."""
    secs = []
    for b in blocks:
        if b.startswith("#") or not secs:
            head = b.split("\n")[0].lstrip("#").strip() if b.startswith("#") else "머리말"
            secs.append({"head": head, "ps": []})
        secs[-1]["ps"].append(b)
    merged = []
    for sec in secs:
        if merged and len(merged[-1]["ps"]) == 1 and merged[-1]["ps"][0].startswith("#"):
            sec = {"head": sec["head"], "ps": merged.pop()["ps"] + sec["ps"]}
        merged.append(sec)
    beats = []
    for sec in merged:
        chunk, n = [], 0
        for b in sec["ps"]:
            if chunk and n + len(b) > NOTE_LIMIT:
                beats.append((sec["head"], chunk)); chunk, n = [], 0
            chunk.append(b); n += len(b)
        if chunk:
            beats.append((sec["head"], chunk))
    out, prev = [], None
    for head, ps in beats:
        title = head
        if head == prev:
            m = re.match(r"\*\*(.+?)\*\*", ps[0]) or re.match(r"-\s*\*\*(.+?)\*\*", ps[0])
            title = head + " · " + (m.group(1)[:16] if m else "이어서")
        prev = head
        out.append({"title": title, "ps": ps})
    return out


def number(bs, key):
    """비트에 id 를 단다 — e<열쇠>-b01 …"""
    for i, b in enumerate(bs):
        b["id"] = "e%s-b%02d" % (key, i + 1)
    return bs
