from __future__ import annotations

import os
import random
from dataclasses import dataclass

import feedparser
import gradio as gr

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

APP_TITLE = "ごろごろ執筆会議"
APP_SUBTITLE = "ニュースを拾って、モード別にブログのネタと構成へ落とし込む相談アプリ"
GITHUB_MODELS_ENDPOINT = "https://models.inference.ai.azure.com"
GITHUB_MODELS_MODEL = os.getenv("GITHUB_MODEL", "meta/Llama-3.3-70B-Instruct")

RSS_FEEDS = [
    "https://news.livedoor.com/topics/rss/top.xml",
    "https://news.yahoo.co.jp/rss/topics/top-picks.xml",
    "https://www3.nhk.or.jp/rss/news/cat0.xml",
]

MODE_LABELS = {
    "深掘りインタビュー": "質問で掘り下げて、理由・体験談・まとめを引き出す",
    "下書きリサイクル": "過去のメモやボツ案を、今の切り口で再生する",
    "トレンド連動": "ニュースを自分のジャンルに無理やり接続してネタ化する",
    "3ワードガチャ": "ランダムな3語をつなげて、意外性のある構成を作る",
    "本日のお題": "今日はこれを書く、を一発で決める",
    "逆張り・論破": "反論を先に立てて、主張の説得力を上げる",
    "読者なりきり": "悩みを持つ読者の声を代弁し、刺さる構成へ寄せる",
}

TONE_LABELS = {
    "ごろにゃん": "やわらかく、少しゆるい",
    "編集長": "短く、厳しめで実務的",
    "アナリスト": "整理重視で、実用的",
}

DAILY_TOPICS = [
    "初心者が今日から試せる小さな改善",
    "失敗談から学んだ再発防止のコツ",
    "最近のニュースを自分ごと化する視点",
    "時間がない日に書ける短文記事の型",
    "読者の誤解をほどく1テーマ解説",
]

GACHA_WORD_POOL = [
    "習慣",
    "失敗",
    "比較",
    "時短",
    "検証",
    "初心者",
    "体験談",
    "本音",
    "継続",
    "SNS",
    "誤解",
    "コツ",
]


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
        f"### ニュースカード\n\n"
        f"**{news.title}**\n\n"
        f"> {summary}\n\n"
        f"- 出典: {news.source}\n"
        f"- URL: {news.link}"
    )


def pick_gacha_words(seed_text: str) -> list[str]:
    pool = GACHA_WORD_POOL[:]
    if seed_text:
        tokens = [t for t in _clean_text(seed_text).replace("、", " ").split(" ") if t]
        pool.extend(tokens[:6])
    random.shuffle(pool)
    return pool[:3]


def tone_prefix(tone: str) -> str:
    if tone == "編集長":
        return "編集長"
    if tone == "アナリスト":
        return "分析班"
    return "ごろにゃん"


def mode_coaching_lines(mode: str, genre: str, draft: str, claim: str, news: NewsItem) -> list[str]:
    if mode == "深掘りインタビュー":
        return [
            f"Q1. このニュースを見て最初に動いた感情は？（{genre or 'あなたのジャンル'}目線で）",
            "Q2. あなたの実体験で、似た状況はあった？",
            "Q3. 読者が明日1つだけ真似するなら何？",
        ]
    if mode == "下書きリサイクル":
        seed = draft or "（メモ未入力）"
        return [
            f"下書きの核: {seed[:80]}",
            "ボツ理由を逆手にして『今だから書く価値』へ変換する",
            "古い視点を最新ニュースで更新して再構成する",
        ]
    if mode == "トレンド連動":
        return [
            f"ニュースの核: {news.title}",
            f"{genre or 'ブログジャンル'}への接続: 生活・仕事・学習のどれに効くかで結ぶ",
            "読者が『自分にも関係ある』と感じる場面を先に置く",
        ]
    if mode == "3ワードガチャ":
        words = pick_gacha_words(f"{genre} {news.title}")
        return [
            f"ガチャワード: {words[0]} / {words[1]} / {words[2]}",
            "3語を順番に H2 に割り当てる",
            "最後にニュース要素を1つ絡めて着地する",
        ]
    if mode == "本日のお題":
        topic = random.choice(DAILY_TOPICS)
        return [
            f"本日のお題: {topic}",
            "制限時間25分で下書きまで進める",
            "完成度より公開できる形を優先する",
        ]
    if mode == "逆張り・論破":
        base_claim = claim or "このニュースは自分には関係ない"
        return [
            f"あなたの主張: {base_claim}",
            "先に強い反論を2つ置く",
            "反論に答えたうえで『だから今書くべき』へ転換する",
        ]
    return [
        "読者の悩みを先に1行で言語化する",
        "その悩みに対する短い回答を先頭に置く",
        "読了後に得られる変化を明示する",
    ]


def build_outline(news: NewsItem, mode: str, tone: str, genre: str, draft: str, claim: str) -> tuple[str, str]:
    base_title = news.title
    mode_hint = MODE_LABELS.get(mode, "")
    tone_hint = TONE_LABELS.get(tone, "")
    summary = news.summary or ""
    coach = tone_prefix(tone)
    lines = mode_coaching_lines(mode, genre, draft, claim, news)

    title_1 = f"{base_title}を{genre or '日常'}ブログに落とす3つの視点"
    title_2 = f"{mode}で組み立てる、今日書ける記事テンプレ"
    title_3 = f"{coach}と作る、ニュース起点のブログ構成案"

    markdown = (
        f"## モード診断\n"
        f"- モード: {mode}（{mode_hint}）\n"
        f"- トーン: {tone}（{tone_hint}）\n"
        f"- ブログジャンル: {genre or '未入力'}\n"
        f"- ニュース核: {summary[:110] or 'ニュース本文から主張を1つ抽出'}\n\n"
        f"## {coach}の進行メモ\n"
        + "\n".join([f"- {line}" for line in lines])
        + "\n\n"
        f"## 記事タイトル案\n"
        f"- {title_1}\n"
        f"- {title_2}\n"
        f"- {title_3}\n\n"
        f"## H2/H3 構成案\n"
        f"- H2: このニュースを一言でいうと何か\n"
        f"- H3: 読者が自分ごと化するポイント\n"
        f"- H3: よくある誤解とその修正\n"
        f"- H2: {mode}で見つけた本質\n"
        f"- H3: 具体例（体験談か観察）\n"
        f"- H3: 今日から試せる1アクション\n"
        f"- H2: まとめ\n"
        f"- H3: 明日の行動に変える一言\n\n"
        f"## 書き出し案\n"
        f"- 今回のニュースを見て、{genre or '多くの人'}に関係があると感じたのはこの点です。\n"
        f"- この記事では、{mode}で整理した視点から、今日書ける形に落とし込みます。"
    )

    copy_text = (
        f"# タイトル候補\n- {title_1}\n- {title_2}\n- {title_3}\n\n"
        f"# 構成\n"
        f"## このニュースを一言でいうと何か\n"
        f"### 読者が自分ごと化するポイント\n"
        f"### よくある誤解とその修正\n"
        f"## {mode}で見つけた本質\n"
        f"### 具体例（体験談か観察）\n"
        f"### 今日から試せる1アクション\n"
        f"## まとめ\n"
        f"### 明日の行動に変える一言\n\n"
        f"# 書き出し\n"
        f"今回のニュースを見て、{genre or '多くの人'}に関係があると感じたのはこの点です。"
    )
    return markdown, copy_text


def build_status(news: NewsItem, mode: str, tone: str, genre: str) -> str:
    return (
        f"拾ったニュース: {news.title}\n"
        f"モード: {mode}\n"
        f"キャラ: {tone}\n"
        f"ジャンル: {genre or '未入力'}"
    )


def build_github_prompt(news: NewsItem, mode: str, tone: str, genre: str, draft: str, claim: str) -> str:
    return (
        "あなたはブログ構成アシスタントです。必ず日本語で返答してください。\n"
        "出力形式は以下を厳守してください。\n"
        "1) モード診断（3行以内）\n"
        "2) 記事タイトル案を3つ\n"
        "3) H2/H3構成案（最低3つのH2）\n"
        "4) 書き出し案（2〜3文）\n"
        "5) コピー用テキスト（Markdown）\n\n"
        f"モード: {mode}\n"
        f"キャラクター: {tone}\n"
        f"ブログジャンル: {genre or '未入力'}\n"
        f"主張メモ: {claim or 'なし'}\n"
        f"下書きメモ: {draft or 'なし'}\n"
        f"ニュースタイトル: {news.title}\n"
        f"ニュース要約: {news.summary or 'なし'}\n"
        f"ニュースURL: {news.link}\n"
        "語尾は不自然なキャラ口調に寄せすぎず、実用性を優先してください。"
    )


def split_github_output(text: str) -> tuple[str, str]:
    marker = "5) コピー用テキスト"
    idx = text.find(marker)
    if idx == -1:
        return text, text
    outline = text[:idx].strip()
    copy_text = text[idx:].strip()
    return outline, copy_text


def generate_with_github_models(
    news: NewsItem,
    mode: str,
    tone: str,
    genre: str,
    draft: str,
    claim: str,
) -> tuple[str, str, str]:
    token = os.getenv("GITHUB_TOKEN", "").strip()
    if not token:
        raise RuntimeError("GITHUB_TOKEN が未設定です。")
    if OpenAI is None:
        raise RuntimeError("openai パッケージが未インストールです。")

    client = OpenAI(base_url=GITHUB_MODELS_ENDPOINT, api_key=token)
    prompt = build_github_prompt(news, mode, tone, genre, draft, claim)
    completion = client.chat.completions.create(
        model=GITHUB_MODELS_MODEL,
        temperature=0.8,
        messages=[
            {"role": "system", "content": "あなたは優秀な日本語のブログ編集者です。"},
            {"role": "user", "content": prompt},
        ],
    )
    content = (completion.choices[0].message.content or "").strip()
    outline, copy_text = split_github_output(content)
    return outline, copy_text, "GitHub Models"


def fetch_news_only() -> tuple[NewsItem, str, str]:
    news = pick_random_news()
    news_markdown = render_news_markdown(news)
    status = f"ニュース更新: {news.title}"
    return news, news_markdown, status


def suggest_with_mode(
    news: NewsItem | None,
    mode: str,
    tone: str,
    genre: str,
    draft: str,
    claim: str,
) -> tuple[NewsItem, str, str, str, str]:
    if not news:
        news = pick_random_news()
    news_markdown = render_news_markdown(news)
    status = build_status(news, mode, tone, genre)

    try:
        outline_markdown, copy_text, backend = generate_with_github_models(
            news, mode, tone, genre, draft, claim
        )
    except Exception:
        outline_markdown, copy_text = build_outline(news, mode, tone, genre, draft, claim)
        backend = "ローカルテンプレ生成"

    status = f"{status}\n生成: {backend}"
    return news, news_markdown, outline_markdown, copy_text, status


def get_launch_settings() -> tuple[str, int, bool]:
    port = int(os.getenv("PORT", "7860"))
    is_spaces = bool(
        os.getenv("SPACE_ID")
        or os.getenv("HF_SPACE_ID")
        or os.getenv("SYSTEM") == "spaces"
    )
    server_name = "0.0.0.0" if is_spaces else "127.0.0.1"
    inbrowser = not is_spaces
    return server_name, port, inbrowser


with gr.Blocks(title=APP_TITLE) as demo:
    gr.Markdown(
        f"# {APP_TITLE}\n{APP_SUBTITLE}\n\n"
        "目玉機能はニュース取得。モードを切り替えて、記事に使える構成を作る。"
    )

    current_news = gr.State(None)

    with gr.Row():
        with gr.Column(scale=1):
            mode = gr.Radio(
                choices=list(MODE_LABELS.keys()),
                value="深掘りインタビュー",
                label="相談モード",
            )
            tone = gr.Radio(
                choices=list(TONE_LABELS.keys()),
                value="ごろにゃん",
                label="キャラクター",
            )
            genre = gr.Textbox(label="ブログジャンル", placeholder="例: ガジェット / 育児 / 勉強法")
            claim = gr.Textbox(label="主張メモ（逆張り用）", placeholder="例: これは一時的な流行だと思う")
            draft = gr.Textbox(
                label="下書き・ボツメモ（リサイクル用）",
                lines=4,
                placeholder="過去メモやボツ案を貼ってください",
            )
            fetch_button = gr.Button("ニュースを拾う", variant="secondary")
            suggest_button = gr.Button("構成を作る", variant="primary")

        with gr.Column(scale=2):
            news_box = gr.Markdown("ここにニュースが表示されます。")
            outline_box = gr.Markdown("ここにモード別の構成案が表示されます。")
            copy_box = gr.Textbox(
                label="コピー用（ブログ下書きにそのまま貼れる）",
                lines=14,
                interactive=False,
            )
            status_box = gr.Textbox(label="状態", interactive=False)

    fetch_button.click(
        fn=fetch_news_only,
        inputs=[],
        outputs=[current_news, news_box, status_box],
    )

    suggest_button.click(
        fn=suggest_with_mode,
        inputs=[current_news, mode, tone, genre, draft, claim],
        outputs=[current_news, news_box, outline_box, copy_box, status_box],
    )


if __name__ == "__main__":
    server_name, port, inbrowser = get_launch_settings()
    print(f"Starting local app at http://{server_name}:{port}")
    demo.launch(
        theme=gr.themes.Soft(),
        server_name=server_name,
        server_port=port,
        inbrowser=inbrowser,
    )
