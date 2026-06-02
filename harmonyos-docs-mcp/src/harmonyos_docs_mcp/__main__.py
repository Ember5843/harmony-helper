"""Entry point: python -m harmonyos_docs_mcp"""

import sys


def main() -> None:
    from .server import mcp
    mcp.run()


if __name__ == "__main__":
    main()
