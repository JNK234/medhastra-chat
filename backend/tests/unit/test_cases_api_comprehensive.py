"""Functional tests for the cases API using real service dependencies."""

import pytest
from uuid import uuid4

from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_cases_returns_paginated_payload(async_test_client: AsyncClient, auth_headers: dict[str, str]) -> None:
    response = await async_test_client.get("/api/v1/cases/", headers=auth_headers)
    assert response.status_code == 200

    payload = response.json()
    assert payload["page"] == 1
    assert payload["limit"] >= 1
    assert isinstance(payload["items"], list)
    assert payload["total"] >= len(payload["items"])

    first_case = payload["items"][0]
    for key in ["id", "title", "specialty_name", "difficulty_level", "estimated_duration_minutes"]:
        assert key in first_case


@pytest.mark.asyncio
async def test_get_case_details_round_trip(async_test_client: AsyncClient, auth_headers: dict[str, str]) -> None:
    list_response = await async_test_client.get("/api/v1/cases/", headers=auth_headers)
    list_response.raise_for_status()
    case_id = list_response.json()["items"][0]["id"]

    detail_response = await async_test_client.get(f"/api/v1/cases/{case_id}", headers=auth_headers)
    assert detail_response.status_code == 200

    detail_payload = detail_response.json()
    assert detail_payload["id"] == case_id
    assert detail_payload["title"]
    assert detail_payload["difficulty_level"] in {"beginner", "intermediate", "advanced"}


@pytest.mark.asyncio
async def test_get_case_scenarios_structure(async_test_client: AsyncClient, auth_headers: dict[str, str]) -> None:
    case_id = uuid4()
    response = await async_test_client.get(f"/api/v1/cases/{case_id}/scenarios", headers=auth_headers)
    assert response.status_code == 200

    scenarios = response.json()
    assert isinstance(scenarios, list)
    assert len(scenarios) > 0
    first = scenarios[0]
    for key in ["phase", "scenario_text", "expected_responses", "hints"]:
        assert key in first


@pytest.mark.asyncio
@pytest.mark.integration
async def test_recommended_cases_include_llm_reason(async_test_client: AsyncClient, auth_headers: dict[str, str]) -> None:
    response = await async_test_client.get("/api/v1/cases/recommended", headers=auth_headers)
    assert response.status_code == 200

    recommendations = response.json()
    assert isinstance(recommendations, list)
    assert len(recommendations) > 0

    for rec in recommendations:
        assert rec["title"]
        reason = rec["recommendation_reason"]
        assert isinstance(reason, str)
        # Ensure the LLM (or fallback) produced substantive guidance.
        assert len(reason.strip()) >= 20
