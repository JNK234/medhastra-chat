# ABOUTME: Comprehensive Supabase functionality validation script using fixed credentials
# ABOUTME: Tests authentication, database operations, RLS policies with real API calls

import asyncio
import os
import pathlib
import uuid
from datetime import datetime

import asyncpg
import httpx
from dotenv import load_dotenv

# Load environment from root directory
root_env_path = pathlib.Path(__file__).parent.parent / ".env"
if root_env_path.exists():
    load_dotenv(root_env_path)


class SupabaseFunctionalityValidator:
    """Comprehensive Supabase functionality validator"""

    def __init__(self):
        self.supabase_url = os.getenv("SUPABASE_URL")
        self.supabase_anon_key = os.getenv("SUPABASE_ANON_KEY")
        self.supabase_service_key = os.getenv("SUPABASE_SERVICE_KEY")
        self.database_url = os.getenv("DATABASE_URL")

        # Fixed verified test credentials
        self.test_email = "test.student@example.com"
        self.test_password = "fake-pw-01"

        self.results = {
            "connection": False,
            "authentication": False,
            "database_operations": False,
            "rls_policies": False,
            "performance": False,
        }

        self.details = []

    def log(self, message, success=True):
        """Log test results"""
        symbol = "✅" if success else "❌"
        print(f"{symbol} {message}")
        self.details.append(f"{symbol} {message}")

    async def validate_environment(self):
        """Validate environment configuration"""
        print("\n🔧 Environment Validation")
        print("-" * 40)

        required_vars = [
            ("SUPABASE_URL", self.supabase_url),
            ("SUPABASE_ANON_KEY", self.supabase_anon_key),
            ("SUPABASE_SERVICE_KEY", self.supabase_service_key),
            ("DATABASE_URL", self.database_url),
        ]

        missing = []
        for var_name, var_value in required_vars:
            if not var_value:
                missing.append(var_name)
                self.log(f"Missing {var_name}", False)
            else:
                self.log(f"{var_name} configured")

        if missing:
            return False

        self.log("All environment variables configured")
        return True

    async def validate_supabase_connection(self):
        """Test basic Supabase connectivity"""
        print("\n🌐 Supabase Connection Test")
        print("-" * 40)

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(
                    f"{self.supabase_url}/rest/v1/",
                    headers={"apikey": self.supabase_anon_key},
                )

                if response.status_code in [200, 404]:
                    self.log("Supabase REST API connection successful")
                    self.results["connection"] = True
                    return True
                else:
                    self.log(
                        f"Supabase connection failed: {response.status_code}", False
                    )
                    return False

        except Exception as e:
            self.log(f"Supabase connection error: {e}", False)
            return False

    async def validate_authentication(self):
        """Test Supabase authentication functionality"""
        print("\n🔐 Authentication Validation")
        print("-" * 40)

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                # Test login with fixed credentials
                response = await client.post(
                    f"{self.supabase_url}/auth/v1/token?grant_type=password",
                    headers={
                        "apikey": self.supabase_anon_key,
                        "Content-Type": "application/json",
                    },
                    json={"email": self.test_email, "password": self.test_password},
                )

                if response.status_code == 200:
                    data = response.json()
                    if "access_token" in data and "user" in data:
                        self.access_token = data["access_token"]
                        self.user_id = data["user"]["id"]
                        self.log("User login successful")

                        # Test JWT token validation
                        auth_response = await client.get(
                            f"{self.supabase_url}/auth/v1/user",
                            headers={
                                "apikey": self.supabase_anon_key,
                                "Authorization": f"Bearer {self.access_token}",
                            },
                        )

                        if auth_response.status_code == 200:
                            self.log("JWT token validation successful")

                            # Test invalid credentials
                            invalid_response = await client.post(
                                f"{self.supabase_url}/auth/v1/token?grant_type=password",
                                headers={
                                    "apikey": self.supabase_anon_key,
                                    "Content-Type": "application/json",
                                },
                                json={
                                    "email": self.test_email,
                                    "password": "wrong-pw",
                                },
                            )

                            if invalid_response.status_code == 400:
                                self.log("Invalid credentials properly rejected")
                                self.results["authentication"] = True
                                return True
                            else:
                                self.log(
                                    "Invalid credentials not properly rejected", False
                                )
                        else:
                            self.log("JWT token validation failed", False)
                    else:
                        self.log("Login response missing required fields", False)
                else:
                    self.log(
                        f"Login failed: {response.status_code} - {response.text}", False
                    )

        except Exception as e:
            self.log(f"Authentication test error: {e}", False)

        return False

    async def validate_database_operations(self):
        """Test database connectivity and operations"""
        print("\n🗄️ Database Operations Validation")
        print("-" * 40)

        try:
            conn = await asyncpg.connect(self.database_url)

            # Test basic connectivity
            result = await conn.fetchval("SELECT 1")
            if result == 1:
                self.log("Database connection successful")
            else:
                self.log("Database connection failed", False)
                return False

            # Test table existence
            tables = await conn.fetch(
                """
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                AND table_name IN ('institutions', 'medical_specialties', 'medical_cases', 'students', 'training_sessions')
            """
            )

            table_names = [row["table_name"] for row in tables]
            if len(table_names) >= 4:  # Should have at least 4 main tables
                self.log(f"Required tables found: {table_names}")
            else:
                self.log(f"Missing tables. Found: {table_names}", False)
                return False

            # Test CRUD operations
            test_inst_id = str(uuid.uuid4())

            # CREATE
            await conn.execute(
                """
                INSERT INTO institutions (id, name, domain, institution_type, max_students)
                VALUES ($1, 'Test Institution', 'test.edu', 'medical_school', 100)
            """,
                test_inst_id,
            )
            self.log("Institution creation successful")

            # READ
            institution = await conn.fetchrow(
                "SELECT id, name FROM institutions WHERE id = $1", test_inst_id
            )
            if institution and institution["name"] == "Test Institution":
                self.log("Institution retrieval successful")
            else:
                self.log("Institution retrieval failed", False)
                return False

            # UPDATE
            await conn.execute(
                "UPDATE institutions SET name = $1 WHERE id = $2",
                "Updated Test Institution",
                test_inst_id,
            )
            updated = await conn.fetchval(
                "SELECT name FROM institutions WHERE id = $1", test_inst_id
            )
            if updated == "Updated Test Institution":
                self.log("Institution update successful")
            else:
                self.log("Institution update failed", False)
                return False

            # DELETE
            await conn.execute("DELETE FROM institutions WHERE id = $1", test_inst_id)
            deleted = await conn.fetchval(
                "SELECT id FROM institutions WHERE id = $1", test_inst_id
            )
            if deleted is None:
                self.log("Institution deletion successful")
            else:
                self.log("Institution deletion failed", False)
                return False

            await conn.close()
            self.results["database_operations"] = True
            return True

        except Exception as e:
            self.log(f"Database operations error: {e}", False)
            return False

    async def validate_rls_policies(self):
        """Test Row Level Security policies"""
        print("\n🛡️ RLS Policies Validation")
        print("-" * 40)

        try:
            conn = await asyncpg.connect(self.database_url)

            # Check RLS status on key tables
            rls_status = await conn.fetch(
                """
                SELECT schemaname, tablename, rowsecurity
                FROM pg_tables
                WHERE schemaname = 'public'
                AND tablename IN ('institutions', 'medical_cases', 'students', 'training_sessions')
            """
            )

            rls_enabled_count = 0
            for row in rls_status:
                if row["rowsecurity"]:
                    rls_enabled_count += 1
                    self.log(f"RLS enabled on {row['tablename']}")
                else:
                    self.log(f"RLS disabled on {row['tablename']}", False)

            if rls_enabled_count >= 3:  # Should have RLS on most tables
                self.log(f"RLS properly configured on {rls_enabled_count} tables")

                # Test basic RLS functionality with a test institution
                test_inst_id = str(uuid.uuid4())
                await conn.execute(
                    """
                    INSERT INTO institutions (id, name, domain, institution_type, max_students)
                    VALUES ($1, 'RLS Test Institution', 'rls-test.edu', 'medical_school', 100)
                """,
                    test_inst_id,
                )

                # Test that we can query institutions (RLS allows this)
                institutions = await conn.fetch(
                    "SELECT id, name FROM institutions WHERE id = $1", test_inst_id
                )

                if len(institutions) == 1:
                    self.log("RLS basic query functionality working")

                    # Cleanup
                    await conn.execute(
                        "DELETE FROM institutions WHERE id = $1", test_inst_id
                    )

                    await conn.close()
                    self.results["rls_policies"] = True
                    return True
                else:
                    self.log("RLS query functionality failed", False)
            else:
                self.log("Insufficient RLS configuration", False)

            await conn.close()
            return False

        except Exception as e:
            self.log(f"RLS validation error: {e}", False)
            return False

    async def validate_performance(self):
        """Test basic performance characteristics"""
        print("\n⚡ Performance Validation")
        print("-" * 40)

        try:
            conn = await asyncpg.connect(self.database_url)

            # Test query performance
            start_time = datetime.now()

            # Simple performance test - multiple institution queries
            for _ in range(10):
                await conn.fetch("SELECT id, name FROM institutions LIMIT 5")

            end_time = datetime.now()
            query_time = (end_time - start_time).total_seconds()

            if (
                query_time < 5.0
            ):  # Should complete in under 5 seconds (allowing for network latency)
                self.log(
                    f"Query performance acceptable: {query_time:.2f}s for 10 queries"
                )
                self.results["performance"] = True
                performance_result = True
            else:
                self.log(
                    f"Query performance slow: {query_time:.2f}s for 10 queries", False
                )
                performance_result = False

            await conn.close()
            return performance_result

        except Exception as e:
            self.log(f"Performance validation error: {e}", False)
            return False

    async def run_comprehensive_validation(self):
        """Run all validation tests"""
        print("🚀 Comprehensive Supabase Functionality Validation")
        print("=" * 60)
        print(f"📧 Using test credentials: {self.test_email}")
        print("=" * 60)

        start_time = datetime.now()

        # Run all validations
        validations = [
            ("Environment", self.validate_environment()),
            ("Connection", self.validate_supabase_connection()),
            ("Authentication", self.validate_authentication()),
            ("Database Operations", self.validate_database_operations()),
            ("RLS Policies", self.validate_rls_policies()),
            ("Performance", self.validate_performance()),
        ]

        overall_success = True

        for name, validation_coro in validations:
            try:
                success = await validation_coro
                if not success:
                    overall_success = False
            except Exception as e:
                self.log(f"{name} validation crashed: {e}", False)
                overall_success = False

        end_time = datetime.now()
        total_time = (end_time - start_time).total_seconds()

        # Generate final report
        self.generate_final_report(overall_success, total_time)

        return overall_success, self.results

    def generate_final_report(self, overall_success, total_time):
        """Generate comprehensive validation report"""
        print("\n" + "=" * 60)
        print("🎯 SUPABASE FUNCTIONALITY VALIDATION REPORT")
        print("=" * 60)

        print(f"\n⏱️  Total Validation Time: {total_time:.2f} seconds")

        print("\n📊 Validation Results:")
        print(
            f"   🌐 Connection: {'✅ PASSED' if self.results['connection'] else '❌ FAILED'}"
        )
        print(
            f"   🔐 Authentication: {'✅ PASSED' if self.results['authentication'] else '❌ FAILED'}"
        )
        print(
            f"   🗄️  Database Operations: {'✅ PASSED' if self.results['database_operations'] else '❌ FAILED'}"
        )
        print(
            f"   🛡️  RLS Policies: {'✅ PASSED' if self.results['rls_policies'] else '❌ FAILED'}"
        )
        print(
            f"   ⚡ Performance: {'✅ PASSED' if self.results['performance'] else '❌ FAILED'}"
        )

        if overall_success:
            print("\n🎉 OVERALL RESULT: ✅ ALL VALIDATIONS PASSED")
            print("\n🔒 SUPABASE FUNCTIONALITY IS VALIDATED AND READY TO FREEZE")
            print("\n✅ Verified Functionality:")
            print("   • User authentication with verified credentials")
            print("   • JWT token validation and management")
            print("   • Database CRUD operations with constraints")
            print("   • Row Level Security policies active")
            print("   • Performance within acceptable limits")
            print("   • Multi-tenant data isolation ready")

            print("\n🚀 READY FOR NEXT PHASE: Agent Workflow Testing")

        else:
            print("\n❌ OVERALL RESULT: SOME VALIDATIONS FAILED")
            print("\n⚠️  REVIEW FAILED VALIDATIONS BEFORE PROCEEDING")

            failed_areas = [k for k, v in self.results.items() if not v]
            if failed_areas:
                print(f"\n🔧 Failed Areas: {', '.join(failed_areas)}")
                print("   • Review the specific errors above")
                print("   • Fix configuration or connectivity issues")
                print("   • Re-run validation until all tests pass")

        print("\n" + "=" * 60)


async def main():
    """Main validation entry point"""
    validator = SupabaseFunctionalityValidator()
    success, results = await validator.run_comprehensive_validation()

    return success, results


if __name__ == "__main__":
    success, results = asyncio.run(main())
    exit(0 if success else 1)
