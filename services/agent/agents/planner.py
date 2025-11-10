
import logging
from typing import Dict, Any
from router import get_llm_completion

logger = logging.getLogger(__name__)


async def planner_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Planner Agent: Breaks down task into executable steps
    """
    logger.info(f"[PLANNER] Processing task: {state['task']}")
    
    prompt = f"""You are a planning agent. Break down the following task into clear, executable steps.

Task: {state['task']}

Context: {state.get('context', {})}

Provide a plan as a numbered list of steps. Each step should be specific and actionable.
Format your response as:
1. Step one description
2. Step two description
...

Keep it concise and focused."""

    try:
        response = await get_llm_completion(prompt, model_type="planner")
        
        # Parse steps from response
        steps = []
        for line in response.strip().split('\n'):
            line = line.strip()
            if line and (line[0].isdigit() or line.startswith('-')):
                # Remove numbering
                step_text = line.split('.', 1)[-1].strip() if '.' in line else line.lstrip('- ').strip()
                if step_text:
                    steps.append({
                        "description": step_text,
                        "status": "pending"
                    })
        
        if not steps:
            steps = [{"description": state['task'], "status": "pending"}]
        
        logger.info(f"[PLANNER] Generated {len(steps)} steps")
        
        state["plan"] = steps
        state["current_step"] = 0
        state["messages"].append(f"Plan created with {len(steps)} steps")
        
        return state
        
    except Exception as e:
        logger.error(f"[PLANNER] Error: {str(e)}", exc_info=True)
        state["plan"] = [{"description": state['task'], "status": "pending"}]
        state["current_step"] = 0
        state["messages"].append(f"Planning error, using simple plan: {str(e)}")
        return state
