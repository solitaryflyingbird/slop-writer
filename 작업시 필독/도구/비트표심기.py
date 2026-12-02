#!/usr/bin/env python3
"""교정지에서 바꾼 완성 체크·비트 제목을 원고 옆 비트표.json 에 옮겨 적는다 (2026-11-01).

    python3 '작업시 필독/도구/비트표심기.py' <살아 있는 교정지 html>

작품 루트에서 실행한다. html 은 Artifact read path=index.html 로 받은 살아 있는 판.
STATE 의 done(참·거짓)·ttl 을 EPS 의 src(원고 경로)와 비트 번호로 짝지어
그 원고 폴더의 비트표.json 에 적는다. 그다음 빌드하면 b.done·b.title 로 실린다.

    {"48화s 초고 불.md": {"01": {"done": true, "title": "라인배틀"}}}
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from 원고 import BEAT_TABLE, dig  # dig: 틀 안 복사본을 피해 살아 있는 STATE 를 판다


def main():
    s = open(sys.argv[1], encoding="utf-8").read()
    state = dig(s, "\nlet STATE = ", "{")
    eps = dig(s, "\nconst EPS = ", "[")
    where = {b["id"]: (e, i) for e in eps for i, b in enumerate(e["beats"])}
    tables, n = {}, 0
    for k, v in state.items():
        has_done = isinstance(v.get("done"), bool)
        ttl = (v.get("ttl") or "").strip()
        if not (has_done or ttl) or k not in where:
            continue
        e, i = where[k]
        if not e.get("src"):
            sys.exit("EPS 에 src 가 없다 — 비트표를 읽는 생성기로 다시 만든 판인지 본다: %s" % k)
        tp = os.path.join(os.path.dirname(e["src"]), BEAT_TABLE)
        if tp not in tables:
            tables[tp] = json.load(open(tp, encoding="utf-8")) if os.path.exists(tp) else {}
        row = tables[tp].setdefault(os.path.basename(e["src"]), {})
        meta = row.setdefault("%02d" % (i + 1), {})
        b = e["beats"][i]
        if has_done:
            if v["done"]: meta["done"] = True
            else: meta.pop("done", None)
        if ttl:
            meta["title"] = ttl
        if not meta:
            row.pop("%02d" % (i + 1))
        n += 1
        print("  %s %02d  %s%s" % (os.path.basename(e["src"]), i + 1,
              ("완성 " if meta.get("done") else "완성 해제 ") if has_done else "",
              ("제목 '%s' → '%s'" % (b["title"], ttl)) if ttl else ""))
    for tp, t in tables.items():
        t = {f: r for f, r in t.items() if r}
        json.dump(t, open(tp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("적음 %s" % tp)
    if not n:
        print("옮길 완성 체크·제목이 없다")


if __name__ == "__main__":
    main()
