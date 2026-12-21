import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import styles from "./quiz.module.css";

type MarkdownContentProps = {
  content: string;
};

export default function MarkdownContent({ content }: MarkdownContentProps) {
  return (
    <div className={styles.markdownContent}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}

        // AIが生成したHTMLを描画しない
        skipHtml

        // 外部画像の自動読み込みを防止
        disallowedElements={["img"]}

        components={{
          // リンクを別タブで開く
          a: ({ href, children }) => (
            <a href={href} target="_blank" rel="noopener noreferrer">
              {children}
            </a>
          ),

          // 横幅の大きな表をスクロール可能にする
          table: ({ children }) => (
            <div className={styles.markdownTableWrapper}>
              <table>{children}</table>
            </div>
          ),
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
}
