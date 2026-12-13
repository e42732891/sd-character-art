"""把仓库共用的画风说明与参照图同步到可独立安装的技能目录。"""

import argparse
import sys
from pathlib import Path


# 以脚本位置定位仓库，允许在任意工作目录运行。
ROOT = Path(__file__).resolve().parents[1]
# 每个技能都携带完整的风格资源，安装时可单独复制。
SKILLS = ("sd-character-art", "sd-environment-art")
# 键是 shared 下的源文件，值是每个技能内的安装路径。
RESOURCES = {
    "battle-style.md": "references/battle-style.md",
    "wick-idle.png": "assets/style/wick-idle.png",
}


def main() -> int:
    """按字节同步文件，或只检查安装副本；遇到错误返回非零状态。"""
    # 参数决定本次运行是否允许更新副本。
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="只检查副本，列出缺失或不一致的文件")
    check_only = parser.parse_args().check

    # 先读齐源文件，再改写副本，避免源文件不全时只更新一半。
    sources = {}
    try:
        for name in RESOURCES:
            # 源文件必须先放在仓库根目录的 shared 中。
            source = ROOT / "shared" / name
            if not source.is_file():
                print(f"缺少共享源文件：{source}", file=sys.stderr)
                return 1
            sources[name] = source.read_bytes()

        # 检查模式会列出所有发生漂移的副本。
        valid = True
        for skill in SKILLS:
            for name, relative_path in RESOURCES.items():
                # 目标路径和期望内容分别来自技能结构和共享源文件。
                target = ROOT / "skills" / skill / relative_path
                expected = sources[name]
                if target.is_file() and target.read_bytes() == expected:
                    continue
                if check_only:
                    reason = "内容不一致" if target.exists() else "缺少副本"
                    print(f"{reason}：{target.relative_to(ROOT)}", file=sys.stderr)
                    valid = False
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(expected)
                    print(f"已同步：{target.relative_to(ROOT)}")
        return 0 if valid else 1
    except OSError as error:
        # 系统错误自带发生读写问题的具体路径。
        print(f"资源读写失败：{error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
