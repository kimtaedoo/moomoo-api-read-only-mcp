# moomoo-api-read-only-mcp

moomoo OpenAPI / OpenD から **参照専用** で市場データを取得する Python 製 MCP サーバーです。
100% ChatGPTを利用して実装しています。

このプロジェクトは次の方針で作っています。

- **注文・取消・口座情報は一切扱わない**
- **板・株価・歩み値・足・市場状態のみ** を取得する
- MCP クライアントから扱いやすいように、返り値を JSON に整形する

## 実装しているツール

- `get_quote(code)`
- `get_order_book(code, depth=10)`
- `get_candles(code, interval="1m", count=60, adjust="none")`
- `get_trades(code, count=50)`
- `get_market_status(code)`
- `health_check()`

## 事前準備

### 1. OpenD を起動してログイン

OpenD は moomoo API のゲートウェイです。ローカル PC またはサーバー上で起動し、ログインした状態にしてください。moomoo の Python API は `OpenQuoteContext` を使って OpenD に接続する構成です。citeturn878483search1turn878483search3

### 2. Python 依存関係をインストール

moomoo の公式ドキュメントでは、Python API は `pip install moomoo-api` で導入できます。citeturn878483search0

```bash
cd C:\Users\yasut\OneDrive\デスクトップ\MCPs\moomoo-api-read-only-mcp
python -m venv .venv
.venv\Scripts\activate
pip install -U pip
pip install -e .
```

## 環境変数

`.env.example` を `.env` にコピーして必要なら編集してください。

```bash
copy .env.example .env
```

主な項目:

- `MOOMOO_OPEND_HOST`: OpenD のホスト
- `MOOMOO_OPEND_PORT`: OpenD のポート
- `MOOMOO_MCP_TRANSPORT`: `stdio` か `streamable-http`

## 起動方法

### 標準入出力で起動

MCP の Python SDK では `FastMCP` を使ってサーバーを構築できます。公式のクイックサンプルでも `from mcp.server.fastmcp import FastMCP` と `mcp.run(...)` の形が案内されています。citeturn254576view0turn254576view1

```bash
python -m moomoo_api_read_only_mcp
```

### MCP Inspector で確認

```bash
npx -y @modelcontextprotocol/inspector
```

## Claude Desktop / 他クライアント向け設定例

`claude_desktop_config.sample.json` を参考に、実際の `uv` または `python` のパスに合わせて設定してください。

## 入力ルール

`code` は moomoo 形式のコードを前提にしています。

例:

- `US.AAPL`
- `US.NVDA`
- `HK.00700`
- `JP.7203`
- `JP.7974`

## 注意点

moomoo のリアルタイム系 `get_*` API は、先に該当のデータ種別を subscribe してから使う前提です。公式 FAQ でも、`get_stock_quote`、`get_order_book`、`get_cur_kline`、`get_rt_ticker` などは購読データに依存し、OpenD 側がまだプッシュを受けていないと返却が遅くなることがあると説明されています。citeturn577272view2turn142307search4

この実装では各ツール呼び出し時に必要な種別だけ購読してから取得します。

## ツールの戻り値の考え方

- できるだけ **pandas DataFrame をそのまま返さず**、LLM が使いやすい辞書・配列に整形
- enum や pandas 独自型は JSON に落とせるように正規化
- 板は `best_bid`, `best_ask`, `spread`, `bid_levels`, `ask_levels` を明示

## Windows での補足

MCP サーバーを `stdio` で動かす場合、標準出力に `print()` すると JSON-RPC を壊します。MCP 公式ドキュメントでも、STDIO サーバーでは stdout にログを書かず、stderr やロガーを使うよう案内されています。citeturn254576view1
