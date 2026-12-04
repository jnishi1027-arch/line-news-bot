import os
import time
import feedparser
from dotenv import load_dotenv
from google import genai
from google.genai.errors import ServerError
from linebot.v3.messaging import (
    Configuration,
    ApiClient,
    MessagingApi,
    PushMessageRequest,
    TextMessage,
)

# 既存のRSS定義とフォールバックモデルリストを再利用
from news_service import RSS_FEEDS, FALLBACK_MODELS

load_dotenv()

gemini_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
line_config = Configuration(access_token=os.getenv("LINE_CHANNEL_ACCESS_TOKEN"))
USER_ID = os.getenv("LINE_USER_ID")


def build_morning_digest() -> str:
    """全カテゴリから2件ずつ記事を集め、Geminiで朝刊ダイジェストを作成する"""
    raw_news = ""
    for category, url in RSS_FEEDS.items():
        feed = feedparser.parse(url)
        entries = feed.entries[:2]  # 各分野から2件ずつ抽出
        if not entries:
            continue
        raw_news += f"\n【{category.upper()}】\n"
        for entry in entries:
            raw_news += f"・{entry.title} ({entry.link})\n"

    prompt = f"""
あなたは優秀なニュースアシスタントです。
以下の全6分野の今朝の重要ニュース（各2件）を、毎朝スマホで1分で読める「朝刊ダイジェスト」にまとめてください。

【出力ルール】
・冒頭に「☀️ おはようございます！今朝のニュースダイジェストです。」と入れること
・カテゴリごとに見出し（例：【AI】、【経済】など）を付け、各ニュースを「・タイトル要点：1行解説」＋「URL」の形式で整理すること
・全体を1,500文字以内にスッキリ収めること

【収集したニュース一覧】
{raw_news}
"""

    for model_name in FALLBACK_MODELS:
        try:
            response = gemini_client.models.generate_content(
                model=model_name,
                contents=prompt,
            )
            return response.text
        except ServerError:
            time.sleep(1)
            continue

    return "⚠️ 今朝のニュース要約の生成中にAIサーバーが混雑していました。"


def send_daily_news():
    if not USER_ID:
        raise ValueError("LINE_USER_ID が設定されていません。")

    digest_text = build_morning_digest()

    with ApiClient(line_config) as api_client:
        line_bot_api = MessagingApi(api_client)
        line_bot_api.push_message(
            PushMessageRequest(
                to=USER_ID,
                messages=[TextMessage(text=digest_text)],
            )
        )
    print("朝刊ダイジェストの送信が完了しました！")


if __name__ == "__main__":
    send_daily_news()