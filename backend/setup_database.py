# ABOUTME: Database setup script for Medhastra real testing
# ABOUTME: Creates tables, inserts test data, and validates Supabase connection

import asyncio
import os

# Load environment variables from root directory
import pathlib
import sys
from uuid import uuid4

import asyncpg
from dotenv import load_dotenv

root_env_path = pathlib.Path(__file__).parent.parent / ".env"
backend_env_path = pathlib.Path(__file__).parent / ".env"

# Try root .env first, then fallback to backend .env
if root_env_path.exists():
    load_dotenv(root_env_path)
elif backend_env_path.exists():
    load_dotenv(backend_env_path)
else:
    load_dotenv()  # Load from current directory as fallback


async def setup_database():
    """Setup Medhastra database with required tables and test data"""

    # Database connection
    DATABASE_URL = os.getenv("DATABASE_URL")
    if not DATABASE_URL:
        print("❌ ERROR: DATABASE_URL not found in environment variables")
        sys.exit(1)

    print("🔌 Connecting to database...")
    try:
        conn = await asyncpg.connect(DATABASE_URL)
        print("✅ Database connected successfully")
    except Exception as e:
        print(f"❌ Failed to connect to database: {e}")
        sys.exit(1)

    try:
        # Run migrations
        print("\n📦 Running database migrations...")

        # Read and execute migration files
        migration_files = [
            "src/migrations/001_initial_schema.sql",
            "src/migrations/002_security_foundation.sql",
        ]

        for migration_file in migration_files:
            if os.path.exists(migration_file):
                print(f"   Executing: {migration_file}")
                with open(migration_file) as f:
                    migration_sql = f.read()
                await conn.execute(migration_sql)
            else:
                print(f"   ⚠️  Migration file not found: {migration_file}")

        # Apply audit trigger fix
        fix_file = "fix_audit_trigger.sql"
        if os.path.exists(fix_file):
            print(f"   Applying fix: {fix_file}")
            with open(fix_file) as f:
                fix_sql = f.read()
            await conn.execute(fix_sql)
        else:
            print(f"   ⚠️  Fix file not found: {fix_file}")

        # Insert test data
        print("\n🏥 Creating test institution...")
        institution_id = str(uuid4())
        await conn.execute(
            """
            INSERT INTO institutions (id, name, domain, institution_type, max_students)
            VALUES ($1, 'Test Medical School', 'test-med.edu', 'medical_school', 1000)
            ON CONFLICT (domain) DO NOTHING
        """,
            institution_id,
        )

        print("🩺 Creating test medical specialty...")
        specialty_id = str(uuid4())
        await conn.execute(
            """
            INSERT INTO medical_specialties (id, name, description, case_count)
            VALUES ($1, 'Cardiology', 'Heart and cardiovascular system disorders', 5)
            ON CONFLICT (name) DO NOTHING
        """,
            specialty_id,
        )

        print("📚 Creating test medical case...")
        case_id = str(uuid4())
        await conn.execute(
            """
            INSERT INTO medical_cases (
                id, title, specialty_id, difficulty_level,
                patient_background, presenting_symptoms, expected_findings,
                correct_diagnoses, treatment_protocols, learning_objectives,
                case_content, created_by, is_active
            ) VALUES (
                $1, 'Acute Chest Pain Assessment', $2, 'intermediate',
                $3, $4, $5, $6, $7, $8, $9, $10, true
            ) ON CONFLICT (title, specialty_id) DO NOTHING
        """,
            case_id,
            specialty_id,
            '{"age": 45, "gender": "male", "medical_history": ["hypertension", "diabetes"]}',
            ["chest pain", "shortness of breath", "diaphoresis"],
            '{"physical_exam": {"heart_rate": "elevated", "blood_pressure": "normal"}}',
            ["myocardial infarction", "unstable angina", "pulmonary embolism"],
            '{"emergency": ["ECG", "cardiac_enzymes", "chest_X-ray"]}',
            ["assess chest pain", "differential diagnosis", "emergency protocols"],
            '{"scenario": "Patient presents to ER with acute onset chest pain"}',
            institution_id,
        )

        # Verify tables were created
        print("\n✅ Verifying database setup...")
        tables = await conn.fetch(
            """
            SELECT table_name FROM information_schema.tables
            WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
            ORDER BY table_name
        """
        )

        print("📋 Created tables:")
        for table in tables:
            print(f"   • {table['table_name']}")

        print("\n🎉 Database setup complete!")
        print(f"   • Institution ID: {institution_id}")
        print(f"   • Specialty ID: {specialty_id}")
        print(f"   • Test Case ID: {case_id}")

    except Exception as e:
        print(f"❌ Error during database setup: {e}")
        raise
    finally:
        await conn.close()
        print("🔌 Database connection closed")


if __name__ == "__main__":
    print("🚀 Medhastra Database Setup")
    print("=" * 40)
    asyncio.run(setup_database())
