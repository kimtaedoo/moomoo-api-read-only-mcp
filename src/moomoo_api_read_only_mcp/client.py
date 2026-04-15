from __future__ import annotations

import logging
from contextlib import contextmanager
from typing import Any, Iterator

import pandas as pd
from moomoo import KLType, AuType, OpenQuoteContext, RET_OK, SubType

from .config import settings
from .utils import MoomooReadOnlyError, as_float, dataframe_to_records, first_row

logger = logging.getLogger(__name__)


KLINE_SUBTYPE_MAP: dict[str, Any] = {
    "1m": SubType.K_1M,
    "3m": SubType.K_3M,
    "5m": SubType.K_5M,
    "15m": SubType.K_15M,
    "30m": SubType.K_30M,
    "60m": SubType.K_60M,
    "day": SubType.K_DAY,
    "week": SubType.K_WEEK,
    "month": SubType.K_MON,
    "quarter": SubType.K_QUARTER,
    "year": SubType.K_YEAR,
}

KLINE_TYPE_MAP: dict[str, Any] = {
    "1m": KLType.K_1M,
    "3m": KLType.K_3M,
    "5m": KLType.K_5M,
    "15m": KLType.K_15M,
    "30m": KLType.K_30M,
    "60m": KLType.K_60M,
    "day": KLType.K_DAY,
    "week": KLType.K_WEEK,
    "month": KLType.K_MON,
    "quarter": KLType.K_QUARTER,
    "year": KLType.K_YEAR,
}

AUTYPE_MAP: dict[str, Any] = {
    "none": AuType.NONE,
    "qfq": AuType.QFQ,
    "hfq": AuType.HFQ,
}


class MoomooQuoteClient:
    def __init__(self, host: str | None = None, port: int | None = None) -> None:
        self.host = host or settings.opend_host
        self.port = port or settings.opend_port

    @contextmanager
    def open(self) -> Iterator[OpenQuoteContext]:
        ctx = OpenQuoteContext(host=self.host, port=self.port)
        try:
            yield ctx
        finally:
            try:
                ctx.close()
            except Exception:
                logger.exception("Failed to close OpenQuoteContext cleanly")

    @staticmethod
    def _check(ret: int, payload: Any, action: str) -> Any:
        if ret != RET_OK:
            raise MoomooReadOnlyError(f"{action} failed: {payload}")
        return payload

    def _subscribe(self, ctx: OpenQuoteContext, code: str, subtype: Any) -> None:
        ret, payload = ctx.subscribe([code], [subtype], subscribe_push=False)
        self._check(ret, payload, f"subscribe({code}, {subtype})")

    def get_quote(self, code: str) -> dict[str, Any]:
        with self.open() as ctx:
            self._subscribe(ctx, code, SubType.QUOTE)
            ret, df = ctx.get_stock_quote([code])
            payload = self._check(ret, df, f"get_stock_quote({code})")
            row = first_row(payload)
            return {
                "code": row.get("code"),
                "name": row.get("name"),
                "data_date": row.get("data_date"),
                "data_time": row.get("data_time"),
                "last_price": row.get("last_price"),
                "open_price": row.get("open_price"),
                "high_price": row.get("high_price"),
                "low_price": row.get("low_price"),
                "prev_close_price": row.get("prev_close_price"),
                "volume": row.get("volume"),
                "turnover": row.get("turnover"),
                "turnover_rate": row.get("turnover_rate"),
                "amplitude": row.get("amplitude"),
                "price_spread": row.get("price_spread"),
                "sec_status": row.get("sec_status"),
                "raw": row,
            }

    def get_order_book(self, code: str, depth: int) -> dict[str, Any]:
        with self.open() as ctx:
            self._subscribe(ctx, code, SubType.ORDER_BOOK)
            ret, data = ctx.get_order_book(code, num=depth)
            payload = self._check(ret, data, f"get_order_book({code})")

            asks = payload.get("Ask") or payload.get("ask") or []
            bids = payload.get("Bid") or payload.get("bid") or []

            ask_levels = [self._normalize_order_book_level(level) for level in asks[:depth]]
            bid_levels = [self._normalize_order_book_level(level) for level in bids[:depth]]

            best_ask = ask_levels[0]["price"] if ask_levels else None
            best_bid = bid_levels[0]["price"] if bid_levels else None
            spread = None
            if best_ask is not None and best_bid is not None:
                spread = round(best_ask - best_bid, 10)

            return {
                "code": payload.get("code") or code,
                "name": payload.get("name"),
                "svr_recv_time_bid": payload.get("svr_recv_time_bid"),
                "svr_recv_time_ask": payload.get("svr_recv_time_ask"),
                "best_bid": best_bid,
                "best_ask": best_ask,
                "spread": spread,
                "bid_total_top_n": sum(level["size"] or 0 for level in bid_levels),
                "ask_total_top_n": sum(level["size"] or 0 for level in ask_levels),
                "bid_levels": bid_levels,
                "ask_levels": ask_levels,
            }

    @staticmethod
    def _normalize_order_book_level(level: Any) -> dict[str, Any]:
        price = None
        size = None
        order_count = None
        detail = None

        if isinstance(level, (list, tuple)):
            if len(level) > 0:
                price = as_float(level[0])
            if len(level) > 1:
                size = int(level[1]) if level[1] is not None else None
            if len(level) > 2:
                order_count = int(level[2]) if level[2] is not None else None
            if len(level) > 3:
                detail = level[3]
        elif isinstance(level, dict):
            price = as_float(level.get("price"))
            raw_size = level.get("volume", level.get("size"))
            size = int(raw_size) if raw_size is not None else None
            raw_order_num = level.get("order_num", level.get("order_count"))
            order_count = int(raw_order_num) if raw_order_num is not None else None
            detail = level.get("detail")

        return {
            "price": price,
            "size": size,
            "order_count": order_count,
            "detail": detail,
        }

    def get_candles(self, code: str, interval: str, count: int, adjust: str) -> dict[str, Any]:
        interval_key = interval.lower()
        if interval_key not in KLINE_TYPE_MAP:
            raise ValueError(f"unsupported interval: {interval}")
        adjust_key = adjust.lower()
        if adjust_key not in AUTYPE_MAP:
            raise ValueError(f"unsupported adjust value: {adjust}")

        with self.open() as ctx:
            self._subscribe(ctx, code, KLINE_SUBTYPE_MAP[interval_key])
            ret, df = ctx.get_cur_kline(
                code=code,
                num=count,
                ktype=KLINE_TYPE_MAP[interval_key],
                autype=AUTYPE_MAP[adjust_key],
            )
            payload = self._check(ret, df, f"get_cur_kline({code})")
            rows = dataframe_to_records(payload)
            return {
                "code": code,
                "interval": interval_key,
                "adjust": adjust_key,
                "count": len(rows),
                "candles": rows,
            }

    def get_trades(self, code: str, count: int) -> dict[str, Any]:
        with self.open() as ctx:
            self._subscribe(ctx, code, SubType.TICKER)
            ret, df = ctx.get_rt_ticker(code=code, num=count)
            payload = self._check(ret, df, f"get_rt_ticker({code})")
            rows = dataframe_to_records(payload)
            return {
                "code": code,
                "count": len(rows),
                "trades": rows,
            }

    def get_market_status(self, code: str) -> dict[str, Any]:
        with self.open() as ctx:
            ret, df = ctx.get_market_state([code])
            payload = self._check(ret, df, f"get_market_state({code})")
            row = first_row(payload)
            return {
                "code": row.get("code", code),
                "market_state": row.get("market_state"),
                "data": row,
            }

    def health_check(self) -> dict[str, Any]:
        with self.open() as ctx:
            ret, sub_info = ctx.query_subscription()
            payload = self._check(ret, sub_info, "query_subscription()")
            if isinstance(payload, pd.DataFrame):
                subscriptions = dataframe_to_records(payload)
            else:
                subscriptions = payload
            return {
                "opend_host": self.host,
                "opend_port": self.port,
                "connected": True,
                "subscriptions": subscriptions,
            }
