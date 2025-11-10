
import logging
from typing import Dict, Any, Optional
from tools.shell_run import shell_run

logger = logging.getLogger(__name__)


async def pytest_run(
    test_path: Optional[str] = None,
    workdir: str = "/workspace",
    timeout: int = 60,
    extra_args: str = ""
) -> Dict[str, Any]:
    """
    Execute pytest in sandbox
    
    Args:
        test_path: Path to test file/directory (optional, runs all tests if None)
        workdir: Working directory
        timeout: Timeout in seconds
        extra_args: Additional pytest arguments
        
    Returns:
        Dict with stdout, stderr, returncode, test results
    """
    logger.info(f"[PYTEST_RUN] Running pytest on {test_path or 'all tests'}")
    
    command = "pytest"
    if test_path:
        command += f" {test_path}"
    if extra_args:
        command += f" {extra_args}"
    
    # Add verbose and color output
    command += " -v --color=yes"
    
    result = await shell_run(
        command=command,
        workdir=workdir,
        timeout=timeout,
        require_approval=False
    )
    
    # Parse test results from output
    stdout = result.get("stdout", "")
    
    # Simple parsing - look for pytest summary
    passed = stdout.count(" PASSED")
    failed = stdout.count(" FAILED")
    errors = stdout.count(" ERROR")
    
    result["test_summary"] = {
        "passed": passed,
        "failed": failed,
        "errors": errors,
        "total": passed + failed + errors
    }
    
    return result
