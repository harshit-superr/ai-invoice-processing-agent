from langgraph.graph import StateGraph, END
from agent.state import AgentState
from agent.nodes.parse import node_parse
from agent.nodes.extract import node_extract
from agent.nodes.match import node_match
from agent.nodes.validate import node_validate
from agent.nodes.decide import node_decide


def should_continue_after_extract(state: AgentState) -> str:
    """Skip straight to decide if extraction completely failed."""
    if not state.get("extracted_fields") or state.get("extraction_confidence", 0) == 0:
        return "decide"
    return "match"


def build_graph():
    graph = StateGraph(AgentState)

    # Register nodes
    graph.add_node("parse",    node_parse)
    graph.add_node("extract",  node_extract)
    graph.add_node("match",    node_match)
    graph.add_node("validate", node_validate)
    graph.add_node("decide",   node_decide)

    # Entry point
    graph.set_entry_point("parse")

    # Edges
    graph.add_edge("parse", "extract")

    graph.add_conditional_edges(
        "extract",
        should_continue_after_extract,
        {
            "match":  "match",
            "decide": "decide",
        }
    )

    graph.add_edge("match",    "validate")
    graph.add_edge("validate", "decide")
    graph.add_edge("decide",   END)

    return graph.compile()


# Compiled once on import
ap_agent = build_graph()