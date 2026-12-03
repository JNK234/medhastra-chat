# ABOUTME: Real Supabase database operations integration tests with actual PostgreSQL calls
# ABOUTME: Tests CRUD operations, constraints, triggers, and data integrity with live Supabase database

import asyncio
import os
import pathlib
from datetime import datetime
from uuid import uuid4

import asyncpg
import pytest
from dotenv import load_dotenv

# Load environment from root directory
root_env_path = pathlib.Path(__file__).parent.parent.parent.parent / ".env"
if root_env_path.exists():
    load_dotenv(root_env_path)


@pytest.mark.integration
@pytest.mark.supabase
@pytest.mark.database
@pytest.mark.asyncio
class TestSupabaseDatabaseOperations:
    """Real Supabase database operations tests with actual PostgreSQL calls"""

    @pytest.fixture(autouse=True)
    async def setup_class(self):
        """Setup database connection and test data"""
        self.database_url = os.getenv("DATABASE_URL")
        assert self.database_url, "DATABASE_URL environment variable required"

        # Create database connection
        self.conn = await asyncpg.connect(self.database_url)

        # Test data IDs for cleanup
        self.test_institution_id = str(uuid4())
        self.test_specialty_id = str(uuid4())
        self.test_case_id = str(uuid4())
        self.test_student_id = str(uuid4())
        self.test_session_id = str(uuid4())

        print("🔌 Database connection established")

    async def test_01_database_connection(self):
        """Test basic database connectivity"""
        result = await self.conn.fetchval("SELECT 1")
        assert result == 1, "Basic database query failed"
        print("✅ Database connection successful")

    async def test_02_table_existence(self):
        """Test that all required tables exist"""
        required_tables = [
            "institutions",
            "user_roles",
            "audit_log",
            "medical_specialties",
            "students",
            "medical_cases",
            "training_sessions",
        ]

        for table in required_tables:
            result = await self.conn.fetchval(
                """
                SELECT EXISTS (
                    SELECT FROM information_schema.tables
                    WHERE table_schema = 'public' AND table_name = $1
                )
            """,
                table,
            )

            assert result, f"Required table '{table}' does not exist"

        print(f"✅ All {len(required_tables)} required tables exist")

    async def test_03_institution_operations(self):
        """Test institution CRUD operations"""
        # Create institution
        await self.conn.execute(
            """
            INSERT INTO institutions (id, name, domain, institution_type, max_students)
            VALUES ($1, 'Test Medical School', 'test-med.edu', 'medical_school', 1000)
        """,
            self.test_institution_id,
        )

        # Read institution
        result = await self.conn.fetchrow(
            """
            SELECT name, domain, institution_type, max_students
            FROM institutions WHERE id = $1
        """,
            self.test_institution_id,
        )

        assert result["name"] == "Test Medical School"
        assert result["domain"] == "test-med.edu"
        assert result["institution_type"] == "medical_school"
        assert result["max_students"] == 1000

        # Update institution
        await self.conn.execute(
            """
            UPDATE institutions SET max_students = 2000 WHERE id = $1
        """,
            self.test_institution_id,
        )

        updated_result = await self.conn.fetchval(
            """
            SELECT max_students FROM institutions WHERE id = $1
        """,
            self.test_institution_id,
        )

        assert updated_result == 2000

        print("✅ Institution CRUD operations successful")

    async def test_04_medical_specialty_operations(self):
        """Test medical specialty CRUD operations"""
        # Create specialty
        await self.conn.execute(
            """
            INSERT INTO medical_specialties (id, name, description, case_count, institution_id)
            VALUES ($1, 'Test Cardiology', 'Heart and cardiovascular disorders', 0, $2)
        """,
            self.test_specialty_id,
            self.test_institution_id,
        )

        # Read specialty
        result = await self.conn.fetchrow(
            """
            SELECT name, description, case_count, institution_id
            FROM medical_specialties WHERE id = $1
        """,
            self.test_specialty_id,
        )

        assert result["name"] == "Test Cardiology"
        assert result["description"] == "Heart and cardiovascular disorders"
        assert result["case_count"] == 0
        assert result["institution_id"] == self.test_institution_id

        print("✅ Medical specialty operations successful")

    async def test_05_student_operations(self):
        """Test student CRUD operations"""
        # Create student
        await self.conn.execute(
            """
            INSERT INTO students (id, email, name, specialty_preferences, current_level, institution_id)
            VALUES ($1, 'test-student.test-med@example.com', 'Test Student', ARRAY['cardiology'], 'beginner', $2)
        """,
            self.test_student_id,
            self.test_institution_id,
        )

        # Read student
        result = await self.conn.fetchrow(
            """
            SELECT email, name, specialty_preferences, current_level, institution_id
            FROM students WHERE id = $1
        """,
            self.test_student_id,
        )

        assert result["email"] == "test-student.test-med@example.com"
        assert result["name"] == "Test Student"
        assert result["specialty_preferences"] == ["cardiology"]
        assert result["current_level"] == "beginner"
        assert result["institution_id"] == self.test_institution_id

        print("✅ Student operations successful")

    async def test_06_medical_case_operations(self):
        """Test medical case CRUD operations"""
        # Create medical case
        await self.conn.execute(
            """
            INSERT INTO medical_cases (
                id, title, specialty_id, difficulty_level, patient_background,
                presenting_symptoms, expected_findings, correct_diagnoses,
                treatment_protocols, learning_objectives, case_content,
                created_by, is_active, institution_id
            ) VALUES (
                $1, 'Test Chest Pain', $2, 'intermediate',
                '{"age": 45, "gender": "male"}',
                ARRAY['chest pain', 'shortness of breath'],
                '{"heart_rate": "elevated"}',
                ARRAY['myocardial infarction', 'unstable angina'],
                '{"emergency": ["ECG", "blood work"]}',
                ARRAY['assess chest pain', 'differential diagnosis'],
                '{"scenario": "ER presentation"}',
                $3, true, $4
            )
        """,
            self.test_case_id,
            self.test_specialty_id,
            self.test_student_id,
            self.test_institution_id,
        )

        # Read medical case
        result = await self.conn.fetchrow(
            """
            SELECT title, difficulty_level, presenting_symptoms, correct_diagnoses, is_active
            FROM medical_cases WHERE id = $1
        """,
            self.test_case_id,
        )

        assert result["title"] == "Test Chest Pain"
        assert result["difficulty_level"] == "intermediate"
        assert result["presenting_symptoms"] == ["chest pain", "shortness of breath"]
        assert result["correct_diagnoses"] == [
            "myocardial infarction",
            "unstable angina",
        ]
        assert result["is_active"]

        print("✅ Medical case operations successful")

    async def test_07_training_session_operations(self):
        """Test training session CRUD operations"""
        # Create training session
        await self.conn.execute(
            """
            INSERT INTO training_sessions (
                id, student_id, case_id, session_type, current_phase,
                phase_progress, session_state, student_responses, agent_interactions
            ) VALUES (
                $1, $2, $3, 'practice', 'history',
                '{"history": "in_progress"}',
                '{"current_agent": "patient"}',
                '[]', '[]'
            )
        """,
            self.test_session_id,
            self.test_student_id,
            self.test_case_id,
        )

        # Read training session
        result = await self.conn.fetchrow(
            """
            SELECT session_type, current_phase, phase_progress, is_completed
            FROM training_sessions WHERE id = $1
        """,
            self.test_session_id,
        )

        assert result["session_type"] == "practice"
        assert result["current_phase"] == "history"
        assert result["phase_progress"] == {"history": "in_progress"}
        assert not result["is_completed"]

        # Update session progress
        await self.conn.execute(
            """
            UPDATE training_sessions
            SET current_phase = 'physical_exam',
                phase_progress = '{"history": "completed", "physical_exam": "in_progress"}'
            WHERE id = $1
        """,
            self.test_session_id,
        )

        updated_result = await self.conn.fetchrow(
            """
            SELECT current_phase, phase_progress FROM training_sessions WHERE id = $1
        """,
            self.test_session_id,
        )

        assert updated_result["current_phase"] == "physical_exam"
        assert updated_result["phase_progress"] == {
            "history": "completed",
            "physical_exam": "in_progress",
        }

        print("✅ Training session operations successful")

    async def test_08_constraint_validation(self):
        """Test database constraints and validation rules"""
        # Test unique constraint (email)
        with pytest.raises(asyncpg.UniqueViolationError):
            await self.conn.execute(
                """
                INSERT INTO students (id, email, name, specialty_preferences, institution_id)
                VALUES ($1, 'test-student.test-med@example.com', 'Another Student', ARRAY['cardiology'], $2)
            """,
                str(uuid4()),
                self.test_institution_id,
            )

        # Test check constraint (difficulty level)
        with pytest.raises(asyncpg.CheckViolationError):
            await self.conn.execute(
                """
                INSERT INTO medical_cases (
                    id, title, specialty_id, difficulty_level, patient_background,
                    presenting_symptoms, expected_findings, correct_diagnoses,
                    treatment_protocols, learning_objectives, case_content,
                    created_by, institution_id
                ) VALUES (
                    $1, 'Invalid Case', $2, 'invalid_level',
                    '{}', ARRAY['symptom'], '{}', ARRAY['diagnosis1', 'diagnosis2'],
                    '{}', ARRAY['objective'], '{}', $3, $4
                )
            """,
                str(uuid4()),
                self.test_specialty_id,
                self.test_student_id,
                self.test_institution_id,
            )

        # Test foreign key constraint
        with pytest.raises(asyncpg.ForeignKeyViolationError):
            await self.conn.execute(
                """
                INSERT INTO medical_cases (
                    id, title, specialty_id, difficulty_level, patient_background,
                    presenting_symptoms, expected_findings, correct_diagnoses,
                    treatment_protocols, learning_objectives, case_content,
                    created_by, institution_id
                ) VALUES (
                    $1, 'Invalid Specialty Case', $2, 'beginner',
                    '{}', ARRAY['symptom'], '{}', ARRAY['diagnosis1', 'diagnosis2'],
                    '{}', ARRAY['objective'], '{}', $3, $4
                )
            """,
                str(uuid4()),
                str(uuid4()),
                self.test_student_id,
                self.test_institution_id,
            )

        print("✅ Database constraints working correctly")

    async def test_09_trigger_functionality(self):
        """Test database triggers and automatic updates"""
        # Check initial case count
        initial_count = await self.conn.fetchval(
            """
            SELECT case_count FROM medical_specialties WHERE id = $1
        """,
            self.test_specialty_id,
        )

        # The case count should have been incremented by trigger when we inserted the test case
        assert initial_count > 0, "Case count trigger not working"

        # Create another case to test trigger
        another_case_id = str(uuid4())
        await self.conn.execute(
            """
            INSERT INTO medical_cases (
                id, title, specialty_id, difficulty_level, patient_background,
                presenting_symptoms, expected_findings, correct_diagnoses,
                treatment_protocols, learning_objectives, case_content,
                created_by, is_active, institution_id
            ) VALUES (
                $1, 'Another Test Case', $2, 'beginner',
                '{"age": 30}', ARRAY['symptom'], '{}', ARRAY['diagnosis1', 'diagnosis2'],
                '{}', ARRAY['objective'], '{}', $3, true, $4
            )
        """,
            another_case_id,
            self.test_specialty_id,
            self.test_student_id,
            self.test_institution_id,
        )

        # Check updated case count
        updated_count = await self.conn.fetchval(
            """
            SELECT case_count FROM medical_specialties WHERE id = $1
        """,
            self.test_specialty_id,
        )

        assert (
            updated_count == initial_count + 1
        ), "Case count trigger not incrementing correctly"

        # Clean up the extra case
        await self.conn.execute(
            "DELETE FROM medical_cases WHERE id = $1", another_case_id
        )

        print("✅ Database triggers working correctly")

    async def test_10_timestamp_updates(self):
        """Test automatic timestamp updates"""
        # Get initial timestamp
        initial_timestamp = await self.conn.fetchval(
            """
            SELECT updated_at FROM students WHERE id = $1
        """,
            self.test_student_id,
        )

        # Wait a moment
        await asyncio.sleep(0.1)

        # Update the student
        await self.conn.execute(
            """
            UPDATE students SET name = 'Updated Test Student' WHERE id = $1
        """,
            self.test_student_id,
        )

        # Get updated timestamp
        updated_timestamp = await self.conn.fetchval(
            """
            SELECT updated_at FROM students WHERE id = $1
        """,
            self.test_student_id,
        )

        assert (
            updated_timestamp > initial_timestamp
        ), "updated_at timestamp not being updated"

        print("✅ Automatic timestamp updates working correctly")

    async def test_11_json_operations(self):
        """Test JSON field operations and queries"""
        # Test JSON field insertion and retrieval
        test_progress = {
            "history": "completed",
            "physical_exam": "in_progress",
            "assessment": "pending",
            "details": {"questions_asked": 5, "correct_answers": 3},
        }

        await self.conn.execute(
            """
            UPDATE training_sessions
            SET phase_progress = $1
            WHERE id = $2
        """,
            test_progress,
            self.test_session_id,
        )

        # Test JSON querying
        result = await self.conn.fetchval(
            """
            SELECT phase_progress->'details'->>'questions_asked'
            FROM training_sessions WHERE id = $1
        """,
            self.test_session_id,
        )

        assert result == "5", "JSON field querying not working correctly"

        # Test JSON containment
        contains_result = await self.conn.fetchval(
            """
            SELECT phase_progress ? 'history' FROM training_sessions WHERE id = $1
        """,
            self.test_session_id,
        )

        assert contains_result, "JSON containment check not working"

        print("✅ JSON operations working correctly")

    async def test_12_array_operations(self):
        """Test array field operations"""
        # Test array field operations
        new_symptoms = ["chest pain", "shortness of breath", "nausea", "sweating"]

        await self.conn.execute(
            """
            UPDATE medical_cases
            SET presenting_symptoms = $1
            WHERE id = $2
        """,
            new_symptoms,
            self.test_case_id,
        )

        # Test array containment
        contains_result = await self.conn.fetchval(
            """
            SELECT 'nausea' = ANY(presenting_symptoms)
            FROM medical_cases WHERE id = $1
        """,
            self.test_case_id,
        )

        assert contains_result, "Array containment check not working"

        # Test array length
        length_result = await self.conn.fetchval(
            """
            SELECT array_length(presenting_symptoms, 1)
            FROM medical_cases WHERE id = $1
        """,
            self.test_case_id,
        )

        assert length_result == 4, "Array length check not working"

        print("✅ Array operations working correctly")

    async def teardown_method(self):
        """Clean up test data after each test"""
        try:
            # Delete in reverse order of dependencies
            await self.conn.execute(
                "DELETE FROM training_sessions WHERE id = $1", self.test_session_id
            )
            await self.conn.execute(
                "DELETE FROM medical_cases WHERE id = $1", self.test_case_id
            )
            await self.conn.execute(
                "DELETE FROM students WHERE id = $1", self.test_student_id
            )
            await self.conn.execute(
                "DELETE FROM medical_specialties WHERE id = $1", self.test_specialty_id
            )
            await self.conn.execute(
                "DELETE FROM institutions WHERE id = $1", self.test_institution_id
            )
        except Exception as e:
            print(f"⚠️ Cleanup warning: {e}")

    async def teardown_class(self):
        """Close database connection"""
        if hasattr(self, "conn"):
            await self.conn.close()
            print("🔌 Database connection closed")


@pytest.mark.integration
@pytest.mark.supabase
@pytest.mark.database
@pytest.mark.performance
@pytest.mark.asyncio
class TestSupabaseDatabasePerformance:
    """Performance and stress tests for database operations"""

    @pytest.fixture(autouse=True)
    async def setup_class(self):
        """Setup database connection"""
        self.database_url = os.getenv("DATABASE_URL")
        assert self.database_url, "DATABASE_URL environment variable required"
        self.conn = await asyncpg.connect(self.database_url)

    async def test_bulk_operations_performance(self):
        """Test performance of bulk database operations"""
        institution_id = str(uuid4())

        # Create test institution
        await self.conn.execute(
            """
            INSERT INTO institutions (id, name, domain, institution_type)
            VALUES ($1, 'Performance Test School', 'perf-test.edu', 'medical_school')
        """,
            institution_id,
        )

        # Bulk insert test
        start_time = datetime.now()

        student_data = [
            (
                str(uuid4()),
                f"student{i}@perf-test.edu",
                f"Student {i}",
                ["cardiology"],
                "beginner",
                institution_id,
            )
            for i in range(100)
        ]

        await self.conn.executemany(
            """
            INSERT INTO students (id, email, name, specialty_preferences, current_level, institution_id)
            VALUES ($1, $2, $3, $4, $5, $6)
        """,
            student_data,
        )

        bulk_time = (datetime.now() - start_time).total_seconds()

        # Verify all records were inserted
        count = await self.conn.fetchval(
            """
            SELECT COUNT(*) FROM students WHERE institution_id = $1
        """,
            institution_id,
        )

        assert count == 100, "Bulk insert failed"
        assert bulk_time < 5.0, f"Bulk insert too slow: {bulk_time}s"

        # Cleanup
        await self.conn.execute(
            "DELETE FROM students WHERE institution_id = $1", institution_id
        )
        await self.conn.execute(
            "DELETE FROM institutions WHERE id = $1", institution_id
        )

        print(
            f"✅ Bulk operations performance test passed - {bulk_time:.2f}s for 100 records"
        )

    async def test_complex_query_performance(self):
        """Test performance of complex queries with joins"""
        start_time = datetime.now()

        # Complex query with multiple joins
        _ = await self.conn.fetch(
            """
            SELECT
                s.name as student_name,
                i.name as institution_name,
                mc.title as case_title,
                ms.name as specialty_name,
                ts.current_phase,
                ts.started_at
            FROM training_sessions ts
            JOIN students s ON ts.student_id = s.id
            JOIN institutions i ON s.institution_id = i.id
            JOIN medical_cases mc ON ts.case_id = mc.id
            JOIN medical_specialties ms ON mc.specialty_id = ms.id
            WHERE ts.is_completed = false
            ORDER BY ts.started_at DESC
            LIMIT 50
        """
        )

        query_time = (datetime.now() - start_time).total_seconds()

        assert query_time < 2.0, f"Complex query too slow: {query_time}s"

        print(f"✅ Complex query performance test passed - {query_time:.2f}s")

    async def teardown_class(self):
        """Close database connection"""
        if hasattr(self, "conn"):
            await self.conn.close()
            print("🔌 Database connection closed")
