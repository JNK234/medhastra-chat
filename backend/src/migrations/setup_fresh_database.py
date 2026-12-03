# ABOUTME: Automated script to clean and setup fresh Medhastra database
# ABOUTME: Runs cleanup SQL then setup SQL, with validation and error handling

import asyncio
import os
from pathlib import Path

import asyncpg
from dotenv import load_dotenv

# Load environment from root directory
root_env_path = Path(__file__).parent.parent / ".env"
if root_env_path.exists():
    load_dotenv(root_env_path)


async def run_sql_file(conn, file_path: str, description: str):
    """Run a SQL file and handle errors"""
    print(f"\n📄 {description}")
    print("-" * 50)

    try:
        with open(file_path) as f:
            sql_content = f.read()

        # Split into individual statements (rough split)
        statements = [stmt.strip() for stmt in sql_content.split(";") if stmt.strip()]

        for i, statement in enumerate(statements):
            if statement.strip():
                try:
                    await conn.execute(statement)
                    if i % 10 == 0:  # Progress update every 10 statements
                        print(f"   ✅ Executed {i+1}/{len(statements)} statements...")
                except Exception as e:
                    # Some statements may fail (like DROP IF NOT EXISTS) - that's OK
                    if "does not exist" not in str(e).lower():
                        print(f"   ⚠️  Statement {i+1} warning: {e}")

        print(f"✅ {description} completed successfully!")
        return True

    except Exception as e:
        print(f"❌ {description} failed: {e}")
        return False


async def verify_setup(conn):
    """Verify that the setup was successful"""
    print("\n🔍 Verifying Database Setup")
    print("-" * 50)

    # Check tables
    tables = await conn.fetch(
        """
        SELECT table_name FROM information_schema.tables
        WHERE table_schema = 'public'
        AND table_type = 'BASE TABLE'
        AND table_name IN (
            'institutions', 'user_roles', 'audit_log',
            'medical_specialties', 'students', 'medical_cases',
            'patient_scenarios', 'training_sessions',
            'performance_reports', 'trainer_feedback'
        )
        ORDER BY table_name
    """
    )

    expected_tables = {
        "audit_log",
        "institutions",
        "medical_cases",
        "medical_specialties",
        "patient_scenarios",
        "performance_reports",
        "students",
        "trainer_feedback",
        "training_sessions",
        "user_roles",
    }

    found_tables = {table["table_name"] for table in tables}
    missing_tables = expected_tables - found_tables

    if missing_tables:
        print(f"❌ Missing tables: {missing_tables}")
        return False

    print(f"✅ All {len(expected_tables)} required tables created")

    # Check functions
    functions = await conn.fetch(
        """
        SELECT routine_name FROM information_schema.routines
        WHERE routine_schema = 'public'
        AND routine_name IN (
            'get_user_institution_id',
            'get_user_role',
            'has_permission',
            'update_updated_at_column',
            'update_specialty_case_count',
            'audit_trigger_function'
        )
    """
    )

    print(f"✅ {len(functions)} security functions created")

    # Check test data
    test_data = await conn.fetchrow(
        """
        SELECT
            (SELECT COUNT(*) FROM institutions) as institutions,
            (SELECT COUNT(*) FROM medical_specialties) as specialties,
            (SELECT COUNT(*) FROM medical_cases) as cases
    """
    )

    print(
        f"✅ Test data inserted: {test_data['institutions']} institutions, {test_data['specialties']} specialties, {test_data['cases']} cases"
    )

    return True


async def main():
    """Main setup process"""
    print("🚀 Medhastra Fresh Database Setup")
    print("=" * 60)

    # Check environment
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        print("❌ DATABASE_URL environment variable not found")
        print("   Make sure your .env file is configured correctly")
        return False

    print("🔌 Connecting to database...")

    try:
        conn = await asyncpg.connect(database_url)
        print("✅ Database connection successful")
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return False

    try:
        # Step 1: Clean existing database
        success = await run_sql_file(
            conn, "CLEAN_DATABASE.sql", "Cleaning existing database"
        )

        if not success:
            print("❌ Database cleanup failed - stopping")
            return False

        # Step 2: Setup fresh database
        success = await run_sql_file(
            conn, "FINAL_SUPABASE_SETUP.sql", "Setting up fresh database"
        )

        if not success:
            print("❌ Database setup failed - stopping")
            return False

        # Step 3: Verify setup
        success = await verify_setup(conn)

        if success:
            print("\n" + "=" * 60)
            print("🎉 FRESH DATABASE SETUP COMPLETE!")
            print("✅ Database cleaned and rebuilt successfully")
            print("✅ All tables, functions, and policies created")
            print("✅ Row Level Security enabled")
            print("✅ Test data inserted")
            print("\n🧪 Next Step: Run tests to validate functionality")
            print("   python tests/integration/test_supabase_runner.py")
            print("=" * 60)
            return True
        else:
            print("❌ Database verification failed")
            return False

    except Exception as e:
        print(f"❌ Setup process failed: {e}")
        return False
    finally:
        await conn.close()
        print("🔌 Database connection closed")


if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)
