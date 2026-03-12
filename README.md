# damo-htx-market

基于 HTX 公共 API 的**合约行情 / 市场监控 skill**。

- Skill 名称：`damo-htx-market`
- 功能：聚合 HTX 上主流合约（USDT 本位永续）的 24 小时行情数据，输出统一 JSON，供情报终端、整点播报、Agent 使用。
- 特点：V1 仅使用公共接口（USDT-M 永续），不需要 API Key，不读取账户、不下单，后续可扩展到账户/交易能力。

---

## 功能简介

V1 版本聚焦一件事：

1. **主流 USDT-M 永续合约行情快照**（Perp Tickers）
   - 使用 HTX USDT-M Futures 公共行情接口，获取：
     - `BTC-USDT`
     - `ETH-USDT`
     - `BNB-USDT`
     - `SOL-USDT`
   - 每个合约输出：
     - 永续最新价 `last`
     - 24 小时涨跌 `change_24h`
     - 24 小时高/低价 `high_24h` / `low_24h`
     - 24 小时成交额 `volume_24h`（USDT 计）
     - 标记价 `mark_price`（如能从公共接口获取）
     - 指数价 `index_price`（现货指数）
     - 当前资金费率 `funding_rate_now`
     - 未平仓量 `open_interest`

2. **统一 JSON 输出结构**

示例结构：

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

该结构与 `damo-bitget-market` 中的合约视图保持对齐，方便在简报脚本中统一处理和对比。

---

## 安装与运行

### 1. 克隆项目

```bash
cd ~/.openclaw/workspace
# 根据实际仓库地址调整
# git clone https://github.com/你的账号/damo-htx-market.git
cd damo-htx-market
```

当前为本地开发阶段，直接在 workspace 内使用即可。

### 2. 运行主脚本

```bash
python3 htx_market.py
```

如配置正确，将在 stdout 输出一段 JSON，包含当前 HTX 永续主流合约的行情快照。

你可以将输出重定向至文件：

```bash
python3 htx_market.py > htx_market_latest.json
```

供后续脚本（如整点简报生成脚本）读取。

---

## 与 OpenClaw / 情报终端集成

在已有的 RSS + Gate/Binance/Bitget 行情 + 早晚报系统中，可以这样接入 HTX：

1. 在系统 cron 中增加一步（例如每小时或每 6 小时）：

   ```bash
   cd ~/.openclaw/workspace/damo-htx-market
   /usr/bin/python3 htx_market.py > ~/.openclaw/workspace/htx_market_latest.json 2>/tmp/htx_market.log
   ```

2. 在简报脚本中：
   - 读取 `htx_market_latest.json`
   - 在简报中追加一个【HTX 合约】版块：
     - 按你习惯的结构，播报 BTC / ETH / BNB / SOL 永续的：
       - 价格 / 24h 涨跌
       - 标记价 / 指数价 / 基差
       - 资金费率
       - 24h 成交额 / 高低价

3. 在对话中约定口令，例如：

   - 「虾叔，看下 HTX 上四大主流币合约」
   - 「虾叔，给我一眼 HTX 主流币永续盘面」

由 Agent 调用 `htx_market.py`，解析 JSON 后按用户偏好的格式播报。

---

## Roadmap

- 支持更多合约（如 HTX 新上线的热门叙事币种永续）。
- 增加 24h 涨幅榜 / 成交量榜等合约市场监控视图。
- 输出更适合人读的 Markdown 简报格式（供直接发 Telegram / 广场）。
- 在你愿意提供 HTX API Key 时，扩展账户/仓位视图（只读）与简单策略执行能力。

---

## 许可证

MIT

欢迎 fork / issue / PR，一起打磨成一个通用的 HTX 合约行情 skill。
