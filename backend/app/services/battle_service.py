import json
import os

from adaption import Adaption
from pydantic import BaseModel, Field


class AIAnswer(BaseModel):
    selected: int | None = Field(ge=0, le=3)
    reason: str = ""


BATTLE_INSTRUCTIONS = """
あなたは4択クイズの回答者です。

与えられた問題文と選択肢から、
あなたが持っている知識に基づいて回答してください。

回答ルール:
- 外部ツールやWeb検索を使用しない
- 正しいと思う選択肢を1つ選ぶ
- 選択肢の番号は0から3とする
- 分からない場合はselectedをnullにする
- 分からない情報を推測で断定しない
- 回答理由を日本語で簡潔に説明する

以下のJSON形式のみで出力してください。

{
    "selected": 0,
    "reason": "回答理由"
}
"""


def generate_battle_answer(
    question: str,
    options: list[str],
) -> AIAnswer:
    """
    Web検索を利用せず、AIにクイズへ回答させる。

    正解や解説は入力に含めない。
    """

    model = os.getenv(
        "BATTLE_AI_MODEL",
        "qwen3.5-397b",
    )

    prompt = json.dumps(
        {
            "question": question,
            "options": [
                {
                    "index": index,
                    "text": option,
                }
                for index, option in enumerate(options)
            ],
        },
        ensure_ascii=False,
    )

    with Adaption(
        timeout=120.0,
        max_retries=0,
    ) as client:
        response = client.responses.create(
            model=model,
            instructions=BATTLE_INSTRUCTIONS,
            input=prompt,
            # Web検索を含むツールを無効化
            tools=[],
            max_output_tokens=4096,
            store=False,
        )

        if response.status != "completed":
            raise RuntimeError(
                f"AI response was not completed: "
                f"status={response.status}, "
                f"error={response.error}, "
                f"incomplete_details={response.incomplete_details}, "
                f"usage={response.usage}"
            )

    # JSONの構造をPydanticで検証
    return AIAnswer.model_validate_json(response.output_text.strip())
