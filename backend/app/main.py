from fastapi import FastAPI
from pydantic import BaseModel

from app.quiz import router as quiz_router

app = FastAPI(title="My Web App API")

# クイズAPIのルーターを登録（追加）
app.include_router(quiz_router)


class MessageRequest(BaseModel):
    name: str


class MessageResponse(BaseModel):
    message: str


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/hello", response_model=MessageResponse)
def hello(request: MessageRequest):
    return MessageResponse(message=f"こんにちは、{request.name}さん！")
