from __future__ import annotations

from .config import settings
from .server import mcp


def main() -> None:
    mcp.run(transport=settings.transport)


if __name__ == "__main__":
    main()
