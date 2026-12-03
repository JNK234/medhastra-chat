# ABOUTME: Comprehensive Supabase test runner that validates all functionality before freezing
# ABOUTME: Runs authentication, database, RLS, and integration tests in sequence with detailed reporting

import asyncio
import os
import sys
from datetime import datetime
from pathlib import Path

import pytest
from dotenv import load_dotenv

# Load environment from root directory
root_env_path = Path(__file__).parent.parent.parent.parent / ".env"
if root_env_path.exists():
    load_dotenv(root_env_path)


class SupabaseTestRunner:
    """Comprehensive test runner for all Supabase functionality"""

    def __init__(self):
        self.results = {
            "auth_tests": [],
            "database_tests": [],
            "rls_tests": [],
            "integration_tests": [],
            "performance_tests": [],
        }

    async def run_all_tests(self):
        """Run all Supabase tests and generate comprehensive report"""
        print("🚀 Starting Comprehensive Supabase Test Suite")
        print("=" * 60)

        start_time = datetime.now()

        # Test categories in order of dependency
        test_categories = [
            ("Environment Validation", self._validate_environment),
            ("Authentication Tests", self._run_auth_tests),
            ("Database Operations Tests", self._run_database_tests),
            ("Row Level Security Tests", self._run_rls_tests),
            ("Performance Tests", self._run_performance_tests),
        ]

        overall_success = True

        for category_name, test_method in test_categories:
            print(f"\n📋 Running {category_name}...")
            print("-" * 40)

            try:
                success = await test_method()
                if success:
                    print(f"✅ {category_name} PASSED")
                else:
                    print(f"❌ {category_name} FAILED")
                    overall_success = False
            except Exception as e:
                print(f"💥 {category_name} CRASHED: {e}")
                overall_success = False

        total_time = (datetime.now() - start_time).total_seconds()

        # Generate final report
        self._generate_final_report(overall_success, total_time)

        return overall_success

    async def _validate_environment(self):
        """Validate all required environment variables"""
        required_vars = [
            "SUPABASE_URL",
            "SUPABASE_ANON_KEY",
            "SUPABASE_SERVICE_KEY",
            "DATABASE_URL",
            "GOOGLE_AI_API_KEY",
        ]

        missing_vars = []
        for var in required_vars:
            if not os.getenv(var):
                missing_vars.append(var)

        if missing_vars:
            print(f"❌ Missing environment variables: {missing_vars}")
            return False

        print("✅ All environment variables present")

        # Test database connectivity
        try:
            import asyncpg

            conn = await asyncpg.connect(os.getenv("DATABASE_URL"))
            result = await conn.fetchval("SELECT 1")
            await conn.close()

            if result == 1:
                print("✅ Database connection successful")
                return True
            else:
                print("❌ Database connection failed")
                return False

        except Exception as e:
            print(f"❌ Database connection error: {e}")
            return False

    async def _run_auth_tests(self):
        """Run authentication tests using pytest"""
        try:
            # Run auth tests
            exit_code = pytest.main(
                [
                    "tests/integration/test_supabase_auth_real.py",
                    "-v",
                    "--tb=short",
                    "-x",  # Stop on first failure
                ]
            )

            success = exit_code == 0
            self.results["auth_tests"] = ["PASSED" if success else "FAILED"]
            return success

        except Exception as e:
            print(f"Auth tests error: {e}")
            return False

    async def _run_database_tests(self):
        """Run database operation tests"""
        try:
            exit_code = pytest.main(
                [
                    "tests/integration/test_supabase_database_real.py",
                    "-v",
                    "--tb=short",
                    "-x",
                ]
            )

            success = exit_code == 0
            self.results["database_tests"] = ["PASSED" if success else "FAILED"]
            return success

        except Exception as e:
            print(f"Database tests error: {e}")
            return False

    async def _run_rls_tests(self):
        """Run Row Level Security tests"""
        try:
            exit_code = pytest.main(
                [
                    "tests/integration/test_supabase_rls_real.py",
                    "-v",
                    "--tb=short",
                    "-x",
                ]
            )

            success = exit_code == 0
            self.results["rls_tests"] = ["PASSED" if success else "FAILED"]
            return success

        except Exception as e:
            print(f"RLS tests error: {e}")
            return False

    async def _run_performance_tests(self):
        """Run performance tests"""
        try:
            exit_code = pytest.main(
                [
                    "tests/integration/test_supabase_database_real.py::TestSupabaseDatabasePerformance",
                    "tests/integration/test_supabase_rls_real.py::TestSupabaseRLSPerformance",
                    "-v",
                    "--tb=short",
                ]
            )

            success = exit_code == 0
            self.results["performance_tests"] = ["PASSED" if success else "FAILED"]
            return success

        except Exception as e:
            print(f"Performance tests error: {e}")
            return False

    def _generate_final_report(self, overall_success: bool, total_time: float):
        """Generate comprehensive test report"""
        print("\n" + "=" * 60)
        print("🎯 SUPABASE FUNCTIONALITY TEST REPORT")
        print("=" * 60)

        print(f"\n⏱️  Total Test Time: {total_time:.2f} seconds")

        print("\n📊 Test Results Summary:")
        print(
            f"   🔐 Authentication Tests: {'✅ PASSED' if self.results['auth_tests'] and self.results['auth_tests'][0] == 'PASSED' else '❌ FAILED'}"
        )
        print(
            f"   🗄️  Database Tests: {'✅ PASSED' if self.results['database_tests'] and self.results['database_tests'][0] == 'PASSED' else '❌ FAILED'}"
        )
        print(
            f"   🛡️  RLS Security Tests: {'✅ PASSED' if self.results['rls_tests'] and self.results['rls_tests'][0] == 'PASSED' else '❌ FAILED'}"
        )
        print(
            f"   ⚡ Performance Tests: {'✅ PASSED' if self.results['performance_tests'] and self.results['performance_tests'][0] == 'PASSED' else '❌ FAILED'}"
        )

        if overall_success:
            print("\n🎉 OVERALL RESULT: ✅ ALL TESTS PASSED")
            print("\n🔒 SUPABASE FUNCTIONALITY IS VALIDATED AND READY TO FREEZE")
            print("\n✅ Verified Components:")
            print("   • User registration and authentication")
            print("   • JWT token validation and refresh")
            print("   • Database CRUD operations")
            print("   • Data constraints and triggers")
            print("   • Multi-tenant data isolation (RLS)")
            print("   • Role-based access control")
            print("   • SQL injection protection")
            print("   • Performance benchmarks")

            print("\n🚀 READY FOR NEXT PHASE: Agent Workflow Testing")

        else:
            print("\n❌ OVERALL RESULT: TESTS FAILED")
            print("\n⚠️  SUPABASE FUNCTIONALITY REQUIRES FIXES BEFORE PROCEEDING")
            print("\n🔧 Next Steps:")
            print("   1. Review failed test output above")
            print("   2. Fix identified issues")
            print("   3. Re-run tests until all pass")
            print("   4. Only proceed to agent testing after 100% pass rate")

        print("\n" + "=" * 60)


async def main():
    """Main test runner entry point"""
    runner = SupabaseTestRunner()
    success = await runner.run_all_tests()

    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    asyncio.run(main())
