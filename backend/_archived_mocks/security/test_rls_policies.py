# ABOUTME: RLS policy validation tests to prevent cross-tenant data leaks
# ABOUTME: Tests multi-tenant isolation for medical training platform security

import uuid
from datetime import datetime
from typing import Any

import asyncpg
import pytest


@pytest.fixture
async def db_connection():
    """Create a direct database connection for testing RLS policies."""
    # Use the same DATABASE_URL as the application
    # In a real test setup, this would use a test database
    conn = await asyncpg.connect(
        "postgresql://user:password@localhost:5432/medhastra_test"
    )
    yield conn
    await conn.close()


@pytest.fixture
async def test_institutions(db_connection: asyncpg.Connection) -> list[dict[str, Any]]:
    """Create test institutions for isolation testing."""
    institutions = [
        {
            "id": str(uuid.uuid4()),
            "name": "Stanford Medical School",
            "domain": "stanford-med.edu",
            "institution_type": "medical_school",
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Harvard Medical School",
            "domain": "hms.harvard.edu",
            "institution_type": "medical_school",
        },
    ]

    # Insert test institutions
    for inst in institutions:
        await db_connection.execute(
            """
            INSERT INTO institutions (id, name, domain, institution_type)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (domain) DO NOTHING
            """,
            inst["id"],
            inst["name"],
            inst["domain"],
            inst["institution_type"],
        )

    return institutions


@pytest.fixture
async def test_users_and_roles(
    db_connection: asyncpg.Connection, test_institutions: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Create test users with roles in different institutions."""
    users = [
        # Stanford users
        {
            "user_id": str(uuid.uuid4()),
            "email": "student1.stanford-med@example.com",
            "institution_id": test_institutions[0]["id"],
            "role": "student",
        },
        {
            "user_id": str(uuid.uuid4()),
            "email": "trainer1.stanford-med@example.com",
            "institution_id": test_institutions[0]["id"],
            "role": "trainer",
        },
        # Harvard users
        {
            "user_id": str(uuid.uuid4()),
            "email": "student1.hms@example.com",
            "institution_id": test_institutions[1]["id"],
            "role": "student",
        },
        {
            "user_id": str(uuid.uuid4()),
            "email": "trainer1.hms@example.com",
            "institution_id": test_institutions[1]["id"],
            "role": "trainer",
        },
    ]

    # Insert user roles
    for user in users:
        await db_connection.execute(
            """
            INSERT INTO user_roles (user_id, institution_id, role_type, permissions, is_active)
            VALUES ($1, $2, $3, $4, $5)
            ON CONFLICT (user_id, institution_id) DO NOTHING
            """,
            user["user_id"],
            user["institution_id"],
            user["role"],
            ["read:own_data"],
            True,
        )

    return users


@pytest.fixture
async def test_students_and_sessions(
    db_connection: asyncpg.Connection, test_users_and_roles: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Create test students and training sessions."""
    students = []
    sessions = []

    # Create students for each student user
    student_users = [u for u in test_users_and_roles if u["role"] == "student"]

    for user in student_users:
        student_id = str(uuid.uuid4())
        session_id = str(uuid.uuid4())

        # Create student
        await db_connection.execute(
            """
            INSERT INTO students (id, email, institution_id, first_name, last_name)
            VALUES ($1, $2, $3, $4, $5)
            ON CONFLICT (email, institution_id) DO NOTHING
            """,
            student_id,
            user["email"],
            user["institution_id"],
            "Test",
            "Student",
        )

        # Create training session
        await db_connection.execute(
            """
            INSERT INTO training_sessions (
                id, student_id, specialty_id, case_id, current_phase,
                session_state, is_completed, created_at
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            ON CONFLICT (id) DO NOTHING
            """,
            session_id,
            student_id,
            str(uuid.uuid4()),
            str(uuid.uuid4()),
            "history_collection",
            "{}",
            False,
            datetime.now(),
        )

        students.append(
            {
                "id": student_id,
                "email": user["email"],
                "institution_id": user["institution_id"],
                "user_id": user["user_id"],
            }
        )

        sessions.append(
            {
                "id": session_id,
                "student_id": student_id,
                "institution_id": user["institution_id"],
                "user_id": user["user_id"],
            }
        )

    return {"students": students, "sessions": sessions}


class TestRLSPolicies:
    """Test suite for Row Level Security policy validation."""

    async def test_training_sessions_isolation(
        self,
        db_connection: asyncpg.Connection,
        test_users_and_roles: list[dict[str, Any]],
        test_students_and_sessions: dict[str, list[dict[str, Any]]],
    ):
        """Test that users can only access training sessions from their institution."""

        stanford_student = next(
            u for u in test_users_and_roles if u["email"] == "student1.stanford-med@example.com"
        )
        harvard_student = next(
            u for u in test_users_and_roles if u["email"] == "student1.hms@example.com"
        )

        # Set RLS context for Stanford student
        await db_connection.execute(
            "SELECT set_config('request.jwt.claim.sub', $1, true)",
            stanford_student["user_id"],
        )
        await db_connection.execute(
            "SELECT set_config('request.jwt.claim.email', $1, true)",
            stanford_student["email"],
        )

        # Stanford student should only see their own sessions
        stanford_sessions = await db_connection.fetch(
            "SELECT id, student_id FROM training_sessions"
        )

        # Should only return Stanford sessions
        assert len(stanford_sessions) > 0, "Student should see their own sessions"

        # Verify all returned sessions belong to Stanford students
        for session in stanford_sessions:
            student = await db_connection.fetchrow(
                "SELECT institution_id FROM students WHERE id = $1",
                session["student_id"],
            )
            assert (
                student["institution_id"] == stanford_student["institution_id"]
            ), "Student should only see sessions from their own institution"

        # Now test Harvard student isolation
        await db_connection.execute(
            "SELECT set_config('request.jwt.claim.sub', $1, true)",
            harvard_student["user_id"],
        )
        await db_connection.execute(
            "SELECT set_config('request.jwt.claim.email', $1, true)",
            harvard_student["email"],
        )

        harvard_sessions = await db_connection.fetch(
            "SELECT id, student_id FROM training_sessions"
        )

        # Should only return Harvard sessions
        assert len(harvard_sessions) > 0, "Student should see their own sessions"

        # Verify no Stanford sessions are visible to Harvard student
        for session in harvard_sessions:
            student = await db_connection.fetchrow(
                "SELECT institution_id FROM students WHERE id = $1",
                session["student_id"],
            )
            assert (
                student["institution_id"] == harvard_student["institution_id"]
            ), "Harvard student should not see Stanford sessions"

    async def test_trainer_cross_institution_access_denied(
        self,
        db_connection: asyncpg.Connection,
        test_users_and_roles: list[dict[str, Any]],
        test_students_and_sessions: dict[str, list[dict[str, Any]]],
    ):
        """Test that trainers cannot access sessions from other institutions."""

        stanford_trainer = next(
            u for u in test_users_and_roles if u["email"] == "trainer1.stanford-med@example.com"
        )

        # Set RLS context for Stanford trainer
        await db_connection.execute(
            "SELECT set_config('request.jwt.claim.sub', $1, true)",
            stanford_trainer["user_id"],
        )
        await db_connection.execute(
            "SELECT set_config('request.jwt.claim.email', $1, true)",
            stanford_trainer["email"],
        )

        # Trainer should only see sessions from their institution
        visible_sessions = await db_connection.fetch(
            "SELECT ts.id, s.institution_id FROM training_sessions ts "
            + "JOIN students s ON ts.student_id = s.id"
        )

        # All visible sessions should be from Stanford
        for session in visible_sessions:
            assert (
                session["institution_id"] == stanford_trainer["institution_id"]
            ), "Trainer should only see sessions from their own institution"

    async def test_performance_reports_isolation(
        self,
        db_connection: asyncpg.Connection,
        test_users_and_roles: list[dict[str, Any]],
        test_students_and_sessions: dict[str, list[dict[str, Any]]],
    ):
        """Test that performance reports respect institution boundaries."""

        # Create some performance reports for testing
        sessions = test_students_and_sessions["sessions"]
        for session in sessions[:2]:  # Create reports for first 2 sessions
            await db_connection.execute(
                """
                INSERT INTO performance_reports (
                    id, session_id, student_score, detailed_feedback,
                    areas_for_improvement, created_at
                )
                VALUES ($1, $2, $3, $4, $5, $6)
                ON CONFLICT (id) DO NOTHING
                """,
                str(uuid.uuid4()),
                session["id"],
                85.5,
                {"overall": "Good performance"},
                ["More clinical reasoning"],
                datetime.now(),
            )

        stanford_student = next(
            u for u in test_users_and_roles if u["email"] == "student1.stanford-med@example.com"
        )

        # Set RLS context for Stanford student
        await db_connection.execute(
            "SELECT set_config('request.jwt.claim.sub', $1, true)",
            stanford_student["user_id"],
        )
        await db_connection.execute(
            "SELECT set_config('request.jwt.claim.email', $1, true)",
            stanford_student["email"],
        )

        # Student should only see their own performance reports
        visible_reports = await db_connection.fetch(
            """
            SELECT pr.id, pr.session_id, s.institution_id
            FROM performance_reports pr
            JOIN training_sessions ts ON pr.session_id = ts.id
            JOIN students s ON ts.student_id = s.id
            """
        )

        # All visible reports should be from the student's institution
        for report in visible_reports:
            assert (
                report["institution_id"] == stanford_student["institution_id"]
            ), "Student should only see performance reports from their institution"

    async def test_no_cross_tenant_email_leak(
        self,
        db_connection: asyncpg.Connection,
        test_users_and_roles: list[dict[str, Any]],
    ):
        """Test the specific vulnerability: users with same email in different institutions."""

        # Create a user with the same email in both institutions (common scenario)
        shared_email = "common.example@example.com"
        shared_user_stanford = str(uuid.uuid4())
        shared_user_harvard = str(uuid.uuid4())

        stanford_inst = test_users_and_roles[0]["institution_id"]
        harvard_inst = test_users_and_roles[2]["institution_id"]

        # Insert shared email user in both institutions
        await db_connection.execute(
            """
            INSERT INTO user_roles (user_id, institution_id, role_type, permissions, is_active)
            VALUES ($1, $2, $3, $4, $5), ($6, $7, $8, $9, $10)
            ON CONFLICT (user_id, institution_id) DO NOTHING
            """,
            shared_user_stanford,
            stanford_inst,
            "student",
            ["read:own_data"],
            True,
            shared_user_harvard,
            harvard_inst,
            "student",
            ["read:own_data"],
            True,
        )

        # Create students with shared email in both institutions
        stanford_student_id = str(uuid.uuid4())
        harvard_student_id = str(uuid.uuid4())

        await db_connection.execute(
            """
            INSERT INTO students (id, email, institution_id, first_name, last_name)
            VALUES ($1, $2, $3, $4, $5), ($6, $7, $8, $9, $10)
            ON CONFLICT (email, institution_id) DO NOTHING
            """,
            stanford_student_id,
            shared_email,
            stanford_inst,
            "Test",
            "Student",
            harvard_student_id,
            shared_email,
            harvard_inst,
            "Test",
            "Student",
        )

        # Create training sessions for both
        stanford_session = str(uuid.uuid4())
        harvard_session = str(uuid.uuid4())

        await db_connection.execute(
            """
            INSERT INTO training_sessions (
                id, student_id, specialty_id, case_id, current_phase,
                session_state, is_completed, created_at
            )
            VALUES
                ($1, $2, $3, $4, $5, $6, $7, $8),
                ($9, $10, $11, $12, $13, $14, $15, $16)
            ON CONFLICT (id) DO NOTHING
            """,
            stanford_session,
            stanford_student_id,
            str(uuid.uuid4()),
            str(uuid.uuid4()),
            "history_collection",
            "{}",
            False,
            datetime.now(),
            harvard_session,
            harvard_student_id,
            str(uuid.uuid4()),
            str(uuid.uuid4()),
            "history_collection",
            "{}",
            False,
            datetime.now(),
        )

        # Test Stanford user access
        await db_connection.execute(
            "SELECT set_config('request.jwt.claim.sub', $1, true)", shared_user_stanford
        )
        await db_connection.execute(
            "SELECT set_config('request.jwt.claim.email', $1, true)", shared_email
        )

        stanford_sessions = await db_connection.fetch(
            """
            SELECT ts.id, s.institution_id
            FROM training_sessions ts
            JOIN students s ON ts.student_id = s.id
            """
        )

        # CRITICAL: Stanford user should ONLY see Stanford sessions
        for session in stanford_sessions:
            assert session["institution_id"] == stanford_inst, (
                "SECURITY BREACH: User can see sessions from other institutions! "
                + f"Expected {stanford_inst}, got {session['institution_id']}"
            )

        # Test Harvard user access
        await db_connection.execute(
            "SELECT set_config('request.jwt.claim.sub', $1, true)", shared_user_harvard
        )

        harvard_sessions = await db_connection.fetch(
            """
            SELECT ts.id, s.institution_id
            FROM training_sessions ts
            JOIN students s ON ts.student_id = s.id
            """
        )

        # CRITICAL: Harvard user should ONLY see Harvard sessions
        for session in harvard_sessions:
            assert session["institution_id"] == harvard_inst, (
                "SECURITY BREACH: User can see sessions from other institutions! "
                + f"Expected {harvard_inst}, got {session['institution_id']}"
            )
