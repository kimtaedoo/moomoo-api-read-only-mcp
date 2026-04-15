from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    opend_host: str = os.getenv("MOOMOO_OPEND_HOST", "127.0.0.1")
    opend_port: int = int(os.getenv("MOOMOO_OPEND_PORT", "11111"))
    default_order_book_depth: int = int(os.getenv("MOOMOO_DEFAULT_ORDER_BOOK_DEPTH", "10"))
    default_kline_count: int = int(os.getenv("MOOMOO_DEFAULT_KLINE_COUNT", "60"))
    default_ticker_count: int = int(os.getenv("MOOMOO_DEFAULT_TICKER_COUNT", "50"))
    transport: str = os.getenv("MOOMOO_MCP_TRANSPORT", "stdio")


settings = Settings()
