from __future__ import annotations

import logging

from mcp.server.fastmcp import FastMCP

from .client import MoomooQuoteClient
from .config import settings
from .utils import ensure_range

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

mcp = FastMCP(
    name="moomoo-api-read-only-mcp",
    instructions=(
        "Read-only market data MCP server backed by moomoo OpenAPI/OpenD. "
        "Use it for quotes, order books, candles, recent trades, and market status only. "
        "Do not attempt order placement, account access, or any trading action."
    ),
    json_response=True,
)

client = MoomooQuoteClient()


@mcp.tool()
def health_check() -> dict:
    """Check whether the server can connect to OpenD and list current subscriptions."""
    return client.health_check()


@mcp.tool()
def get_quote(code: str) -> dict:
    """Get a real-time quote for a moomoo security code such as US.AAPL or JP.7974."""
    return client.get_quote(code=code.strip().upper())


@mcp.tool()
def get_order_book(code: str, depth: int = settings.default_order_book_depth) -> dict:
    """Get the real-time order book for a security code.

    Args:
        code: moomoo security code such as US.AAPL or JP.7203
        depth: number of price levels to return, usually 1 to 10
    """
    safe_depth = ensure_range("depth", depth, 1, 10)
    return client.get_order_book(code=code.strip().upper(), depth=safe_depth)


@mcp.tool()
def get_candles(code: str, interval: str = "1m", count: int = settings.default_kline_count, adjust: str = "none") -> dict:
    """Get real-time candles for a security.

    Args:
        code: moomoo security code such as US.NVDA or JP.6758
        interval: one of 1m, 3m, 5m, 15m, 30m, 60m, day, week, month, quarter, year
        count: number of candles to return
        adjust: none, qfq, or hfq
    """
    safe_count = ensure_range("count", count, 1, 1000)
    return client.get_candles(
        code=code.strip().upper(),
        interval=interval.strip().lower(),
        count=safe_count,
        adjust=adjust.strip().lower(),
    )


@mcp.tool()
def get_trades(code: str, count: int = settings.default_ticker_count) -> dict:
    """Get recent trades (tick-by-tick / tape) for a security code."""
    safe_count = ensure_range("count", count, 1, 1000)
    return client.get_trades(code=code.strip().upper(), count=safe_count)


@mcp.tool()
def get_market_status(code: str) -> dict:
    """Get the current market state for a security code."""
    return client.get_market_status(code=code.strip().upper())
