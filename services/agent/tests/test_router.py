
"""Test model router"""
import pytest
from router import ModelRouter


@pytest.mark.asyncio
async def test_model_router_initialization():
    """Test that model router initializes correctly"""
    router = ModelRouter()
    assert router is not None
    assert router.policy in ["LOCAL_FIRST", "LOCAL_ONLY", "CLOUD_ONLY"]


@pytest.mark.asyncio
async def test_router_policies():
    """Test different routing policies"""
    # This is a basic test - in real scenario you'd mock the LLM calls
    router = ModelRouter()
    assert router.policy is not None
