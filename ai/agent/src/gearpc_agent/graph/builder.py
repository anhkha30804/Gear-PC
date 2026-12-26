"""Puts the steps together: prepare -> ask_model <-> run_tools, then check_answer, which may ask
the model once more, then finish."""

from uuid import UUID

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from gearpc_agent.graph.nodes import (
    after_check,
    after_model,
    ask_model,
    check_answer,
    finish,
    prepare,
    run_tools,
)
from gearpc_agent.graph.state import AgentState, TurnContext

type AgentGraph = CompiledStateGraph[AgentState, TurnContext, AgentState, AgentState]


def build_graph(checkpointer: BaseCheckpointSaver[str]) -> AgentGraph:
    """Run it with `thread_config`, so each conversation has its own state."""
    graph = StateGraph(AgentState, context_schema=TurnContext)
    graph.add_node("prepare", prepare)
    graph.add_node("ask_model", ask_model)
    graph.add_node("run_tools", run_tools)
    graph.add_node("check_answer", check_answer)
    graph.add_node("finish", finish)
    graph.add_edge(START, "prepare")
    graph.add_edge("prepare", "ask_model")
    graph.add_conditional_edges("ask_model", after_model)
    graph.add_edge("run_tools", "ask_model")
    graph.add_conditional_edges("check_answer", after_check)
    graph.add_edge("finish", END)
    return graph.compile(checkpointer=checkpointer)


def thread_config(conversation_id: UUID) -> RunnableConfig:
    return {"configurable": {"thread_id": str(conversation_id)}}
