
import logging
from typing import Dict, Any
import os
from router import get_llm_completion

logger = logging.getLogger(__name__)


async def coder_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Coder Agent: Writes code based on current step
    """
    current_idx = state["current_step"]
    
    if current_idx >= len(state["plan"]):
        state["status"] = "completed"
        state["result"] = "All steps completed"
        return state
    
    current_step = state["plan"][current_idx]
    logger.info(f"[CODER] Processing step {current_idx + 1}: {current_step['description']}")
    
    prompt = f"""You are a coding agent. Implement the following step:

Step: {current_step['description']}

Original Task: {state['task']}
Context: {state.get('context', {})}

Write clean, working code. If this step requires creating a file, format your response as:
FILE: <filename>
```
<code content>
```

If no file is needed, just provide the implementation details."""

    try:
        response = await get_llm_completion(prompt, model_type="coder")
        
        # Check if response contains a file
        code_artifact = {
            "step": current_idx,
            "description": current_step['description'],
            "code": response,
            "filename": None
        }
        
        # Parse FILE: format
        if "FILE:" in response:
            lines = response.split('\n')
            for i, line in enumerate(lines):
                if line.startswith("FILE:"):
                    filename = line.replace("FILE:", "").strip()
                    code_artifact["filename"] = filename
                    
                    # Extract code block
                    code_start = response.find("```", i)
                    if code_start != -1:
                        code_end = response.find("```", code_start + 3)
                        if code_end != -1:
                            code_content = response[code_start + 3:code_end].strip()
                            # Remove language identifier if present
                            if '\n' in code_content:
                                first_line = code_content.split('\n')[0]
                                if first_line.strip() and not ' ' in first_line.strip():
                                    code_content = '\n'.join(code_content.split('\n')[1:])
                            code_artifact["code"] = code_content
                            
                            # Write file to workspace
                            workspace = "/workspace"
                            os.makedirs(workspace, exist_ok=True)
                            filepath = os.path.join(workspace, filename)
                            
                            # Create parent directories if needed
                            os.makedirs(os.path.dirname(filepath), exist_ok=True)
                            
                            with open(filepath, 'w') as f:
                                f.write(code_content)
                            
                            logger.info(f"[CODER] Wrote file: {filepath}")
                            code_artifact["filepath"] = filepath
                    break
        
        state["code_generated"].append(code_artifact)
        state["plan"][current_idx]["status"] = "completed"
        state["current_step"] += 1
        state["messages"].append(f"Step {current_idx + 1} completed: {current_step['description']}")
        
        logger.info(f"[CODER] Step {current_idx + 1} completed")
        
        return state
        
    except Exception as e:
        logger.error(f"[CODER] Error: {str(e)}", exc_info=True)
        state["messages"].append(f"Coding error on step {current_idx + 1}: {str(e)}")
        state["current_step"] += 1  # Skip failed step
        return state
