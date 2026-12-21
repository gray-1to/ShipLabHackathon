from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_questions():
    response = client.get("/api/quiz/questions")

    assert response.status_code == 200

    questions = response.json()

    assert len(questions) == 3
    assert len(questions[0]["options"]) == 4


def test_questions_hide_answers():
    response = client.get("/api/quiz/questions")

    assert response.status_code == 200

    for question in response.json():
        assert "answer" not in question
        assert "explanation" not in question


def test_correct_answer():
    response = client.post(
        "/api/quiz/answer",
        json={
            "question_id": "1",
            "selected": 1,
        },
    )

    assert response.status_code == 200
    assert response.json()["correct"] is True
    assert response.json()["correct_index"] == 1


def test_incorrect_answer():
    response = client.post(
        "/api/quiz/answer",
        json={
            "question_id": "1",
            "selected": 0,
        },
    )

    assert response.status_code == 200
    assert response.json()["correct"] is False
    assert response.json()["correct_index"] == 1


def test_question_not_found():
    response = client.post(
        "/api/quiz/answer",
        json={
            "question_id": "unknown",
            "selected": 1,
        },
    )

    assert response.status_code == 404


def test_invalid_selection():
    response = client.post(
        "/api/quiz/answer",
        json={
            "question_id": "1",
            "selected": 5,
        },
    )

    assert response.status_code == 422


def test_ask():
    response = client.post(
        "/api/quiz/ask",
        json={
            "question": "ウィンダム・クラークについて教えて",
        },
    )

    assert response.status_code == 200
    assert response.json()["mode"] == "mock"
    assert "全米オープン優勝" in response.json()["answer"]


def test_ask_unknown_question():
    response = client.post(
        "/api/quiz/ask",
        json={
            "question": "未登録のニュースについて教えて",
        },
    )

    assert response.status_code == 200
    assert "デモでは" in response.json()["answer"]


def test_ask_empty_question():
    response = client.post(
        "/api/quiz/ask",
        json={
            "question": "",
        },
    )

    assert response.status_code == 422
