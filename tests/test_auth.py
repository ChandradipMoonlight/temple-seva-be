"""Authentication tests"""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_user(client: AsyncClient):
    """Test user registration"""
    response = await client.post(
        "/api/auth/register",
        json={
            "email": "test@example.com",
            "password": "testpassword123",
            "role": "admin",
            "organization_id": 1,
        },
    )
    assert response.status_code == 201
    assert "email" in response.json()


@pytest.mark.asyncio
async def test_login(client: AsyncClient):
    """Test user login"""
    # First register
    await client.post(
        "/api/auth/register",
        json={
            "email": "test@example.com",
            "password": "testpassword123",
            "role": "admin",
            "organization_id": 1,
        },
    )

    # Then login
    response = await client.post(
        "/api/auth/login",
        data={
            "username": "test@example.com",
            "password": "testpassword123",
        },
    )
    assert response.status_code == 200
    assert "access_token" in response.json()
