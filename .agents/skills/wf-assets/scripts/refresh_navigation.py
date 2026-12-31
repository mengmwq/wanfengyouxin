"""从本地项目文件刷新搜索页，保留页面样式与操作。"""
import argparse
import json
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[4]
NAV = ROOT / "00_项目文件导航.html"
CATEGORIES = {"01": "小说与剧本", "02": "创作与人物资料", "03": "公用资产库",
              "04": "分集制作", "05": "视频与宣发成片"}
ASSETS = {"01": "公用角色资产", "02": "公用场景库", "03": "公用道具库"}


def inventory():
    for p in sorted(ROOT.rglob("*")):
        rel = p.relative_to(ROOT)
        if (p == NAV or any(part.startswith(".") for part in rel.parts)
                or not p.is_file() or p.is_symlink() or p.suffix in {".swp", ".pyc"}):
            continue
        group = CATEGORIES.get(rel.parts[0][:2], "项目入口")
        if group == "公用资产库" and len(rel.parts)>1:
            group = ASSETS.get(rel.parts[1][:2], group)
        yield [group, rel.as_posix(), p.stat().st_size, quote(rel.as_posix())]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    old = NAV.read_text(encoding="utf-8")
    start = old.index("const files=") + len("const files=")
    _, length = json.JSONDecoder().raw_decode(old[start:])
    rows = list(inventory())
    block = "[" + ",\n".join(json.dumps(r,ensure_ascii=False) for r in rows) + "]"
    new = old[:start] + block.replace("<", r"\u003c") + old[start+length:]
    if args.check and old != new:
        raise SystemExit("文件导航已过期")
    if old != new:
        NAV.write_text(new, encoding="utf-8")
    print(f"导航与磁盘一致，共 {len(rows)} 项")
