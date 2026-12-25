"""Puts the steps together. One step for now; tools and requirements join in Phase B."""

from uuid import UUID

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from gearpc_agent.graph.nodes import respond
from gearpc_agent.graph.state import AgentState, TurnContext

type AgentGraph = CompiledStateGraph[AgentState, TurnContext, AgentState, AgentState]


def build_graph(checkpointer: BaseCheckpointSaver[str]) -> AgentGraph:
    """Run it with `thread_config`, so each conversation has its own state."""
    graph = StateGraph(AgentState, context_schema=TurnContext)
    graph.add_node("respond", respond)
    graph.add_edge(START, "respond")
    graph.add_edge("respond", END)
    return graph.compile(checkpointer=checkpointer)


def thread_config(conversation_id: UUID) -> RunnableConfig:
    return {"configurable": {"thread_id": str(conversation_id)}}
