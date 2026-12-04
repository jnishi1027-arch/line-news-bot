✨ 主な機能
リッチメニューによる6カテゴリ即時要約（オンデマンド応答）
トーク画面下部のリッチメニュー（またはテキストコマンド）から AI / 経済 / 国内 / 国際 / 技術 / 科学 の6分野をワンタップで呼び出し、最新記事5件の要点とURLを即座に返信します。

毎朝7:30の自動朝刊ダイジェスト配信（定時バッチ処理）
GitHub Actions の Cron スケジューラにより、毎朝全6カテゴリから重要ニュースを2件ずつ抽出し、1分で読める朝刊フォーマットに整形して自動プッシュ通知します。

可用性を意識したエラーハンドリング
非同期応答（BackgroundTasks）： LINE Webhook のタイムアウト制約を回避するため、署名検証後に即時 200 OK を返却し、RSS取得とAI要約をバックグラウンドで実行します。
モデル自動フォールバック： メインモデル（gemini-3.5-flash-lite）で 503 UNAVAILABLE（高負荷エラー）が発生した場合、自動的に予備モデル（gemini-3-flash）へ切り替えてリトライします。


🏗 システムアーキテクチャ
[ユーザー (LINEアプリ)]
   │  ▲
   │  │ ① リッチメニュー / コマンド送信（Webhook）
   ▼  │ ② 要約ニュース返信（Reply API）
[LINE Messaging API]
   │  ▲
   ▼  │
[FastAPI サーバー (Render / US-West)] ──▶ [RSSフィード (Yahoo!ニュース / Zenn)]
   │                                           ▲
   ▼                                           │
[Google Gemini API (フォールバック対応)] ◀─────┘
   ▲
   │ ③ 毎朝 7:30 JST 定期実行（Push API）
[GitHub Actions (Cron Workflow)]


🛠 使用技術　
言語：Python 3.12　　用途：バックエンド・バッチ処理実装
Webフレームワーク：FastAPI / Uvicorn   用途：非同期Webhookサーバー構築
AI / LLM：Google GenAI SDK (gemini-3.5-flash-lite / gemini-3-flash)  用途：ニュース記事の要約・構造化フォーマット生成
メッセージング：LINE Messaging API (line-bot-sdk v3)　用途：Webhook受信・Reply返信・Push自動配信・リッチメニュー
データ収集：feedparser　用途：各メディアのRSSフィード解析
ホスティング：Render (Oregon / US-West)　用途：24時間稼働クラウドサーバー
CI/CD・定期実行：GitHub Actions　用途：毎朝の定時配信ワークフロー実行


📂 ディレクトリ構成
line-news-bot/
├── .github/
│   └── workflows/
│       └── daily_news.yml   # 毎朝7:30(JST)に朝刊配信を実行するGitHub Actions定義
├── main.py                  # FastAPI Webhookエンドポイント・署名検証・非同期処理
├── news_service.py          # RSS取得・Gemini要約・503エラー時フォールバックロジック
├── daily_push.py            # 全カテゴリ横断の朝刊ダイジェスト生成・Push送信スクリプト
├── requirements.txt         # 依存パッケージ一覧
├── .gitignore               # .env / venv 除外設定
└── README.md


🚀 セットアップ・デプロイ手順

1. リポジトリのクローンと仮想環境の構築git clone https://github.com/jnishi1027-arch/line-news-bot.git
cd line-news-bot

python -m venv venv
# Windowsの場合
venv\Scripts\activate
# macOS / Linuxの場合
source venv/bin/activate

pip install -r requirements.txt

2. 環境変数の設定プロジェクトルートに .env ファイルを作成し、各APIキーを設定します。GEMINI_API_KEY=your_gemini_api_key
LINE_CHANNEL_SECRET=your_line_channel_secret
LINE_CHANNEL_ACCESS_TOKEN=your_line_channel_access_token
LINE_USER_ID=your_line_user_id

3. ローカルでの動作確認# Webhookサーバー起動
uvicorn main:app --reload

# 朝刊ダイジェスト送信の単体テスト
python daily_push.py

※ローカルでWebhookをテストする場合は、cloudflared tunnel --url http://localhost:8000 等で発行したHTTPS URLの末尾に /callback を付けて LINE Developers の Webhook URL に登録します。

4. 本番デプロイ（Render & GitHub Actions）

Render (Web Service):
Region に Oregon (US West) を選択（API地域制限回避のため）。
Build Command: pip install -r requirements.txt
Start Command: uvicorn main:app --host 0.0.0.0 --port $PORT
Environment Variables に .env と同じ環境変数を登録し、発行されたURL（https://<app-name>.onrender.com/callback）を LINE Developers の Webhook URL に設定します。

GitHub Actions (定時配信):
リポジトリの Settings > Secrets and variables > Actions に GEMINI_API_KEY、LINE_CHANNEL_ACCESS_TOKEN、LINE_USER_ID を登録します。
