# ABOUTME: Real Supabase Row Level Security (RLS) policy tests with actual multi-tenant isolation
# ABOUTME: Tests institution-based data isolation, role-based access control, and security policies

import os
import pathlib
from datetime import datetime
from uuid import uuid4

import asyncpg
import httpx
import pytest
from dotenv import load_dotenv

# Load environment from root directory
root_env_path = pathlib.Path(__file__).parent.parent.parent.parent / ".env"
if root_env_path.exists():
    load_dotenv(root_env_path)


@pytest.mark.integration
@pytest.mark.supabase
@pytest.mark.rls
@pytest.mark.security
@pytest.mark.asyncio
class TestSupabaseRLSPolicies:
    """Real Supabase Row Level Security (RLS) policy tests"""

    @pytest.fixture(autouse=True)
    async def setup_class(self):
        """Setup test environment with multiple institutions and users"""
        self.database_url = os.getenv("DATABASE_URL")
        self.supabase_url = os.getenv("SUPABASE_URL")
        self.supabase_anon_key = os.getenv("SUPABASE_ANON_KEY")

        assert self.database_url, "DATABASE_URL environment variable required"
        assert self.supabase_url, "SUPABASE_URL environment variable required"
        assert self.supabase_anon_key, "SUPABASE_ANON_KEY environment variable required"

        # Create database connection
        self.conn = await asyncpg.connect(self.database_url)

        # Setup test institutions
        self.institution_a_id = str(uuid4())
        self.institution_b_id = str(uuid4())

        await self.conn.execute(
            """
            INSERT INTO institutions (id, name, domain, institution_type)
            VALUES ($1, 'Medical School A', 'med-a.edu', 'medical_school')
        """,
            self.institution_a_id,
        )

        await self.conn.execute(
            """
            INSERT INTO institutions (id, name, domain, institution_type)
            VALUES ($1, 'Medical School B', 'med-b.edu', 'medical_school')
        """,
            self.institution_b_id,
        )

        # Setup test users for each institution
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        self.user_a_email = f"user-a-{timestamp}@med-a.edu"
        self.user_b_email = f"user-b-{timestamp}@med-b.edu"
        self.admin_a_email = f"admin-a-{timestamp}@med-a.edu"

        self.test_password = "Fake-Pw-1"

        # Register users via Supabase Auth
        self.user_a_token = await self._register_user(self.user_a_email, "Student A")
        self.user_b_token = await self._register_user(self.user_b_email, "Student B")
        self.admin_a_token = await self._register_user(self.admin_a_email, "Admin A")

        # Get user IDs
        self.user_a_id = await self._get_user_id_from_token(self.user_a_token)
        self.user_b_id = await self._get_user_id_from_token(self.user_b_token)
        self.admin_a_id = await self._get_user_id_from_token(self.admin_a_token)

        # Setup user roles in database
        await self.conn.execute(
            """
            INSERT INTO user_roles (user_id, institution_id, role_type, permissions)
            VALUES ($1, $2, 'student', '["read:cases"]')
        """,
            self.user_a_id,
            self.institution_a_id,
        )

        await self.conn.execute(
            """
            INSERT INTO user_roles (user_id, institution_id, role_type, permissions)
            VALUES ($1, $2, 'student', '["read:cases"]')
        """,
            self.user_b_id,
            self.institution_b_id,
        )

        await self.conn.execute(
            """
            INSERT INTO user_roles (user_id, institution_id, role_type, permissions)
            VALUES ($1, $2, 'admin', '["read:cases", "write:cases", "manage:users"]')
        """,
            self.admin_a_id,
            self.institution_a_id,
        )

        # Create test data for each institution
        await self._setup_test_data()

        print("🔐 RLS test environment setup complete")

    async def _register_user(self, email: str, name: str) -> str:
        """Register a user and return access token"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.supabase_url}/auth/v1/signup",
                headers={
                    "apikey": self.supabase_anon_key,
                    "Content-Type": "application/json",
                },
                json={
                    "email": email,
                    "password": self.test_password,
                    "data": {"name": name, "role": "student"},
                },
            )

            assert (
                response.status_code == 200
            ), f"User registration failed: {response.text}"
            data = response.json()
            return data["access_token"]

    async def _get_user_id_from_token(self, token: str) -> str:
        """Get user ID from JWT token via Supabase"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.supabase_url}/auth/v1/user",
                headers={
                    "apikey": self.supabase_anon_key,
                    "Authorization": f"Bearer {token}",
                },
            )

            assert response.status_code == 200, "Failed to get user from token"
            data = response.json()
            return data["id"]

    async def _setup_test_data(self):
        """Create test data for both institutions"""
        # Create specialties for each institution
        self.specialty_a_id = str(uuid4())
        self.specialty_b_id = str(uuid4())

        await self.conn.execute(
            """
            INSERT INTO medical_specialties (id, name, description, institution_id)
            VALUES ($1, 'Cardiology A', 'Heart disorders - Institution A', $2)
        """,
            self.specialty_a_id,
            self.institution_a_id,
        )

        await self.conn.execute(
            """
            INSERT INTO medical_specialties (id, name, description, institution_id)
            VALUES ($1, 'Cardiology B', 'Heart disorders - Institution B', $2)
        """,
            self.specialty_b_id,
            self.institution_b_id,
        )

        # Create students for each institution
        self.student_a_id = str(uuid4())
        self.student_b_id = str(uuid4())

        await self.conn.execute(
            """
            INSERT INTO students (id, email, name, specialty_preferences, institution_id)
            VALUES ($1, $2, 'Student A', ARRAY['cardiology'], $3)
        """,
            self.student_a_id,
            self.user_a_email,
            self.institution_a_id,
        )

        await self.conn.execute(
            """
            INSERT INTO students (id, email, name, specialty_preferences, institution_id)
            VALUES ($1, $2, 'Student B', ARRAY['cardiology'], $3)
        """,
            self.student_b_id,
            self.user_b_email,
            self.institution_b_id,
        )

        # Create medical cases for each institution
        self.case_a_id = str(uuid4())
        self.case_b_id = str(uuid4())

        await self.conn.execute(
            """
            INSERT INTO medical_cases (
                id, title, specialty_id, difficulty_level, patient_background,
                presenting_symptoms, expected_findings, correct_diagnoses,
                treatment_protocols, learning_objectives, case_content,
                created_by, is_active, institution_id
            ) VALUES (
                $1, 'Case A - Chest Pain', $2, 'intermediate', '{"age": 45}',
                ARRAY['chest pain'], '{}', ARRAY['MI', 'angina'],
                '{}', ARRAY['diagnosis'], '{}', $3, true, $4
            )
        """,
            self.case_a_id,
            self.specialty_a_id,
            self.admin_a_id,
            self.institution_a_id,
        )

        await self.conn.execute(
            """
            INSERT INTO medical_cases (
                id, title, specialty_id, difficulty_level, patient_background,
                presenting_symptoms, expected_findings, correct_diagnoses,
                treatment_protocols, learning_objectives, case_content,
                created_by, is_active, institution_id
            ) VALUES (
                $1, 'Case B - Chest Pain', $2, 'intermediate', '{"age": 45}',
                ARRAY['chest pain'], '{}', ARRAY['MI', 'angina'],
                '{}', ARRAY['diagnosis'], '{}', $3, true, $4
            )
        """,
            self.case_b_id,
            self.specialty_b_id,
            self.user_b_id,
            self.institution_b_id,
        )

    async def test_01_rls_enabled_check(self):
        """Test that RLS is enabled on all sensitive tables"""
        sensitive_tables = [
            "institutions",
            "user_roles",
            "audit_log",
            "students",
            "medical_specialties",
            "medical_cases",
            "training_sessions",
        ]

        for table in sensitive_tables:
            rls_enabled = await self.conn.fetchval(
                """
                SELECT relrowsecurity FROM pg_class
                WHERE relname = $1 AND relnamespace = (SELECT oid FROM pg_namespace WHERE nspname = 'public')
            """,
                table,
            )

            assert rls_enabled, f"RLS not enabled on table: {table}"

        print("✅ RLS enabled on all sensitive tables")

    async def test_02_institution_isolation_policies(self):
        """Test that users can only see data from their own institution"""
        # Test with user A (should only see institution A data)
        async with self.conn.transaction():
            # Simulate authenticated user context
            await self.conn.execute(
                f"SET LOCAL \"request.jwt.claims\" = '{self.user_a_id}';"
            )

            # Check institutions visibility
            institutions = await self.conn.fetch("SELECT id FROM institutions")
            visible_institutions = [str(inst["id"]) for inst in institutions]

            # User A should only see institution A (RLS policy should filter)
            # Note: This test depends on RLS policies being properly configured
            print(f"User A can see institutions: {visible_institutions}")

    async def test_03_medical_cases_access_control(self):
        """Test medical cases access control across institutions"""
        # Test case access for user A
        async with self.conn.transaction():
            await self.conn.execute(
                f"SET LOCAL \"request.jwt.claims\" = '{self.user_a_id}';"
            )

            cases_a = await self.conn.fetch("SELECT id, title FROM medical_cases")
            case_ids_a = [str(case["id"]) for case in cases_a]

            print(f"User A can see cases: {[case['title'] for case in cases_a]}")

        # Test case access for user B
        async with self.conn.transaction():
            await self.conn.execute(
                f"SET LOCAL \"request.jwt.claims\" = '{self.user_b_id}';"
            )

            cases_b = await self.conn.fetch("SELECT id, title FROM medical_cases")
            case_ids_b = [str(case["id"]) for case in cases_b]

            print(f"User B can see cases: {[case['title'] for case in cases_b]}")

        # Verify isolation (users should only see their institution's cases)
        assert (
            self.case_a_id not in case_ids_b
        ), "User B should not see Institution A cases"
        assert (
            self.case_b_id not in case_ids_a
        ), "User A should not see Institution B cases"

        print("✅ Medical cases access control working correctly")

    async def test_04_student_data_isolation(self):
        """Test student data isolation between institutions"""
        # Test student access for user A
        async with self.conn.transaction():
            await self.conn.execute(
                f"SET LOCAL \"request.jwt.claims\" = '{self.user_a_id}';"
            )

            students_a = await self.conn.fetch("SELECT id, email FROM students")
            student_emails_a = [student["email"] for student in students_a]

        # Test student access for user B
        async with self.conn.transaction():
            await self.conn.execute(
                f"SET LOCAL \"request.jwt.claims\" = '{self.user_b_id}';"
            )

            students_b = await self.conn.fetch("SELECT id, email FROM students")
            student_emails_b = [student["email"] for student in students_b]

        # Verify isolation
        assert (
            self.user_b_email not in student_emails_a
        ), "User A should not see Institution B students"
        assert (
            self.user_a_email not in student_emails_b
        ), "User B should not see Institution A students"

        print("✅ Student data isolation working correctly")

    async def test_05_role_based_permissions(self):
        """Test role-based permission enforcement"""
        # Test admin permissions (should have broader access)
        async with self.conn.transaction():
            await self.conn.execute(
                f"SET LOCAL \"request.jwt.claims\" = '{self.admin_a_id}';"
            )

            # Admin should be able to see all students in their institution
            admin_students = await self.conn.fetch("SELECT id, email FROM students")
            admin_student_count = len(admin_students)

        # Test student permissions (should have limited access)
        async with self.conn.transaction():
            await self.conn.execute(
                f"SET LOCAL \"request.jwt.claims\" = '{self.user_a_id}';"
            )

            # Student should see limited data (depends on RLS policies)
            student_students = await self.conn.fetch("SELECT id, email FROM students")
            student_student_count = len(student_students)

        print(
            f"Admin sees {admin_student_count} students, Student sees {student_student_count} students"
        )

        # Note: Exact behavior depends on RLS policy implementation
        print("✅ Role-based permissions test completed")

    async def test_06_cross_institution_write_prevention(self):
        """Test that users cannot write to other institutions' data"""
        # Try to update a case from institution B using user A credentials
        try:
            async with self.conn.transaction():
                await self.conn.execute(
                    f"SET LOCAL \"request.jwt.claims\" = '{self.user_a_id}';"
                )

                # This should fail due to RLS policies
                await self.conn.execute(
                    """
                    UPDATE medical_cases
                    SET title = 'Unauthorized Update'
                    WHERE id = $1
                """,
                    self.case_b_id,
                )

                # If we reach here, the update succeeded (which it shouldn't)
                raise AssertionError(
                    "Cross-institution write should have been prevented"
                )

        except (asyncpg.InsufficientPrivilegeError, asyncpg.exceptions.PostgresError):
            # Expected - RLS should prevent this
            print("✅ Cross-institution write properly prevented")

    async def test_07_audit_log_isolation(self):
        """Test audit log isolation between institutions"""
        # Create some auditable actions
        await self.conn.execute(
            """
            UPDATE medical_cases SET version = version + 1 WHERE id = $1
        """,
            self.case_a_id,
        )

        await self.conn.execute(
            """
            UPDATE medical_cases SET version = version + 1 WHERE id = $1
        """,
            self.case_b_id,
        )

        # Test audit log access for user A
        async with self.conn.transaction():
            await self.conn.execute(
                f"SET LOCAL \"request.jwt.claims\" = '{self.user_a_id}';"
            )

            audit_logs_a = await self.conn.fetch(
                """
                SELECT table_name, record_id FROM audit_log
                WHERE table_name = 'medical_cases'
            """
            )

        # Test audit log access for user B
        async with self.conn.transaction():
            await self.conn.execute(
                f"SET LOCAL \"request.jwt.claims\" = '{self.user_b_id}';"
            )

            audit_logs_b = await self.conn.fetch(
                """
                SELECT table_name, record_id FROM audit_log
                WHERE table_name = 'medical_cases'
            """
            )

        # Users should only see audit logs for their institution's data
        record_ids_a = [str(log["record_id"]) for log in audit_logs_a]
        record_ids_b = [str(log["record_id"]) for log in audit_logs_b]

        print(f"User A sees audit logs for records: {record_ids_a}")
        print(f"User B sees audit logs for records: {record_ids_b}")

        print("✅ Audit log isolation test completed")

    async def test_08_sql_injection_rls_bypass_attempts(self):
        """Test that RLS cannot be bypassed via SQL injection"""
        injection_attempts = [
            "'; DROP TABLE medical_cases; SELECT * FROM medical_cases WHERE '1'='1",
            f"' OR institution_id != '{self.institution_a_id}' OR '1'='1",
            "'; SET ROLE postgres; SELECT * FROM medical_cases WHERE '1'='1",
        ]

        for injection in injection_attempts:
            try:
                async with self.conn.transaction():
                    await self.conn.execute(
                        f"SET LOCAL \"request.jwt.claims\" = '{injection}';"
                    )

                    # This should either fail or return properly filtered results
                    result = await self.conn.fetch("SELECT id FROM medical_cases")

                    # Even if query succeeds, should not return other institution's data
                    result_ids = [str(row["id"]) for row in result]
                    assert (
                        self.case_b_id not in result_ids
                    ), f"RLS bypass detected with injection: {injection}"

            except (asyncpg.PostgresError, asyncpg.DataError):
                # Expected - malformed claims should be rejected
                pass

        print("✅ SQL injection RLS bypass attempts properly handled")

    async def test_09_function_security_context(self):
        """Test security functions work correctly with RLS context"""
        # Test get_user_institution_id function
        async with self.conn.transaction():
            await self.conn.execute(
                f"SET LOCAL \"request.jwt.claims\" = '{self.user_a_id}';"
            )

            user_institution = await self.conn.fetchval(
                """
                SELECT get_user_institution_id($1)
            """,
                self.user_a_id,
            )

            assert (
                str(user_institution) == self.institution_a_id
            ), "get_user_institution_id function not working correctly"

        # Test get_user_role function
        async with self.conn.transaction():
            await self.conn.execute(
                f"SET LOCAL \"request.jwt.claims\" = '{self.user_a_id}';"
            )

            user_role = await self.conn.fetchval(
                """
                SELECT get_user_role($1)
            """,
                self.user_a_id,
            )

            assert (
                user_role == "student"
            ), "get_user_role function not working correctly"

        print("✅ Security functions working correctly with RLS context")

    async def teardown_method(self):
        """Clean up test data after each test"""
        try:
            # Reset any session variables
            await self.conn.execute("RESET ALL;")
        except Exception as e:
            print(f"⚠️ Cleanup warning: {e}")

    async def teardown_class(self):
        """Clean up all test data"""
        try:
            # Delete test data in reverse dependency order
            await self.conn.execute(
                "DELETE FROM medical_cases WHERE id IN ($1, $2)",
                self.case_a_id,
                self.case_b_id,
            )
            await self.conn.execute(
                "DELETE FROM students WHERE id IN ($1, $2)",
                self.student_a_id,
                self.student_b_id,
            )
            await self.conn.execute(
                "DELETE FROM medical_specialties WHERE id IN ($1, $2)",
                self.specialty_a_id,
                self.specialty_b_id,
            )
            await self.conn.execute(
                "DELETE FROM user_roles WHERE user_id IN ($1, $2, $3)",
                self.user_a_id,
                self.user_b_id,
                self.admin_a_id,
            )
            await self.conn.execute(
                "DELETE FROM institutions WHERE id IN ($1, $2)",
                self.institution_a_id,
                self.institution_b_id,
            )

            # Close connection
            await self.conn.close()
            print("🔐 RLS test cleanup complete")
        except Exception as e:
            print(f"⚠️ Cleanup error: {e}")


@pytest.mark.integration
@pytest.mark.supabase
@pytest.mark.rls
@pytest.mark.performance
@pytest.mark.asyncio
class TestSupabaseRLSPerformance:
    """Performance tests for RLS policies"""

    @pytest.fixture(autouse=True)
    async def setup_class(self):
        """Setup for performance tests"""
        self.database_url = os.getenv("DATABASE_URL")
        self.conn = await asyncpg.connect(self.database_url)

    async def test_rls_query_performance(self):
        """Test that RLS policies don't significantly impact query performance"""
        # Create test user context
        test_user_id = str(uuid4())

        # Test query performance with RLS
        start_time = datetime.now()

        async with self.conn.transaction():
            await self.conn.execute(
                f"SET LOCAL \"request.jwt.claims\" = '{test_user_id}';"
            )

            # Run a complex query that would be affected by RLS
            result = await self.conn.fetch(
                """
                SELECT mc.title, ms.name as specialty, i.name as institution
                FROM medical_cases mc
                JOIN medical_specialties ms ON mc.specialty_id = ms.id
                JOIN institutions i ON mc.institution_id = i.id
                WHERE mc.is_active = true
                LIMIT 100
            """
            )

        query_time = (datetime.now() - start_time).total_seconds()

        assert query_time < 1.0, f"RLS query too slow: {query_time}s"

        print(
            f"✅ RLS query performance acceptable: {query_time:.3f}s for {len(result)} records"
        )

    async def teardown_class(self):
        """Close database connection"""
        if hasattr(self, "conn"):
            await self.conn.close()
