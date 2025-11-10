
import logging
import subprocess
from typing import Dict, Any, Optional
import asyncio

logger = logging.getLogger(__name__)


async def shell_run(
    command: str,
    workdir: str = "/workspace",
    timeout: int = 30,
    require_approval: bool = True
) -> Dict[str, Any]:
    """
    Execute shell command in sandbox container
    
    Args:
        command: Shell command to execute
        workdir: Working directory
        timeout: Timeout in seconds
        require_approval: Whether human approval is required
        
    Returns:
        Dict with stdout, stderr, returncode
    """
    logger.info(f"[SHELL_RUN] Executing: {command}")
    
    if require_approval:
        logger.warning(f"[SHELL_RUN] Command requires approval (not implemented in demo)")
        # In production, this would wait for human approval via checkpoint
    
    try:
        # Run command in sandbox via docker exec
        # For demo purposes, we'll run locally with restrictions
        # In production, use: docker exec sandbox <command>
        
        result = await asyncio.create_subprocess_shell(
            command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=workdir,
            # Security: run with limited environment
            env={"PATH": "/usr/local/bin:/usr/bin:/bin"}
        )
        
        try:
            stdout, stderr = await asyncio.wait_for(
                result.communicate(),
                timeout=timeout
            )
            
            return {
                "stdout": stdout.decode('utf-8', errors='replace'),
                "stderr": stderr.decode('utf-8', errors='replace'),
                "returncode": result.returncode,
                "success": result.returncode == 0
            }
        except asyncio.TimeoutError:
            result.kill()
            await result.wait()
            return {
                "stdout": "",
                "stderr": f"Command timed out after {timeout} seconds",
                "returncode": -1,
                "success": False
            }
            
    except Exception as e:
        logger.error(f"[SHELL_RUN] Error: {str(e)}", exc_info=True)
        return {
            "stdout": "",
            "stderr": str(e),
            "returncode": -1,
            "success": False
        }
