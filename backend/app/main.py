import json
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

from app.agent.service import answer_question, create_thread
from app.core.db import init_models
from app.core.exceptions import ApplicationError
from app.ingest.pipeline import ingest_manifest
from app.retrieval.store import rebuild_index


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_models()
    await ingest_manifest()
    await rebuild_index()
    yield


app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class MessageIn(BaseModel):
    content: str


@app.exception_handler(ApplicationError)
async def application_error_handler(request: Request, exc: ApplicationError):
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": exc.code, "data": None, "message": exc.message},
    )


@app.get("/health")
async def health():
    return {"code": "ok", "data": {"status": "up"}, "message": ""}


@app.post("/threads")
async def post_thread(x_user_id: str = Header(default="1")):
    thread = await create_thread(x_user_id)
    return {"code": "ok", "data": {"id": str(thread.id)}, "message": ""}


@app.post("/threads/{thread_id}/messages")
async def post_message(thread_id: uuid.UUID, payload: MessageIn):
    async def events():
        async for item in answer_question(thread_id, payload.content):
            yield {"event": item["event"], "data": json.dumps(item["data"], ensure_ascii=False), "id": item["id"]}

    return EventSourceResponse(events())
