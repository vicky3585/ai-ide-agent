#!/usr/bin/env python3
"""
Health check script for vLLM service
Checks if the vLLM API server is ready to serve requests
"""

import sys
import httpx


def check_health():
    """Check if vLLM server is healthy"""
    try:
        # Check if server is responding
        response = httpx.get("http://localhost:8000/health", timeout=5.0)
        if response.status_code == 200:
            return True
        return False
    except Exception as e:
        print(f"Health check failed: {e}", file=sys.stderr)
        return False


def check_models():
    """Check if models endpoint is available"""
    try:
        response = httpx.get("http://localhost:8000/v1/models", timeout=5.0)
        if response.status_code == 200:
            data = response.json()
            if "data" in data and len(data["data"]) > 0:
                return True
        return False
    except Exception as e:
        print(f"Models check failed: {e}", file=sys.stderr)
        return False


if __name__ == "__main__":
    # Check both health and models endpoints
    if check_health() and check_models():
        print("✅ vLLM is healthy and ready")
        sys.exit(0)
    else:
        print("❌ vLLM is not ready", file=sys.stderr)
        sys.exit(1)
