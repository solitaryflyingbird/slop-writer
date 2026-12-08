#!/usr/bin/env python3
"""돌아온 고침을 원본 md 에 확정한다.

왕복의 **두 번째 다리**다. 첫 다리는 문체 요청을 받아 고침 칸에 심어 올리는
것이고(§8), 이 다리는 사람이 폰에서 보고 걸러 보낸 것을 원고에 넣는 것이다.
「보내기」가 곧 사람의 승낙이므로 따로 묻지 않는다.

    python3 '작업시 필독/도구/고침확정.py' <받은 html> <원고 md ...>

받은 html 하나에 필요한 게 다 들어 있다. 그 판의 비트 지도(EPS)와 사람이 적은
표시(STATE)가 같이 박혀 있어서, 표시가 어느 판에 찍힌 것인지 헷갈릴 일이 없다.

**안 맞으면 아무것도 쓰지 않고 죽는다.** 확정은 되돌리기 어려운 일이라,
의심스러우면 멈추는 쪽이 맞다. 죽는 자리는 넷이다.

  * 강도가 살아 있는 비트가 있다  → 아직 첫 다리다. 확정할 때가 아니다
  * 비트를 이어 붙인 것이 md 본문과 다르다 → 표시가 다른 판에 찍혔다
  * 화 번호에 맞는 md 가 인자에 없다
  * 한 비트에 메모와 고침이 **같이** 달렸다 → 어느 쪽이 지시인지 알 수 없다

**메모만 달린 비트는 막지 않는다.** 말로 적은 지시라 기계가 못 읽을 뿐이니,
그 비트는 건드리지 않고 넘긴 뒤 끝에 모아 찍는다. 사람이 읽고 손으로 넣는다.
메모 하나 때문에 고침 열둘이 막히면 확정이 매번 손으로 돌아간다.

흐름: 표시 읽기 → 죽을 자리 검사 → 화마다 계획(아직 안 씀) → 쓰기 → 비트표 번호 당기기.
계획이 다 서기 전에는 한 글자도 쓰지 않는다. 그래서 「안 맞으면 아무것도 안 쓴다」가 지켜진다.
"""
import argparse, json, os, re, shutil, sys, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from 공통 import BREAK
from 원고 import SEP, beat_table_path, dig, ep_key, is_end, nchar, note_blocks, notes_arg, paras, read, read_ep
from 원고 import BEAT_TABLE, auto_beats, manual_beats  # noqa: F401  옛 판에서 이 모듈로 가져다 쓰던 이름


# ── 표시 읽기 ───────────────────────────────────────────────
def load(html):
    s = read(html)
    m = re.search(r'STAMP = "([0-9a-f]{6})"', s)
    return dig(s, 'const EPS = [{"', "["), dig(s, 'let STATE = {', "{"), (m.group(1) if m else "------")


def live_marks(st):
    """무엇이든 표시가 달린 비트만."""
    return {k: v for k, v in st.items()
            if v.get("fix", "").strip() or v.get("cut") or v.get("styl") or isinstance(v.get("bon"), dict) or v.get("memo", "").strip()}


def refuse_early(live):
    """죽을 자리 하나 · 둘. 통과하면 메모만 달린 비트 {id: 메모} 를 돌려준다."""
    styl = {k: v["styl"] for k, v in live.items() if v.get("styl")}
    if styl:
        sys.exit("강도가 살아 있는 비트가 있다 — 확정할 때가 아니다.\n"
                 "  %s\n"
                 "문체 지침대로 고쳐 **고침 칸에** 심어 올리는 것이 먼저다 (§8)."
                 % ", ".join("%s 문체%d" % kv for kv in sorted(styl.items())))
    bon = sorted(k for k, v in live.items() if isinstance(v.get("bon"), dict) and not v.get("cut"))   # 삭제 비트는 지운다 — 쓸 것이 없다
    if bon:
        sys.exit("본문화 요청이 살아 있다 — 확정할 때가 아니다.\n"
                 "  %s\n"
                 "빈 화(e…-sum)면 본문화쓰기.py 로 원고에 쓰고 교정지를 다시 만들어 올리는 것이 먼저다.\n"
                 "비트(옛 판의 비트 본문화)면 고침 칸에 심어 올린다(고침심기가 bon 을 지운다)."
                 % ", ".join(bon))
    memo = {k: v["memo"].strip() for k, v in live.items() if v.get("memo", "").strip()}
    both = sorted(k for k in memo if live[k].get("fix", "").strip())
    if both:
        sys.exit("한 비트에 메모와 고침이 같이 달렸다 — 어느 쪽이 지시인지 알 수 없다.\n"
                 + "\n".join("  %s  %s" % (k, memo[k]) for k in both)
                 + "\n사람이 읽고 정한다. 아무것도 쓰지 않았다.")
    return memo


# ── 비트에 표시를 얹어 새 문단을 짠다 ──────────────────────────
def apply_beat(b, v, split):
    """비트 하나 → (새 문단들, 고쳤나, 뺐나). 메모가 달린 고침은 손대지 않는다."""
    if v.get("cut"):
        return [], 0, 1
    fx = v.get("fix", "").strip()
    if fx and not v.get("memo", "").strip():
        return split(fx), 1, 0
    return list(b["ps"]), 0, 0


def fix_paras(fx):
    return [q.strip() for q in fx.split("\n\n") if q.strip()]


def note_paras(fx):
    """설정 메모는 덩이 안의 줄바꿈을 살린다."""
    return [q.strip("\n").rstrip() for q in re.split(r"\n\s*\n", fx) if q.strip()]


def drop_loose_breaks(out):
    """비트를 빼면 구분선이 서로 붙거나 맨 앞 · 끝에 남는다. 그건 원고가 아니다.

    맨 앞 것은 아래 첫 조건(`not cleaned`)이 이미 버린다. 옛 판의 「맨 앞 구분선 떼기」
    고리는 한 번도 돌 수 없는 죽은 코드라 뺐다."""
    cleaned = []
    for q in out:
        if q == BREAK and (not cleaned or cleaned[-1] == BREAK):
            continue
        cleaned.append(q)
    while cleaned and cleaned[-1] == BREAK:
        cleaned.pop()
    return cleaned


# ── 화마다 계획 (쓰지 않는다) ────────────────────────────────
def plan_notes(e, live, notes):
    """설정집 탭: 원고가 아니라 설정 메모다. 머리말·구분선이 없다 (2026-10-19)."""
    if not notes:
        sys.exit("설정집 탭에 표시가 있는데 설정 메모 md 가 없다 (--notes 를 주거나 「작업시 필독/설정집.md」 를 둔다).")
    path = unicodedata.normalize("NFC", notes)
    blocks = note_blocks(read(path))
    flat = [p for b in e["beats"] for p in b["ps"]]
    if flat != blocks:
        sys.exit("%s — 칸을 이어 붙인 것이 지금 설정 메모와 다르다 (%d덩이 vs %d덩이).\n"
                 "표시가 다른 판에 찍혔다는 뜻이다. 확정하지 않는다." % (path, len(flat), len(blocks)))
    out, n_fix, n_cut = [], 0, 0
    for b in e["beats"]:
        ps, f, c = apply_beat(b, live.get(b["id"], {}), note_paras)
        out += ps; n_fix += f; n_cut += c
    return (path, None, out, [], blocks, n_fix, n_cut)


def plan_manuscript(e, live, path):
    md = read(path)
    if md.count(SEP) != 1:
        sys.exit("%s — 머리말 구분선이 하나가 아니다." % path)
    head, body = md.split(SEP)
    ps = paras(body)
    tail = [ps.pop()] if is_end(ps[-1]) else []

    # 죽을 자리 셋: 표시가 다른 판에 찍혔다.
    # **비트에는 `+***+` 가 없다.** auto_beats 가 그걸 덩이 구분자로 쓰고 버린다.
    # 그래서 맞대 볼 때도 빼고, 다시 끼울 때도 따로 다룬다.
    flat = [p for b in e["beats"] for p in b["ps"]]
    body_ps = [p for p in ps if p != BREAK]
    if flat != body_ps:
        sys.exit("%s — 비트를 이어 붙인 것이 본문과 다르다 (%d문단 vs %d문단).\n"
                 "표시가 지금 md 가 아닌 다른 판에 찍혔다는 뜻이다. 확정하지 않는다."
                 % (path, len(flat), len(body_ps)))

    out, n_fix, n_cut, ptr = [], 0, 0, 0
    for b in e["beats"]:
        while ptr < len(ps) and ps[ptr] == BREAK:     # 이 비트 앞에 있던 장면 구분선을 먼저 옮긴다
            out.append(BREAK)
            ptr += 1
        ptr += len(b["ps"])
        got, f, c = apply_beat(b, live.get(b["id"], {}), fix_paras)
        out += got; n_fix += f; n_cut += c
    # 마지막 비트 뒤에는 구분선만 남는데(위 대조가 보장), 끝에 선 구분선은 어차피 떼어진다.
    # 옛 판은 그걸 옮겨 붙였다가 다시 뗐다 — 결과가 같아서 뺐다.
    return (path, head, drop_loose_breaks(out), tail, body_ps, n_fix, n_cut)


def make_plans(eps, live, byname, notes):
    """(계획들, {원고 경로: 살아남은 비트의 옛 번호}) — 비트표 번호를 당기는 데 쓴다."""
    plans, kept = [], {}
    for e in eps:
        if not ({b["id"] for b in e["beats"]} & set(live)):
            continue
        if e.get("notes"):
            plans.append(plan_notes(e, live, notes))
            continue
        if e["key"] not in byname:
            sys.exit("%s 표시가 있는데 그 화의 md 가 인자에 없다." % e["tab"])
        path = byname[e["key"]]
        plan = plan_manuscript(e, live, path)
        if plan[6]:
            kept[path] = [i for i, b in enumerate(e["beats"]) if not live.get(b["id"], {}).get("cut")]
        plans.append(plan)
    return plans, kept


# ── 쓰기 ────────────────────────────────────────────────────
def nch(ps):
    """자수는 공백 제외, 끝표시 제외 — 생성기·페이지의 셈과 같아야 한다."""
    return sum(nchar(p) for p in ps if p != BREAK)


def write_plans(plans, trash, stamp, dry):
    for path, head, out, tail, before, n_fix, n_cut in plans:
        print("%s\n  고침 %d비트 · 삭제 %d비트 · 문단 %d → %d · 자수 %d → %d"
              % (path, n_fix, n_cut, len(before), len([q for q in out if q != BREAK]),
                 nch(before), nch(out)))
        if dry:
            continue
        os.makedirs(trash, exist_ok=True)
        bak = os.path.join(trash, "%s.bak-확정전-%s" % (os.path.basename(path), stamp))
        shutil.copy2(path, bak)
        text = "\n\n".join(out) + "\n" if head is None else head + SEP + "\n\n".join(out + tail) + "\n"
        open(path, "w", encoding="utf-8").write(text)
        print("  한 벌 떠 뒀다: %s" % bak)


def renumber_tables(kept, trash, stamp, dry):
    """비트표.json 은 비트 번호로 제목·완성 체크를 짝짓는다. 비트를 빼면 뒤 번호가
    하나씩 어긋나 엉뚱한 비트에 제목이 붙는다. 여기서 같이 당긴다 (2026-11-04)."""
    backed = set()
    for path, ks in kept.items():
        tp = beat_table_path(path)
        if not os.path.exists(tp):
            continue
        table = json.load(open(tp, encoding="utf-8"))
        row = table.get(os.path.basename(path))
        if not row:
            continue
        new = {"%02d" % (j + 1): row["%02d" % (i + 1)] for j, i in enumerate(ks) if "%02d" % (i + 1) in row}
        gone = sorted(k for k in row if int(k) - 1 not in ks)
        print("%s 비트표 — 번호 %d칸 옮김%s" % (os.path.basename(path), len(new),
              (" · 뺀 비트의 칸 버림 " + ", ".join(gone)) if gone else ""))
        if dry:
            continue
        if tp not in backed:          # 고치기 전 표를 한 번만 떠 둔다
            shutil.copy2(tp, os.path.join(trash, "%s.bak-확정전-%s" % (BEAT_TABLE, stamp)))
            backed.add(tp)
        if new:
            table[os.path.basename(path)] = new
        else:
            table.pop(os.path.basename(path))
        json.dump(table, open(tp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html", help="페이지가 보내 온 교정지 html")
    ap.add_argument("files", nargs="+", help="원고 md")
    ap.add_argument("--trash", default="쓰레기통", help="고치기 전 한 벌을 둘 곳")
    ap.add_argument("--dry", action="store_true", help="쓰지 않고 무엇이 바뀌는지만 본다")
    ap.add_argument("--notes", default="", help="설정 메모 md — 설정집 탭의 표시를 여기에 넣는다. 안 주면 「작업시 필독/설정집.md」")
    x = ap.parse_args()

    eps, st, stamp = load(x.html)
    live = live_marks(st)
    if not live:
        print("표시가 없다. 확정할 것이 없다.")
        return
    memo = refuse_early(live)
    byname = {}
    for f in x.files:                         # 화 번호로 md 를 짝짓는다
        num, letter, _, _ = read_ep(f)
        byname[ep_key(num, letter)] = unicodedata.normalize("NFC", f)
    x.notes = notes_arg(x.notes)
    plans, kept = make_plans(eps, live, byname, x.notes)

    write_plans(plans, x.trash, stamp, x.dry)
    renumber_tables(kept, x.trash, stamp, x.dry)

    if memo:
        print("\n메모가 달린 비트 — 손으로 넣는다. 이 비트들은 건드리지 않았다.")
        for k in sorted(memo):
            print("  %s  %s" % (k, memo[k]))
    if x.dry:
        print("\n--dry 라 아무것도 쓰지 않았다.")
    else:
        print("\n확정했다. 메모를 반영한 뒤 생성기를 다시 돌려 같은 URL 로 올린다."
              if memo else "\n확정했다. 생성기를 다시 돌려 같은 URL 로 올린다.")


if __name__ == "__main__":
    main()
