
import logging
from typing import Dict, Any
from tools import generate_tests, playwright_run, pytest_run, propose_patch, apply_patch

logger = logging.getLogger(__name__)


async def auto_fixer_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Auto-Fixer Agent: Implements self-testing loop with auto-fix
    
    Flow:
    1. Generate tests for the code
    2. Run tests
    3. If tests fail, propose a patch
    4. Apply patch (with approval if required)
    5. Re-run tests
    6. Repeat until tests pass or max iterations
    """
    logger.info("[AUTO_FIXER] Starting self-testing loop")
    
    max_iterations = state.get("max_fix_iterations", 3)
    current_iteration = state.get("current_fix_iteration", 0)
    
    # Get the last generated code
    if not state.get("code_generated"):
        logger.info("[AUTO_FIXER] No code to test, skipping")
        state["auto_fix_complete"] = True
        return state
    
    last_code = state["code_generated"][-1]
    code_file = last_code.get("filename")
    
    if not code_file:
        logger.info("[AUTO_FIXER] No filename in last code, skipping auto-fix")
        state["auto_fix_complete"] = True
        return state
    
    # Initialize auto-fix state if first iteration
    if "auto_fix_state" not in state:
        state["auto_fix_state"] = {
            "code_file": code_file,
            "test_file": None,
            "tests_passed": False,
            "iterations": [],
            "current_iteration": 0
        }
    
    auto_fix = state["auto_fix_state"]
    iteration_num = auto_fix["current_iteration"]
    
    if iteration_num >= max_iterations:
        logger.warning(f"[AUTO_FIXER] Max iterations ({max_iterations}) reached")
        state["messages"].append(f"Auto-fix stopped after {max_iterations} iterations")
        state["auto_fix_complete"] = True
        return state
    
    iteration_data = {
        "iteration": iteration_num + 1,
        "steps": []
    }
    
    try:
        # Step 1: Generate tests (only on first iteration)
        if iteration_num == 0:
            logger.info("[AUTO_FIXER] Step 1: Generating tests")
            state["messages"].append(f"Generating tests for {code_file}")
            
            # Determine test type based on file extension
            if code_file.endswith(('.html', '.ts', '.tsx')):
                test_type = "playwright"
            elif code_file.endswith('.py'):
                test_type = "pytest"
            else:
                test_type = "jest"
            
            test_result = await generate_tests(
                code_file=code_file,
                test_type=test_type,
                workdir="/workspace",
                context={"task": state.get("task"), "step": last_code.get("description")}
            )
            
            if not test_result.get("success"):
                error = test_result.get("error", "Unknown error")
                logger.error(f"[AUTO_FIXER] Test generation failed: {error}")
                state["messages"].append(f"Failed to generate tests: {error}")
                state["auto_fix_complete"] = True
                return state
            
            auto_fix["test_file"] = test_result["test_file"]
            auto_fix["test_type"] = test_result["test_type"]
            iteration_data["steps"].append({
                "step": "generate_tests",
                "success": True,
                "test_file": test_result["test_file"]
            })
            state["messages"].append(f"Generated test file: {test_result['test_file']}")
        
        # Step 2: Run tests
        logger.info(f"[AUTO_FIXER] Step 2: Running tests (iteration {iteration_num + 1})")
        state["messages"].append(f"Running tests (attempt {iteration_num + 1})")
        
        test_file = auto_fix["test_file"]
        test_type = auto_fix.get("test_type", "playwright")
        
        if test_type == "playwright":
            run_result = await playwright_run(
                test_file=test_file,
                workdir="/workspace",
                timeout=60
            )
        else:  # pytest
            run_result = await pytest_run(
                test_file=test_file,
                workdir="/workspace",
                timeout=60
            )
        
        test_passed = run_result.get("success", False)
        iteration_data["steps"].append({
            "step": "run_tests",
            "success": test_passed,
            "output": run_result.get("stdout", ""),
            "errors": run_result.get("stderr", "")
        })
        
        if test_passed:
            logger.info("[AUTO_FIXER] ✅ Tests PASSED!")
            state["messages"].append("✅ All tests passed!")
            auto_fix["tests_passed"] = True
            auto_fix["iterations"].append(iteration_data)
            state["auto_fix_complete"] = True
            state["test_results"].append({
                "auto_fix": True,
                "passed": True,
                "iterations": iteration_num + 1
            })
            return state
        
        # Tests failed - need to fix
        logger.warning("[AUTO_FIXER] ❌ Tests FAILED, proposing fix")
        state["messages"].append(f"❌ Tests failed (attempt {iteration_num + 1})")
        
        # Step 3: Propose patch
        logger.info("[AUTO_FIXER] Step 3: Proposing patch")
        
        error_output = run_result.get("stderr", "") or run_result.get("stdout", "")
        
        patch_result = await propose_patch(
            file_path=code_file,
            error_message=error_output[:1000],  # Limit error message size
            test_output=error_output[:2000],
            workdir="/workspace",
            context={"iteration": iteration_num + 1, "task": state.get("task")}
        )
        
        if not patch_result.get("success"):
            error = patch_result.get("error", "Unknown error")
            logger.error(f"[AUTO_FIXER] Patch generation failed: {error}")
            state["messages"].append(f"Failed to generate patch: {error}")
            auto_fix["iterations"].append(iteration_data)
            state["auto_fix_complete"] = True
            return state
        
        patch_str = patch_result.get("patch", "")
        fixed_content = patch_result.get("fixed_content", "")
        
        iteration_data["steps"].append({
            "step": "propose_patch",
            "success": True,
            "patch": patch_str,
            "diff_lines": patch_result.get("diff_lines", 0)
        })
        
        state["messages"].append(f"Proposed patch with {patch_result.get('diff_lines', 0)} changes")
        
        # Store patch for approval
        if state.get("require_approval"):
            state["pending_patch"] = {
                "file_path": code_file,
                "patch": patch_str,
                "fixed_content": fixed_content,
                "iteration": iteration_num + 1
            }
            state["approval_pending"] = True
            state["messages"].append("⏸️  Patch requires approval")
            auto_fix["iterations"].append(iteration_data)
            return state
        
        # Step 4: Apply patch (auto-approved in demo mode)
        logger.info("[AUTO_FIXER] Step 4: Applying patch")
        
        apply_result = await apply_patch(
            file_path=code_file,
            fixed_content=fixed_content,
            workdir="/workspace",
            require_approval=False,  # Auto-apply in demo
            approved=True
        )
        
        if not apply_result.get("success"):
            error = apply_result.get("error", "Unknown error")
            logger.error(f"[AUTO_FIXER] Patch application failed: {error}")
            state["messages"].append(f"Failed to apply patch: {error}")
            auto_fix["iterations"].append(iteration_data)
            state["auto_fix_complete"] = True
            return state
        
        iteration_data["steps"].append({
            "step": "apply_patch",
            "success": True,
            "backup": apply_result.get("backup_path")
        })
        
        state["messages"].append(f"✓ Applied patch to {code_file}")
        
        # Increment iteration counter and continue loop
        auto_fix["current_iteration"] += 1
        auto_fix["iterations"].append(iteration_data)
        
        # Clear approval flag for next iteration
        state["approval_pending"] = False
        
        logger.info(f"[AUTO_FIXER] Iteration {iteration_num + 1} complete, continuing...")
        
    except Exception as e:
        logger.error(f"[AUTO_FIXER] Error: {str(e)}", exc_info=True)
        state["messages"].append(f"Auto-fix error: {str(e)}")
        state["auto_fix_complete"] = True
    
    return state
