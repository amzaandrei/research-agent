"""Wire the nodes together as a LangGraph StateGraph.

Shape:

    START -> planner -> search -+-> search (loop while more to do)
                                 `-> write -> END
"""

from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from .nodes import plan_node, search_node, should_continue, write_node
from .state import ResearchState


def build_graph():
    g = StateGraph(ResearchState)
    g.add_node("planner", plan_node)
    g.add_node("search", search_node)
    g.add_node("write", write_node)
    g.add_edge(START, "planner")
    g.add_edge("planner", "search")
    g.add_conditional_edges(
        "search", should_continue, {"search": "search", "write": "write"}
    )
    g.add_edge("write", END)
    return g.compile()
