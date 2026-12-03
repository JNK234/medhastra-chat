# ABOUTME: Comprehensive unit tests for SessionService - implements test analysis report specifications
# ABOUTME: Tests create_session, get_session, and update_session with all scenarios and edge cases

"""
Test module for SessionService core business logic.

Focus: create_session/get_session happy paths and failure handling using mocked Supabase client.
"""

import pytest
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import Mock, patch
from uuid import UUID, uuid4

from src.agents.state_schema import TrainingPhase
from src.models.training_session import TrainingSession
from src.schemas.errors import SessionStateException
from src.services.session_service import SessionService


def _build_query(result=None, *, side_effect=None):
    """Create a synchronous Supabase-style query mock."""
    query = Mock()
    query.select.return_value = query
    query.insert.return_value = query
    query.update.return_value = query
    query.delete.return_value = query
    query.eq.return_value = query
    query.filter.return_value = query
    query.order.return_value = query
    query.limit.return_value = query
    if side_effect is not None:
        query.execute.side_effect = side_effect
    else:
        query.execute.return_value = result
    return query

def make_result(data, error=None):
    return SimpleNamespace(data=data, error=error)


@pytest.mark.unit
class TestSessionService:
    """Unit coverage for SessionService interactions with Supabase client."""

    @pytest.fixture
    def session_service(self) -> SessionService:
        return SessionService()

    @pytest.fixture
    def valid_session_config(self):
        return {
            "session_type": "diagnosis",
            "difficulty": "intermediate",
            "time_limit": 3600,
        }

    @pytest.mark.asyncio
    async def test_create_session_success(
        self, session_service, mock_supabase_service_client, sample_case_data, valid_session_config
    ):
        student_id = uuid4()
        case_id = UUID(sample_case_data["id"])

        case_query = _build_query(make_result([sample_case_data]))
        active_query = _build_query(make_result([]))
        insert_query = _build_query(make_result([{"id": str(uuid4())}]))

        mock_supabase_service_client.from_.side_effect = [case_query, active_query, insert_query]

        result = await session_service.create_session(student_id, case_id, valid_session_config)

        assert isinstance(result, TrainingSession)
        assert result.student_id == student_id
        assert result.case_id == case_id
        assert result.current_phase == TrainingPhase.HISTORY
        assert not result.is_completed
        case_query.execute.assert_called_once()
        active_query.execute.assert_called_once()
        insert_query.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_session_case_not_found(self, session_service, mock_supabase_service_client):
        student_id = uuid4()
        case_id = uuid4()
        config = {"session_type": "practice"}

        case_query = _build_query(make_result([]))
        mock_supabase_service_client.from_.return_value = case_query

        with pytest.raises(ValueError, match="Case not found"):
            await session_service.create_session(student_id, case_id, config)

    @pytest.mark.asyncio
    async def test_create_session_active_session_exists(
        self, session_service, mock_supabase_service_client, sample_case_data, valid_session_config
    ):
        student_id = uuid4()
        case_id = UUID(sample_case_data["id"])
        existing_session_id = uuid4()

        case_query = _build_query(make_result([sample_case_data]))
        active_query = _build_query(make_result([{
                "id": str(existing_session_id),
                "student_id": str(student_id),
                "case_id": str(case_id),
                "is_completed": False,
            }]))

        mock_supabase_service_client.from_.side_effect = [case_query, active_query]

        with pytest.raises(SessionStateException) as exc_info:
            await session_service.create_session(student_id, case_id, valid_session_config)

        error_model = exc_info.value.model
        assert error_model.error_code == "ACTIVE_SESSION_EXISTS"
        assert error_model.session_id == existing_session_id

    @pytest.mark.asyncio
    async def test_create_session_database_failure(
        self, session_service, mock_supabase_service_client, sample_case_data, valid_session_config
    ):
        student_id = uuid4()
        case_id = UUID(sample_case_data["id"])

        case_query = _build_query(make_result([sample_case_data]))
        active_query = _build_query(make_result([]))
        insert_query = _build_query(make_result([], error="Insert failed"))

        mock_supabase_service_client.from_.side_effect = [case_query, active_query, insert_query]

        with pytest.raises(SessionStateException) as exc_info:
            await session_service.create_session(student_id, case_id, valid_session_config)

        assert exc_info.value.model.error_code == "SESSION_CREATION_FAILED"

    @pytest.mark.asyncio
    async def test_create_session_unexpected_error(
        self, session_service, mock_supabase_service_client
    ):
        student_id = uuid4()
        case_id = uuid4()
        config = {"session_type": "practice"}

        case_query = _build_query(make_result([]), side_effect=Exception("Database connection failed"))
        mock_supabase_service_client.from_.return_value = case_query

        with pytest.raises(SessionStateException) as exc_info:
            await session_service.create_session(student_id, case_id, config)

        assert exc_info.value.model.error_code == "SESSION_CREATION_ERROR"

    @pytest.mark.asyncio
    async def test_create_session_invalid_uuid_format(self, session_service):
        config = {"session_type": "practice"}
        with pytest.raises((ValueError, TypeError)):
            await session_service.create_session("not-a-uuid", uuid4(), config)

    @pytest.mark.asyncio
    async def test_get_session_success(
        self, session_service, mock_supabase_service_client, sample_session_data
    ):
        session_id = UUID(sample_session_data["id"])
        session_result = _build_query(make_result([sample_session_data]))
        mock_supabase_service_client.from_.return_value = session_result

        result = await session_service.get_session(session_id)

        assert isinstance(result, TrainingSession)
        assert result.id == session_id
        session_result.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_session_not_found(self, session_service, mock_supabase_service_client):
        session_id = uuid4()
        query = _build_query(make_result([]))
        mock_supabase_service_client.from_.return_value = query

        with pytest.raises(ValueError, match="Session not found"):
            await session_service.get_session(session_id)

        query.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_session_initializes_agent_orchestrator(
        self, session_service, mock_supabase_service_client, sample_case_data, valid_session_config
    ):
        student_id = uuid4()
        case_id = UUID(sample_case_data["id"])

        case_query = _build_query(make_result([sample_case_data]))
        active_query = _build_query(make_result([]))
        insert_query = _build_query(make_result([{"id": str(uuid4())}]))

        mock_supabase_service_client.from_.side_effect = [case_query, active_query, insert_query]

        with patch("src.services.session_service.AgentOrchestrator") as orchestrator_mock:
            orchestrator_instance = Mock()
            orchestrator_mock.return_value = orchestrator_instance

            await session_service.create_session(student_id, case_id, valid_session_config)

            orchestrator_mock.assert_called_once()
            args, kwargs = orchestrator_mock.call_args
            assert kwargs.get("session_id") is not None
            assert kwargs.get("case_data") == sample_case_data
