
from typing import TypedDict, List, Optional, Annotated
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
import logging

from agents.planner import planner_node
from agents.coder import coder_node
from agents.tester import tester_node
from agents.auto_fixer import auto_fixer_node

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
    # Auto-fix fields
    auto_fix_enabled: Optional[bool]
    auto_fix_complete: Optional[bool]
    auto_fix_state: Optional[dict]
    max_fix_iterations: Optional[int]
    pending_patch: Optional[dict]


def should_continue_after_coder(state: AgentState) -> str:
    """Decide next node after coder"""
    if state.get("code_generated") and state.get("auto_fix_enabled", True):
        return "auto_fixer"
    elif state.get("code_generated"):
        return "tester"
    else:
        return "end"


def should_continue_after_auto_fixer(state: AgentState) -> str:
    """Decide next node after auto_fixer"""
    if state.get("approval_pending"):
        return "wait_approval"
    
    if state.get("auto_fix_complete"):
        # Auto-fix done, continue with next step
        if state["current_step"] < len(state["plan"]):
            return "coder"
        else:
            return "end"
    else:
        # Continue auto-fix loop
        return "auto_fixer"


def should_continue_after_tester(state: AgentState) -> str:
    """Decide next node after tester"""
    if state.get("approval_pending"):
        return "wait_approval"
    
    if state["current_step"] < len(state["plan"]):
        return "coder"
    else:
        return "end"


def create_agent_graph():
    """Create the LangGraph workflow with auto-fix loop"""
    
    # Create graph
    workflow = StateGraph(AgentState)
    
    # Add nodes
    workflow.add_node("planner", planner_node)
    workflow.add_node("coder", coder_node)
    workflow.add_node("tester", tester_node)
    workflow.add_node("auto_fixer", auto_fixer_node)
    
    # Define edges
    workflow.set_entry_point("planner")
    
    # Planner → Coder
    workflow.add_edge("planner", "coder")
    
    # Coder → Auto-Fixer or Tester (based on auto_fix_enabled)
    workflow.add_conditional_edges(
        "coder",
        should_continue_after_coder,
        {
            "auto_fixer": "auto_fixer",
            "tester": "tester",
            "end": END
        }
    )
    
    # Auto-Fixer → Coder (next step) or Auto-Fixer (retry) or Wait
    workflow.add_conditional_edges(
        "auto_fixer",
        should_continue_after_auto_fixer,
        {
            "auto_fixer": "auto_fixer",  # Continue fix loop
            "coder": "coder",  # Move to next step
            "wait_approval": "coder",  # Wait for approval then continue
            "end": END
        }
    )
    
    # Tester → Coder (next step) or End
    workflow.add_conditional_edges(
        "tester",
        should_continue_after_tester,
        {
            "coder": "coder",
            "end": END,
            "wait_approval": "coder"
        }
    )
    
    # Add memory checkpointer for snapshots/rollback
    memory = MemorySaver()
    
    # Compile graph
    app = workflow.compile(checkpointer=memory)
    
    return app
