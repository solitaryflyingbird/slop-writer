#!/usr/bin/env python3
"""문체 수정 결과를 교정지의 고침 칸에 심는다.

왕복의 **첫 번째 다리**다(§8). 두 번째 다리는 사람이 폰에서 걸러 보낸 것을
원고에 넣는 `고침확정.py` 다.

    python3 '작업시 필독/도구/고침심기.py' <교정지 html> <고침 json>

고침 json 은 **문단 배열**로 쓴다. STATE 모양({fix,memo,cut,styl})으로 쓰지
않는다. 문단을 빈 줄로 잇는 일, 강도를 0으로 내리는 일은 여기서 한다.

    {"e4-b01": ["첫 문단.", "둘째 문단."], "e4-b03": [...]}

긴 글(본문화 · 새로 쓰기)은 **글 파일**로 넘겨도 된다(2026-12-04). 따옴표 · 줄바꿈을
json 으로 감싸다 깨지는 일이 없다. `@@비트id` 한 줄로 비트를 열고, 문단은 빈 줄로 가른다.

    @@e4-b01
    첫 문단.

    둘째 문단.
    @@e4-b03
    ...

**고치지 않은 비트는 심지 않는다.** 이게 이 도구가 있는 이유다.

문체 일괄 수정은 화 전체에 강도가 걸려 온다. 강도를 0 으로 내리려면 비트마다
레코드를 건드려야 하는데, 그때 고치지도 않은 본문을 고침 칸에 같이 넣기 쉽다.
그러면 스물아홉 비트가 전부 고쳐진 것처럼 보여서 **무엇을 손댔는지 폰에서
읽을 수가 없다.** 확정 보고도 「고침 29비트」로 부풀려진다.

그래서 넘긴 전문을 그 판의 원문과 한 비트씩 대조해서, 다른 것만 심는다.
같은 것은 레코드째 뺀다 — 표시가 없으면 확정할 때 원문이 그대로 남는다.
화 전체를 넘겨도 되고, 넘겨야 한다. 무엇이 걸러졌는지는 끝에 찍는다.

문단은 앞뒤 공백을 떼고 빈 것을 버린다. 다만 `**` 는 남긴다 — 그건 장면이
바뀌었다는 **소설 본문의 표시**이지 비트를 끊는 자리 표시(`+***+`)가 아니다.
"""
import argparse, io, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from 원고 import dig, nchar  # noqa: F401  dig 는 옛 판에서 이 모듈로 가져다 쓰던 이름


def tidy(ps):
    """문단을 다듬는다. `**` 는 본문이라 남긴다."""
    return [p.strip() for p in ps if p.strip()]


def load_fixes(path):
    """고침 전문을 읽는다 — json {비트id: [문단]} 또는 `@@비트id` 글 파일."""
    t = io.open(path, encoding="utf-8-sig").read()          # 메모장 BOM 도 받는다
    if not t.lstrip().startswith("@@"):
        return json.loads(t)
    # 머리 줄은 「@@」 로 시작하는 줄 전부다. id 뒤에 딴 말이 붙으면 앞 비트 글로 섞이지 않게 멈춘다.
    raw, k, buf = {}, None, []
    for ln in t.split("\n") + ["@@\0"]:
        if not ln.lstrip().startswith("@@"):
            buf.append(ln); continue
        if k is not None:
            raw[k] = re.split(r"\n[ \t]*\n", "\n".join(buf))
        elif "".join(buf).strip():
            sys.exit("글 파일 맨 앞이 「@@비트id」 줄이 아니다.")
        if ln == "@@\0":
            break
        head = ln.strip()[2:].strip()
        if not head or len(head.split()) != 1:
            sys.exit("머리 줄은 「@@비트id」 하나만: %r" % ln.strip())
        if head in raw:
            sys.exit("같은 비트가 두 번 나온다: %s" % head)
        k, buf = head, []
    return raw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html", help="심을 교정지 html — 제자리에서 고쳐 쓴다")
    ap.add_argument("json", help="고침 전문 — json {비트id: [문단, ...]} 또는 `@@비트id` 글 파일")
    ap.add_argument("--keep", action="store_true",
                    help="이미 있는 표시를 지우지 않고 얹는다")
    x = ap.parse_args()

    s = io.open(x.html, encoding="utf-8").read()
    eps = dig(s, 'const EPS = [{"', "[")
    orig = {b["id"]: b["ps"] for e in eps for b in e["beats"]}

    raw = load_fixes(x.json)
    bad = [k for k in raw if k not in orig]
    if bad:
        sys.exit("없는 비트에 심으려 한다: %s" % ", ".join(sorted(bad)[:5]))

    st = dig(s, 'let STATE = {', "{")
    # 갈아 끼우면 이번에 심지 않은 비트의 본문화 요청도 지워진다 — 그러면 확정이 막히지 않고
    # 초고가 그대로 원고에 남는다. 화를 나눠 쓰다 일어나기 쉬워서 막는다 (2026-12-05).
    # 앞서 심고 아직 사람이 안 본 고침(「sent」 칸이 없다 — 페이지가 보낸 표시엔 늘 있다)도 같다.
    def names(ks): return ", ".join(ks[:8]) + (" 외 %d" % (len(ks) - 8) if len(ks) > 8 else "")
    beats = {k: v for k, v in st.items() if not k.startswith("_") and isinstance(v, dict) and k not in raw}
    lost = sorted(k for k, v in beats.items() if isinstance(v.get("bon"), dict) and not v.get("cut"))
    prev = sorted(k for k, v in beats.items() if (v.get("fix") or "").strip() and "sent" not in v)
    if lost and not x.keep:
        sys.exit("본문화 요청이 걸린 비트를 심지 않고 지우려 한다: %s\n"
                 "같은 글 파일에 같이 쓰거나, 화를 나눠 심으려면 --keep 을 붙인다." % names(lost))
    if prev and not x.keep:
        sys.exit("앞서 심은 고침(사람이 아직 안 봄)을 지우려 한다: %s\n"
                 "나눠 심는 중이면 --keep 을 붙인다." % names(prev))
    if not x.keep:   # 갈아 끼우기 — 비트 표시는 다 지우되 「_지침」(교정지에서 고친 문체 지침)처럼 비트가 아닌 칸은 남긴다
        st = {k: v for k, v in st.items() if k.startswith("_")}
    put, skip = [], []
    for k, v in raw.items():
        ps = tidy(v)
        if not ps:
            sys.exit("%s 의 고침이 비었다. 지우려면 고침이 아니라 삭제 칸이다." % k)
        if ps == tidy(orig[k]):
            if isinstance((st.get(k) or {}).get("bon"), dict):
                print("  주의: %s 는 본문화 걸린 비트인데 원문과 같다 — 요청을 지운다." % k)
            skip.append(k)
            st.pop(k, None)
            continue
        put.append(k)
        st[k] = {"fix": "\n\n".join(ps), "memo": "", "cut": False, "styl": 0}

    i = s.find('let STATE = {')
    j = i + len("let STATE = ") + json.JSONDecoder().raw_decode(s[i + len("let STATE = "):])[1]
    io.open(x.html, "w", encoding="utf-8").write(
        s[:i] + "let STATE = " + json.dumps(st, ensure_ascii=False) + s[j:])

    o = sum(nchar(p) for k in put for p in orig[k])
    n = sum(nchar(p) for k in put for p in tidy(raw[k]))
    print("심었다 %d비트 · 그대로라 걸러낸 것 %d비트" % (len(put), len(skip)))
    if put:
        print("  손댄 비트: %s" % ", ".join(k.split("-")[-1] for k in sorted(put)))
        print("  그 비트들 %d자 → %d자 (%+.1f%%)" % (o, n, (n / o - 1) * 100 if o else 0))
    if skip:
        print("  걸러낸 비트: %s" % ", ".join(k.split("-")[-1] for k in sorted(skip)))
    if not put:
        print("  고친 게 하나도 없다. 교정지는 그대로 두는 편이 낫다.")


if __name__ == "__main__":
    main()
