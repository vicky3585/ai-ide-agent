
import logging
from typing import Dict, Any, Optional
import os
import difflib
from router import get_llm_completion

logger = logging.getLogger(__name__)


async def propose_patch(
    file_path: str,
    error_message: str,
    test_output: str,
    workdir: str = "/workspace",
    context: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Propose a patch to fix failing tests using LLM
    
    Args:
        file_path: Path to the file that needs fixing
        error_message: Error message from test failure
        test_output: Full test output
        workdir: Working directory
        context: Additional context
        
    Returns:
        Dict with proposed patch (unified diff format)
    """
    logger.info(f"[PROPOSE_PATCH] Analyzing failure for: {file_path}")
    
    try:
        # Read the current file
        full_path = os.path.join(workdir, file_path) if not file_path.startswith('/') else file_path
        
        if not os.path.exists(full_path):
            return {
                "success": False,
                "error": f"File not found: {full_path}",
                "patch": None
            }
        
        with open(full_path, 'r') as f:
            original_content = f.read()
        
        # Generate fix using LLM
        prompt = f"""You are a code fixing agent. Analyze the test failure and propose a minimal patch.

File: {file_path}
Original Code:
```
{original_content}
```

Test Failure:
{error_message}

Full Test Output:
{test_output}

Context: {context or {}}

Instructions:
1. Identify the root cause of the test failure
2. Propose a MINIMAL fix (only change what's necessary)
3. Provide the COMPLETE FIXED VERSION of the code
4. Do NOT include explanations, ONLY the fixed code

Output the complete fixed code:
```
<fixed code here>
```
"""

        response = await get_llm_completion(
            prompt,
            model_type="coder",
            temperature=0.2,
            max_tokens=3000
        )
        
        # Extract fixed code from response
        fixed_content = response
        if "```" in response:
            start_idx = response.find("```")
            end_idx = response.rfind("```")
            if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
                fixed_content = response[start_idx + 3:end_idx].strip()
                # Remove language identifier
                if '\n' in fixed_content:
                    first_line = fixed_content.split('\n')[0]
                    if first_line.strip() and not ' ' in first_line.strip():
                        fixed_content = '\n'.join(fixed_content.split('\n')[1:])
        
        # Generate unified diff
        original_lines = original_content.splitlines(keepends=True)
        fixed_lines = fixed_content.splitlines(keepends=True)
        
        diff = list(difflib.unified_diff(
            original_lines,
            fixed_lines,
            fromfile=f"a/{file_path}",
            tofile=f"b/{file_path}",
            lineterm=''
        ))
        
        patch_str = ''.join(diff)
        
        logger.info(f"[PROPOSE_PATCH] Generated patch ({len(diff)} lines)")
        
        return {
            "success": True,
            "patch": patch_str,
            "original_content": original_content,
            "fixed_content": fixed_content,
            "file_path": file_path,
            "diff_lines": len(diff)
        }
        
    except Exception as e:
        logger.error(f"[PROPOSE_PATCH] Error: {str(e)}", exc_info=True)
        return {
            "success": False,
            "error": str(e),
            "patch": None
        }


async def apply_patch(
    file_path: str,
    fixed_content: str,
    workdir: str = "/workspace",
    require_approval: bool = True,
    approved: bool = False
) -> Dict[str, Any]:
    """
    Apply a patch to fix a file
    
    Args:
        file_path: Path to the file to fix
        fixed_content: The fixed content to write
        workdir: Working directory
        require_approval: Whether approval is required
        approved: Whether the patch has been approved
        
    Returns:
        Dict with success status and details
    """
    logger.info(f"[APPLY_PATCH] Applying patch to: {file_path}")
    
    if require_approval and not approved:
        logger.warning(f"[APPLY_PATCH] Patch requires approval, waiting...")
        return {
            "success": False,
            "pending_approval": True,
            "message": "Patch requires user approval",
            "file_path": file_path
        }
    
    try:
        # Write the fixed content
        full_path = os.path.join(workdir, file_path) if not file_path.startswith('/') else file_path
        
        # Backup original
        backup_path = full_path + ".backup"
        if os.path.exists(full_path):
            with open(full_path, 'r') as f:
                original = f.read()
            with open(backup_path, 'w') as f:
                f.write(original)
        
        # Apply fix
        with open(full_path, 'w') as f:
            f.write(fixed_content)
        
        logger.info(f"[APPLY_PATCH] Patch applied successfully, backup at {backup_path}")
        
        return {
            "success": True,
            "file_path": file_path,
            "backup_path": backup_path,
            "message": "Patch applied successfully"
        }
        
    except Exception as e:
        logger.error(f"[APPLY_PATCH] Error: {str(e)}", exc_info=True)
        return {
            "success": False,
            "error": str(e),
            "message": f"Failed to apply patch: {str(e)}"
        }
