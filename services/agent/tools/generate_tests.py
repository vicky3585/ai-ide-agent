
import logging
from typing import Dict, Any, Optional
import os
import json
from router import get_llm_completion

logger = logging.getLogger(__name__)


async def generate_tests(
    code_file: str,
    test_type: str = "playwright",
    workdir: str = "/workspace",
    context: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Generate test file for given code using LLM
    
    Args:
        code_file: Path to the code file to test
        test_type: Type of test (playwright, pytest, jest)
        workdir: Working directory
        context: Additional context about the code
        
    Returns:
        Dict with test_file path, content, and success status
    """
    logger.info(f"[GENERATE_TESTS] Generating {test_type} tests for: {code_file}")
    
    try:
        # Read the code file
        code_path = os.path.join(workdir, code_file) if not code_file.startswith('/') else code_file
        
        if not os.path.exists(code_path):
            return {
                "success": False,
                "error": f"Code file not found: {code_path}",
                "test_file": None,
                "content": None
            }
        
        with open(code_path, 'r') as f:
            code_content = f.read()
        
        # Determine test file name based on test type
        test_file_map = {
            "playwright": f"tests/{os.path.splitext(os.path.basename(code_file))[0]}.spec.ts",
            "pytest": f"test_{os.path.splitext(os.path.basename(code_file))[0]}.py",
            "jest": f"{os.path.splitext(os.path.basename(code_file))[0]}.test.js"
        }
        test_file = test_file_map.get(test_type, f"test_{code_file}")
        
        # Generate test using LLM
        prompt = f"""You are a test generation agent. Generate {test_type} tests for the following code.

Code File: {code_file}
Code Content:
```
{code_content}
```

Context: {json.dumps(context or {}, indent=2)}

Requirements:
1. Generate comprehensive tests covering main functionality
2. Include edge cases and error scenarios
3. Make tests specific and descriptive
4. For Playwright: test UI interactions and assertions
5. For pytest: test functions and classes with various inputs
6. Include at least one test that will initially FAIL to demonstrate the auto-fix loop

Output format:
```{test_type}
<test code here>
```

Generate only the test code, no explanations."""

        response = await get_llm_completion(
            prompt,
            model_type="coder",
            temperature=0.3,
            max_tokens=2000
        )
        
        # Extract test code from response
        test_content = response
        if "```" in response:
            # Extract code block
            start_idx = response.find("```")
            end_idx = response.rfind("```")
            if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
                test_content = response[start_idx + 3:end_idx].strip()
                # Remove language identifier
                if '\n' in test_content:
                    first_line = test_content.split('\n')[0]
                    if first_line.strip() and not ' ' in first_line.strip():
                        test_content = '\n'.join(test_content.split('\n')[1:])
        
        # Write test file
        test_path = os.path.join(workdir, test_file)
        os.makedirs(os.path.dirname(test_path), exist_ok=True)
        
        with open(test_path, 'w') as f:
            f.write(test_content)
        
        logger.info(f"[GENERATE_TESTS] Generated test file: {test_path}")
        
        return {
            "success": True,
            "test_file": test_file,
            "test_path": test_path,
            "content": test_content,
            "test_type": test_type
        }
        
    except Exception as e:
        logger.error(f"[GENERATE_TESTS] Error: {str(e)}", exc_info=True)
        return {
            "success": False,
            "error": str(e),
            "test_file": None,
            "content": None
        }
