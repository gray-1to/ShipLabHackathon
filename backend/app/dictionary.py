from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router = APIRouter(
    prefix="/api/dictionary",
    tags=["dictionary"],
)


# =========================
# データモデル
# =========================


class WordSummary(BaseModel):
    term: str
    category: str
    summary: str


class WordDetail(WordSummary):
    meaning: str
    background: str
    example: str
    related_words: list[str]


class SearchRequest(BaseModel):
    term: str = Field(min_length=1, max_length=100)


class SearchResponse(BaseModel):
    found: bool
    word: WordDetail | None = None
    mode: str = "mock"
    message: str = ""


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(
        min_length=1,
        max_length=4000,
    )


class ChatRequest(BaseModel):
    term: str = Field(
        min_length=1,
        max_length=100,
    )
    question: str = Field(
        min_length=1,
        max_length=1000,
    )
    history: list[ChatMessage] = Field(
        default_factory=list,
        max_length=20,
    )


class ChatResponse(BaseModel):
    answer: str
    mode: str = "mock"


# =========================
# ダミーデータ
# =========================

WORDS = [
    WordDetail(
        term="バイブコーディング",
        category="AI・IT",
        summary="AIと対話しながら開発する",
        meaning=(
            "自然言語でAIに指示を与え、"
            "コードを生成・修正しながら"
            "ソフトウェアを作る開発スタイルです。"
        ),
        background=(
            "生成AIのコーディング能力の向上に伴い、"
            "2025年から注目された開発スタイルです。"
        ),
        example=("AIに画面の要件を伝えて、バイブコーディングで試作品を作った。"),
        related_words=[
            "AIエージェント",
            "コンテキストエンジニアリング",
        ],
    ),
    WordDetail(
        term="AIエージェント",
        category="AI・IT",
        summary="自律的にタスクを進めるAI",
        meaning=(
            "与えられた目標に向けて計画を立て、"
            "必要なツールを使いながら"
            "タスクを実行するAIシステムです。"
        ),
        background=(
            "大規模言語モデルのツール利用や"
            "推論能力の向上により、"
            "業務自動化への応用が広がっています。"
        ),
        example=("AIエージェントに情報収集と資料作成を依頼する。"),
        related_words=[
            "バイブコーディング",
            "コンテキストエンジニアリング",
        ],
    ),
    WordDetail(
        term="コンテキストエンジニアリング",
        category="AI・IT",
        summary="AIに渡す情報を最適化する",
        meaning=(
            "AIが適切にタスクを処理できるよう、"
            "指示、検索結果、履歴、ツール情報などの"
            "入力文脈を設計することです。"
        ),
        background=(
            "複雑なAIアプリケーションでは、"
            "プロンプトだけでなく周辺情報の管理も"
            "重要になっています。"
        ),
        example=("コンテキストエンジニアリングによってAIの回答品質を改善した。"),
        related_words=[
            "AIエージェント",
            "バイブコーディング",
        ],
    ),
    WordDetail(
        term="フィジカルAI",
        category="AI・IT",
        summary="現実世界で動くAI",
        meaning=(
            "ロボットなどを通じて物理的な環境を認識し、その環境に対して行動するAIです。"
        ),
        background=("認識・制御技術と基盤モデルの組み合わせが研究されています。"),
        example=("工場でフィジカルAIを使った作業の自動化を検討する。"),
        related_words=["AIエージェント"],
    ),
    WordDetail(
        term="リスキリング",
        category="ビジネス",
        summary="新しい仕事に向けた学び直し",
        meaning=("業務の変化に対応するため、新たな知識やスキルを習得することです。"),
        background=(
            "デジタル化や業務構造の変化に伴い、以前から重視されている考え方です。"
        ),
        example=("生成AI活用に向けたリスキリング研修を受ける。"),
        related_words=["AIエージェント"],
    ),
    WordDetail(
        term="タイパ",
        category="カルチャー",
        summary="時間対効果を重視する考え方",
        meaning=(
            "タイムパフォーマンスの略で、"
            "費やした時間に対して得られる価値を"
            "重視する考え方です。"
        ),
        background=("動画視聴や情報収集など、以前からさまざまな場面で使われています。"),
        example="タイパを重視してニュースの要約を読む。",
        related_words=[],
    ),
]


# 表記ゆれへの対応
ALIASES = {
    "vibe coding": "バイブコーディング",
    "バイブコーディング": "バイブコーディング",
    "ai agent": "AIエージェント",
    "context engineering": "コンテキストエンジニアリング",
    "physical ai": "フィジカルAI",
    "reskilling": "リスキリング",
    "タイムパフォーマンス": "タイパ",
}


# =========================
# 注目ワード取得API
# =========================


@router.get("/words", response_model=list[WordSummary])
def get_words(category: str | None = None):
    """
    注目ワードの一覧を取得する。
    カテゴリによる絞り込みにも対応する。
    """
    return [word for word in WORDS if category is None or word.category == category]


# =========================
# カテゴリ取得API
# =========================


@router.get("/categories", response_model=list[str])
def get_categories():
    """
    登録済みのカテゴリ一覧を取得する。
    """
    return sorted({word.category for word in WORDS})


# =========================
# 辞典検索API
# =========================


@router.post("/search", response_model=SearchResponse)
def search_word(request: SearchRequest):
    """
    指定された言葉について解説する。
    現在は固定データを使用する。
    """
    query = request.term.strip().casefold()

    if not query:
        return SearchResponse(
            found=False,
            message="検索する言葉を入力してください。",
        )

    normalized = ALIASES.get(query, query).casefold()

    # 完全一致
    for word in WORDS:
        if word.term.casefold() == normalized:
            return SearchResponse(
                found=True,
                word=word,
            )

    # 部分一致
    matches = [word for word in WORDS if normalized in word.term.casefold()]

    if len(matches) == 1:
        return SearchResponse(
            found=True,
            word=matches[0],
        )

    if len(matches) > 1:
        return SearchResponse(
            found=False,
            message="複数の言葉が該当します。より具体的な言葉を入力してください。",
        )

    return SearchResponse(
        found=False,
        message=(
            "この言葉はデモ辞典に登録されていません。注目ワードからお試しください。"
        ),
    )


# =========================
# 追加質問用のダミーデータ
# =========================

FOLLOWUP_ANSWERS = {
    "AIエージェント": {
        "comparison": (
            "一般的な生成AIが入力に対して文章などを生成するのに対し、"
            "AIエージェントは目標を達成するために計画を立て、"
            "複数の処理やツールを組み合わせて実行できます。"
        ),
        "usage": (
            "例えば、ニュースを検索し、内容を分類し、"
            "要約してレポートを作成する一連の業務に活用できます。"
            "問い合わせ対応やデータ分析にも応用できます。"
        ),
        "risk": (
            "誤った判断による処理の実行や、"
            "意図しない情報共有などが課題です。"
            "権限制御や人間による承認が重要になります。"
        ),
    },
    "バイブコーディング": {
        "comparison": (
            "従来の開発では人間がコードを直接記述しますが、"
            "バイブコーディングでは自然言語による指示と"
            "AIの生成結果の確認が中心になります。"
        ),
        "usage": (
            "Webアプリの試作品や小規模な業務効率化ツールを"
            "短期間で作る用途に活用できます。"
            "ハッカソンでの開発にも適しています。"
        ),
        "risk": (
            "生成されたコードにバグや脆弱性が含まれる可能性があります。"
            "コードレビューや自動テストによる検証が必要です。"
        ),
    },
    "フィジカルAI": {
        "comparison": (
            "テキスト生成AIとは異なり、"
            "センサーから得た情報を利用して"
            "物理的な環境に対して行動します。"
        ),
        "usage": (
            "工場の組立作業、倉庫の物流ロボット、自律移動などへの応用が考えられます。"
        ),
        "risk": (
            "現実世界で動作するため、安全性の検証や異常時に停止する仕組みが重要です。"
        ),
    },
}


# =========================
# 追加質問API
# =========================


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    """
    選択した単語について追加質問に回答する。

    現在はキーワードマッチングによるダミー実装。
    将来的にAdaption APIへ置き換える。
    """

    term = request.term.strip().casefold()
    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=422,
            detail="Question must not be empty",
        )

    # 対象の単語を取得
    word = next(
        (item for item in WORDS if item.term.casefold() == term),
        None,
    )

    if word is None:
        raise HTTPException(
            status_code=404,
            detail="Word not found",
        )

    answers = FOLLOWUP_ANSWERS.get(word.term, {})

    # 追加質問の内容に応じて回答
    if any(
        keyword in question
        for keyword in [
            "違い",
            "比較",
            "従来",
        ]
    ):
        answer = answers.get(
            "comparison",
            f"{word.term}とは、{word.meaning}",
        )

    elif any(
        keyword in question
        for keyword in [
            "注意",
            "課題",
            "リスク",
            "デメリット",
        ]
    ):
        answer = answers.get(
            "risk",
            "この用語の注意点については、デモ用の回答がまだ登録されていません。",
        )

    elif any(
        keyword in question
        for keyword in [
            "具体",
            "活用",
            "使い方",
            "事例",
            "業務",
        ]
    ):
        answer = answers.get(
            "usage",
            f"具体的な使用例として、「{word.example}」が挙げられます。",
        )

    elif any(
        keyword in question
        for keyword in [
            "背景",
            "歴史",
            "由来",
            "流行",
        ]
    ):
        answer = word.background

    elif any(
        keyword in question
        for keyword in [
            "意味",
            "簡単",
            "わかりやすく",
        ]
    ):
        answer = word.meaning

    elif request.history:
        # 会話履歴を受け取る処理のデモ
        previous_question = next(
            (
                message.content
                for message in reversed(request.history)
                if message.role == "user"
            ),
            None,
        )

        if previous_question:
            answer = (
                f"先ほどの「{previous_question}」に続く質問ですね。\n\n"
                f"{word.meaning}\n\n"
                "デモでは意味、背景、活用例、"
                "他の技術との違い、注意点について回答できます。"
            )
        else:
            answer = word.meaning

    else:
        answer = (
            f"「{word.term}」についての質問ですね。\n\n"
            f"{word.meaning}\n\n"
            "具体的な活用例や、他の技術との違いについても"
            "質問できます。"
        )

    return ChatResponse(
        answer=answer,
        mode="mock",
    )
