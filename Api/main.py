from contextlib import asynccontextmanager

from fastapi import FastAPI
from pydantic import BaseModel

import service
from db import postgres
from db import qdrant as qdrant_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    await postgres.init_pool()
    qdrant_db.init_client()
    yield
    await postgres.close_pool()
    await qdrant_db.close_client()


app = FastAPI(title="thalamus", lifespan=lifespan)


class PreCallRequest(BaseModel):
    session_id: str
    message_id: str | None = None
    messages: list[dict]


class PreCallResponse(BaseModel):
    messages: list[dict]
    context_key: str | None = None
    cached: dict | None = None


class PostCallRequest(BaseModel):
    session_id: str
    message_id: str
    content: str


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@app.post("/precall", response_model=PreCallResponse)
async def precall(payload: PreCallRequest) -> PreCallResponse:
    """Invocato dal ThalamusGuardrail (async_pre_call_hook) prima dell'inferenza."""
    cached = None
    if payload.message_id:
        idempotency = await service.check_idempotency(payload.message_id)
        if idempotency["exists"]:
            cached = idempotency

    result = await service.sanitize_and_enrich(payload.session_id, payload.messages)
    return PreCallResponse(
        messages=result["messages"],
        context_key=result["context_key"],
        cached=cached,
    )


@app.post("/postcall")
async def postcall(payload: PostCallRequest) -> dict:
    """Invocato dal ThalamusGuardrail (async_post_call_success_hook) dopo l'inferenza."""
    return await service.update_state(payload.session_id, payload.message_id, payload.content)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
