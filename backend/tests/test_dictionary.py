from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_get_words():
    response = client.get("/api/dictionary/words")

    assert response.status_code == 200
    assert len(response.json()) == 6


def test_get_words_by_category():
    response = client.get(
        "/api/dictionary/words",
        params={"category": "AI・IT"},
    )

    assert response.status_code == 200

    words = response.json()

    assert len(words) == 4
    assert all(word["category"] == "AI・IT" for word in words)


def test_get_categories():
    response = client.get("/api/dictionary/categories")

    assert response.status_code == 200
    assert "AI・IT" in response.json()
    assert "ビジネス" in response.json()


def test_search_word():
    response = client.post(
        "/api/dictionary/search",
        json={"term": "バイブコーディング"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["found"] is True
    assert data["mode"] == "mock"
    assert data["word"]["term"] == "バイブコーディング"
    assert data["word"]["meaning"]


def test_search_alias():
    response = client.post(
        "/api/dictionary/search",
        json={"term": "Vibe Coding"},
    )

    assert response.status_code == 200
    assert response.json()["found"] is True

    assert response.json()["word"]["term"] == "バイブコーディング"


def test_search_partial_match():
    response = client.post(
        "/api/dictionary/search",
        json={"term": "フィジカル"},
    )

    assert response.status_code == 200
    assert response.json()["found"] is True


def test_search_unknown_word():
    response = client.post(
        "/api/dictionary/search",
        json={"term": "未登録の言葉"},
    )

    assert response.status_code == 200
    assert response.json()["found"] is False
    assert response.json()["word"] is None


def test_search_empty_word():
    response = client.post(
        "/api/dictionary/search",
        json={"term": ""},
    )

    assert response.status_code == 422


def test_search_long_word():
    response = client.post(
        "/api/dictionary/search",
        json={"term": "a" * 101},
    )

    assert response.status_code == 422


def test_search_whitespace():
    response = client.post(
        "/api/dictionary/search",
        json={"term": "   "},
    )

    assert response.status_code == 200
    assert response.json()["found"] is False


# =========================
# 追加質問APIのテスト
# =========================


def test_chat():
    response = client.post(
        "/api/dictionary/chat",
        json={
            "term": "AIエージェント",
            "question": "具体的な活用例は？",
            "history": [],
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["mode"] == "mock"
    assert "レポート" in data["answer"]


def test_chat_with_history():
    response = client.post(
        "/api/dictionary/chat",
        json={
            "term": "AIエージェント",
            "question": "それについてもう少し教えて",
            "history": [
                {
                    "role": "user",
                    "content": "従来の生成AIとの違いは？",
                },
                {
                    "role": "assistant",
                    "content": "目標に向けてタスクを実行できます。",
                },
            ],
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert "従来の生成AIとの違いは？" in data["answer"]


def test_chat_comparison():
    response = client.post(
        "/api/dictionary/chat",
        json={
            "term": "バイブコーディング",
            "question": "従来の開発との違いは？",
        },
    )

    assert response.status_code == 200
    assert "自然言語" in response.json()["answer"]


def test_chat_unknown_word():
    response = client.post(
        "/api/dictionary/chat",
        json={
            "term": "未登録の単語",
            "question": "詳しく教えて",
        },
    )

    assert response.status_code == 404


def test_chat_empty_question():
    response = client.post(
        "/api/dictionary/chat",
        json={
            "term": "AIエージェント",
            "question": "",
        },
    )

    assert response.status_code == 422


def test_chat_whitespace_question():
    response = client.post(
        "/api/dictionary/chat",
        json={
            "term": "AIエージェント",
            "question": "   ",
        },
    )

    assert response.status_code == 422


def test_chat_invalid_role():
    response = client.post(
        "/api/dictionary/chat",
        json={
            "term": "AIエージェント",
            "question": "詳しく教えて",
            "history": [
                {
                    "role": "system",
                    "content": "Invalid role",
                },
            ],
        },
    )

    assert response.status_code == 422


def test_chat_long_question():
    response = client.post(
        "/api/dictionary/chat",
        json={
            "term": "AIエージェント",
            "question": "a" * 1001,
        },
    )

    assert response.status_code == 422


def test_chat_history_limit():
    response = client.post(
        "/api/dictionary/chat",
        json={
            "term": "AIエージェント",
            "question": "詳しく教えて",
            "history": [
                {
                    "role": "user",
                    "content": "質問",
                }
                for _ in range(21)
            ],
        },
    )

    assert response.status_code == 422
