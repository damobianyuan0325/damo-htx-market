---
name: damo-htx-market
description: |
  使用 HTX 公共 USDT-M Futures API 获取 BTC-USDT / ETH-USDT / BNB-USDT / SOL-USDT 等主流合约的
  24 小时行情快照（永续视角）。仅使用公共接口，不需要 API Key，不读取账户、不下单。
metadata:
  author: damobianyuan0325
  version: "0.1.0"
license: MIT
---

# damo-htx-market Skill

## 概览

`damo-htx-market` 是一个只读合约行情 skill，用于从 HTX 公共 USDT-M 永续接口获取主流合约
的 24 小时行情快照。

- 仅调用公共 REST API，不需要任何账户信息或 API Key。
- 不读取资产、不修改订单，适合作为安全的市场数据源。
- 视角与 `damo-bitget-market` 的永续视图保持一致，方便对比。

---

## 输出字段

主脚本 `htx_market.py` 执行时，将输出类似结构的 JSON：

```json
{
  "generated_at": 1234567890,
  "exchange": "HTX",
  "perp": [
    {
      "symbol": "BTC-USDT",
      "last": "70288.1",
      "change_24h": "0.0010",
      "high_24h": "71315",
      "low_24h": "69178.7",
      "volume_24h": "4270000000",
      "mark_price": "70288.7",
      "index_price": "70332.6",
      "funding_rate_now": "-0.000106",
      "open_interest": "123456.78"
    }
  ]
}
```

字段说明：

- `generated_at`：Unix 时间戳（秒），表示数据生成时间。
- `exchange`：固定为 `HTX`。
- `perp`：数组，每个元素对应一个 USDT 本位永续合约：
  - `symbol`：合约代码（如 `BTC-USDT`、`ETH-USDT`）。
  - `last`：永续最新成交价。
  - `change_24h`：24 小时涨跌幅（比例字符串，例如 `-0.0174` 表示约 -1.74%）。
  - `high_24h`：24 小时最高价。
  - `low_24h`：24 小时最低价。
  - `volume_24h`：24 小时永续成交额（以 USDT 计价）。
  - `mark_price`：标记价（Mark Price），用于计算盈亏/强平的参考价格。
  - `index_price`：指数价（Index Price），通常为现货指数，用于衡量现货价格水平。
  - `funding_rate_now`：当前/最近一期资金费率（多头为正，空头为负，单位为每 8 小时）。
  - `open_interest`：未平仓量（Open Interest），代表当前总持仓规模。

后续如需要，可扩展：

- `elite_long_short_account_ratio`：大户账户多空占比。
- `elite_long_short_position_ratio`：大户仓位多空占比。
- `basis_pct`：永续相对指数价的基差百分比（升水/贴水）。

---

## 使用方式

在 OpenClaw 环境中：

1. 切换到 skill 目录：

   ```bash
   cd ~/.openclaw/workspace/damo-htx-market
   ```

2. 运行脚本：

   ```bash
   python3 htx_market.py
   ```

3. 由 Agent 解析 JSON 输出，并生成自然语言回答。例如：

> HTX 永续合约：  
> - BTC-USDT：价格 70,288.1，24h +0.10%，标记价 70,288.7，指数价 70,332.6，资金费率 -0.0106% / 8h，24h 成交额约 42.7 亿 USDT，高/低：71,315 / 69,178.7。  
> - ETH-USDT：价格 2,071.4，24h +1.06%，标记价 2,071.5，指数价 2,072.4，资金费率 -0.0041% / 8h，24h 成交额约 20.9 亿 USDT，高/低：2,094.6 / 2,016.3。

可以在对话中约定口令，例如：

- 「虾叔，看下 HTX 上四大主流币合约」
- 「虾叔，给我一眼 HTX 主流币永续盘面」

---

## 安全说明

- 不需要提供 API Key 或账户信息（当前版本只调用公共行情接口）。
- 不会执行下单、撤单、转账等任何账户相关操作。
- 仅访问 HTX 公共合约行情接口，作为信息参考使用。

未来如扩展到账户/仓位/交易相关能力，将单独增加 API Key 管理与确认机制，避免任何意外操作。
