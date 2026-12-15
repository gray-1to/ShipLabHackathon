from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="My Web App API")


class MessageRequest(BaseModel):
    name: str


class MessageResponse(BaseModel):
    message: str


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/hello", response_model=MessageResponse)
def hello(request: MessageRequest):
    return MessageResponse(
        message=f"こんにちは、{request.name}さん！"
    )