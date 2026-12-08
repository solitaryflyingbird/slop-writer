#!/usr/bin/env python3
"""확정부터 발행 직전까지 한 번에 돈다.

§10 의 「한 바퀴」가 문서에만 있고 실행되는 물건이 아니었다. 그래서 확정만 하고
본문 추출과 뷰어를 빠뜨리는 일이 반복됐다. 원고가 3269자에서 3762자로 가는
동안 `본문/` 은 비어 있었고 `전체보기.html` 은 이틀 묵어 있었다.

**로컬 md 는 확정이 바로 쓴다. 안 따라오는 건 거기서 파생되는 것들이다.**
그 둘을 한 순서에 묶어 둔다.

    python3 '작업시 필독/도구/한바퀴.py' <받은 html> *화*.md \
        --title 'OO 교정지' --sub '...' --out 교정지.html

받은 html 을 빼면 (`--no-confirm`) 확정 없이 나머지만 돈다. 원고를 손으로
고쳤을 때 쓴다.

**이 스크립트는 발행하지 않는다.** 페이지가 원고를 발행하면 안 되는 것과 같은
이유다 (§6①) — 무엇이 최신인지 아는 건 사람과 클로드뿐이다. 마지막에
「이제 발행하라」고 찍고 끝낸다.

한 단계라도 실패하면 **거기서 멈춘다.** 깨진 원고로 다음 단계를 돌리면
산출물까지 같이 깨진다.
"""
import argparse, os, subprocess, sys, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable


def step(title, args, cwd):
    # 하위 프로세스는 터미널에 바로 쓴다. 내 print 를 비우지 않으면 단계 제목이
    # 그 단계의 출력보다 뒤에 찍혀서 무엇이 무엇인지 알 수 없게 된다.
    print("\n── %s ─────────────────────────────" % title, flush=True)
    r = subprocess.run([PY] + args, cwd=cwd)
    if r.returncode != 0:
        sys.exit("\n[멈춤] %s 에서 죽었다. 다음 단계를 돌리지 않는다." % title)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html", nargs="?", default="",
                    help="페이지가 보내 온 교정지 html. 없으면 확정을 건너뛴다")
    ap.add_argument("files", nargs="+", help="원고 md")
    ap.add_argument("--title", default="교정지")
    ap.add_argument("--sub", default="")
    ap.add_argument("--out", default="교정지.html")
    ap.add_argument("--style", default="작업시 필독/문체 예시포함.md")
    ap.add_argument("--summary", default="요약",
                    help="요약 md 폴더. 없으면 그냥 넘어간다")
    ap.add_argument("--state", default="", help="고침을 심을 때 (§8 첫 다리)")
    ap.add_argument("--no-confirm", action="store_true", help="확정을 건너뛴다")
    ap.add_argument("--no-spell", action="store_true", help="맞춤법 자동 반영을 건너뛴다")
    ap.add_argument("--notes", default="", help="설정 메모 md — 교정지에 「설정집」 탭으로 싣고 확정도 한다. "
                    "안 주면 「작업시 필독/설정집.md」 가 있을 때 그것, 「-」 면 끈다")
    x = ap.parse_args()

    # argparse 는 앞 자리를 탐욕적으로 채운다. 받은 html 없이 원고만 주면
    # **첫 원고가 html 자리로 들어간다.** 확장자로 되돌린다.
    if x.html and x.html.lower().endswith(".md"):
        x.files.insert(0, x.html)
        x.html = ""

    root = os.getcwd()
    # --notes 는 그대로 넘긴다. 안 주면 생성기 · 확정이 「작업시 필독/설정집.md」 를 스스로 찾는다.
    files = [unicodedata.normalize("NFC", f) for f in x.files]
    t = lambda name: os.path.join(HERE, name)

    # 0. 교정지에서 고친 문체 지침 — 있으면 문서에 먼저 쓴다(없으면 조용히 넘어간다)
    if x.html:
        r = subprocess.run([PY, t("지침반영.py"), x.html, "--style", x.style, "--quiet"], cwd=root)
        if r.returncode != 0:
            sys.exit("\n[멈춤] 문체 지침 반영에서 죽었다. 다음 단계를 돌리지 않는다.")

    # 1. 돌아온 고침을 원고에 넣는다
    if x.html and not x.no_confirm:
        step("확정", [t("고침확정.py"), x.html] + files + (["--notes", x.notes] if x.notes else []), root)
    else:
        print("\n── 확정 건너뜀 (받은 html 없음) ──", flush=True)

    # 2. 맞춤법 — 자동 칸만 반영하고, 사람이 볼 것은 찍어 준다
    if not x.no_spell:
        step("맞춤법 반영", [t("맞춤법.py"), "--fix"] + files, root)
        step("맞춤법 보고", [t("맞춤법.py")] + files, root)

    # 3. 로컬 산출물 — 여기가 여태 빠지던 자리다
    step("본문 추출", [t("본문추출.py")], root)
    step("읽기용 뷰어", [t("뷰어생성.py")], root)

    # 4. 교정지 — 발행 전 점검이 이 안에 붙어 있다
    gen = [t("통합교정지생성.py")] + files + ["--title", x.title, "--out", x.out,
                                             "--style", x.style]
    if x.sub:
        gen += ["--sub", x.sub]
    if x.summary and os.path.isdir(x.summary):
        gen += ["--summary", x.summary]
    if x.state:
        gen += ["--state", x.state]
    if x.notes:
        gen += ["--notes", x.notes]
    step("교정지 생성", gen, root)

    # 5. 발행본 — 발행한 적이 있으면 같은 범위로 다시 만들어 본다. 발행된 화를 꺼내 고쳐
    #    확정했으면 발행본도 갈아야 한다(2026-12-03 사용자). 바뀐 화가 없으면 아무것도 안 쓴다.
    if os.path.exists(os.path.join(root, "발행본", "기록.json")):
        step("발행본 갱신", [t("발행본생성.py"), "--refresh"], root)

    print("\n" + "=" * 52)
    print("한 바퀴 끝. 로컬이 전부 같은 판본이다.")
    print("  원고 md · 본문/*.txt · 전체보기.html · %s" % x.out)
    print("이제 클로드가 같은 URL 로 발행한다. 이 스크립트는 발행하지 않는다.")


if __name__ == "__main__":
    main()
