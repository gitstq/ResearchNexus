"""ResearchNexus 入口点。

支持通过 python -m research_nexus 启动。
"""

import sys

from research_nexus.cli import CLI


def main() -> int:
    """ResearchNexus 主入口函数。

    Returns:
        退出码（0 表示成功，非 0 表示错误）。
    """
    cli = CLI()
    return cli.run()


if __name__ == "__main__":
    sys.exit(main())
