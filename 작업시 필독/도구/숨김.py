#!/usr/bin/env python3
"""교정지에서 숨길 화를 고친다 — `작업시 필독/교정지 숨김.txt`.

    python3 '작업시 필독/도구/숨김.py'              # 지금 숨긴 화
    python3 '작업시 필독/도구/숨김.py' 더하기 1-5,7
    python3 '작업시 필독/도구/숨김.py' 빼기 3        # 「꺼내기」 — 다시 교정지에 나온다

숨김은 **교정지에서만** 뺀다. 원고 md · 발행본은 그대로다. 발행하면서 숨기는 일은
발행본생성.py --hide 가 이걸 부른다. 고친 뒤에는 교정지를 다시 만들어 올려야 화면에 반영된다.
파일을 고쳐 쓰기 전에 쓰레기통/ 에 한 벌 떠 둔다. 파일의 # 줄(주석)은 남긴다.
"""
import os, re, shutil, sys, time

HIDE_FILE = os.path.join("작업시 필독", "교정지 숨김.txt")


def parse(spec):
    """「1-4,7」 → {1,2,3,4,7}. 통합교정지생성.parse_hide 와 같은 읽기."""
    out = set()
    for part in re.split(r"[,\s]+", spec.strip()):
        if not part:
            continue
        a, _, b = part.partition("-")
        if not a.isdigit() or (b and not b.isdigit()):
            sys.exit("화 번호를 못 읽었어요: %s (예: 1-4,7)" % part)
        out.update(range(int(a), int(b or a) + 1))
    return out


def fmt(nums):
    """{1,2,3,4,7} → 「1-4,7」."""
    out, run = [], []
    for n in sorted(nums):
        if run and n == run[-1] + 1:
            run.append(n)
            continue
        if run:
            out.append("%d-%d" % (run[0], run[-1]) if len(run) > 1 else str(run[0]))
        run = [n]
    if run:
        out.append("%d-%d" % (run[0], run[-1]) if len(run) > 1 else str(run[0]))
    return ",".join(out)


def read():
    if not os.path.exists(HIDE_FILE):
        return set(), []
    lines = open(HIDE_FILE, encoding="utf-8").read().split("\n")
    notes = [l for l in lines if l.strip().startswith("#")]
    return parse(",".join(l.split("#")[0] for l in lines)), notes


def write(nums, notes):
    if os.path.exists(HIDE_FILE):
        os.makedirs("쓰레기통", exist_ok=True)
        shutil.copy2(HIDE_FILE, os.path.join("쓰레기통", "교정지 숨김.txt.bak-%s" % time.strftime("%m%d-%H%M%S")))
    os.makedirs(os.path.dirname(HIDE_FILE), exist_ok=True)
    head = notes or ["# 교정지에서 숨길 화 — 숨김.py 가 고친다. 원고 · 발행본은 그대로다."]
    open(HIDE_FILE, "w", encoding="utf-8").write("\n".join(head + ([fmt(nums)] if nums else [])) + "\n")


def change(add=(), remove=()):
    """숨김을 고치고 (전, 후) 를 돌려준다. 바뀐 게 없으면 파일을 안 건드린다."""
    nums, notes = read()
    new = (nums | set(add)) - set(remove)
    if new != nums:
        write(new, notes)
    return nums, new


def main():
    a = sys.argv[1:]
    if not a:
        nums, _ = read()
        print("숨긴 화: %s" % (fmt(nums) + "화" if nums else "없음"))
        return
    if len(a) != 2 or a[0] not in ("더하기", "빼기"):
        sys.exit(__doc__)
    nums = parse(a[1])
    before, after = change(add=nums) if a[0] == "더하기" else change(remove=nums)
    if before == after:
        print("그대로예요 — 숨긴 화: %s" % (fmt(after) + "화" if after else "없음"))
        return
    print("숨긴 화: %s → %s" % (fmt(before) + "화" if before else "없음", fmt(after) + "화" if after else "없음"))
    print("교정지를 다시 만들어(한바퀴.py, 받은 html 없이) 교정지 주소에 올려야 화면에 반영돼요.")


if __name__ == "__main__":
    main()
