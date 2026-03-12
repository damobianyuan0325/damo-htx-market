#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Minimal HTX USDT-M Futures market snapshot.

V1: fetch 24h ticker-like data for a few core USDT-M perpetual contracts
using HTX public REST API. Focus on **perp视角，不看现货**。

Usage:
    python3 htx_market.py

Outputs JSON to stdout, e.g.:
{
  "generated_at": 1772903371,
  "exchange": "HTX",
  "perp": [
    {"symbol": "BTC-USDT", ...},
    {"symbol": "ETH-USDT", ...}
  ]
}

Note: This script intentionally使用**只读公共接口**，不触账户、不下单。

参考文档：HTX USDT-M Futures（baseUrl=https://api.hbdm.com）
- 市场概况:   /linear-swap-ex/market/overview
- 指数价:     /linear-swap-api/v1/swap_index
- 资金费率:   /linear-swap-api/v1/swap_funding_rate

为减少复杂度，V1 只调用 overview + funding + index 三类接口，
一些暂不方便获取的字段留空（None），后续可按需补齐。
"""

import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE_URL = "https://api.hbdm.com"

# 默认监控的 USDT-M 永续合约代码（HTX 合约命名习惯）
PERP_CONTRACTS = [
    "BTC-USDT",
    "ETH-USDT",
    "BNB-USDT",
    "SOL-USDT",
]


def http_get(path: str, params: dict | None = None) -> dict | None:
    """简单封装 GET 请求，返回解析后的 JSON 对象。

    出错时返回 None，并在 stderr 打日志。
    """

    if params:
        query = urllib.parse.urlencode(params)
        url = f"{BASE_URL}{path}?{query}"
    else:
        url = f"{BASE_URL}{path}"

    try:
        with urllib.request.urlopen(url, timeout=10) as resp:
            raw = resp.read().decode("utf-8", errors="ignore")
        return json.loads(raw)
    except urllib.error.HTTPError as e:  # noqa: BLE001
        detail = e.read().decode("utf-8", errors="ignore") if e.fp else ""
        print(f"[ERR] HTTP {e.code} for {url}: {detail}", file=sys.stderr)
    except Exception as e:  # noqa: BLE001
        print(f"[ERR] Request failed for {url}: {e}", file=sys.stderr)
    return None


def fetch_overview(contract_code: str) -> dict:
    """从 /linear-swap-ex/market/overview 获取单个合约的 24h 行情概况。

    若失败，则返回带 error 字段的占位结构。
    """

    # 注意：overview 接口不接受 contract_code 参数，是全市场快照
    # 我们需要拉全量后在本地按 symbol 过滤，例如 BTC-USDT / ETH-USDT 等。
    payload = http_get("/linear-swap-ex/market/overview", None)
    if not payload:
        return {"symbol": contract_code, "error": "overview_request_failed"}

    status = payload.get("status")
    if status != "ok":
        return {
            "symbol": contract_code,
            "error": f"overview_status_{status}",
        }

    data_list = payload.get("data") or []
    row = None
    for d in data_list:
        if d.get("symbol") == contract_code:
            row = d
            break

    if row is None:
        return {"symbol": contract_code, "error": "overview_symbol_not_found"}

    return {
        "symbol": contract_code,
        "last": row.get("close"),
        # HTX 概览里没有直接给涨跌幅，这里先留空，后续如有需要再根据 open/close 计算
        "change_24h": None,
        "high_24h": row.get("high"),
        "low_24h": row.get("low"),
        # amount 一般是成交量，trade_turnover 是成交额；这里优先用成交额
        "volume_24h": row.get("trade_turnover") or row.get("amount"),
    }


def fetch_funding_rate(contract_code: str) -> str | None:
    """获取当前资金费率（swap_funding_rate）。

    返回字符串（如 "0.0001"），出错时返回 None。
    """

    payload = http_get("/linear-swap-api/v1/swap_funding_rate", {"contract_code": contract_code})
    if not payload:
        return None

    status = payload.get("status")
    if status != "ok":
        return None

    data = payload.get("data")
    # 有的情况下 data 可能是空列表/None，直接返回 None 避免 KeyError
    if not data:
        return None

    # 官方文档示例使用列表，这里兼容列表/单对象两种情况
    if isinstance(data, list):
        row = data[0]
    elif isinstance(data, dict):
        row = data
    else:
        return None

    return row.get("funding_rate")


def fetch_index_price(contract_code: str) -> str | None:
    """获取指数价（swap_index）。

    返回字符串价格，失败时返回 None。
    """

    payload = http_get("/linear-swap-api/v1/swap_index", {"contract_code": contract_code})
    if not payload:
        return None

    status = payload.get("status")
    if status != "ok":
        return None

    data_list = payload.get("data") or []
    if not data_list:
        return None

    row = data_list[0]
    return row.get("index_price")


def fetch_elite_ratios(contract_code: str) -> tuple[dict | None, dict | None]:
    """获取大户多空占比（账户多空 & 仓位多空）。

    来自：
      - /linear-swap-api/v1/swap_elite_account_ratio
      - /linear-swap-api/v1/swap_elite_position_ratio

    返回 (account_ratio, position_ratio)，任意一项失败则为 None。
    """

    account_payload = http_get(
        "/linear-swap-api/v1/swap_elite_account_ratio",
        {"contract_code": contract_code},
    )
    position_payload = http_get(
        "/linear-swap-api/v1/swap_elite_position_ratio",
        {"contract_code": contract_code},
    )

    def parse_ratio(payload: dict | None) -> dict | None:
        if not payload or payload.get("status") != "ok":
            return None
        data = payload.get("data") or []
        if not data:
            return None
        row = data[0]
        # 预期字段为 long / short，这里做健壮访问
        long_v = row.get("long")
        short_v = row.get("short")
        return {
            "long": float(long_v) if long_v is not None else None,
            "short": float(short_v) if short_v is not None else None,
        }

    return parse_ratio(account_payload), parse_ratio(position_payload)


def main() -> None:
    perp = []

    for contract in PERP_CONTRACTS:
        base = fetch_overview(contract)

        # 如果基础数据都拉不到，直接占位并继续
        if "error" in base:
            perp.append({
                "symbol": contract,
                "error": base["error"],
            })
            continue

        funding = fetch_funding_rate(contract)
        index_price = fetch_index_price(contract)
        elite_account, elite_position = fetch_elite_ratios(contract)

        # 先用 overview 的 close 作为 last，mark_price 暂时留空（后续如有需要再查 mark_price_kline）
        entry: dict[str, object] = {
            "symbol": base["symbol"],
            "last": base.get("last"),
            "change_24h": base.get("change_24h"),
            "high_24h": base.get("high_24h"),
            "low_24h": base.get("low_24h"),
            "volume_24h": base.get("volume_24h"),
            "mark_price": None,  # V1 暂不单独查询，后续可扩展
            "index_price": index_price,
            "funding_rate_now": funding,
            "open_interest": None,  # 可用 /linear-swap-ex/market/open_interest 后续补齐
            "elite_long_short_account_ratio": elite_account,
            "elite_long_short_position_ratio": elite_position,
        }

        perp.append(entry)

    result = {
        "generated_at": int(time.time()),
        "exchange": "HTX",
        "perp": perp,
    }

    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
