# ABOUTME: Unit tests for session management service - TDD implementation for T051
# ABOUTME: Tests create_session, get_session, update_phase, validate_phase_transition, get_session_history, calculate_session_score

import uuid
from datetime import datetime
from unittest.mock import patch
from uuid import UUID

import pytest
import pytest_asyncio

from src.agents.state_schema import TrainingPhase
from src.schemas.errors import PhaseValidationError, SessionStateError
from src.services.session_service import SessionService


class TestSessionService:
    """
    Unit tests for SessionService - TDD for T051

    CRITICAL: These tests MUST FAIL until SessionService is implemented.
    Tests the business logic for managing training sessions.
    """

    @pytest_asyncio.fixture
    async def session_service(self):
        """Create SessionService instance for testing"""
        # This will fail until service is implemented
        from src.services.session_service import SessionService

        return SessionService()

    @pytest.fixture
    def sample_student_id(self) -> UUID:
        """Sample student ID for testing"""
        return UUID("550e8400-e29b-41d4-a716-446655440001")

    @pytest.fixture
    def sample_case_id(self) -> UUID:
        """Sample case ID for testing"""
        return UUID("550e8400-e29b-41d4-a716-446655440002")

    @pytest.fixture
    def sample_session_config(self) -> dict:
        """Sample session configuration"""
        return {
            "session_type": "practice",
            "difficulty_level": "intermediate",
            "time_limit_minutes": 60,
            "hints_enabled": True,
        }

    @pytest_asyncio.fixture
    async def mock_db_session(self):
        """Mock database session"""
        with patch("src.services.session_service.supabase_client") as mock:
            yield mock

    @pytest_asyncio.fixture
    async def mock_agent_orchestrator(self):
        """Mock agent orchestrator service"""
        with patch("src.services.session_service.AgentOrchestrator") as mock:
            yield mock

    @pytest.mark.asyncio
    async def test_create_session_success(
        self,
        session_service: SessionService,
        sample_student_id: UUID,
        sample_case_id: UUID,
        sample_session_config: dict,
        mock_db_session,
        mock_agent_orchestrator,
    ):
        """Test successful session creation with valid parameters"""
        # Arrange
        mock_case_data = {
            "id": str(sample_case_id),
            "title": "Chest Pain Case",
            "specialty": "Cardiology",
            "difficulty": "intermediate",
        }
        mock_db_session.table().select().eq().execute.return_value.data = [
            mock_case_data
        ]

        # Act
        result = await session_service.create_session(
            student_id=sample_student_id,
            case_id=sample_case_id,
            config=sample_session_config,
        )

        # Assert
        assert result is not None
        assert result.student_id == sample_student_id
        assert result.case_id == sample_case_id
        assert result.current_phase == TrainingPhase.HISTORY
        assert result.is_completed is False
        assert result.started_at is not None
        assert result.session_type == "practice"

        # Verify database interaction
        mock_db_session.from_table.assert_called_with("training_sessions")

        # Verify agent initialization
        mock_agent_orchestrator.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_session_invalid_case(
        self,
        session_service: SessionService,
        sample_student_id: UUID,
        sample_session_config: dict,
        mock_db_session,
    ):
        """Test session creation with non-existent case ID"""
        # Arrange
        invalid_case_id = UUID("550e8400-e29b-41d4-a716-446655440999")
        mock_db_session.service_client.from_.return_value.select.return_value.eq.return_value.execute.return_value.data = []

        # Act & Assert
        with pytest.raises(ValueError, match="Case not found"):
            await session_service.create_session(
                student_id=sample_student_id,
                case_id=invalid_case_id,
                config=sample_session_config,
            )

    @pytest.mark.asyncio
    async def test_create_session_duplicate_active_session(
        self,
        session_service: SessionService,
        sample_student_id: UUID,
        sample_case_id: UUID,
        sample_session_config: dict,
        mock_db_session,
    ):
        """Test prevention of duplicate active sessions for same student/case"""
        # Arrange
        mock_existing_session = {
            "id": str(uuid.uuid4()),
            "student_id": str(sample_student_id),
            "case_id": str(sample_case_id),
            "is_completed": False,
        }
        mock_db_session.from_table().select().eq().eq().eq().execute.return_value.data = [
            mock_existing_session
        ]

        # Act & Assert
        with pytest.raises(SessionStateError, match="Active session already exists"):
            await session_service.create_session(
                student_id=sample_student_id,
                case_id=sample_case_id,
                config=sample_session_config,
            )

    @pytest.mark.asyncio
    async def test_get_session_success(
        self, session_service: SessionService, mock_db_session
    ):
        """Test successful session retrieval"""
        # Arrange
        session_id = UUID("550e8400-e29b-41d4-a716-446655440003")
        mock_session_data = {
            "id": str(session_id),
            "student_id": "550e8400-e29b-41d4-a716-446655440001",
            "case_id": "550e8400-e29b-41d4-a716-446655440002",
            "current_phase": "history",
            "is_completed": False,
            "started_at": datetime.utcnow().isoformat(),
        }
        mock_db_session.from_table().select().eq().execute.return_value.data = [
            mock_session_data
        ]

        # Act
        result = await session_service.get_session(session_id)

        # Assert
        assert result is not None
        assert result.id == session_id
        assert result.current_phase == TrainingPhase.HISTORY
        assert result.is_completed is False

    @pytest.mark.asyncio
    async def test_get_session_not_found(
        self, session_service: SessionService, mock_db_session
    ):
        """Test session retrieval with invalid session ID"""
        # Arrange
        invalid_session_id = UUID("550e8400-e29b-41d4-a716-446655440999")
        mock_db_session.from_table().select().eq().execute.return_value.data = []

        # Act & Assert
        with pytest.raises(ValueError, match="Session not found"):
            await session_service.get_session(invalid_session_id)

    @pytest.mark.asyncio
    async def test_update_phase_success(
        self, session_service: SessionService, mock_db_session
    ):
        """Test successful phase update"""
        # Arrange
        session_id = UUID("550e8400-e29b-41d4-a716-446655440003")
        new_phase = TrainingPhase.REVIEW_SYSTEMS

        mock_session_data = {
            "id": str(session_id),
            "current_phase": "history",
            "phase_progress": {"history": {"completed": True, "score": 0.85}},
        }
        mock_db_session.from_table().select().eq().execute.return_value.data = [
            mock_session_data
        ]
        mock_db_session.from_table().update().eq().execute.return_value.data = [
            {"id": str(session_id)}
        ]

        # Act
        result = await session_service.update_phase(session_id, new_phase)

        # Assert
        assert result is not None
        assert result.current_phase == new_phase

        # Verify database update
        mock_db_session.from_table().update.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_phase_invalid_transition(
        self, session_service: SessionService, mock_db_session
    ):
        """Test phase update with invalid transition"""
        # Arrange
        session_id = UUID("550e8400-e29b-41d4-a716-446655440003")
        invalid_new_phase = TrainingPhase.TREATMENT  # Skip several phases

        mock_session_data = {
            "id": str(session_id),
            "current_phase": "history",
            "phase_progress": {},
        }
        mock_db_session.from_table().select().eq().execute.return_value.data = [
            mock_session_data
        ]

        # Act & Assert
        with pytest.raises(PhaseValidationError, match="Invalid phase transition"):
            await session_service.update_phase(session_id, invalid_new_phase)

    def test_validate_phase_transition_valid_sequences(
        self, session_service: SessionService
    ):
        """Test validation of valid phase transitions"""
        valid_transitions = [
            (TrainingPhase.HISTORY, TrainingPhase.REVIEW_SYSTEMS),
            (TrainingPhase.REVIEW_SYSTEMS, TrainingPhase.PHYSICAL_EXAM),
            (TrainingPhase.PHYSICAL_EXAM, TrainingPhase.DIFFERENTIAL),
            (TrainingPhase.DIFFERENTIAL, TrainingPhase.LAB_ORDERS),
            (TrainingPhase.LAB_ORDERS, TrainingPhase.ASSESSMENT),
            (TrainingPhase.ASSESSMENT, TrainingPhase.TREATMENT),
        ]

        for current, next_phase in valid_transitions:
            assert (
                session_service.validate_phase_transition(current, next_phase) is True
            )

    def test_validate_phase_transition_invalid_sequences(
        self, session_service: SessionService
    ):
        """Test validation of invalid phase transitions"""
        invalid_transitions = [
            (TrainingPhase.HISTORY, TrainingPhase.DIFFERENTIAL),  # Skip phases
            (TrainingPhase.TREATMENT, TrainingPhase.HISTORY),  # Go backwards
            (
                TrainingPhase.PHYSICAL_EXAM,
                TrainingPhase.TREATMENT,
            ),  # Skip multiple phases
        ]

        for current, next_phase in invalid_transitions:
            assert (
                session_service.validate_phase_transition(current, next_phase) is False
            )

    @pytest.mark.asyncio
    async def test_get_session_history_success(
        self, session_service: SessionService, mock_db_session
    ):
        """Test successful conversation history retrieval"""
        # Arrange
        session_id = UUID("550e8400-e29b-41d4-a716-446655440003")
        mock_history_data = [
            {
                "id": "msg-1",
                "session_id": str(session_id),
                "role": "student",
                "content": "Hello, I'd like to start taking history",
                "timestamp": datetime.utcnow().isoformat(),
            },
            {
                "id": "msg-2",
                "session_id": str(session_id),
                "role": "patient",
                "content": "Hi doctor, I'm experiencing chest pain",
                "timestamp": datetime.utcnow().isoformat(),
            },
        ]
        mock_db_session.from_table().select().eq().order().execute.return_value.data = (
            mock_history_data
        )

        # Act
        result = await session_service.get_session_history(session_id)

        # Assert
        assert result is not None
        assert len(result) == 2
        assert result[0]["role"] == "student"
        assert result[1]["role"] == "patient"
        assert "content" in result[0]
        assert "timestamp" in result[0]

    @pytest.mark.asyncio
    async def test_get_session_history_empty(
        self, session_service: SessionService, mock_db_session
    ):
        """Test conversation history retrieval for session with no messages"""
        # Arrange
        session_id = UUID("550e8400-e29b-41d4-a716-446655440003")
        mock_db_session.from_table().select().eq().order().execute.return_value.data = []

        # Act
        result = await session_service.get_session_history(session_id)

        # Assert
        assert result is not None
        assert len(result) == 0

    @pytest.mark.asyncio
    async def test_calculate_session_score_success(
        self, session_service: SessionService, mock_db_session
    ):
        """Test successful session score calculation"""
        # Arrange
        session_id = UUID("550e8400-e29b-41d4-a716-446655440003")
        mock_session_data = {
            "id": str(session_id),
            "phase_progress": {
                "history": {"score": 0.85, "completed": True},
                "review_systems": {"score": 0.90, "completed": True},
                "physical_exam": {"score": 0.75, "completed": True},
            },
        }
        mock_db_session.from_table().select().eq().execute.return_value.data = [
            mock_session_data
        ]

        # Act
        result = await session_service.calculate_session_score(session_id)

        # Assert
        assert result is not None
        assert isinstance(result, dict)
        assert "overall_score" in result
        assert "phase_scores" in result
        assert "completed_phases" in result
        assert result["overall_score"] > 0.7  # Should be around 0.83

    @pytest.mark.asyncio
    async def test_calculate_session_score_no_progress(
        self, session_service: SessionService, mock_db_session
    ):
        """Test score calculation for session with no progress"""
        # Arrange
        session_id = UUID("550e8400-e29b-41d4-a716-446655440003")
        mock_session_data = {"id": str(session_id), "phase_progress": {}}
        mock_db_session.from_table().select().eq().execute.return_value.data = [
            mock_session_data
        ]

        # Act
        result = await session_service.calculate_session_score(session_id)

        # Assert
        assert result is not None
        assert result["overall_score"] == 0.0
        assert len(result["phase_scores"]) == 0
        assert result["completed_phases"] == 0


# Test markers for categorization
pytestmark = [
    pytest.mark.asyncio,
    pytest.mark.unit,
    pytest.mark.services,
    pytest.mark.sessions,
    pytest.mark.tdd,
]
