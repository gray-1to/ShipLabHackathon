# My Web App

Next.js + FastAPIによるWebアプリケーション。

## 技術スタック

| Layer | Technology |
|---|---|
| Frontend | Next.js / TypeScript / Tailwind CSS |
| Backend | FastAPI / Python 3.12 |
| Package Manager | npm / uv |
| CI/CD | GitHub Actions |

## 必要な開発環境

- Git
- Node.js（`.nvmrc`で指定）
- Python 3.12
- nvm
- uv

WindowsではWSL2 / Ubuntu上での開発を推奨する。

## セットアップ

### Frontend

```bash
cd frontend
nvm install
nvm use
npm ci
cp .env.example .env.local
```

### Backend

```bash
cd backend
uv sync --locked --dev
```

## 開発サーバーの起動

### Frontend

```bash
cd frontend
npm run dev
```

### Backend

```bash
cd backend
uv run uvicorn app.main:app --reload --port 8000
```

## アクセス先

- Webアプリケーション: http://localhost:3000
- Swagger UI: http://localhost:8000/docs
- Health Check: http://localhost:8000/api/health

## コード品質の確認

### Frontend

```bash
cd frontend
npm run lint
npm run build
npm run typecheck
```

### Backend

```bash
cd backend
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

### Integration Test

開発サーバーを停止し、フロントエンドをビルドした状態で実行する。

```bash
bash scripts/smoke-test.sh
```

## 開発ルール

- mainブランチへの直接Pushは禁止する。
- featureブランチを作成して開発する。
- Pull Requestを通して変更をマージする。
- CIが成功したことを確認する。
- APIキーや認証情報はコミットしない。
- 依存関係のロックファイルをコミットする。

## CI/CD

Pull Requestの作成時、およびmainブランチへのPush時にGitHub Actionsが実行される。

- Frontend: Lint / Build / Type Check
- Backend: Lint / Format Check / pytest
- Integration: Next.jsとFastAPIの疎通確認