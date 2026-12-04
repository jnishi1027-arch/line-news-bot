import os
import time
import feedparser
from dotenv import load_dotenv
from google import genai
from google.genai.errors import ServerError

# .envからAPIキーを読み込み
load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# コマンド（分野）とRSS URLの対応表（6カテゴリ）
RSS_FEEDS = {
    "スポーツ": "https://news.yahoo.co.jp/rss/topics/sports.xml",
    "経済": "https://news.yahoo.co.jp/rss/topics/business.xml",
    "国内": "https://news.yahoo.co.jp/rss/topics/domestic.xml",
    "国際": "https://news.yahoo.co.jp/rss/topics/world.xml",
    "技術": "https://zenn.dev/feed",
    "科学": "https://news.yahoo.co.jp/rss/topics/science.xml",
}

# 混雑時に自動で切り替えるモデルの優先順位
FALLBACK_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3-flash",
]


def get_summarized_news(category: str) -> str:
    key = category.strip().lower()
    if key not in RSS_FEEDS:
        available = " / ".join(RSS_FEEDS.keys())
        return f"対応していないコマンドです。\n以下のいずれかを送ってください：\n{available}"

    # 1. RSSから最新ニュースを5件取得
    feed = feedparser.parse(RSS_FEEDS[key])
    entries = feed.entries[:5]
    if not entries:
        return "ニュースの取得に失敗しました。時間を置いて試してください。"

    articles_text = ""
    for i, entry in enumerate(entries, 1):
        articles_text += f"{i}. タイトル: {entry.title}\n   URL: {entry.link}\n"

    # 2. Gemini APIでLINE向けに読みやすく要約・整形
    prompt = f"""
あなたは優秀なニュースアシスタントです。
以下の「{category}」カテゴリの最新ニュース5件について、LINEでスマホからサッと読めるように整理してください。

【出力ルール】
・各ニュースごとに「■ タイトルの要点」と「1〜2行の簡潔な解説」、最後に「URL」を記載すること
・挨拶や前置きは省き、すぐ本文から始めること
・全体で600文字以内に収めること

【ニュース一覧】
{articles_text}
"""

    # モデルを順番に試して503（混雑）エラーを回避する
    for model_name in FALLBACK_MODELS:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
            )
            return response.text
        except ServerError:
            # 503等のサーバー側エラーなら1秒待って次のモデルへ切り替え
            time.sleep(1)
            continue

    return "現在Geminiサーバーが非常に混雑しています。1〜2分ほど時間を置いてから、もう一度ボタンを押してください。"


if __name__ == "__main__":
    print(get_summarized_news("ai"))