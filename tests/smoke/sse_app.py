import uuid

from fastapi import FastAPI
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.graph import END, START, StateGraph
from sse_starlette.sse import EventSourceResponse
from typing_extensions import TypedDict

DATABASE_URL = "postgresql://insureguide:insureguide@postgres:5432/insureguide"

app = FastAPI()


class SmokeState(TypedDict):
    text: str


def _answer(state: SmokeState):
    return {"text": "犹豫期不得少于 15 日"}


@app.get("/smoke/sse")
async def smoke_sse():
    async def events():
        async with AsyncPostgresSaver.from_conn_string(DATABASE_URL) as saver:
            await saver.setup()
            builder = StateGraph(SmokeState)
            builder.add_node("answer", _answer)
            builder.add_edge(START, "answer")
            builder.add_edge("answer", END)
            graph = builder.compile(checkpointer=saver)
            thread_id = str(uuid.uuid4())
            result = await graph.ainvoke(
                {"text": ""},
                {"configurable": {"thread_id": thread_id}},
            )
            yield {"event": "token", "data": result["text"]}
            snapshot = await graph.aget_state({"configurable": {"thread_id": thread_id}})
            yield {"event": "done", "data": snapshot.values["text"]}

    return EventSourceResponse(events())
