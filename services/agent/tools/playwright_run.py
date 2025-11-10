
import logging
from typing import Dict, Any, Optional
from tools.shell_run import shell_run

logger = logging.getLogger(__name__)


async def playwright_run(
    test_file: str,
    workdir: str = "/workspace",
    timeout: int = 120,
    headless: bool = True
) -> Dict[str, Any]:
    """
    Execute Playwright test in sandbox
    
    Args:
        test_file: Path to Playwright test file
        workdir: Working directory
        timeout: Timeout in seconds
        headless: Run in headless mode
        
    Returns:
        Dict with stdout, stderr, returncode
    """
    logger.info(f"[PLAYWRIGHT_RUN] Running Playwright test: {test_file}")
    
    # Playwright command
    command = f"playwright test {test_file}"
    if headless:
        command += " --headed=false"
    
    result = await shell_run(
        command=command,
        workdir=workdir,
        timeout=timeout,
        require_approval=False
    )
    
    return result
