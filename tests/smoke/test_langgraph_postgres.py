import operator
import uuid
from typing import Annotated, TypedDict

import httpx
import pytest
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, Send, interrupt

DATABASE_URL = "postgresql://insureguide:insureguide@postgres:5432/insureguide"


class FanState(TypedDict):
    policies: list[str]
    results: Annotated[list[str], operator.add]


class BranchState(TypedDict):
    policy_id: str


class AskState(TypedDict):
    question: str
    answer: str


def _fan_out(state: FanState):
    return [Send("lookup", {"policy_id": policy_id}) for policy_id in state["policies"]]


def _lookup(state: BranchState):
    return {"results": [f"hit:{state['policy_id']}"]}


def _ask(state: AskState):
    decision = interrupt({"reason": "escalate", "question": state["question"]})
    return {"answer": f"confirmed:{decision}"}


@pytest.fixture
async def saver():
    async with AsyncPostgresSaver.from_conn_string(DATABASE_URL) as checkpointer:
        await checkpointer.setup()
        yield checkpointer


@pytest.mark.asyncio
async def test_setup_creates_checkpoint_tables(saver):
    async with saver.conn.cursor() as cur:
        await cur.execute(
            "SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND tablename LIKE 'checkpoint%'"
        )
        names = {row["tablename"] for row in await cur.fetchall()}
    assert "checkpoints" in names


@pytest.mark.asyncio
async def test_send_merge_collects_each_policy(saver):
    builder = StateGraph(FanState)
    builder.add_node("lookup", _lookup)
    builder.add_conditional_edges(START, _fan_out, ["lookup"])
    builder.add_edge("lookup", END)
    graph = builder.compile(checkpointer=saver)
    result = await graph.ainvoke(
        {"policies": ["P-CI", "P-MED"], "results": []},
        {"configurable": {"thread_id": str(uuid.uuid4())}},
    )
    assert sorted(result["results"]) == ["hit:P-CI", "hit:P-MED"]


@pytest.mark.asyncio
async def test_interrupt_resume_returns_human_decision(saver):
    builder = StateGraph(AskState)
    builder.add_node("ask", _ask)
    builder.add_edge(START, "ask")
    builder.add_edge("ask", END)
    graph = builder.compile(checkpointer=saver)
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    paused = await graph.ainvoke({"question": "转人工", "answer": ""}, config)
    interrupts = paused.get("__interrupt__")
    assert interrupts, paused
    resumed = await graph.ainvoke(Command(resume="yes"), config)
    assert resumed["answer"] == "confirmed:yes"


@pytest.mark.asyncio
async def test_sse_endpoint_streams_checkpointed_answer():
    async with httpx.AsyncClient(timeout=20) as client:
        async with client.stream("GET", "http://smoke:8010/smoke/sse") as response:
            assert response.status_code == 200
            body = ""
            async for chunk in response.aiter_text():
                body += chunk
                if "event: done" in body:
                    break
    assert "event: token" in body
    assert "犹豫期不得少于 15 日" in body
    assert "event: done" in body
