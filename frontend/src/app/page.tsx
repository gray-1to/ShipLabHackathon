"use client";

import { useState } from "react";

export default function Home() {
  const [name, setName] = useState("");
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const sendRequest = async () => {
    setLoading(true);
    setError("");

    try {
      const response = await fetch("/api/hello", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ name }),
      });

      if (!response.ok) {
        throw new Error("APIリクエストに失敗しました");
      }

      const data = await response.json();
      setMessage(data.message);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "不明なエラーが発生しました"
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="flex min-h-screen flex-col
                     items-center justify-center gap-6 p-8">

      <h1 className="text-3xl font-bold">
        Next.js + FastAPI
      </h1>

      <input
        type="text"
        value={name}
        onChange={(e) => setName(e.target.value)}
        placeholder="名前を入力"
        className="rounded-lg border p-3"
      />

      <button
        onClick={sendRequest}
        disabled={loading || !name.trim()}
        className="rounded-lg bg-blue-600 px-6 py-3
                   text-white disabled:opacity-50"
      >
        {loading ? "処理中..." : "Python APIを呼び出す"}
      </button>

      {message && (
        <p className="text-xl">{message}</p>
      )}

      {error && (
        <p className="text-red-500">{error}</p>
      )}
    </main>
  );
}