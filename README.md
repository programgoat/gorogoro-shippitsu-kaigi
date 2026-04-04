---
title: ごろごろ執筆会議
emoji: "🐾"
colorFrom: blue
colorTo: green
sdk: gradio
sdk_version: 6.11.0
app_file: app.py
pinned: false
---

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

## Hugging Face Spaces 公開手順（必須設定つき）

### 1. Space 作成時の選択

- SDK: Gradio
- Visibility: Public または Private（どちらでも可）
- Hardware: CPU Basic で開始可能

### 2. Space に必要なファイル

- app.py
- requirements.txt
- README.md（このファイル）

この README 冒頭の YAML 設定で、Space が以下を認識します。

- sdk: gradio
- app_file: app.py
- sdk_version: 6.11.0

### 3. Settings -> Variables and secrets の設定

Secrets（推奨）

- Name: GITHUB_TOKEN
- Value: GitHub Models を呼び出せる新しいトークン

Variables（任意）

- Name: GITHUB_MODEL
- Value: meta/Llama-3.3-70B-Instruct

### 4. 再起動と動作確認

1. Space を Restart
2. App を開いて「ニュースを拾う」->「構成を作る」を実行
3. 状態欄に以下のどちらかが出ることを確認
  - 生成: GitHub Models（接続成功）
  - 生成: ローカルテンプレ生成（フォールバック）

### 5. Build に失敗する時の確認順

1. requirements.txt の依存解決エラーがないか
2. app.py が存在するか
3. README の先頭 YAML が壊れていないか
4. Secret 名が GITHUB_TOKEN と完全一致しているか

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

### 2-1) Hugging Face で Models に接続できない

- Space の Secrets に GITHUB_TOKEN が入っているか確認
- トークンを再発行した場合は、Space 側も最新値へ更新
- Secret 更新後は Space を Restart

### 2-2) GitHub Actions で Space へデプロイする場合

- これは別トークン（Hugging Face トークン）を GitHub Secrets に入れる
- GitHub Models 用の GITHUB_TOKEN とは用途が別
- Space でアプリを動かすだけなら GitHub Actions は必須ではない

### 3) 文字化けして見える

- ターミナル表示だけ文字化けすることがあります
- ブラウザ UI 側の表示を優先して確認してください

## ファイル構成

- `app.py`: アプリ本体
- `requirements.txt`: 依存ライブラリ
- `.github/agents/blog-idea-partner.agent.md`: 専用カスタムエージェント
