
from typing import TypedDict, List, Optional, Annotated
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
import logging

from agents.planner import planner_node
from agents.coder import coder_node
from agents.tester import tester_node

logger = logging.getLogger(__name__)


class AgentState(TypedDict):
    """State shared across all agents"""
    task: str
    user_id: int
    context: dict
    require_approval: bool
    plan: List[dict]
    current_step: int
    code_generated: List[dict]
    test_results: List[dict]
    status: str
    messages: List[str]
    result: Optional[str]
    approval_pending: Optional[bool]


def should_continue(state: AgentState) -> str:
    """Decide next node based on state"""
    if state.get("approval_pending"):
        return "wait_approval"
    
    if state["current_step"] < len(state["plan"]):
        return "coder"
    else:
        return "end"


def create_agent_graph():
    """Create the LangGraph workflow"""
    
    # Create graph
    workflow = StateGraph(AgentState)
    
    # Add nodes
    workflow.add_node("planner", planner_node)
    workflow.add_node("coder", coder_node)
    workflow.add_node("tester", tester_node)
    
    # Define edges
    workflow.set_entry_point("planner")
    
    workflow.add_edge("planner", "coder")
    
    workflow.add_conditional_edges(
        "coder",
        lambda state: "tester" if state.get("code_generated") else "end",
        {
            "tester": "tester",
            "end": END
        }
    )
    
    workflow.add_conditional_edges(
        "tester",
        should_continue,
        {
            "coder": "coder",
            "end": END,
            "wait_approval": "coder"  # For simplicity, continue after approval
        }
    )
    
    # Add memory checkpointer
    memory = MemorySaver()
    
    # Compile graph
    app = workflow.compile(checkpointer=memory)
    
    return app
