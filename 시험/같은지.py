#!/usr/bin/env python3
"""슬롭라이터 도구가 옛 도구(작업시 필독/도구)와 **같은 일을 하는지** 본다.

    python3 시험/같은지.py                 # 옛 판 vs 슬롭라이터
    python3 시험/같은지.py --old A --new B # 아무 두 도구 폴더나
    python3 시험/같은지.py --keep          # 임시 폴더를 지우지 않고 남긴다
    python3 시험/같은지.py --raw           # 결정(DECISIONS)을 대지 않은 맨 옛 판과 견준다

어떻게 보나
  1. 임시 폴더에 작품 루트를 두 벌 만든다(옛 · 새). 재료/ 의 원고 · 요약 · 설정 메모 ·
     비트표 · 삽화와, 진짜 「작업시 필독/*.md」를 똑같이 넣고, 도구만 다르게 넣는다
     (둘 다 같은 자리 `작업시 필독/도구/` 에 — 도구가 제 위치로 경로를 셈하기 때문).
  2. 아래 SCENARIO 의 걸음을 두 루트에서 차례로 같이 돌린다.
  3. 걸음마다 견준다: 종료 코드 · 표준출력 · 표준에러 · 그 뒤의 파일 트리(바이트).
     실패해야 하는 걸음은 실패하는지, 그리고 아무것도 안 썼는지도 본다.
다르면 어느 파일 몇째 줄이 어떻게 다른지 찍는다.

걸러 내는 것(원래 판마다 달라지는 값)은 이것뿐이다.
  - 출력 속 임시 루트 경로 → <ROOT>, 생성기 점검이 쓰는 node 임시 폴더 → <TMP>/
  - 트리에서 `작업시 필독/도구/` 자체(두 판이 다른 게 당연한 곳)
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SLOP = os.path.dirname(HERE)
PROJ = os.path.dirname(SLOP)
ORIG = os.environ.get("SLOP_ORIG") or os.path.expanduser("~/Desktop/작문 api 버전")   # 옛 판이 있는 원래 프로젝트(관리자용, 사본에서 돌릴 때 쓴다)
_first = lambda *ps: next((p for p in ps if os.path.isdir(p)), ps[-1])
# 작업시 필독 md: 원래 자리(슬롭라이터가 프로젝트 안)면 프로젝트 것, 따로 떼어 낸 사본이면 제 것
GUIDE = _first(os.path.join(PROJ, "작업시 필독"), os.path.join(SLOP, "작업시 필독"), os.path.join(ORIG, "작업시 필독"))
OLD_TOOLS = _first(os.path.join(PROJ, "작업시 필독", "도구"), os.path.join(ORIG, "작업시 필독", "도구"))
NEW_TOOLS = _first(os.path.join(SLOP, "도구"), os.path.join(SLOP, "작업시 필독", "도구"))
T = "작업시 필독/도구/"
EPS_FILES = ["1화 시작.md", "2화 둘째.md", "3화a 알파.md", "3화b 베타.md", "4화 다음편.md", "5화 상편.md", "99화 별첨.md"]


# ── 걸음 사이에 두 루트에 똑같이 하는 손질(도구 바깥의 일) ─────────────
def write(rel, text):
    def f(root):
        p = os.path.join(root, rel)
        os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
        open(p, "w", encoding="utf-8").write(text)
    f.__name__ = "쓰기 " + rel
    return f


def remove(rel):
    def f(root):
        os.remove(os.path.join(root, rel))
    f.__name__ = "치우기 " + rel
    return f


def copy(a, b, edit=None):
    def f(root):
        s = open(os.path.join(root, a), encoding="utf-8").read()
        open(os.path.join(root, b), "w", encoding="utf-8").write(edit(s) if edit else s)
    f.__name__ = "베끼기 %s → %s" % (a, b)
    return f


def eps_of(root, html):
    s = open(os.path.join(root, html), encoding="utf-8").read()
    i = s.find('const EPS = [{"')
    return json.JSONDecoder().raw_decode(s[s.find("[", i):])[0]


def fix_json(html, out, pick):
    """교정지의 EPS 에서 비트 본문을 꺼내 고침 json 을 만든다. pick(id, ps) → 새 문단 목록 또는 None."""
    def f(root):
        d = {}
        for e in eps_of(root, html):
            for b in e["beats"]:
                v = pick(b["id"], b["ps"])
                if v is not None:
                    d[b["id"]] = v
        open(os.path.join(root, out), "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False, indent=1))
    f.__name__ = "고침 json " + out
    return f


def rec(**kw):
    """페이지가 쓰는 모양 그대로의 표시 한 칸(작성 양식 §3.2). 빠진 칸이 있으면 페이지가 죽는다."""
    return dict({"memo": "", "fix": "", "cut": False, "styl": 0, "open": False, "sent": False}, **kw)


def state_json(out, st):
    return write(out, json.dumps({k: rec(**v) for k, v in st.items()}, ensure_ascii=False))


def edit_fix(bid, ps):
    if bid == "e1-b01":
        return ps[:3] + ["새로 쓴 문단이다."] + ps[3:]
    if bid == "e1-b02":
        return list(ps)                      # 그대로 — 걸러져야 한다
    if bid == "e2-b04":
        return [p.replace("밤이", "밤은") for p in ps]
    return None


# ── 시나리오 ────────────────────────────────────────────────────
# (이름, 명령 | 손질 함수, 기대: "ok" 성공 · "fail" 실패하고 아무것도 안 씀 · None 상관없음, 표준입력)
GEN = [T + "통합교정지생성.py"] + EPS_FILES
SCENARIO = [
    # 인자 정의가 그대로인지(도움말 글까지) — argparse 도움말이 있는 다섯
    ("도움말 한바퀴", [T + "한바퀴.py", "-h"], "ok", None),
    ("도움말 고침심기", [T + "고침심기.py", "-h"], "ok", None),
    ("도움말 고침확정", [T + "고침확정.py", "-h"], "ok", None),
    ("도움말 티검사", [T + "티검사.py", "-h"], "ok", None),
    ("도움말 지침뷰어", [T + "지침뷰어생성.py", "-h"], "ok", None),
    ("맞춤법 보고", [T + "맞춤법.py", "1화 시작.md", "2화 둘째.md"], "ok", None),
    ("맞춤법 표준입력", [T + "맞춤법.py", "--fix", "-"], "ok", "몇일 뒤 됬다. 할수 있는게 없다...\n“어디?” 두개를 샀다.\n"),
    ("티검사 전체", [T + "티검사.py", "1화 시작.md"], "ok", None),
    ("티검사 칸 · 조용히", [T + "티검사.py", "1화 시작.md", "--cells", "1,3", "--quiet"], "ok", None),
    ("티검사 2화(기준선 1화)", [T + "티검사.py", "2화 둘째.md"], "ok", None),
    ("본문추출", [T + "본문추출.py"], "ok", None),
    ("뷰어생성", [T + "뷰어생성.py"], "ok", None),
    ("지침뷰어 기본", [T + "지침뷰어생성.py"], "ok", None),
    ("지침뷰어 --src", [T + "지침뷰어생성.py", "--src", "설계", "--out", "설계뷰어.html", "--kicker", "시험 · 설계", "--title", "설계"], "ok", None),
    ("구판 교정지 문단 목록", [T + "교정지생성.py", "2화 둘째.md"], "ok", None),
    ("구판 교정지", [T + "교정지생성.py", "2화 둘째.md", "--beats", "beats2.txt", "--out", "구판.html", "--sub", "시험"], "ok", None),
    ("구판 교정지 기본 이름 · 키", [T + "교정지생성.py", "2화 둘째.md", "--beats", "beats2.txt", "--title", "둘째 화", "--key", "k1"], "ok", None),
    (write("나쁜경계.txt", "없음\t이런 문단은 없다.\n"), None, None, None),
    ("구판 교정지 경계 실패", [T + "교정지생성.py", "2화 둘째.md", "--beats", "나쁜경계.txt", "--out", "x.html"], "fail", None),
    (write("나쁜칸.txt", "칸이하나뿐\n"), None, None, None),
    ("구판 교정지 칸 실패", [T + "교정지생성.py", "2화 둘째.md", "--beats", "나쁜칸.txt", "--out", "x.html"], "fail", None),
    (copy("1화 시작.md", "1화 고친판.md", lambda s: s.replace("그는 됬다고 말했다.", "그는 됐다고 말했다.\n\n새 문단이 끼었다.").replace("다시 시작했다.", "")), None, None, None),
    ("대조본", [T + "대조본생성.py", "1화 시작.md", "1화 고친판.md", "--title", "1화 — 시작", "--sub", "고침 대조본", "--a", "전", "--b", "고침", "--out", "1화 대조본.html"], "ok", None),
    ("대조본 기본값", [T + "대조본생성.py", "1화 시작.md", "1화 고친판.md"], "ok", None),
    ("대조본 같으면 실패", [T + "대조본생성.py", "1화 시작.md", "1화 시작.md", "--out", "y.html"], "fail", None),
    ("통합 교정지 전부", GEN + ["--summary", "요약", "--notes", "설계/설정.md", "--beats", "2화=beats2.txt", "--title", "시험 교정지", "--out", "교정지.html"], "ok", None),
    ("통합 교정지 기본(자동 비트)", GEN + ["--out", "자동.html", "--sub", "부제"], "ok", None),
    ("통합 --hide", GEN + ["--hide", "3-4,99", "--summary", "요약", "--out", "숨김.html"], "ok", None),
    (write("작업시 필독/교정지 숨김.txt", "5   # 상편은 숨긴다\n7\n"), None, None, None),
    ("통합 숨김 파일", GEN + ["--summary", "요약", "--out", "숨김2.html"], "ok", None),
    (remove("작업시 필독/교정지 숨김.txt"), None, None, None),
    (state_json("나쁜상태.json", {"e9-b01": {"memo": "x"}}), None, None, None),
    ("통합 없는 비트 심기 실패", GEN + ["--state", "나쁜상태.json", "--out", "z.html"], "fail", None),
    # 첫 다리: 고침심기
    (copy("교정지.html", "심은.html"), None, None, None),
    (fix_json("교정지.html", "고침.json", edit_fix), None, None, None),
    ("고침심기", [T + "고침심기.py", "심은.html", "고침.json"], "ok", None),
    (write("고침2.json", json.dumps({"e3a-b01": ["알파의 첫 문단!", "알파의 둘째 문단."]}, ensure_ascii=False)), None, None, None),
    ("고침심기 --keep", [T + "고침심기.py", "심은.html", "고침2.json", "--keep"], "ok", None),
    (write("고침3.json", json.dumps({"e3a-b01": ["알파의 첫 문단.", "알파의 둘째 문단."]}, ensure_ascii=False)), None, None, None),
    (copy("교정지.html", "심은2.html"), None, None, None),
    ("고침심기 다 그대로", [T + "고침심기.py", "심은2.html", "고침3.json"], "ok", None),
    (write("고침4.json", '{"e42-b01": ["x"]}'), None, None, None),
    ("고침심기 없는 비트 실패", [T + "고침심기.py", "심은2.html", "고침4.json"], "fail", None),
    (write("고침5.json", '{"e1-b01": ["  ", ""]}'), None, None, None),
    ("고침심기 빈 고침 실패", [T + "고침심기.py", "심은2.html", "고침5.json"], "fail", None),
    # 생성기 --state 와 비트표심기
    (state_json("상태.json", {"e2-b01": {"done": True, "ttl": "새 아침"}, "e2-b02": {"done": False},
                             "e2-b03": {"ttl": "  "}, "e1-b02": {"fix": "", "memo": "", "sug": ["안"]},
                             "e1-b03": {"kind": "회상"}, "e3b-b01": {"fix": "베타의 첫 문단.\n\n베타 둘째."}}), None, None, None),
    ("통합 --state", GEN + ["--summary", "요약", "--notes", "설계/설정.md", "--beats", "2화=beats2.txt", "--state", "상태.json", "--out", "상태.html"], "ok", None),
    ("비트표심기", [T + "비트표심기.py", "상태.html"], "ok", None),
    ("비트표심기 옮길 것 없음", [T + "비트표심기.py", "교정지.html"], "ok", None),
    # 확정이 죽는 자리
    (state_json("s강도.json", {"e1-b01": {"fix": "", "memo": "", "cut": False, "styl": 2}}), None, None, None),
    ("통합 강도 심기", GEN + ["--state", "s강도.json", "--out", "강도.html"], "ok", None),
    ("확정 실패: 강도", [T + "고침확정.py", "강도.html"] + EPS_FILES, "fail", None),
    (state_json("s둘다.json", {"e2-b01": {"fix": "고친 문단.", "memo": "이렇게 해"}}), None, None, None),
    ("통합 메모+고침", GEN + ["--state", "s둘다.json", "--out", "둘다.html"], "ok", None),
    ("확정 실패: 메모와 고침", [T + "고침확정.py", "둘다.html"] + EPS_FILES, "fail", None),
    ("확정 실패: md 없음", [T + "고침확정.py", "심은.html", "1화 시작.md"], "fail", None),
    (state_json("s설정.json", {"eset-b02": {"fix": "## 인물\n\n- **루나** 주인공이다"}}), None, None, None),
    ("통합 설정 고침", GEN + ["--notes", "설계/설정.md", "--state", "s설정.json", "--out", "설정.html"], "ok", None),
    ("확정 실패: --notes 없음", [T + "고침확정.py", "설정.html"] + EPS_FILES, "fail", None),
    (state_json("s2화.json", {"e2-b01": {"fix": "둘째 날이 밝았다.\n\n아침은 길었다."}}), None, None, None),
    ("통합 2화만", GEN + ["--state", "s2화.json", "--out", "2화만.html"], "ok", None),
    (copy("2화 둘째.md", "2화 바뀜.md", lambda s: s.replace("저녁이 왔다.", "저녁이 왔다.\n\n끼어든 문단.")), None, None, None),
    ("확정 실패: 다른 판", [T + "고침확정.py", "2화만.html", "1화 시작.md", "2화 바뀜.md"], "fail", None),
    (copy("2화 둘째.md", "2화 구분선둘.md", lambda s: s.replace("둘째 날이 밝았다.", "둘째 날이 밝았다.\n\n---\n\n덧")), None, None, None),
    ("확정 실패: 머리말 구분선 둘", [T + "고침확정.py", "2화만.html", "2화 구분선둘.md"], "fail", None),
    ("확정 --trash", [T + "고침확정.py", "2화만.html", "2화 둘째.md", "--trash", "옛것"], "ok", None),
    (remove("2화 바뀜.md"), None, None, None),
    (remove("2화 구분선둘.md"), None, None, None),
    (remove("1화 고친판.md"), None, None, None),
    ("확정 표시 없음", [T + "고침확정.py", "교정지.html"] + EPS_FILES, "ok", None),
    # 확정 성공: 고침 · 삭제 · 메모만 · 설정집
    (state_json("s확정.json", {"e1-b01": {"fix": "첫 문단을 새로.\n\n둘째 문단도.\n\n\n\n셋째.", "memo": "", "cut": False, "styl": 0},
                              "e1-b03": {"fix": "", "memo": "여기 손으로 고칠 것", "cut": False},
                              "e2-b02": {"cut": True},
                              "e3a-b02": {"cut": True},
                              "e3b-b01": {"cut": True},
                              "eset-b03": {"fix": "## 장소\n\n- 바뀐 장소 설명\n  들여쓴 줄"},
                              "eset-b01": {"cut": True}}), None, None, None),
    ("통합 확정용", GEN + ["--summary", "요약", "--notes", "설계/설정.md", "--state", "s확정.json", "--out", "확정용.html"], "ok", None),
    ("확정 --dry", [T + "고침확정.py", "확정용.html", "--dry", "--notes", "설계/설정.md"] + EPS_FILES, "ok", None),
    ("확정", [T + "고침확정.py", "확정용.html", "--notes", "설계/설정.md"] + EPS_FILES, "ok", None),
    ("확정 뒤 본문추출", [T + "본문추출.py"], "ok", None),
    # 한바퀴
    ("한바퀴 받은 html 없음", [T + "한바퀴.py"] + EPS_FILES + ["--title", "한바퀴", "--sub", "부제", "--out", "바퀴.html"], "ok", None),
    (state_json("s바퀴.json", {"e2-b03": {"fix": "저녁이 왔다.\n\n몇일 뒤 모두 잠들었다."}}), None, None, None),
    ("통합 바퀴용", GEN + ["--out", "바퀴받음.html"], "ok", None),
    ("고침심기 바퀴용", [T + "고침심기.py", "바퀴받음.html", "고침.json"], None, None),
    (state_json("s바퀴2.json", {"e2-b03": {"fix": "저녁이 왔다.\n\n몇일 뒤 모두 잠들었다."}, "eset-b04": {"memo": "설정 메모만"}}), None, None, None),
    ("통합 바퀴용2", GEN + ["--notes", "설계/설정.md", "--state", "s바퀴2.json", "--out", "바퀴받음2.html"], "ok", None),
    ("한바퀴 받은 html", [T + "한바퀴.py", "바퀴받음2.html"] + EPS_FILES + ["--notes", "설계/설정.md", "--summary", "요약", "--out", "바퀴2.html", "--title", "둘째 바퀴"], "ok", None),
    ("한바퀴 --no-spell · --state", [T + "한바퀴.py"] + EPS_FILES + ["--no-spell", "--state", "상태.json", "--out", "바퀴3.html"], None, None),
    ("한바퀴 확정에서 멈춤", [T + "한바퀴.py", "강도.html"] + EPS_FILES + ["--out", "바퀴4.html"], None, None),
]


# ── 사람이 정한 결과 변경 — 옛 판 사본에 똑같이 대 놓고 견준다 ─────────
# 옛 판을 고치는 게 아니다. 임시 폴더의 옛 도구 사본에만 대어 「옛 판 + 결정 = 새 판」을 바이트로 본다.
# --raw 로 돌리면 대지 않는다. 그때는 결정이 바꾼 걸음만 달라야 한다.
END_LAST = 'if {v} and re.fullmatch(r"\\*\\*.*?끝\\*\\*", {v}[-1]): {v}.pop()'
DECISIONS = [
    # 2026-12-01 끝표시 통일: 맨 끝 문단의 `**…끝**` 하나만 뗀다(교정지 · 확정과 같은 규칙).
    ("본문추출.py",
     '    ps = [p.strip() for p in body.split("\\n\\n")\n          if p.strip() and not re.fullmatch(r"\\*\\*.*?끝\\*\\*", p.strip())]\n',
     '    ps = [p.strip() for p in body.split("\\n\\n") if p.strip()]\n    ' + END_LAST.format(v="ps") + "\n"),
    ("교정지생성.py",
     '        if not p or re.fullmatch(r"\\*\\*\\d+화 끝\\*\\*", p):\n            continue\n        out.append(p)\n    return out\n',
     '        if not p:\n            continue\n        out.append(p)\n    ' + END_LAST.format(v="out") + "\n    return out\n"),
    ("대조본생성.py",
     '        if not p or re.fullmatch(r"\\*\\*.*?끝\\*\\*", p):\n            continue\n        out.append(p)\n    return out\n',
     '        if not p:\n            continue\n        out.append(p)\n    ' + END_LAST.format(v="out") + "\n    return out\n"),
    ("뷰어생성.py",
     '    paras = [p.strip() for p in body.split("\\n\\n") if p.strip() and p.strip() != "**%s화 끝**" % num]\n',
     '    paras = [p.strip() for p in body.split("\\n\\n") if p.strip()]\n    ' + END_LAST.format(v="paras") + "\n"),
    # 2026-12-01 문체 창: 번호 붙은 포인트까지만 싣고 예시 소설은 뺀다.
    ("통합교정지생성.py",
     '    return s[a:].strip()\n\n\ndef stamp',
     '    keep, seen = [], False\n    for line in s[a:].split("\\n"):\n'
     '        if re.match(r"\\s*\\d+\\s*\\.", line):\n            seen = True\n'
     '        elif seen and not line.strip():\n            break\n        keep.append(line)\n'
     '    return "\\n".join(keep).strip()\n\n\ndef stamp'),
    # 2026-12-02 틀: 번호 누르기 버그(fd) 고침 · 스크립트 오류 띠 · 문체 창 「지침 고치기」.
    # 틀은 통째로 새 판의 것을 옛 사본에 넣는다(a, b 가 None). 그러면 「옛 생성기 + 새 틀 = 새 생성기 + 새 틀」 —
    # 생성기 · 도구 셈이 그대로인지를 본다. 틀 안의 동작(누르기 · 지침 고치기)은 시험/누르기.test.js 가 본다.
    ("통합교정지틀.html", None, None),
    # 2026-12-03 점검 고침: 맞춤법(그 날 · 바램 경계, --fix 전 쓰레기통 백업, 작품 고유 규칙 뺌) ·
    # 뷰어(갈래 화 탭 · 작품 이름 뺌) · 원고 읽기(BOM, 구분선 둘 이상이면 멈춤). 통째로 새 판 것을 쓴다.
    ("원고.py", None, None),
    ("맞춤법.py", None, None),
    ("뷰어생성.py", None, None),
    # 2026-12-03 발행 · 숨김: 교정지에 숨긴 본편 목록을 싣는다(발행 창의 「숨긴 화」 꺼내기 · 「몇 화까지」).
    ("통합교정지생성.py",
     'def guard(tpl):\n',
     'def hidden_eps(files, hidden):\n    """교정지에서 숨긴 본편 — 발행 창의 「숨긴 화」 목록 · 「몇 화까지」 에 쓴다 (2026-12-03).\n    갈래 · 다음편 · 별첨은 넣지 않는다(발행본에 안 실린다)."""\n    out = {}\n    for f in files:\n        n, l, t, ps = read_ep(f)\n        if n in hidden and not l and n not in out and not re.search(r"다음편|다음화|별첨\\s*·", t):\n            out[n] = re.sub(r"^\\s*\\d+화\\s*(?:[—–-]\\s*)?", "", t).strip()\n    return [{"num": n, "title": out[n]} for n in sorted(out)]\n\n\ndef guard(tpl):\n'),
    ("통합교정지생성.py",
     '              .replace("%IMGS%", json.dumps(collect_imgs(eps), ensure_ascii=False)))\n    # 순서가',
     '              .replace("%IMGS%", json.dumps(collect_imgs(eps), ensure_ascii=False))\n              .replace("%HIDDEN%", json.dumps(hidden_eps(x.files, hidden), ensure_ascii=False)))\n    # 순서가'),
    # 2026-12-04 본문화: 비트 표시 bon 을 살려 심고(생성기), bon 이 남으면 확정을 막고(고침확정),
    # 고침심기는 `@@비트id` 글 파일도 받는다(도움말 문구가 바뀐다). 두 도구는 통째로 새 판 것을 쓴다.
    ("통합교정지생성.py",
     '            if v.get("cut") or v.get("styl") or v.get("memo") or v.get("sug") or v.get("kind")',
     '            if v.get("cut") or v.get("styl") or v.get("bon") or v.get("memo") or v.get("sug") or v.get("kind")'),
    ("고침심기.py", None, None),
    ("고침확정.py", None, None),
    # 2026-12-07 화면 말: 구판 교정지 · 대조본 틀에 언어 칸과 ko · en · ja · zh 사전을 넣었다(통합교정지틀은 위에서 이미 통째로 쓴다).
    # 생성기는 그대로다 — 틀만 통째로 새 판 것을 쓴다. 틀 안의 동작은 시험/언어.test.js 가 본다.
    ("교정지틀.html", None, None),
    ("대조본틀.html", None, None),
    # 2026-12-07 설정집(D · B): --notes 를 안 주면 「작업시 필독/설정집.md」 가 있을 때 그것을 싣고 확정한다(「-」 면 끈다).
    # 시험 폴더엔 그 파일을 안 넣으므로(build) 결과는 같고, 한바퀴 도움말 문구만 바뀐다. 동작은 시험/설정집.test.js 가 본다.
    ("한바퀴.py",
     'help="설정 메모 md — 교정지에 「설정집」 탭으로 싣고 확정도 한다")',
     'help="설정 메모 md — 교정지에 「설정집」 탭으로 싣고 확정도 한다. "\n                    "안 주면 「작업시 필독/설정집.md」 가 있을 때 그것, 「-」 면 끈다")'),
]


def decide(tools_dir, new_dir=NEW_TOOLS):
    for f, a, b in DECISIONS:
        p = os.path.join(tools_dir, f)
        if a is None:                # 통째로 새 판의 파일을 쓴다
            shutil.copy2(os.path.join(new_dir, f), p)
            continue
        s = open(p, encoding="utf-8").read()
        if s.count(a) != 1:
            if s.count(b) == 1:      # 옛 판에도 이미 같은 고침이 들어갔다
                continue
            raise SystemExit("결정을 옛 판 %s 에 댈 자리를 못 찾았다(옛 판이 바뀌었나?)" % f)
        open(p, "w", encoding="utf-8").write(s.replace(a, b))


# ── 돌리기 · 견주기 ──────────────────────────────────────────
def build(root, tools):
    shutil.copytree(os.path.join(HERE, "재료"), root)
    os.makedirs(os.path.join(root, "작업시 필독"))
    for f in sorted(os.listdir(GUIDE)):
        # 설정집.md 는 작품 것이다 — 저장소에서 새화.py 를 한 번 돌려 생겼어도 견주기에 끼우지 않는다(새 도구만 탭을 세우므로)
        if f.endswith(".md") and f != "설정집.md":
            shutil.copy2(os.path.join(GUIDE, f), os.path.join(root, "작업시 필독", f))
    shutil.copytree(tools, os.path.join(root, T), ignore=shutil.ignore_patterns("__pycache__"))


def snap(root):
    out = {}
    for d, ds, fs in os.walk(root):
        rel = os.path.relpath(d, root)
        if rel.replace(os.sep, "/").startswith(T.rstrip("/")):
            ds[:] = []
            continue
        for f in fs:
            p = os.path.join(d, f)
            # 백업 이름의 시각(-MMDD-HHMMSS)은 두 판이 몇 초 어긋날 수 있어 가린다
            out[re.sub(r"-\d{4}-\d{6}$", "-<시각>", os.path.normpath(os.path.relpath(p, root)))] = open(p, "rb").read()
    return out


TMP_RE = re.compile(r"\S*/tmp[A-Za-z0-9_]{6,}/")    # 생성기 점검(check)이 node 로 돌리는 임시 폴더


def norm(s, root):
    for r in {root, os.path.realpath(root)}:
        s = s.replace(r, "<ROOT>")
    return TMP_RE.sub("<TMP>/", s)


ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONHASHSEED="0", LC_ALL="ko_KR.UTF-8", PYTHONIOENCODING="utf-8")


def run(root, cmd, stdin):
    r = subprocess.run([sys.executable] + cmd, cwd=root, input=stdin, capture_output=True, text=True, env=ENV, timeout=300)
    return r.returncode, norm(r.stdout, root), norm(r.stderr, root)


def first_diff(a, b):
    try:
        la, lb = a.decode("utf-8").split("\n"), b.decode("utf-8").split("\n")
    except UnicodeDecodeError:
        return "바이너리 %d B vs %d B" % (len(a), len(b))
    for i, (x, y) in enumerate(zip(la, lb), 1):
        if x != y:
            k = next((j for j, (c, d) in enumerate(zip(x, y)) if c != d), min(len(x), len(y)))
            s = max(0, k - 40)
            return "%d째 줄 %d째 글자\n      옛: %s\n      새: %s" % (i, k + 1, x[s:s + 120], y[s:s + 120])
    return "줄 수 %d vs %d" % (len(la), len(lb))


def tree_diff(a, b):
    out = []
    for k in sorted(set(a) | set(b)):
        if k not in a:
            out.append("  새 판에만 있는 파일: %s" % k)
        elif k not in b:
            out.append("  옛 판에만 있는 파일: %s" % k)
        elif a[k] != b[k]:
            out.append("  다른 파일: %s — %s" % (k, first_diff(a[k], b[k])))
    return out


def text_diff(name, a, b):
    if a == b:
        return []
    return ["  %s 다름 — %s" % (name, first_diff(a.encode(), b.encode()))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--old", default=OLD_TOOLS)
    ap.add_argument("--new", default=NEW_TOOLS)
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("-v", action="store_true", help="걸음마다 옛 판 출력도 찍는다")
    ap.add_argument("--raw", action="store_true", help="사람이 정한 결과 변경(DECISIONS)을 옛 판 사본에 대지 않는다")
    x = ap.parse_args()
    if not os.path.isfile(os.path.join(x.old, "통합교정지생성.py")):
        print("건너뜀: 견줄 옛 판이 없어요. 이 시험은 원래 일반판을 가진 관리자용이에요(SLOP_ORIG=<원래 프로젝트> 또는 --old 로 줄 수 있어요).")
        return

    tmp = tempfile.mkdtemp(prefix="같은지-")
    A, B = os.path.join(tmp, "옛"), os.path.join(tmp, "새")
    build(A, x.old)
    if not x.raw:
        decide(os.path.join(A, T), x.new)
    build(B, x.new)
    print("옛: %s%s\n새: %s\n" % (x.old, "" if x.raw else " + 결정 %d개(DECISIONS)" % len(DECISIONS), x.new))
    passed = failed = 0
    for name, cmd, want, stdin in SCENARIO:
        if callable(name):
            name(A); name(B)
            continue
        before_a, before_b = snap(A), snap(B)
        ra, rb = run(A, cmd, stdin), run(B, cmd, stdin)
        after_a, after_b = snap(A), snap(B)
        bad = []
        if ra[0] != rb[0]:
            bad.append("  종료 코드 %d vs %d" % (ra[0], rb[0]))
        bad += text_diff("표준출력", ra[1], rb[1])
        bad += text_diff("표준에러", ra[2], rb[2])
        bad += tree_diff(after_a, after_b)
        if want == "ok" and ra[0] != 0:
            bad.append("  성공해야 하는데 옛 판이 %d 로 끝남:\n%s" % (ra[0], ra[2][-600:]))
        if want == "fail":
            if ra[0] == 0:
                bad.append("  실패해야 하는데 성공함")
            for tag, b0, b1 in (("옛", before_a, after_a), ("새", before_b, after_b)):
                if b0 != b1:
                    bad.append("  %s 판이 실패하면서 파일을 썼다:\n%s" % (tag, "\n".join(tree_diff(b0, b1))))
        if bad:
            failed += 1
            print("✗ %s\n%s" % (name, "\n".join(bad)))
        else:
            passed += 1
            print("✓ %s%s" % (name, "  (종료 %d)" % ra[0] if ra[0] else ""))
        if x.v:
            print("    " + (ra[1] + ra[2]).strip().replace("\n", "\n    ")[:3000])
    print("\n%d 통과 · %d 실패   (임시 폴더 %s%s)" % (passed, failed, tmp, "" if x.keep else " — 지움"))
    if not x.keep:
        shutil.rmtree(tmp)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
