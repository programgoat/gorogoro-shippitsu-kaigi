# ごろごろ執筆会議

ニュースを起点に、ブログのネタ出しと構成作成を行う Gradio アプリです。

## 主な機能

- ニュース取得（RSS からランダム取得）
- 相談モード切り替え
  - 深掘りインタビュー
  - 下書きリサイクル
  - トレンド連動
  - 3ワードガチャ
  - 本日のお題
  - 逆張り・論破
  - 読者なりきり
- キャラクター切り替え
  - ごろにゃん
  - 編集長
  - アナリスト
- 出力
  - 記事タイトル案
  - H2/H3 構成案
  - 書き出し案
  - コピー用テキスト

## 技術構成

- Python
- Gradio
- feedparser
- GitHub Models（任意）

`GITHUB_TOKEN` が設定されていれば GitHub Models を使って生成し、
未設定または API エラー時はローカルテンプレ生成に自動フォールバックします。

## セットアップ（ローカル）

1. 仮想環境を有効化

```powershell
& .\.venv\Scripts\Activate.ps1
```

2. 依存関係をインストール

```powershell
pip install -r requirements.txt
```

3. （任意）GitHub Models 用トークンを設定

```powershell
$env:GITHUB_TOKEN = "YOUR_GITHUB_TOKEN"
```

4. アプリ起動

```powershell
python app.py
```

起動後、ターミナルに表示される `http://127.0.0.1:xxxxx` をブラウザで開いてください。

## 環境変数

- `GITHUB_TOKEN`（任意）
  - GitHub Models を使う場合に必要
- `GITHUB_MODEL`（任意）
  - 既定値: `meta/Llama-3.3-70B-Instruct`

例:

```powershell
$env:GITHUB_MODEL = "meta/Llama-3.3-70B-Instruct"
```

## Hugging Face Spaces で公開する場合

1. このリポジトリを Space に配置
2. Space の `Settings` -> `Variables and secrets` で以下を設定
   - `GITHUB_TOKEN`（Secret）
   - 必要なら `GITHUB_MODEL`（Variable か Secret）
3. Space を再起動

## セキュリティ注意

- トークンをコードに直書きしない
- トークンを README やコミット履歴に残さない
- 一度でも漏れたトークンは失効して再発行する

## よくある問題

### 1) 起動できない / すぐ終了する

- 依存関係を再インストール

```powershell
pip install -r requirements.txt
```

- 既存の Python プロセスが干渉している場合は終了して再起動

### 2) GitHub Models が使われない

- `GITHUB_TOKEN` が設定されているか確認

```powershell
if ($env:GITHUB_TOKEN) { "SET" } else { "EMPTY" }
```

- 画面の状態欄で `生成: GitHub Models` になっているか確認

### 3) 文字化けして見える

- ターミナル表示だけ文字化けすることがあります
- ブラウザ UI 側の表示を優先して確認してください

## ファイル構成

- `app.py`: アプリ本体
- `requirements.txt`: 依存ライブラリ
- `.github/agents/blog-idea-partner.agent.md`: 専用カスタムエージェント
