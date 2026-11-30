# -*- coding: utf-8 -*-
"""产物完整性自检。用法：python scripts/selfcheck.py --out /app/output
退出码 0=全过，2=有缺项。"""
import argparse
import json
import os
import sys

REQUIRED = ["bilingual.json", "bilingual.md", "translation.md", "diff.md", "glossary.csv", "qc.json", "revision_log.md", "result.json"]
PLACEHOLDER = ["TODO", "待补充", "同上", "placeholder", "lorem ipsum"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/app/output")
    a = ap.parse_args()
    problems, ok = [], []
    for name in REQUIRED:
        p = os.path.join(a.out, name)
        if not os.path.exists(p):
            problems.append((name, "缺失"))
            continue
        if os.path.getsize(p) == 0:
            problems.append((name, "空文件"))
            continue
        if name.endswith((".json", ".jsonl")):
            try:
                with open(p, "r", encoding="utf-8") as f:
                    txt = f.read()
                if name.endswith(".json"):
                    json.loads(txt)
                else:
                    for line in txt.splitlines():
                        if line.strip():
                            json.loads(line)
            except Exception as e:
                problems.append((name, "JSON 解析失败: %s" % e))
                continue
        else:
            with open(p, "r", encoding="utf-8", errors="ignore") as f:
                txt = f.read()
            hit = [w for w in PLACEHOLDER if w in txt]
            if hit:
                problems.append((name, "占位内容: %s" % ",".join(hit)))
                continue
        ok.append((name, os.path.getsize(p)))

    rp = os.path.join(a.out, "result.json")
    if os.path.exists(rp):
        try:
            with open(rp, "r", encoding="utf-8") as f:
                r = json.load(f)
            for k in ("case_id", "status", "artifacts"):
                if k not in r:
                    problems.append(("result.json", "缺字段 %s" % k))
            art = set(r.get("artifacts") or [])
            miss = [n for n in REQUIRED if n not in art and n != "result.json"]
            if miss:
                problems.append(("result.json", "artifacts 未声明: %s" % ",".join(miss)))
        except Exception as e:
            problems.append(("result.json", "解析失败: %s" % e))

    for n, s in ok:
        print("  PASS  %-24s %8d bytes" % (n, s))
    for n, why in problems:
        print("  FAIL  %-24s %s" % (n, why))
    print("-- %d passed, %d failed --" % (len(ok), len(problems)))
    return 0 if not problems else 2


if __name__ == "__main__":
    sys.exit(main())
