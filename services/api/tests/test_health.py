
"""Test health endpoint"""
import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_health_endpoint():
    """Test the health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert data["status"] == "healthy"


def test_readiness_endpoint():
    """Test the readiness check endpoint"""
    response = client.get("/health/ready")
    assert response.status_code in [200, 503]  # May be not ready in test
