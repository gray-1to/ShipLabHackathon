
"use client";

import { useEffect, useState } from "react";
import styles from "./quiz.module.css";

// =========================
// 型定義
// =========================

type Question = {
  id: string;
  category: string;
  question: string;
  options: string[];
};

type Result = {
  correct: boolean;
  correct_index: number;
  explanation: string;
};

type AskResponse = {
  answer: string;
  mode: "mock" | "estimate" | "adaption";

  model?: string;

  usage?: {
    input_tokens: number | null;
    output_tokens: number | null;
    total_tokens: number | null;
    cost_usd: number | null;
  };

  estimate?: {
    model: string;
    estimated_input_tokens: number;
    estimated_output_tokens: number;
    estimated_cost_credits: number;
  };
};

type Mode = "quiz" | "ask";

// =========================
// APIクライアント
// =========================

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
    throw new Error(`API error: ${response.status}`);
  }

  return response.json();
}

// =========================
// メインコンポーネント
// =========================

export default function QuizPage() {
  // 画面モード
  const [mode, setMode] = useState<Mode>("quiz");

  // クイズ関連
  const [questions, setQuestions] = useState<Question[]>([]);
  const [index, setIndex] = useState(0);
  const [selected, setSelected] = useState<number | null>(null);
  const [result, setResult] = useState<Result | null>(null);
  const [score, setScore] = useState(0);

  // AI質問関連
  const [prompt, setPrompt] = useState("");
  const [reply, setReply] = useState("");
  const [askResponse, setAskResponse] = useState<AskResponse | null>(null);

  // 共通状態
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  // =========================
  // 初期データ取得
  // =========================

  useEffect(() => {
    api<Question[]>("questions")
      .then(setQuestions)
      .catch(() => {
        setError(
          "問題の取得に失敗しました。FastAPIの起動を確認してください。",
        );
      });
  }, []);

  const question = questions[index];

  const finished =
    questions.length > 0 &&
    index === questions.length;

  // =========================
  // クイズの回答処理
  // =========================

  async function submitAnswer() {
    if (!question || selected === null || busy || result) {
      return;
    }

    setBusy(true);
    setError("");

    try {
      const response = await api<Result>("answer", {
        question_id: question.id,
        selected,
      });

      setResult(response);

      if (response.correct) {
        setScore((previous) => previous + 1);
      }
    } catch {
      setError("採点に失敗しました。もう一度お試しください。");
    } finally {
      setBusy(false);
    }
  }

  // =========================
  // 次の問題への遷移
  // =========================

  function nextQuestion() {
    setIndex((previous) => previous + 1);
    setSelected(null);
    setResult(null);
    setError("");
  }

  // =========================
  // クイズのリセット
  // =========================

  function resetQuiz() {
    setIndex(0);
    setScore(0);
    setSelected(null);
    setResult(null);
    setError("");
  }

  // =========================
  // AIへの質問処理
  // =========================

  async function askAI() {
    if (!prompt.trim() || busy) {
      return;
    }

    setBusy(true);
    setError("");
    setReply("");
    setAskResponse(null);

    try {
      const response = await api<AskResponse>("ask", {
        question: prompt,
      });

      setReply(response.answer);
      setAskResponse(response);
    } catch {
      setError("回答の取得に失敗しました。");
    } finally {
      setBusy(false);
    }
  }

  // =========================
  // UI
  // =========================

  return (
    <main className={styles.shell}>
      {/* ヘッダー */}
      <header className={styles.header}>
        <span className={styles.logo}>
          26<span> / </span>REWIND
        </span>

        <span className={styles.demo}>
          MOCK DEMO
        </span>
      </header>

      {/* タイトル */}
      <section className={styles.hero}>
        <p>THE YEAR IN REVIEW</p>

        <h1>
          2026<span>.</span>
          <br />
          どこまで知ってる？
        </h1>

        <p>
          今年のニュースを、クイズとAIで振り返ろう。
        </p>
      </section>

      {/* モード切り替え */}
      <nav
        className={styles.tabs}
        aria-label="モード選択"
      >
        <button
          disabled={busy}
          className={
            mode === "quiz" ? styles.active : ""
          }
          onClick={() => {
            setMode("quiz");
            setError("");
          }}
        >
          クイズに挑戦
        </button>

        <button
          disabled={busy}
          className={
            mode === "ask" ? styles.active : ""
          }
          onClick={() => {
            setMode("ask");
            setError("");
          }}
        >
          AIに質問する
        </button>
      </nav>

      {/* メインパネル */}
      <section className={styles.panel}>

        {/* =========================
            クイズモード
        ========================= */}

        {mode === "quiz" && (
          <>
            {finished ? (

              /* 結果画面 */

              <div className={styles.finish}>
                <p>YOUR SCORE</p>

                <h2>
                  {score} / {questions.length}
                </h2>

                <p>
                  2026年の振り返り、
                  お疲れさまでした！
                </p>

                <button
                  className={styles.primary}
                  onClick={resetQuiz}
                >
                  もう一度挑戦
                </button>
              </div>

            ) : question ? (

              /* クイズ画面 */

              <>
                <div className={styles.meta}>
                  <span>
                    QUESTION{" "}
                    {String(index + 1).padStart(2, "0")}
                    {" / "}
                    {questions.length}
                  </span>

                  <span>
                    正解 {score}
                  </span>
                </div>

                {/* 進捗バー */}
                <div className={styles.track}>
                  <div
                    style={{
                      width: `${
                        ((index + 1) / questions.length) * 100
                      }%`,
                    }}
                  />
                </div>

                {/* カテゴリ */}
                <span className={styles.category}>
                  {question.category}
                </span>

                {/* 問題文 */}
                <h2>{question.question}</h2>

                {/* 選択肢 */}
                <div className={styles.options}>
                  {question.options.map((option, i) => (
                    <button
                      key={i}
                      disabled={busy || !!result}
                      aria-pressed={selected === i}
                      className={[
                        styles.option,
                        selected === i
                          ? styles.chosen
                          : "",
                        result?.correct_index === i
                          ? styles.correct
                          : "",
                        result &&
                        selected === i &&
                        !result.correct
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

                {/* 採点結果 */}
                {result ? (
                  <>
                    <div
                      className={styles.feedback}
                      role="status"
                    >
                      <strong>
                        {result.correct
                          ? "正解！"
                          : "不正解"}
                      </strong>

                      <p>{result.explanation}</p>
                    </div>

                    <button
                      className={styles.primary}
                      onClick={nextQuestion}
                    >
                      {index + 1 === questions.length
                        ? "結果を見る"
                        : "次の問題 →"}
                    </button>
                  </>
                ) : (
                  <button
                    className={styles.primary}
                    disabled={selected === null || busy}
                    onClick={submitAnswer}
                  >
                    {busy
                      ? "採点中…"
                      : "回答する →"}
                  </button>
                )}
              </>
            ) : (
              <p>
                {error || "問題を読み込み中…"}
              </p>
            )}
          </>
        )}

        {/* =========================
            AI質問モード
        ========================= */}

        {mode === "ask" && (
          <>
            <span className={styles.category}>
              AI ANSWER
            </span>

            <h2>2026年について質問しよう</h2>

            <p className={styles.muted}>
              2026年のできごとについて質問できます。
              動作モードに応じて、AI回答または料金見積もりを表示します。
            </p>

            {/* 質問例 */}
            <div className={styles.suggestions}>
              {[
                "2026年の冬季五輪はどこ？",
                "2026年のW杯の開催国は？",
                "2026年は令和何年？",
              ].map((suggestion) => (
                <button
                  key={suggestion}
                  disabled={busy}
                  onClick={() => {
                    setPrompt(suggestion);
                    setReply("");
                    setAskResponse(null);
                  }}
                >
                  {suggestion}
                </button>
              ))}
            </div>

            {/* 質問入力欄 */}
            <textarea
              value={prompt}
              maxLength={500}
              disabled={busy}
              onChange={(event) =>
                setPrompt(event.target.value)
              }
              placeholder="2026年について聞いてみよう"
              aria-label="AIへの質問"
            />

            <button
              className={styles.primary}
              disabled={busy || !prompt.trim()}
              onClick={askAI}
            >
              {busy
                ? "回答中…"
                : "AIに聞く →"}
            </button>

            {/* AIの回答 */}
            {reply && askResponse && (
              <div
                className={styles.feedback}
                role="status"
              >
                <strong>
                  {askResponse.mode === "estimate"
                    ? "API料金見積もり"
                    : askResponse.mode === "adaption"
                      ? "Adaption AIによる回答"
                      : "AI回答（ダミー）"}
                </strong>

                <p>{reply}</p>

                {/* 実際のAPI利用料金 */}
                {askResponse.mode === "adaption" &&
                  askResponse.usage && (
                    <div
                      style={{
                        borderTop: "1px solid #d3d9ce",
                        marginTop: "16px",
                        paddingTop: "12px",
                        fontSize: "13px",
                      }}
                    >
                      <strong>API利用状況</strong>

                      <p>モデル：{askResponse.model}</p>

                      <p>
                        入力トークン：
                        {askResponse.usage.input_tokens ?? "不明"}
                      </p>

                      <p>
                        出力トークン：
                        {askResponse.usage.output_tokens ?? "不明"}
                      </p>

                      <p>
                        合計トークン：
                        {askResponse.usage.total_tokens ?? "不明"}
                      </p>

                      <p>
                        利用料金：
                        {askResponse.usage.cost_usd != null
                          ? `$${askResponse.usage.cost_usd.toFixed(6)}`
                          : "取得できませんでした"}
                      </p>
                    </div>
                  )}
              </div>
            )}
          </>
        )}

        {/* エラー表示 */}
        {error && (question || mode === "ask") && (
          <p
            role="alert"
            className={styles.error}
          >
            {error}
          </p>
        )}
      </section>

      {/* フッター */}
      <footer className={styles.footer}>
        2026 REWIND / Prototype · Adaption integration planned
      </footer>
    </main>
  );
}
