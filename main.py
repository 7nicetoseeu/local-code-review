from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from local_code_review.flow import CodeReviewFlow


def main():
    if len(sys.argv) < 2:
        print("用法: python main.py <Python 文件路径>")
        print("示例: python main.py test_bad_code.py")
        sys.exit(1)

    file_path = sys.argv[1]
    resolved = Path(file_path).resolve()

    if not resolved.exists():
        print(f"错误: 文件 '{file_path}' 不存在")
        sys.exit(1)

    if not resolved.suffix == ".py":
        print(f"警告: '{file_path}' 不是 .py 文件，尝试继续分析...")

    print(f"目标文件: {resolved}")
    flow = CodeReviewFlow()
    flow.kickoff(inputs={"file_path": str(resolved)})


if __name__ == "__main__":
    main()
