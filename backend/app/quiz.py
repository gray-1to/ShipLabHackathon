import logging
import os

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.adaption_service import (
    estimate_answer_cost,
    generate_answer,
)
from app.services.battle_service import (
    AIAnswer,
    generate_battle_answer,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/quiz", tags=["quiz"])


# デモ用のダミーデータ
QUESTIONS = [
    # {
    #     "id": "1",
    #     "category": "スポーツ",
    #     "question": "2026年の冬季オリンピックの開催国は？",
    #     "options": [
    #         "フランス",
    #         "イタリア",
    #         "カナダ",
    #         "日本",
    #     ],
    #     "answer": 1,
    #     "explanation": ("ミラノ・コルティナ大会の開催国はイタリアです。"),
    # },
    # {
    #     "id": "2",
    #     "category": "スポーツ",
    #     "question": "2026年のサッカーW杯の開催国は何か国？",
    #     "options": [
    #         "1か国",
    #         "2か国",
    #         "3か国",
    #         "4か国",
    #     ],
    #     "answer": 2,
    #     "explanation": ("カナダ、メキシコ、米国の3か国による共同開催です。"),
    # },
    {
        "id": "1",
        "category": "スポーツ",
        "question": (
            "2026年にシャインコック・ヒルズ・ゴルフクラブで開催された男子ゴルフの全米オープンで、"
            "自身2度目となる優勝を飾った選手は誰でしょうか？"
        ),
        "options": [
            "スコッティ・シェフラー",
            "ウィンダム・クラーク",
            "ローリー・マキロイ",
            "ブライソン・デシャンボー",
        ],
        "answer": 1,
        "explanation": (
            "ウィンダム・クラークは、2026年の全米オープンで同じアメリカ出身のサム・バーンズを"
            "1打差で破り、2023年以来となる2度目の全米オープン優勝を果たしました。"
        ),
    },
    # {
    #     "id": "1",
    #     "category": "スポーツ",
    #     "question": "2026年の冬季オリンピックの開催国は？",
    #     "options": [
    #         "フランス",
    #         "イタリア",
    #         "カナダ",
    #         "日本",
    #     ],
    #     "answer": 1,
    #     "explanation": ("ミラノ・コルティナ大会の開催国はイタリアです。"),
    # },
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


class BattleRequest(BaseModel):
    question_id: str
    selected: int = Field(ge=0, le=3)


class ExplanationRequest(BaseModel):
    question_id: str
    ai_selected: int | None = Field(
        default=None,
        ge=0,
        le=3,
    )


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
        if "ウィンダム・クラーク" in question:
            result = QUESTIONS[0]["explanation"]

        elif "W杯" in question or "ワールドカップ" in question:
            result = QUESTIONS[1]["explanation"]

        elif "令和" in question:
            result = QUESTIONS[2]["explanation"]
        
        else:
            result = (
                "デモではウィンダム・クラーク、"
                "サッカーW杯、令和の年号について回答できます。"
            )
            
        return {
            "answer": result,
            "mode": "mock",
        }

    raise HTTPException(
        status_code=500,
        detail="Invalid AI_MODE configuration",
    )


@router.post("/battle")
def battle(request: BattleRequest):
    """
    ユーザーとWeb検索なしのAIの回答を比較する。
    """

    question = next(
        (item for item in QUESTIONS if item["id"] == request.question_id),
        None,
    )

    if question is None:
        raise HTTPException(
            status_code=404,
            detail="Question not found",
        )

    mode = os.getenv("AI_MODE", "mock").lower()

    if mode == "estimate":
        raise HTTPException(
            status_code=409,
            detail="AI_MODE=estimateでは対戦を実行できません。",
        )

    # AIの回答を取得する
    if mode == "mock":
        # デモ用の固定回答（実際のモデル評価ではない）
        mock_answers = {
            "1": None,
            "2": 2,
            "3": 0,
        }

        ai_answer = AIAnswer(
            selected=mock_answers.get(question["id"]),
            reason="UI確認用のダミー回答です。",
        )

    elif mode == "adaption":
        try:
            ai_answer = generate_battle_answer(
                question=question["question"],
                options=question["options"],
            )

        except Exception:
            logger.exception("Battle AI request failed")

            raise HTTPException(
                status_code=502,
                detail="AIの回答を取得できませんでした。",
            ) from None

    else:
        raise HTTPException(
            status_code=500,
            detail="Invalid AI_MODE",
        )

    correct_index = question["answer"]

    # ユーザーとAIの回答を同じ正解データで採点
    user_correct = request.selected == correct_index
    ai_correct = ai_answer.selected == correct_index

    return {
        "question_id": question["id"],
        "correct_index": correct_index,
        "mode": mode,
        "user": {
            "selected": request.selected,
            "correct": user_correct,
        },
        "ai": {
            "selected": ai_answer.selected,
            "correct": ai_correct,
            "reason": ai_answer.reason,
        },
    }


@router.post("/explain")
def explain(request: ExplanationRequest):
    """
    Web検索ありのAIによって、クイズの正解を解説する。
    """

    question = next(
        (item for item in QUESTIONS if item["id"] == request.question_id),
        None,
    )

    if question is None:
        raise HTTPException(
            status_code=404,
            detail="Question not found",
        )

    correct_answer = question["options"][question["answer"]]

    ai_selected = request.ai_selected

    ai_answer = (
        question["options"][ai_selected]
        if ai_selected is not None
        else "回答できなかった"
    )

    mode = os.getenv("AI_MODE", "mock").lower()

    if mode == "mock":
        return {
            "answer": question["explanation"],
            "sources": [],
            "mode": "mock",
        }

    if mode == "estimate":
        raise HTTPException(
            status_code=409,
            detail="AI_MODE=estimateでは解説を生成できません。",
        )

    if mode != "adaption":
        raise HTTPException(
            status_code=500,
            detail="Invalid AI_MODE",
        )

    prompt = f"""
あなたは2026年のできごとに詳しいクイズ解説者です。

以下のクイズについてWeb検索を行い、
信頼できる情報源に基づいて解説してください。

## 入力情報

問題:
{question["question"]}

選択肢:
{question["options"]}

登録されている正解:
{correct_answer}

Web検索なしのAIの回答:
{ai_answer}

## 回答ルール

- 日本語で分かりやすく説明する
- Web検索で確認できた事実に基づいて回答する
- 検索なしAIの回答が正しいかどうかを説明する
- AIが誤答した場合は、その内容を訂正する
- 登録されている正解と検索結果が矛盾する場合は、
  その違いを明示する
- 確認できない情報を推測で補完しない
- 実際に参照した情報源を示す

## 出力形式

回答はMarkdown形式で出力してください。

以下の構成を使用してください。

## 正解
正解を太字で示す。

## できごとの概要
問題に関連する事実を分かりやすく解説する。

## AIの回答について
Web検索なしのAIの回答を評価し、
必要に応じて訂正する。

## 覚えておきたいポイント
重要な情報を箇条書きで3つ程度示す。

必要に応じて以下のMarkdown記法を使用してください。

- 見出し
- 太字
- 箇条書き
- 番号付きリスト
- 表
- 引用
- リンク

Markdown全体をコードブロックで囲まないでください。
HTMLタグは使用しないでください。
JSON形式ではなく、Markdown本文のみを出力してください。
存在を確認できない出典やURLは生成しないでください。
"""

    try:
        # とろろさんの解説生成処理との接続箇所
        result = generate_answer(prompt)

    except Exception:
        logger.exception("Explanation request failed")

        raise HTTPException(
            status_code=502,
            detail="AI解説を取得できませんでした。",
        ) from None

    return {
        "answer": result["answer"],
        "sources": result.get("sources", []),
        "usage": result.get("usage"),
        "mode": "adaption",
    }
