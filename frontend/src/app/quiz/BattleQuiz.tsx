
"use client";

import { useEffect, useState } from "react";
import styles from "./quiz.module.css";

type Question = {
  id: string;
  category: string;
  question: string;
  options: string[];
};

type BattleResult = {
  question_id: string;
  correct_index: number;
  mode: "mock" | "adaption";
  user: {
    selected: number;
    correct: boolean;
  };
  ai: {
    selected: number | null;
    correct: boolean;
    reason: string;
  };
};

type Explanation = {
  answer: string;
  mode: string;
  sources: {
    title: string;
    url: string;
  }[];
};

async function api<T>(
  path: string,
  body?: object,
): Promise<T> {
  const response = await fetch(
    `/api/quiz/${path}`,
    body
      ? {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify(body),
        }
      : undefined,
  );

  if (!response.ok) {
    const data = await response.json().catch(() => null);

    throw new Error(
      typeof data?.detail === "string"
        ? data.detail
        : `API error: ${response.status}`,
    );
  }

  return response.json();
}

export default function BattleQuiz() {
  const [questions, setQuestions] = useState<Question[]>([]);
  const [index, setIndex] = useState(0);
  const [selected, setSelected] = useState<number | null>(null);

  const [result, setResult] = useState<BattleResult | null>(null);
  const [explanation, setExplanation] =
    useState<Explanation | null>(null);

  const [userScore, setUserScore] = useState(0);
  const [aiScore, setAiScore] = useState(0);

  const [loading, setLoading] = useState(true);
  const [battleBusy, setBattleBusy] = useState(false);
  const [explainBusy, setExplainBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;

    api<Question[]>("questions")
      .then((data) => {
        if (!cancelled) setQuestions(data);
      })
      .catch(() => {
        if (!cancelled) setError("問題の取得に失敗しました。");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, []);

  const question = questions[index];

  const finished =
    questions.length > 0 && index === questions.length;

  async function submitBattle() {
    if (
      !question ||
      selected === null ||
      battleBusy ||
      result
    ) return;

    setBattleBusy(true);
    setError("");

    try {
      const data = await api<BattleResult>("battle", {
        question_id: question.id,
        selected,
      });

      setResult(data);

      if (data.user.correct) {
        setUserScore((score) => score + 1);
      }

      if (data.ai.correct) {
        setAiScore((score) => score + 1);
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "対戦処理に失敗しました。",
      );
    } finally {
      setBattleBusy(false);
    }
  }

  async function requestExplanation() {
    if (!question || !result || explainBusy || explanation) {
      return;
    }

    setExplainBusy(true);
    setError("");

    try {
      const data = await api<Explanation>("explain", {
        question_id: question.id,
        ai_selected: result.ai.selected,
      });

      setExplanation(data);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "解説の取得に失敗しました。",
      );
    } finally {
      setExplainBusy(false);
    }
  }

  function nextQuestion() {
    setIndex((value) => value + 1);
    setSelected(null);
    setResult(null);
    setExplanation(null);
    setError("");
  }

  function resetBattle() {
    setIndex(0);
    setSelected(null);
    setResult(null);
    setExplanation(null);
    setUserScore(0);
    setAiScore(0);
    setError("");
  }

  return (
    <div>
      {/* 累計スコア */}

      <div className={styles.scoreBoard}>
        <div className={styles.scoreCard}>
          <span>あなた</span>
          <strong>{userScore}</strong>
          <span>POINTS</span>
        </div>

        <div className={styles.versus}>VS</div>

        <div className={styles.scoreCard}>
          <span>AI（検索なし）</span>
          <strong>{aiScore}</strong>
          <span>POINTS</span>
        </div>
      </div>

      <section className={styles.panel}>
        {loading && <p>問題を読み込み中…</p>}

        {!loading && !question && !finished && !error && (
          <p>登録されている問題がありません。</p>
        )}

        {finished && (
          <div className={styles.finish}>
            <h2>
              {userScore > aiScore
                ? "あなたの勝利！"
                : userScore < aiScore
                  ? "AIの勝利"
                  : "引き分け！"}
            </h2>

            <p>
              あなた {userScore} 点 ／ AI {aiScore} 点
            </p>

            <button
              className={styles.primary}
              onClick={resetBattle}
            >
              もう一度対戦する
            </button>
          </div>
        )}

        {question && (
          <>
            {/* 問題文 */}

            <div className={styles.meta}>
              <span>
                QUESTION {index + 1} / {questions.length}
              </span>
            </div>

            <div className={styles.track}>
              <div
                style={{
                  width: `${((index + 1) / questions.length) * 100}%`,
                }}
              />
            </div>

            <span className={styles.category}>
              {question.category}
            </span>

            <h2>{question.question}</h2>

            {/* 選択肢 */}

            <div className={styles.options}>
              {question.options.map((option, i) => (
                <button
                  key={i}
                  disabled={battleBusy || !!result}
                  aria-pressed={selected === i}
                  className={[
                    styles.option,
                    selected === i ? styles.chosen : "",
                    result?.correct_index === i
                      ? styles.correct
                      : "",
                    result &&
                    selected === i &&
                    !result.user.correct
                      ? styles.wrong
                      : "",
                  ].join(" ")}
                  onClick={() => setSelected(i)}
                >
                  <span>{"ABCD"[i]}</span>
                  {option}
                </button>
              ))}
            </div>

            {/* 対戦開始ボタン */}

            {!result && (
              <button
                className={styles.primary}
                disabled={selected === null || battleBusy}
                onClick={submitBattle}
              >
                {battleBusy
                  ? "AIが回答を考えています…"
                  : "回答してAIと勝負する →"}
              </button>
            )}

            {/* 対戦結果 */}

            {result && (
              <section className={styles.battleResult}>
                <h3>対戦結果</h3>

                {result.mode === "mock" && (
                  <p className={styles.muted}>
                    ダミーAIによる対戦結果です。
                  </p>
                )}

                <div className={styles.resultGrid}>
                  <div className={styles.resultCard}>
                    <p>あなた</p>

                    <h4>
                      {question.options[result.user.selected]}
                    </h4>

                    <span
                      className={
                        result.user.correct
                          ? styles.correctBadge
                          : styles.wrongBadge
                      }
                    >
                      {result.user.correct ? "正解" : "不正解"}
                    </span>
                  </div>

                  <div className={styles.resultCard}>
                    <p>AI（Web検索なし）</p>

                    <h4>
                      {result.ai.selected === null
                        ? "回答できない"
                        : question.options[result.ai.selected]}
                    </h4>

                    <span
                      className={
                        result.ai.correct
                          ? styles.correctBadge
                          : styles.wrongBadge
                      }
                    >
                      {result.ai.correct ? "正解" : "不正解"}
                    </span>

                    <p className={styles.aiReason}>
                      {result.ai.reason}
                    </p>
                  </div>
                </div>

                <div className={styles.correctAnswer}>
                  正解：
                  {question.options[result.correct_index]}
                </div>

                {/* Web検索ありの解説を取得 */}

                {!explanation && (
                  <button
                    className={styles.primary}
                    disabled={explainBusy}
                    onClick={requestExplanation}
                  >
                    {explainBusy
                      ? "Web検索による解説を生成中…"
                      : "Web検索ありのAIによる解説を見る"}
                  </button>
                )}
              </section>
            )}

            {/* AI解説 */}

            {explanation && (
              <section className={styles.explanationPanel}>
                <div className={styles.explanationHeader}>
                  <span className={styles.category}>
                    {explanation.mode === "mock"
                      ? "MOCK EXPLANATION"
                      : "WEB SEARCH"}
                  </span>

                  <h3>AIによる解説</h3>
                </div>

                <p className={styles.explanationText}>
                  {explanation.answer}
                </p>

                <div className={styles.sources}>
                  <h4>出典</h4>

                  {explanation.sources.length > 0 ? (
                    <ol>
                      {explanation.sources.map((source) => (
                        <li key={source.url}>
                          <a
                            href={source.url}
                            target="_blank"
                            rel="noopener noreferrer"
                          >
                            {source.title} ↗
                          </a>
                        </li>
                      ))}
                    </ol>
                  ) : (
                    <p className={styles.muted}>
                      出典情報は取得されていません。
                    </p>
                  )}
                </div>
              </section>
            )}

            {result && (
              <button
                className={styles.nextButton}
                disabled={explainBusy}
                onClick={nextQuestion}
              >
                {index + 1 === questions.length
                  ? "最終結果を見る"
                  : "次の問題へ →"}
              </button>
            )}
          </>
        )}

        {error && (
          <p role="alert" className={styles.error}>
            {error}
          </p>
        )}
      </section>
    </div>
  );
}
