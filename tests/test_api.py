"""
Tests for API Endpoints
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture
def client():
    """Create a test client for the main app."""
    return TestClient(app)


class TestHealthEndpoint:
    """Tests for the /health endpoint."""
    
    def test_health_returns_200(self, client):
        """Health endpoint should return 200 OK."""
        response = client.get("/health")
        assert response.status_code == 200
    
    def test_health_returns_healthy_status(self, client):
        """Health endpoint should return healthy status."""
        response = client.get("/health")
        assert response.json() == {"status": "healthy"}


class TestResourceEndpoint:
    """Tests for the /api/resource endpoint."""
    
    def test_resource_returns_200(self, client):
        """Resource endpoint should return 200 OK."""
        response = client.get(
            "/api/resource",
            headers={"X-API-Key": "api-test-key"}
        )
        assert response.status_code == 200
    
    def test_resource_returns_message(self, client):
        """Resource endpoint should return expected message."""
        response = client.get(
            "/api/resource",
            headers={"X-API-Key": "api-test-key-2"}
        )
        data = response.json()
        assert "message" in data
        assert "data" in data


class TestExpensiveEndpoint:
    """Tests for the /api/expensive endpoint."""
    
    def test_expensive_returns_200(self, client):
        """Expensive endpoint should return 200 OK."""
        response = client.get(
            "/api/expensive",
            headers={"X-API-Key": "expensive-test-key"}
        )
        assert response.status_code == 200
    
    def test_expensive_returns_cost(self, client):
        """Expensive endpoint should indicate high cost."""
        response = client.get(
            "/api/expensive",
            headers={"X-API-Key": "expensive-test-key-2"}
        )
        data = response.json()
        assert data["cost"] == "high"

