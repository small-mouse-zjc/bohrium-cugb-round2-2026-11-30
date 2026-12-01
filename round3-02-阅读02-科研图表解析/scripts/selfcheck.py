#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""验收脚本：契约、产物、回溯、占位、越界、可解析性。退出码 0 全过，2 有缺项。

用法：python selfcheck.py --out /app/output
"""

import argparse
import csv
import json
import os
import re
import sys

REQUIRED = ['figures.json', 'chart_data.csv', 'table_data.csv', 'evidence.json', 'reading_report.md', 'revision_log.md', 'material_index.csv', 'result.json']

PLACEHOLDERS = ["TODO", "待补", "xxx", "XXX", "（待译）", "占位", "lorem", "FIXME",
                "example.com", "<INSERT", "placeholder text"]
STATUS = ("success", "partial", "cannot_determine", "rejected")


def read_text(p):
    with open(p, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/app/output")
    a = ap.parse_args()
    out = a.out
    issues = []
    warns = []

    if not os.path.isdir(out):
        print("FAIL 输出目录不存在: %s" % out)
        return 2

    files = {}
    for root, _d, fs in os.walk(out):
        for fn in fs:
            full = os.path.join(root, fn)
            files[os.path.relpath(full, out).replace("\\", "/")] = full

    # 1. result.json
    rj = os.path.join(out, "result.json")
    res = None
    if not os.path.isfile(rj):
        issues.append("缺 result.json")
    else:
        try:
            res = json.loads(read_text(rj))
        except Exception as e:
            issues.append("result.json 无法解析: %s" % e)
    if isinstance(res, dict):
        if not res.get("case_id"):
            issues.append("result.json 缺 case_id")
        if res.get("status") not in STATUS:
            issues.append("status 非法: %r" % res.get("status"))
        if not isinstance(res.get("artifacts"), list):
            issues.append("artifacts 不是数组")
        if not isinstance(res.get("uncertainties"), list):
            issues.append("uncertainties 不是数组")
        # 契约键：result.json 里除元信息外的键应覆盖 output_contract（无法读 case.json 时按 REQUIRED 兜底）
        contract = None
        for cand in ("/input/case.json", os.path.join(os.path.dirname(out), "input", "case.json")):
            if os.path.isfile(cand):
                try:
                    contract = json.loads(read_text(cand)).get("output_contract")
                    break
                except Exception:
                    pass
        if isinstance(contract, dict):
            keys = list(contract.keys())
        elif isinstance(res.get("output_contract_keys"), list) and res["output_contract_keys"]:
            keys = res["output_contract_keys"]
        else:
            keys = REQUIRED
        for k in keys:
            if k not in res:
                issues.append("result.json 缺契约键: %s" % k)
            elif res[k] in (None, "", [], {}):
                issues.append("契约键为空: %s" % k)
        # artifacts 与磁盘一致
        listed = {}
        for it in res.get("artifacts") or []:
            if isinstance(it, dict):
                listed[it.get("path")] = it
            elif isinstance(it, str):
                listed[it] = {}
        disk = set(files) - {"result.json"}
        for p in sorted(disk - set(listed)):
            issues.append("磁盘有但 artifacts 未登记: %s" % p)
        for p in sorted(set(listed) - disk):
            issues.append("artifacts 登记了不存在的文件: %s" % p)
        for p, meta in listed.items():
            if p in files:
                size = os.path.getsize(files[p])
                if size == 0:
                    issues.append("空文件: %s" % p)
                if meta.get("bytes") and meta["bytes"] != size:
                    warns.append("bytes 与实际不符: %s (%s vs %s)" % (p, meta["bytes"], size))

    # 2. 必备产物
    for r in REQUIRED:
        if r not in files:
            issues.append("缺必备产物: %s" % r)
        elif os.path.getsize(files[r]) == 0:
            issues.append("必备产物为空: %s" % r)

    # 3. 可解析性 + 占位符
    for rel, full in files.items():
        if rel.endswith(".json"):
            try:
                json.loads(read_text(full))
            except Exception as e:
                issues.append("%s 不是合法 JSON: %s" % (rel, e))
        if rel.endswith(".csv"):
            try:
                with open(full, "r", encoding="utf-8", newline="") as f:
                    rows = list(csv.reader(f))
                if not rows or not rows[0]:
                    issues.append("%s 缺表头" % rel)
            except Exception as e:
                issues.append("%s 读取失败: %s" % (rel, e))
        if rel.endswith(".md") and os.path.getsize(full) < 40:
            issues.append("%s 内容过短（<40 字节）" % rel)
        if os.path.getsize(full) > 500 * 1024:
            warns.append("%s 超过 500KB" % rel)
        if rel.lower().endswith((".png", ".jpg", ".jpeg", ".pdf", ".gif", ".bmp",
                                 ".docx", ".xlsx", ".pptx", ".zip")):
            continue  # 二进制不做占位符扫描
        if rel.lower().endswith((".png", ".jpg", ".jpeg", ".pdf", ".gif", ".bmp",
                                 ".docx", ".xlsx", ".pptx", ".zip")):
            continue  # 二进制不做占位符扫描
        try:
            txt = read_text(full)
        except Exception:
            continue
        for ph in PLACEHOLDERS:
            if ph in txt:
                issues.append("%s 含占位符: %s" % (rel, ph))
        if re.search(r"[A-Za-z]:\\\\Users\\\\|/Users/[a-z]", txt):
            warns.append("%s 含本机绝对路径" % rel)

    # 4. 总大小
    total = sum(os.path.getsize(p) for p in files.values())
    if total > 2 * 1024 * 1024 and len(files) <= 50:
        warns.append("产物总大小 %.1f KB（仅限包内 2MB；运行产物不限）" % (total / 1024.0))

    print("检查目录: %s" % out)
    print("文件数: %d，总大小: %.1f KB" % (len(files), total / 1024.0))
    if warns:
        print("\n提示（不阻断）:")
        for w in warns:
            print("  - " + w)
    if issues:
        print("\n未通过 %d 项:" % len(issues))
        for i in issues:
            print("  x " + i)
        return 2
    print("\n全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
