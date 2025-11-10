
import logging
from typing import Dict, Any
from tools.shell_run import shell_run

logger = logging.getLogger(__name__)


async def npm_run(
    script: str,
    workdir: str = "/workspace",
    timeout: int = 120
) -> Dict[str, Any]:
    """
    Execute npm script in sandbox
    
    Args:
        script: npm script to run (e.g., "install", "build", "test")
        workdir: Working directory
        timeout: Timeout in seconds
        
    Returns:
        Dict with stdout, stderr, returncode
    """
    logger.info(f"[NPM_RUN] Running npm {script}")
    
    command = f"npm {script}"
    result = await shell_run(
        command=command,
        workdir=workdir,
        timeout=timeout,
        require_approval=False  # npm commands typically don't need approval
    )
    
    return result
