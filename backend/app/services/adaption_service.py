
import os
from functools import lru_cache

from adaption import Adaption
from transformers import AutoTokenizer

# =========================
# モデル設定
# =========================

DEFAULT_MODEL = "qwen3.5-397b"

TOKENIZER_MODEL = "Qwen/Qwen3.5-397B-A17B"

MAX_OUTPUT_TOKENS = 1000

# 100万トークンあたりの料金（credits）
INPUT_PRICE = 0.55
OUTPUT_PRICE = 3.50


INSTRUCTIONS = """
あなたは2026年のできごとに詳しいAIアシスタントです。

ユーザーからの質問に日本語で分かりやすく回答してください。

回答ルール:
- 2026年に起きた出来事を中心に回答する
- 必要に応じてWeb検索を利用する
- 事実に基づいて回答する
- 不明な情報を推測で補完しない
- 確認できた情報については出典を示す
- 回答は簡潔にまとめる
"""


# =========================
# トークナイザーの取得
# =========================


@lru_cache(maxsize=1)
def get_tokenizer():
    """
    Hugging FaceからQwenのトークナイザーを取得する。

    初回のみロードし、以降はキャッシュを利用する。
    モデルの重みはロードしない。
    """

    return AutoTokenizer.from_pretrained(
        TOKENIZER_MODEL,
        trust_remote_code=False,
    )


# =========================
# 文字列のトークン数算出
# =========================


def count_tokens(text: str) -> int:
    tokenizer = get_tokenizer()

    token_ids = tokenizer.encode(
        text,
        add_special_tokens=False,
    )

    return len(token_ids)


# =========================
# 入力トークン数の算出
# =========================


def count_input_tokens(question: str) -> int:
    """
    システムプロンプト、ユーザーの質問、
    チャットテンプレートを含むトークン数を算出する。
    """

    tokenizer = get_tokenizer()

    messages = [
        {
            "role": "system",
            "content": INSTRUCTIONS,
        },
        {
            "role": "user",
            "content": question,
        },
    ]

    formatted_prompt = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True,
    )

    token_ids = tokenizer.encode(
        formatted_prompt,
        add_special_tokens=False,
    )

    return len(token_ids)


# =========================
# API利用料金の見積もり
# =========================


def estimate_answer_cost(
    question: str,
    expected_answer: str | None = None,
) -> dict:
    """
    Adaption APIを呼び出さずに料金を概算する。

    入力トークン数:
        Qwenトークナイザーによって算出する。

    出力トークン数:
        想定回答が指定されている場合は、
        その回答のトークン数を算出する。
        指定されていない場合は最大出力トークン数を使用する。
    """

    # 入力トークン数の算出
    input_tokens = count_input_tokens(question)

    # 出力トークン数の算出
    if expected_answer is not None:
        output_tokens = min(
            count_tokens(expected_answer),
            MAX_OUTPUT_TOKENS,
        )
    else:
        output_tokens = MAX_OUTPUT_TOKENS

    # 入力料金
    input_cost = (
        input_tokens * INPUT_PRICE / 1_000_000
    )

    # 出力料金
    output_cost = (
        output_tokens * OUTPUT_PRICE / 1_000_000
    )

    # 合計料金
    total_cost = input_cost + output_cost

    return {
        "model": DEFAULT_MODEL,
        "tokenizer_model": TOKENIZER_MODEL,
        "estimated_input_tokens": input_tokens,
        "estimated_output_tokens": output_tokens,
        "estimated_total_tokens": (
            input_tokens + output_tokens
        ),
        "estimated_input_cost": input_cost,
        "estimated_output_cost": output_cost,
        "estimated_cost_credits": total_cost,
    }


# =========================
# Adaption APIによる回答生成
# =========================
from urllib.parse import urlsplit


def extract_sources(response) -> list[dict]:
    sources = []
    seen_urls = set()

    for item in response.output or []:
        if item.type != "message":
            continue

        for content in item.content or []:
            for annotation in content.annotations or []:

                if annotation.get("type") != "url_citation":
                    continue

                url = annotation.get("url")

                if not isinstance(url, str):
                    continue

                parsed = urlsplit(url)

                if parsed.scheme not in ("http", "https"):
                    continue

                if not parsed.netloc or url in seen_urls:
                    continue

                seen_urls.add(url)

                sources.append(
                    {
                        "title": annotation.get("title") or url,
                        "url": url,
                    }
                )

    return sources

def generate_answer(question: str) -> dict:
    """
    Adaption APIを利用して回答を生成する。
    """

    model = os.getenv(
        "ADAPTION_MODEL",
        DEFAULT_MODEL,
    )

    with Adaption(
        timeout=60.0,
        max_retries=0,
    ) as client:

        response = client.responses.create(
            model=model,
            instructions=INSTRUCTIONS,
            input=question,
            tools=[
                {
                    "type": "web_search",
                }
            ],
            max_output_tokens=MAX_OUTPUT_TOKENS,
            store=False,
        )

        usage = response.usage
        answer = response.output_text

    if not answer or not answer.strip():
        raise RuntimeError("Adaption returned no answer")

    return {
        "answer": answer,
        "model": model,
        "mode": "adaption",
        "usage": {
            "input_tokens": (
                usage.input_tokens if usage else None
            ),
            "output_tokens": (
                usage.output_tokens if usage else None
            ),
            "total_tokens": (
                usage.total_tokens if usage else None
            ),
            "cost_usd": (
                usage.cost if usage else None
            ),
        },
        "sources": extract_sources(response),
    }
