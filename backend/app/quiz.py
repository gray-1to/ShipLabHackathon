from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/quiz", tags=["quiz"])


# デモ用のダミーデータ
QUESTIONS = [
    {
        "id": "1",
        "category": "スポーツ",
        "question": "2026年の冬季オリンピックの開催国は？",
        "options": [
            "フランス",
            "イタリア",
            "カナダ",
            "日本",
        ],
        "answer": 1,
        "explanation": ("ミラノ・コルティナ大会の開催国はイタリアです。"),
    },
    {
        "id": "2",
        "category": "スポーツ",
        "question": "2026年のサッカーW杯の開催国は何か国？",
        "options": [
            "1か国",
            "2か国",
            "3か国",
            "4か国",
        ],
        "answer": 2,
        "explanation": ("カナダ、メキシコ、米国の3か国による共同開催です。"),
    },
    {
        "id": "3",
        "category": "カルチャー",
        "question": "2026年は日本の元号で令和何年？",
        "options": [
            "6年",
            "7年",
            "8年",
            "9年",
        ],
        "answer": 2,
        "explanation": ("2019年が令和元年なので、2026年は令和8年です。"),
    },
]


# =========================
# リクエストモデル
# =========================


class AnswerRequest(BaseModel):
    question_id: str
    selected: int = Field(ge=0, le=3)


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)


# =========================
# クイズ取得API
# =========================


@router.get("/questions")
def questions():
    """
    クイズの問題と選択肢を取得する。
    正解と解説はフロントエンドに送信しない。
    """

    return [
        {
            key: value
            for key, value in question.items()
            if key not in ("answer", "explanation")
        }
        for question in QUESTIONS
    ]


# =========================
# クイズ採点API
# =========================


@router.post("/answer")
def answer(request: AnswerRequest):
    """
    ユーザーが選択した回答を採点する。
    """

    for question in QUESTIONS:
        if question["id"] == request.question_id:
            return {
                "correct": (request.selected == question["answer"]),
                "correct_index": question["answer"],
                "explanation": question["explanation"],
            }

    raise HTTPException(
        status_code=404,
        detail="Question not found",
    )


# =========================
# AI回答API（ダミー実装）
# =========================


@router.post("/ask")
def ask(request: AskRequest):
    """
    ユーザーの質問に回答する。

    現在はキーワードマッチングによるダミー実装。
    将来的にAdaption APIへ置き換える。
    """

    text = request.question.strip()

    if "オリンピック" in text or "五輪" in text:
        result = QUESTIONS[0]["explanation"]

    elif "W杯" in text or "ワールドカップ" in text:
        result = QUESTIONS[1]["explanation"]

    elif "令和" in text:
        result = QUESTIONS[2]["explanation"]

    else:
        result = "デモでは冬季五輪、サッカーW杯、令和の年号について回答できます。"

    return {
        "answer": result,
        "mode": "mock",
    }
