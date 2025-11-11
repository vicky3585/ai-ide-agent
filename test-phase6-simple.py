#!/usr/bin/env python3
"""
Simple test for Phase 6 implementation (no execution required)
"""

import ast
import os

def check_tool_implementation(filepath, required_functions):
    """Check if a tool file has required functions"""
    if not os.path.exists(filepath):
        return False, f"File not found: {filepath}"
    
    with open(filepath, 'r') as f:
        tree = ast.parse(f.read())
    
    functions = [node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]
    
    missing = [func for func in required_functions if func not in functions]
    if missing:
        return False, f"Missing functions: {missing}"
    
    return True, "All functions present"

def main():
    print("\n" + "="*60)
    print("PHASE 6 - SIMPLE VERIFICATION")
    print("="*60)
    
    tests = [
        ("generate_tests.py", 
         "/home/ubuntu/web-ide-agent/services/agent/tools/generate_tests.py",
         ["generate_tests"]),
        ("apply_patch.py",
         "/home/ubuntu/web-ide-agent/services/agent/tools/apply_patch.py",
         ["propose_patch", "apply_patch"]),
        ("auto_fixer.py",
         "/home/ubuntu/web-ide-agent/services/agent/agents/auto_fixer.py",
         ["auto_fixer_node"]),
    ]
    
    all_passed = True
    for name, path, funcs in tests:
        success, message = check_tool_implementation(path, funcs)
        status = "✅" if success else "❌"
        print(f"\n{status} {name}: {message}")
        if not success:
            all_passed = False
    
    print("\n" + "="*60)
    if all_passed:
        print("✅ ALL PHASE 6 COMPONENTS VERIFIED")
    else:
        print("❌ SOME COMPONENTS FAILED VERIFICATION")
    print("="*60)
    
    return 0 if all_passed else 1

if __name__ == "__main__":
    import sys
    sys.exit(main())
