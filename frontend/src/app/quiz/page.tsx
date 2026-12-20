
"use client";

import { useState } from "react";

import BattleQuiz from "./BattleQuiz";
import styles from "./quiz.module.css";

type Mode = "battle" | "ask";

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
};

export default function QuizPage() {
  const [mode, setMode] = useState<Mode>("battle");

  const [prompt, setPrompt] = useState("");
  const [response, setResponse] =
    useState<AskResponse | null>(null);

  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function askAI() {
    if (!prompt.trim() || busy) return;

    setBusy(true);
    setResponse(null);
    setError("");

    try {
      const res = await fetch("/api/quiz/ask", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          question: prompt,
        }),
      });

      if (!res.ok) {
        throw new Error(`API error: ${res.status}`);
      }

      const data: AskResponse = await res.json();

      setResponse(data);
    } catch {
      setError("回答の取得に失敗しました。");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className={styles.shell}>
      <header className={styles.header}>
        <span className={styles.logo}>
          26<span> / </span>REWIND
        </span>
      </header>

      <section className={styles.hero}>
        <h1>
          2026<span>.</span>
          <br />
          AIも知らない2026年。
        </h1>

        <p>
          Web検索を使わないAIと、
          2026年のできごとの知識で勝負しよう。
        </p>
      </section>

      <nav
        className={styles.tabs}
        aria-label="モード選択"
      >
        <button
          disabled={busy}
          className={
            mode === "battle" ? styles.active : ""
          }
          onClick={() => setMode("battle")}
        >
          AIと勝負する
        </button>

        <button
          disabled={busy}
          className={
            mode === "ask" ? styles.active : ""
          }
          onClick={() => setMode("ask")}
        >
          AIに質問する
        </button>
      </nav>

      {/* hiddenを使用し、タブ切替時も対戦状態を維持 */}

      <div hidden={mode !== "battle"}>
        <BattleQuiz />
      </div>

      <section
        hidden={mode !== "ask"}
        className={styles.panel}
      >
        <span className={styles.category}>
          AI ANSWER
        </span>

        <h2>2026年について質問しよう</h2>

        <p className={styles.muted}>
          2026年のできごとについて質問できます。
        </p>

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
                setResponse(null);
                setError("");
              }}
            >
              {suggestion}
            </button>
          ))}
        </div>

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
          {busy ? "回答中…" : "AIに聞く →"}
        </button>

        {response && (
          <div className={styles.feedback} role="status">
            <strong>
              {response.mode === "estimate"
                ? "API料金見積もり"
                : response.mode === "mock"
                  ? "AI回答（ダミー）"
                  : "Adaption AIによる回答"}
            </strong>

            <p>{response.answer}</p>

            {response.usage && (
              <div className={styles.usage}>
                <p>モデル：{response.model}</p>

                <p>
                  入力トークン：
                  {response.usage.input_tokens ?? "不明"}
                </p>

                <p>
                  出力トークン：
                  {response.usage.output_tokens ?? "不明"}
                </p>

                <p>
                  利用料金：
                  {response.usage.cost_usd != null
                    ? `$${response.usage.cost_usd.toFixed(6)}`
                    : "不明"}
                </p>
              </div>
            )}
          </div>
        )}

        {error && (
          <p role="alert" className={styles.error}>
            {error}
          </p>
        )}
      </section>

      <footer className={styles.footer}>
        2026 REWIND
      </footer>
    </main>
  );
}
