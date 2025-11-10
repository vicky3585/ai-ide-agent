
# Agent Tools Specification

This document defines the tools available to the AI agent for code execution and testing.

## Tool: shell_run

Execute arbitrary shell commands in the sandbox container.

**Status**: Requires human approval (configurable in policies/default.yaml)

### Input

```python
{
    "command": str,           # Shell command to execute
    "workdir": str,           # Working directory (default: /workspace)
    "timeout": int,           # Timeout in seconds (default: 30)
    "require_approval": bool  # Whether to wait for approval (default: true)
}
```

### Output

```python
{
    "stdout": str,      # Standard output
    "stderr": str,      # Standard error
    "returncode": int,  # Exit code
    "success": bool     # True if returncode == 0
}
```

### Examples

```python
# Simple command
result = await shell_run(command="echo 'Hello World'")
# Output: {"stdout": "Hello World\n", "stderr": "", "returncode": 0, "success": true}

# List files
result = await shell_run(command="ls -la", workdir="/workspace")

# Run Python script
result = await shell_run(command="python3 script.py")
```

### Security

- Runs as non-root user (sandbox:1001)
- Seccomp filtering enabled
- Resource limits: 1GB RAM, 1 CPU
- Timeout enforced
- Requires human approval by default

---

## Tool: npm_run

Execute npm scripts in the sandbox.

**Status**: No approval required

### Input

```python
{
    "script": str,    # npm script name (e.g., "install", "build", "test")
    "workdir": str,   # Working directory (default: /workspace)
    "timeout": int    # Timeout in seconds (default: 120)
}
```

### Output

```python
{
    "stdout": str,      # Standard output
    "stderr": str,      # Standard error
    "returncode": int,  # Exit code
    "success": bool     # True if returncode == 0
}
```

### Examples

```python
# Install dependencies
result = await npm_run(script="install")

# Run build
result = await npm_run(script="build")

# Run tests
result = await npm_run(script="test")

# Custom script
result = await npm_run(script="run dev")
```

---

## Tool: pytest_run

Execute Python tests using pytest in the sandbox.

**Status**: No approval required

### Input

```python
{
    "test_path": str | None,  # Path to test file/directory (None = all tests)
    "workdir": str,           # Working directory (default: /workspace)
    "timeout": int,           # Timeout in seconds (default: 60)
    "extra_args": str         # Additional pytest arguments (default: "")
}
```

### Output

```python
{
    "stdout": str,          # Standard output
    "stderr": str,          # Standard error
    "returncode": int,      # Exit code
    "success": bool,        # True if all tests passed
    "test_summary": {
        "passed": int,      # Number of passed tests
        "failed": int,      # Number of failed tests
        "errors": int,      # Number of errors
        "total": int        # Total tests run
    }
}
```

### Examples

```python
# Run all tests
result = await pytest_run()

# Run specific test file
result = await pytest_run(test_path="tests/test_api.py")

# Run with coverage
result = await pytest_run(extra_args="--cov=src")

# Run specific test function
result = await pytest_run(
    test_path="tests/test_api.py::test_login",
    extra_args="-v"
)
```

---

## Tool: playwright_run

Execute Playwright browser tests in the sandbox.

**Status**: No approval required

### Input

```python
{
    "test_file": str,   # Path to Playwright test file
    "workdir": str,     # Working directory (default: /workspace)
    "timeout": int,     # Timeout in seconds (default: 120)
    "headless": bool    # Run in headless mode (default: true)
}
```

### Output

```python
{
    "stdout": str,      # Standard output
    "stderr": str,      # Standard error
    "returncode": int,  # Exit code
    "success": bool     # True if all tests passed
}
```

### Examples

```python
# Run Playwright test
result = await playwright_run(test_file="tests/e2e/login.spec.ts")

# Run with headed browser (for debugging)
result = await playwright_run(
    test_file="tests/e2e/checkout.spec.ts",
    headless=False
)
```

---

## Tool Usage in Agent Workflow

### Planner Agent

The Planner agent does not directly use tools. It analyzes the task and creates a step-by-step plan.

### Coder Agent

The Coder agent writes code but does not execute tools directly. It generates file content and writes to `/workspace`.

### Tester Agent

The Tester agent uses tools to validate code:

```python
# Example: Testing Python code
code_artifact = state["code_generated"][-1]
if code_artifact["filename"].endswith(".py"):
    # Run the Python file
    result = await shell_run(
        command=f"python3 {code_artifact['filename']}",
        require_approval=False
    )
    
    # Or run tests if they exist
    if os.path.exists("tests"):
        test_result = await pytest_run()
```

---

## Adding New Tools

To add a new tool:

1. Create tool file in `services/agent/tools/my_tool.py`:

```python
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

async def my_tool(param1: str, param2: int) -> Dict[str, Any]:
    """
    Tool description
    
    Args:
        param1: Description
        param2: Description
        
    Returns:
        Dict with results
    """
    logger.info(f"[MY_TOOL] Executing with {param1}, {param2}")
    
    # Implementation
    result = do_something(param1, param2)
    
    return {
        "success": True,
        "result": result
    }
```

2. Add to `services/agent/tools/__init__.py`:

```python
from tools.my_tool import my_tool
__all__ = [..., "my_tool"]
```

3. Configure in `policies/default.yaml`:

```yaml
tools:
  my_tool:
    enabled: true
    require_approval: false
    timeout: 60
```

4. Use in agent code:

```python
from tools import my_tool
result = await my_tool(param1="value", param2=42)
```

---

## Tool Best Practices

1. **Always handle errors**: Wrap tool execution in try-except
2. **Use timeouts**: Prevent hanging operations
3. **Log extensively**: Use logger for debugging
4. **Return structured data**: Always return dict with consistent schema
5. **Validate inputs**: Check parameters before execution
6. **Respect approval policies**: Check `require_approval` flag

---

## Tool Security Considerations

- All tools execute in isolated sandbox container
- Tools cannot access host filesystem
- Network access is limited to bridge network
- Resource limits prevent DoS
- Dangerous operations require human approval
- All commands are logged for audit

---

**Version**: 1.0.0  
**Last Updated**: November 2025
