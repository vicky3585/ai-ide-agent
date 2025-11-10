
import logging
from typing import Dict, Any
from router import get_llm_completion

logger = logging.getLogger(__name__)


async def tester_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Tester Agent: Validates code and execution
    """
    if not state["code_generated"]:
        logger.info("[TESTER] No code to test, skipping")
        return state
    
    last_code = state["code_generated"][-1]
    logger.info(f"[TESTER] Validating: {last_code.get('filename', 'code')}")
    
    prompt = f"""You are a testing agent. Review the following code:

Step: {last_code['description']}
Filename: {last_code.get('filename', 'N/A')}
Code:
{last_code['code']}

Evaluate:
1. Does it fulfill the step requirement?
2. Are there any obvious bugs or issues?
3. Is it production-ready?

Provide a brief assessment (PASS/FAIL) and reasoning."""

    try:
        response = await get_llm_completion(prompt, model_type="tester")
        
        test_result = {
            "step": last_code["step"],
            "filename": last_code.get("filename"),
            "assessment": response,
            "passed": "PASS" in response.upper()
        }
        
        state["test_results"].append(test_result)
        state["messages"].append(f"Test result: {'PASS' if test_result['passed'] else 'FAIL'}")
        
        logger.info(f"[TESTER] Assessment: {'PASS' if test_result['passed'] else 'FAIL'}")
        
        # If requiring approval and test passed, set approval pending
        if state.get("require_approval") and test_result["passed"]:
            state["approval_pending"] = True
            state["messages"].append("Approval required before proceeding")
        
        return state
        
    except Exception as e:
        logger.error(f"[TESTER] Error: {str(e)}", exc_info=True)
        state["messages"].append(f"Testing error: {str(e)}")
        return state
