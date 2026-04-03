from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Iterable

import feedparser
import gradio as gr

APP_TITLE = "ごろごろ執筆会議"
APP_SUBTITLE = "ニュースを1件拾って、ブログのネタと構成に変える小さな相談アプリ"

RSS_FEEDS = [
    "https://news.livedoor.com/topics/rss/top.xml",
    "https://news.yahoo.co.jp/rss/topics/top-picks.xml",
    "https://www3.nhk.or.jp/rss/news/cat0.xml",
]

MODE_LABELS = {
    "インタビュー型": "質問で掘り下げて、理由・体験談・まとめを引き出す",
    "逆張り・論破型": "読者の反論を先に出して、記事の説得力を上げる",
    "お題・ガチャ型": "意外な切り口を足して、発想を広げる",
    "読者なりきり型": "悩みを持つ読者として問いを投げる",
}

TONE_LABELS = {
    "ごろにゃん": "やわらかく、少しゆるい",
    "編集長": "短く、厳しめで実務的",
    "アナリスト": "整理重視で、実用的",
}


@dataclass
class NewsItem:
    title: str
    link: str
    summary: str
    source: str


def _clean_text(value: str) -> str:
    text = " ".join((value or "").split())
    return text.strip()


def fetch_news_from_feeds() -> list[NewsItem]:
    items: list[NewsItem] = []
    for feed_url in RSS_FEEDS:
        parsed = feedparser.parse(feed_url)
        feed_title = _clean_text(getattr(parsed.feed, "title", "RSS")) or "RSS"
        for entry in parsed.entries[:10]:
            title = _clean_text(entry.get("title", ""))
            link = _clean_text(entry.get("link", ""))
            summary = _clean_text(entry.get("summary", entry.get("description", "")))
            if title and link:
                items.append(
                    NewsItem(
                        title=title,
                        link=link,
                        summary=summary,
                        source=feed_title,
                    )
                )
    return items


def pick_random_news() -> NewsItem:
    items = fetch_news_from_feeds()
    if items:
        return random.choice(items)
    return NewsItem(
        title="ニュース取得に失敗しました",
        link="https://news.livedoor.com/",
        summary="RSSの取得に失敗したため、今は仮のニュースを表示しています。",
        source="fallback",
    )


def render_news_markdown(news: NewsItem) -> str:
    summary = news.summary or "要約は取得できませんでした。"
    return (
        f"### {news.title}\n\n"
        f"> {summary}\n\n"
        f"- 出典: {news.source}\n"
        f"- URL: {news.link}"
    )


def build_outline(news: NewsItem, mode: str, tone: str) -> str:
    base_title = news.title
    mode_hint = MODE_LABELS.get(mode, "")
    tone_hint = TONE_LABELS.get(tone, "")
    summary = news.summary or ""

    if mode == "インタビュー型":
        body = [
            "- まず、このニュースのどこが気になったかを一言で言う",
            "- 自分の体験や立場を1つ足す",
            "- 読者が真似できるポイントを整理する",
            "- 最後に、どう行動すればいいかで締める",
        ]
    elif mode == "逆張り・論破型":
        body = [
            "- その意見に対する反論を先に置く",
            "- 反論を受けても残る強みを示す",
            "- 感情論ではなく根拠を補う",
            "- 読者が納得しやすい結論に落とす",
        ]
    elif mode == "お題・ガチャ型":
        body = [
            "- ニュースを別ジャンルの話に無理やりつなぐ",
            "- 意外な比較対象を1つ入れる",
            "- タイトルで遊びつつ内容は実用的にする",
            "- 書き出しで引きを作る",
        ]
    else:
        body = [
            "- 読者が今いちばん困っていそうな点を想像する",
            "- その悩みに対する答えを先に置く",
            "- 必要なら不安や反論も代弁する",
            "- 最後に読むメリットを明確にする",
        ]

    return (
        f"## 記事タイトル案\n"
        f"- {base_title}を自分のブログ目線で言い換える\n"
        f"- {base_title}から見つける {tone} 向けの切り口\n"
        f"- {base_title}をネタにした、{mode}の見出し案\n\n"
        f"## このニュースの切り口\n"
        f"- モード: {mode}（{mode_hint}）\n"
        f"- トーン: {tone}（{tone_hint}）\n"
        f"- 要約から拾える核: {summary[:120] or 'ニュース本文から主張を1つ抜き出す'}\n\n"
        f"## 構成案\n"
        + "\n".join(body)
        + "\n\n"
        f"## 書き出し案\n"
        f"- いま気になっているのは、{base_title}のどこか。\n"
        f"- まずはこのニュースを、あなたのブログ読者向けにどう言い換えるかを考える。\n"
        f"- この記事では、何を伝えるべきかを先に整理する。"
    )


def format_result(news: NewsItem, mode: str, tone: str) -> tuple[str, str, str]:
    news_markdown = render_news_markdown(news)
    outline = build_outline(news, mode, tone)
    status = f"拾ったニュース: {news.title}\nモード: {mode}\nトーン: {tone}"
    return news_markdown, outline, status


def fetch_and_suggest(mode: str, tone: str):
    news = pick_random_news()
    news_markdown, outline, status = format_result(news, mode, tone)
    return news, news_markdown, outline, status


def suggest_with_current(news: NewsItem | None, mode: str, tone: str):
    if not news:
        news = pick_random_news()
    news_markdown, outline, status = format_result(news, mode, tone)
    return news_markdown, outline, status


with gr.Blocks(title=APP_TITLE) as demo:
    gr.Markdown(
        f"# {APP_TITLE}\n{APP_SUBTITLE}\n\n"
        "ニュースを拾って、そのままブログのネタと見出しに変える。"
    )

    current_news = gr.State(None)

    with gr.Row():
        with gr.Column(scale=1):
            mode = gr.Radio(
                choices=list(MODE_LABELS.keys()),
                value="インタビュー型",
                label="相談モード",
            )
            tone = gr.Radio(
                choices=list(TONE_LABELS.keys()),
                value="ごろにゃん",
                label="話し方",
            )
            fetch_button = gr.Button("ニュースを拾って構成を作る", variant="primary")
            regen_button = gr.Button("今のニュースで再生成")

        with gr.Column(scale=2):
            news_box = gr.Markdown("ここにニュースが表示されます。")
            outline_box = gr.Markdown("ここに構成案が表示されます。")
            status_box = gr.Textbox(label="状態", interactive=False)

    fetch_button.click(
        fn=fetch_and_suggest,
        inputs=[mode, tone],
        outputs=[current_news, news_box, outline_box, status_box],
    )

    regen_button.click(
        fn=suggest_with_current,
        inputs=[current_news, mode, tone],
        outputs=[news_box, outline_box, status_box],
    )


if __name__ == "__main__":
    demo.launch(theme=gr.themes.Soft())
