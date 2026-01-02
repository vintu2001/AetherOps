"""
Test suite for API endpoints
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_root_endpoint():
    """Test root endpoint"""
    response = client.get("/")
    assert response.status_code == 200
    assert "name" in response.json()


def test_health_check():
    """Test health check endpoint"""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


@pytest.mark.asyncio
async def test_execute_request_dry_run():
    """Test execution request in dry run mode"""
    response = client.post(
        "/api/v1/execute",
        json={
            "request": "Scale the web-tier to 5 instances",
            "dry_run": True
        }
    )
    assert response.status_code == 200
    assert "job_id" in response.json()
