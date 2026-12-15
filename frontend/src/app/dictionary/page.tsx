
"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";

import styles from "./dictionary.module.css";

// =========================
// 型定義
// =========================

type WordSummary = {
  term: string;
  category: string;
  summary: string;
};

type WordDetail = WordSummary & {
  meaning: string;
  background: string;
  example: string;
  related_words: string[];
};

type SearchResponse = {
  found: boolean;
  word: WordDetail | null;
  mode: string;
  message: string;
};

type ChatMessage = {
  role: "user" | "assistant";
  content: string;
};

type ChatResponse = {
  answer: string;
  mode: string;
};

// =========================
// APIクライアント
// =========================

async function api<T>(
  path: string,
  body?: object,
): Promise<T> {
  const response = await fetch(
    `/api/dictionary/${path}`,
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

export default function DictionaryPage() {
  // =========================
  // 辞典関連のState
  // =========================

  const [query, setQuery] = useState("");
  const [words, setWords] = useState<WordSummary[]>([]);
  const [categories, setCategories] = useState<string[]>([]);
  const [category, setCategory] = useState("すべて");

  const [result, setResult] = useState<WordDetail | null>(
    null,
  );

  const [mode, setMode] = useState("mock");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState("");
  const [initialError, setInitialError] = useState("");

  // =========================
  // 追加質問関連のState
  // =========================

  const [chatMessages, setChatMessages] = useState<
    ChatMessage[]
  >([]);

  const [chatInput, setChatInput] = useState("");
  const [chatBusy, setChatBusy] = useState(false);
  const [chatError, setChatError] = useState("");
  const [chatMode, setChatMode] = useState("mock");

  // チャット領域への参照
  const chatContainerRef = useRef<HTMLDivElement>(null);

  // =========================
  // 初期データ取得
  // =========================

  useEffect(() => {
    let cancelled = false;

    Promise.all([
      api<WordSummary[]>("words"),
      api<string[]>("categories"),
    ])
      .then(([wordData, categoryData]) => {
        if (cancelled) return;

        setWords(wordData);
        setCategories(categoryData);
      })
      .catch(() => {
        if (cancelled) return;

        setInitialError(
          "辞典データの取得に失敗しました。",
        );
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, []);

  // =========================
  // チャットの自動スクロール
  // =========================

  useEffect(() => {
    const container = chatContainerRef.current;

    if (container) {
      container.scrollTop = container.scrollHeight;
    }
  }, [chatMessages, chatBusy]);

  // =========================
  // カテゴリフィルタリング
  // =========================

  const filteredWords =
    category === "すべて"
      ? words
      : words.filter(
          (word) => word.category === category,
        );

  // =========================
  // 辞典の検索処理
  // =========================

  async function searchWord(term: string) {
    const text = term.trim();

    if (!text || busy || chatBusy) {
      return;
    }

    setQuery(text);
    setBusy(true);
    setMessage("");
    setResult(null);

    // 単語の変更に伴いチャットをリセット
    setChatMessages([]);
    setChatInput("");
    setChatError("");
    setChatMode("mock");

    try {
      const response = await api<SearchResponse>(
        "search",
        {
          term: text,
        },
      );

      setMode(response.mode);
      setChatMode(response.mode);

      if (response.found && response.word) {
        setResult(response.word);
      } else {
        setMessage(
          response.message ||
            "言葉が見つかりませんでした。",
        );
      }
    } catch {
      setMessage(
        "検索に失敗しました。バックエンドの起動を確認してください。",
      );
    } finally {
      setBusy(false);
    }
  }

  // =========================
  // 検索フォームの送信
  // =========================

  function handleSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault();

    void searchWord(query);
  }

  // =========================
  // AIへの追加質問
  // =========================

  async function sendChatMessage(question: string) {
    const text = question.trim();

    if (!text || !result || chatBusy || busy) {
      return;
    }

    if (text.length > 1000) {
      setChatError(
        "質問は1000文字以内で入力してください。",
      );
      return;
    }

    const userMessage: ChatMessage = {
      role: "user",
      content: text,
    };

    // 今回の質問を送信する前の会話履歴
    const previousMessages = [...chatMessages];

    // ユーザーの質問を即座に画面へ表示
    setChatMessages([
      ...previousMessages,
      userMessage,
    ]);

    setChatInput("");
    setChatBusy(true);
    setChatError("");

    try {
      const response = await api<ChatResponse>(
        "chat",
        {
          // 現在選択している単語
          term: result.term,

          // 今回の質問
          question: text,

          // 過去の会話履歴（最大20メッセージ）
          history: previousMessages
            .slice(-20)
            .map((message) => ({
              ...message,
              content: message.content.slice(0, 4000),
            })),
        },
      );

      const assistantMessage: ChatMessage = {
        role: "assistant",
        content: response.answer,
      };

      // AIの回答を会話履歴に追加
      setChatMessages((previous) => [
        ...previous,
        assistantMessage,
      ]);

      setChatMode(response.mode);
    } catch {
      // 通信に失敗した場合は送信前の状態へ戻す
      setChatMessages(previousMessages);
      setChatInput(text);

      setChatError(
        "回答の取得に失敗しました。もう一度お試しください。",
      );
    } finally {
      setChatBusy(false);
    }
  }

  // =========================
  // 追加質問フォームの送信
  // =========================

  function handleChatSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault();

    void sendChatMessage(chatInput);
  }

  // =========================
  // 会話履歴のリセット
  // =========================

  function clearChat() {
    if (chatBusy) {
      return;
    }

    setChatMessages([]);
    setChatInput("");
    setChatError("");
  }

  // =========================
  // AIの表示名
  // =========================

  const assistantName =
    chatMode === "mock"
      ? "2026 AI（ダミー）"
      : "2026 AI";

  // =========================
  // UI
  // =========================

  return (
    <main className={styles.shell}>
      {/* =========================
          ヘッダー
      ========================= */}

      <header className={styles.header}>
        <Link href="/" className={styles.logo}>
          26<span> / </span>WORDS
        </Link>

        <span className={styles.demo}>
          {mode === "mock"
            ? "MOCK DEMO"
            : "ADAPTION AI"}
        </span>
      </header>

      {/* =========================
          メインタイトル
      ========================= */}

      <section className={styles.hero}>
        <p className={styles.eyebrow}>
          THE LANGUAGE OF OUR TIME
        </p>

        <h1>
          2026<span>.</span>
          <br />
          ことばで知る、今年。
        </h1>

        <p className={styles.muted}>
          聞いたことはあるけど、よく知らない。
          <br />
          そんな言葉をAIでひもとこう。
        </p>
      </section>

      {/* =========================
          検索フォーム
      ========================= */}

      <form
        className={styles.searchForm}
        onSubmit={handleSubmit}
      >
        <input
          type="search"
          value={query}
          maxLength={100}
          disabled={busy || chatBusy}
          onChange={(event) =>
            setQuery(event.target.value)
          }
          placeholder="気になる言葉を検索"
          aria-label="検索する言葉"
        />

        <button
          type="submit"
          disabled={
            busy || chatBusy || !query.trim()
          }
          className={styles.searchButton}
        >
          {busy ? "検索中…" : "検索 →"}
        </button>
      </form>

      {/* =========================
          注目ワード
      ========================= */}

      <section className={styles.trending}>
        <div className={styles.sectionHeader}>
          <h2>注目のことば</h2>

          <span>
            {words.length} WORDS
          </span>
        </div>

        <p className={styles.muted}>
          {mode === "mock"
            ? "デモ用のサンプル用語です。2026年に登場した新語とは限りません。"
            : "2026年に注目された言葉を紹介します。"}
        </p>

        {/* カテゴリ切り替え */}

        <div
          className={styles.filters}
          aria-label="カテゴリ"
        >
          {["すべて", ...categories].map((item) => (
            <button
              key={item}
              type="button"
              aria-pressed={category === item}
              className={
                category === item
                  ? styles.active
                  : ""
              }
              onClick={() => setCategory(item)}
            >
              {item}
            </button>
          ))}
        </div>

        {/* 初期読み込み */}

        {loading && (
          <p className={styles.muted}>
            注目ワードを読み込み中…
          </p>
        )}

        {/* 初期データ取得エラー */}

        {initialError && (
          <p
            role="alert"
            className={styles.error}
          >
            {initialError}
          </p>
        )}

        {/* ワードカード一覧 */}

        <div className={styles.wordGrid}>
          {filteredWords.map((word) => (
            <button
              key={word.term}
              type="button"
              disabled={busy || chatBusy}
              className={styles.wordCard}
              onClick={() =>
                void searchWord(word.term)
              }
            >
              <span className={styles.category}>
                {word.category}
              </span>

              <strong>
                {word.term}
              </strong>

              <span className={styles.summary}>
                {word.summary}
              </span>

              <span className={styles.arrow}>
                →
              </span>
            </button>
          ))}
        </div>
      </section>

      {/* =========================
          検索結果
      ========================= */}

      <section aria-live="polite">
        {/* 検索中の表示 */}

        {busy && (
          <div className={styles.detail}>
            <div className={styles.loading}>
              <span className={styles.spinner} />

              <p>
                「{query}」について調べています…
              </p>
            </div>
          </div>
        )}

        {/* 検索結果が見つからない場合 */}

        {message && (
          <div className={styles.detail}>
            <h2>検索結果</h2>

            <p>{message}</p>
          </div>
        )}

        {/* =========================
            単語の詳細解説
        ========================= */}

        {result && (
          <article className={styles.detail}>
            {/* カテゴリ・AIモード */}

            <div className={styles.detailHeader}>
              <span className={styles.category}>
                {result.category}
              </span>

              <span className={styles.aiLabel}>
                {mode === "mock"
                  ? "AI解説・ダミー"
                  : "Adaption AI"}
              </span>
            </div>

            {/* 単語名 */}

            <h2>
              {result.term}
            </h2>

            <p className={styles.lead}>
              {result.summary}
            </p>

            {/* 01 言葉の意味 */}

            <section className={styles.detailSection}>
              <h3>
                <span>01</span>
                どんな意味？
              </h3>

              <p>
                {result.meaning}
              </p>
            </section>

            {/* 02 登場・流行した背景 */}

            <section className={styles.detailSection}>
              <h3>
                <span>02</span>
                登場・注目された背景
              </h3>

              <p>
                {result.background}
              </p>
            </section>

            {/* 03 使用例 */}

            <section className={styles.detailSection}>
              <h3>
                <span>03</span>
                使い方の例
              </h3>

              <blockquote className={styles.example}>
                「{result.example}」
              </blockquote>
            </section>

            {/* 04 関連ワード */}

            <section className={styles.detailSection}>
              <h3>
                <span>04</span>
                関連ワード
              </h3>

              <div className={styles.related}>
                {result.related_words.length > 0 ? (
                  result.related_words.map((word) => (
                    <button
                      key={word}
                      type="button"
                      disabled={busy || chatBusy}
                      onClick={() =>
                        void searchWord(word)
                      }
                    >
                      {word} →
                    </button>
                  ))
                ) : (
                  <p className={styles.muted}>
                    関連ワードはありません。
                  </p>
                )}
              </div>
            </section>
          </article>
        )}
      </section>

      {/* =========================
          AI追加質問セクション
      ========================= */}

      {result && (
        <section
          className={styles.chatPanel}
          aria-label="AIへの追加質問"
        >
          {/* チャットヘッダー */}

          <div className={styles.chatHeader}>
            <div>
              <p className={styles.eyebrow}>
                DEEP DIVE WITH AI
              </p>

              <h2>
                <span className={styles.chatAccent}>
                  ✦
                </span>
                AIにもっと聞いてみる
              </h2>
            </div>

            <button
              type="button"
              className={styles.clearChat}
              disabled={
                chatBusy || chatMessages.length === 0
              }
              onClick={clearChat}
            >
              履歴をクリア
            </button>
          </div>

          {/* 現在の会話対象 */}

          <div className={styles.chatTopic}>
            <span>
              会話のテーマ
            </span>

            <strong>
              {result.term}
            </strong>
          </div>

          {/* =========================
              会話履歴
          ========================= */}

          <div
            ref={chatContainerRef}
            className={styles.chatMessages}
            role="log"
            aria-live="polite"
            aria-label="会話履歴"
          >
            {/* 最初の案内メッセージ */}

            {chatMessages.length === 0 && (
              <div className={styles.assistantRow}>
                <div className={styles.aiAvatar}>
                  ✦
                </div>

                <div className={styles.messageContent}>
                  <span className={styles.messageLabel}>
                    {assistantName}
                  </span>

                  <div className={styles.assistantBubble}>
                    「{result.term}」について、
                    もっと知りたいことはありますか？
                    具体例や他の技術との違いなど、
                    気軽に質問してください。
                  </div>
                </div>
              </div>
            )}

            {/* ユーザーとAIの会話 */}

            {chatMessages.map((message, index) => (
              <div
                key={index}
                className={
                  message.role === "user"
                    ? styles.userRow
                    : styles.assistantRow
                }
              >
                {/* AIのアイコン */}

                {message.role === "assistant" && (
                  <div className={styles.aiAvatar}>
                    ✦
                  </div>
                )}

                {/* メッセージ */}

                <div className={styles.messageContent}>
                  <span className={styles.messageLabel}>
                    {message.role === "user"
                      ? "あなた"
                      : assistantName}
                  </span>

                  <div
                    className={
                      message.role === "user"
                        ? styles.userBubble
                        : styles.assistantBubble
                    }
                  >
                    {message.content}
                  </div>
                </div>
              </div>
            ))}

            {/* AI回答のローディング */}

            {chatBusy && (
              <div className={styles.assistantRow}>
                <div className={styles.aiAvatar}>
                  ✦
                </div>

                <div className={styles.messageContent}>
                  <span className={styles.messageLabel}>
                    {assistantName}
                  </span>

                  <div className={styles.assistantBubble}>
                    <span className={styles.typingDots}>
                      <span />
                      <span />
                      <span />
                    </span>

                    回答を生成しています…
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* =========================
              おすすめの追加質問
          ========================= */}

          <div className={styles.chatSuggestions}>
            <p>
              こんな質問もできます
            </p>

            <div className={styles.chatSuggestionList}>
              {[
                "もっと簡単に説明して",
                "従来の技術との違いは？",
                "具体的な活用例は？",
                "注意点や課題は？",
              ].map((suggestion) => (
                <button
                  key={suggestion}
                  type="button"
                  disabled={chatBusy || busy}
                  onClick={() =>
                    void sendChatMessage(suggestion)
                  }
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </div>

          {/* =========================
              追加質問の入力フォーム
          ========================= */}

          <form
            className={styles.chatForm}
            onSubmit={handleChatSubmit}
          >
            <input
              type="text"
              value={chatInput}
              maxLength={1000}
              disabled={chatBusy || busy}
              onChange={(event) =>
                setChatInput(event.target.value)
              }
              placeholder={
                `${result.term}について質問する…`
              }
              aria-label="追加質問"
            />

            <button
              type="submit"
              className={styles.chatSendButton}
              disabled={
                chatBusy ||
                busy ||
                !chatInput.trim()
              }
            >
              {chatBusy
                ? "生成中…"
                : "送信 ↑"}
            </button>
          </form>

          {/* エラー表示 */}

          {chatError && (
            <p
              className={styles.error}
              role="alert"
            >
              {chatError}
            </p>
          )}

          {/* AIの利用状況 */}

          <p className={styles.chatDisclaimer}>
            {chatMode === "mock"
              ? "現在はダミー回答を使用しています。Adaption APIには接続していません。"
              : "AIによる回答には誤りが含まれる可能性があります。"}
          </p>
        </section>
      )}

      {/* =========================
          フッター
      ========================= */}

      <footer className={styles.footer}>
        {mode === "mock"
          ? "2026 WORDS / Prototype · Adaption integration planned"
          : "2026 WORDS / Powered by Adaption"}
      </footer>
    </main>
  );
}
