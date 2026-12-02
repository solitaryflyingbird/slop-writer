#!/usr/bin/env python3
"""두 판본을 나란히 놓지 않고 겹쳐서 비교하는 페이지를 만든다.

바뀐 자리만 박스로 묶이고, 그 박스를 누르면 다른 판본의 문장으로 뒤집힌다.
한 번 더 누르면 돌아온다. 상단 버튼으로 전부 한꺼번에 뒤집을 수도 있다.

**무엇을 비교하든 쓴다.** 원고 전후, 문체 리뉴얼 전후, 3인칭↔1인칭, 축약 전후.
목적은 라벨로만 정하므로 도구 자체는 용도를 안 가린다.

사용 (작품 루트에서):
    python3 '작업시 필독/도구/대조본생성.py' 앞.md 뒤.md \
        --title '4화 — 수재' --sub '고침 대조본' \
        --a 전 --b 고침 --out '4화 대조본.html'

인자
    앞, 뒤      비교할 두 파일. md면 머리말(--- 앞)과 맨 끝 `**N화 끝**`이 자동으로 빠진다
    --title     상단 제목. 페이지 제목으로도 쓰인다
    --sub       제목 옆 작은 라벨 (없어도 된다)
    --a         앞 판본 라벨. 기본 '전'
    --b         뒤 판본 라벨. 기본 '후'
    --lede      안내문. 기본값이 라벨에 맞춰 자동으로 만들어진다
    --end       문서 끝 표시. 기본 '끝'
    --out       출력 파일명

문단 단위로 비교한다. 문장 단위가 필요하면 원고를 한 문장 한 문단으로 쓰면 된다.
바뀌지 않은 문단은 박스 없이 그냥 흐르므로, 전체를 읽으면서 고친 자리만 짚어볼 수 있다.

출력물은 아티팩트로 올려도 그대로 돈다 — 외부 스크립트가 없고 폰트만 구글에서 받는다.
"""
import argparse, difflib, html as H, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from 공통 import BREAK
from 원고 import body_of, drop_end, paras as split_paras, read

TPL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "대조본틀.html")


def paras(path):
    """md면 머리말과 맨 끝 끝표시가 빠진 문단들."""
    return drop_end(split_paras(body_of(read(path))))


def pjoin(ps):
    if not ps:
        return '<p class="empty">(없던 자리)</p>'
    return "".join('<p class="br">* * *</p>' if x == BREAK else "<p>%s</p>" % H.escape(x)
                   for x in ps)


def build(A, B, lab_b):
    out, k = [], 0
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B).get_opcodes():
        if tag == "equal":
            out.append(pjoin(B[j1:j2]))
            continue
        k += 1
        out.append(
            '<div class="edit" data-old="%s" data-new="%s">'
            '<span class="chip">%s %02d</span><div class="slot">%s</div></div>'
            % (H.escape(pjoin(A[i1:i2]), quote=True),
               H.escape(pjoin(B[j1:j2]), quote=True),
               H.escape(lab_b), k, pjoin(B[j1:j2])))
    return "\n".join(out), k


def main():
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("before"); ap.add_argument("after")
    ap.add_argument("--title", default="대조본")
    ap.add_argument("--sub", default="")
    ap.add_argument("--a", default="전")
    ap.add_argument("--b", default="후")
    ap.add_argument("--lede", default="")
    ap.add_argument("--end", default="끝")
    ap.add_argument("--out")
    x = ap.parse_args()

    A, B = paras(x.before), paras(x.after)
    doc, k = build(A, B, x.b)
    if not k:
        sys.exit("두 판본이 같다. 바뀐 문단이 없다.")

    lede = x.lede or (
        "바뀐 자리는 <b>박스</b>로 묶여 있습니다. <b>누르면 %s 문장</b>이 나오고, "
        "다시 누르면 %s 문장으로 돌아옵니다. 박스 색이 바뀌는 것으로 어느 쪽을 "
        "보고 있는지 알 수 있습니다." % (H.escape(x.a), H.escape(x.b)))

    t = open(TPL, encoding="utf-8").read()
    for key, val in [("%TITLE%", x.title), ("%SUB%", x.sub), ("%LAB_A%", x.a),
                     ("%LAB_B%", x.b), ("%LEDE%", lede), ("%END%", x.end), ("%DOC%", doc)]:
        t = t.replace(key, val)

    out = x.out or (x.title + " 대조본.html")
    open(out, "w", encoding="utf-8").write(t)
    print("생성: %s — 박스 %d개 (%s %d문단 → %s %d문단)"
          % (out, k, x.a, len(A), x.b, len(B)))


if __name__ == "__main__":
    main()
