#!/usr/bin/env python3
"""본문화쓰기 — 빈 화 원고에 새로 쓴 본문을 넣는다 (2026-12-05).

본문화는 **빈 화**에 본문을 새로 쓰는 요청이다. 고칠 비트가 없으니 고침 칸에
심을 자리도 없다 — 그래서 원고 md 에 바로 쓰고, 교정지를 다시 만들어 올린다.
「원고 md 는 확정 때만」의 유일한 예외다. 그래서 **본문이 한 문단이라도 있는
원고는 거절한다.** 이미 쓴 글을 덮는 길이 되면 안 된다.

    python3 '작업시 필독/도구/본문화쓰기.py' "1화 제목.md" 글.txt --beats 8

글 파일은 원고 본문 그대로다 — 문단 사이 빈 줄, 비트 사이 `+***+` 한 줄.
--beats 를 주면 비트 수가 맞아야 쓴다. 머리말(`> …`)은 그대로 둔다.
쓰기 전 원고 한 벌을 `쓰레기통/` 에 남긴다.
"""
import argparse, os, re, shutil, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from 공통 import BREAK
from 원고 import SEP, drop_end, nchar, paras, read


def split_head(md):
    """(머리, 본문). 구분선이 없으면 제목 줄만 있는 원고로 보고 본문을 비운다."""
    if md.count(SEP) > 1:
        sys.exit("머리말 구분선이 하나가 아니다 — 원고 모양을 먼저 바로잡는다.")
    if SEP in md:
        return md.split(SEP)
    # 「---」 로 끝나는데 뒤 빈 줄이 모자란 원고도 받는다.
    m = re.match(r"(?s)(.*?)\n+---\s*$", md)
    if m:
        return m.group(1), ""
    if all(ln.startswith(("#", ">")) or not ln.strip() for ln in md.splitlines()):
        return md.rstrip(), ""
    sys.exit("머리말 구분선(---)이 없고 본문처럼 보이는 줄이 있다 — 빈 화가 아니다.")


def beats_of(text):
    """글 → 비트(문단 목록)들. 빈 비트는 버린다."""
    out, cur = [], []
    text = text.replace("\r\n", "\n")
    # 구분선 앞뒤에 빈 줄이 없어도(문단에 붙어 있어도) 비트 경계로 본다.
    text = re.sub(r"(?m)^[ \t]*" + re.escape(BREAK) + r"[ \t]*$", "\n\n" + BREAK + "\n\n", text)
    for p in paras(text):
        if p == BREAK:
            if cur: out.append(cur); cur = []
        else:
            cur.append(p)
    if cur: out.append(cur)
    return out


def main():
    ap = argparse.ArgumentParser(description="빈 화 원고에 본문화 결과를 쓴다.")
    ap.add_argument("md", help="빈 화 원고 (N화 제목.md)")
    ap.add_argument("text", help="쓴 본문 — 비트 사이 +***+")
    ap.add_argument("--beats", type=int, help="지켜야 할 비트 수")
    ap.add_argument("--trash", default="쓰레기통")
    x = ap.parse_args()

    md = read(x.md)
    head, body = split_head(md)
    if drop_end(paras(body)):
        sys.exit("%s 에는 이미 본문이 있다 — 본문화는 빈 화에만 쓴다. 고치는 건 고침심기 · 확정으로." % x.md)
    bs = beats_of(read(x.text))
    if not bs:
        sys.exit("글 파일이 비었다.")
    if x.beats and len(bs) != x.beats:
        sys.exit("비트가 %d개다 — 요청은 %d개. `+***+` 로 나눈 수를 맞춘다." % (len(bs), x.beats))

    new = head.rstrip("\n") + SEP + ("\n\n" + BREAK + "\n\n").join("\n\n".join(b) for b in bs) + "\n"
    os.makedirs(x.trash, exist_ok=True)
    shutil.copy2(x.md, os.path.join(x.trash, "%s.bak-본문화전-%s" % (os.path.basename(x.md), time.strftime("%Y%m%d-%H%M%S"))))
    open(x.md, "w", encoding="utf-8").write(new)

    n = [sum(nchar(p) for p in b) for b in bs]
    print("본문화: %s — 비트 %d개 · %s자" % (x.md, len(bs), format(sum(n), ",")))
    for i, (b, c) in enumerate(zip(bs, n), 1):
        print("  %02d  %5s자  %s" % (i, format(c, ","), b[0][:24]))
    print("이제 교정지를 다시 만들어 같은 주소에 올린다.")


if __name__ == "__main__":
    main()
