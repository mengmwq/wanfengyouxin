#!/usr/bin/env python3
"""把 .agents/skills（唯一真源）同步到 .claude/skills（镜像）。

背景：
  Antigravity 自动发现 .agents/skills/<name>/SKILL.md
  Claude Code 只读 .claude/skills/<name>/SKILL.md
  两边无法共享同一路径，所以用本脚本做单向镜像。

用法：
  python tools/sync_skills.py           # 同步 .agents -> .claude
  python tools/sync_skills.py --check   # 只检查差异，不写入（有差异时退出码 1）

约定：只改 .agents/skills 下的文件，改完跑一次本脚本。
"""

import hashlib
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, ".agents", "skills")
DST = os.path.join(ROOT, ".claude", "skills")


def digest(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def walk(base):
    """返回 {相对路径: 绝对路径}，相对路径以 / 分隔。"""
    out = {}
    for dirpath, _dirnames, filenames in os.walk(base):
        for name in filenames:
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, base).replace(os.sep, "/")
            out[rel] = full
    return out


def main():
    check_only = "--check" in sys.argv[1:]
    if not os.path.isdir(SRC):
        sys.exit("找不到源目录: %s" % SRC)

    src_files = walk(SRC)
    dst_files = walk(DST) if os.path.isdir(DST) else {}

    added, updated, removed = [], [], []

    for rel, src_path in sorted(src_files.items()):
        dst_path = os.path.join(DST, *rel.split("/"))
        if rel not in dst_files:
            added.append(rel)
        elif digest(src_path) != digest(dst_path):
            updated.append(rel)

    for rel in sorted(dst_files):
        if rel not in src_files:
            removed.append(rel)

    if not (added or updated or removed):
        print("已同步，无需改动。")
        return 0

    for label, items in (("新增", added), ("更新", updated), ("多余(仅镜像端)", removed)):
        for rel in items:
            print("%s  %s" % (label, rel))

    if check_only:
        print("\n存在差异（--check 模式，未写入）。")
        return 1

    for rel, src_path in src_files.items():
        dst_path = os.path.join(DST, *rel.split("/"))
        os.makedirs(os.path.dirname(dst_path), exist_ok=True)
        shutil.copyfile(src_path, dst_path)

    for rel in removed:
        os.remove(os.path.join(DST, *rel.split("/")))

    # 清理镜像端变空的目录
    for dirpath, dirnames, filenames in os.walk(DST, topdown=False):
        if not dirnames and not filenames and os.path.abspath(dirpath) != os.path.abspath(DST):
            os.rmdir(dirpath)

    print("\n同步完成：%d 新增 / %d 更新 / %d 删除。" % (len(added), len(updated), len(removed)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
