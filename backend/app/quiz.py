import logging
import os

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.adaption_service import (
    estimate_answer_cost,
    generate_answer,
)

logger = logging.getLogger(__name__)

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
    AIへの質問に回答する。

    mock: ダミーデータによる回答
    estimate: API料金の概算
    adaption: Adaption APIによる回答
    """

    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=422,
            detail="Question must not be empty",
        )

    mode = os.getenv(
        "AI_MODE",
        "mock",
    ).lower()

    # =========================
    # 料金見積もりモード
    # =========================

    if mode == "estimate":
        estimate = estimate_answer_cost(question)

        return {
            "answer": (
                "Adaption APIの料金見積もり結果\n\n"
                f"モデル: {estimate['model']}\n"
                f"想定入力トークン数: "
                f"{estimate['estimated_input_tokens']}\n"
                f"想定出力トークン数: "
                f"{estimate['estimated_output_tokens']}\n"
                f"概算料金: "
                f"{estimate['estimated_cost_credits']:.6f} credits\n\n"
                "Web検索の追加費用などは含みません。\n"
                "実際のAPI呼び出しは行っていません。"
            ),
            "mode": "estimate",
            "estimate": estimate,
        }

    # =========================
    # Adaption APIモード
    # =========================

    if mode == "adaption":
        try:
            return generate_answer(question)

        except Exception:
            logger.exception("Adaption API request failed")

            raise HTTPException(
                status_code=502,
                detail="Adaption API request failed",
            ) from None

    # =========================
    # ダミー回答モード
    # =========================

    if mode == "mock":

        if (
            "オリンピック" in question
            or "五輪" in question
        ):
            result = QUESTIONS[0]["explanation"]

        elif (
            "W杯" in question
            or "ワールドカップ" in question
        ):
            result = QUESTIONS[1]["explanation"]

        elif "令和" in question:
            result = QUESTIONS[2]["explanation"]

        else:
            result = (
                "デモでは冬季五輪、サッカーW杯、"
                "令和の年号について回答できます。"
            )

        return {
            "answer": result,
            "mode": "mock",
        }

    raise HTTPException(
        status_code=500,
        detail="Invalid AI_MODE configuration",
    )

