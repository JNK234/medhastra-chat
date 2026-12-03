#!/usr/bin/env python3
"""
ABOUTME: Script to apply audit trigger fix to Supabase database
ABOUTME: Executes SQL to fix the training_sessions audit trigger issue
"""

import os
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

import asyncio
from src.database.connection import supabase_client

async def apply_audit_fix():
    """Apply the audit trigger fix to the database"""

    # Read the SQL fix
    with open('fix_audit_trigger.sql', 'r') as f:
        sql_fix = f.read()

    try:
        # Execute the SQL fix using the service client
        result = supabase_client.service_client.rpc('exec_sql', {'sql': sql_fix}).execute()
        print("✅ Audit trigger fix applied successfully")
        print(f"Result: {result}")
        return True
    except Exception as e:
        print(f"❌ Error applying audit trigger fix: {e}")
        # Try alternative approach with manual SQL execution
        try:
            # Use direct SQL execution through the postgrest client
            result = supabase_client.service_client.postgrest.rpc('exec_sql', {'sql': sql_fix}).execute()
            print("✅ Audit trigger fix applied successfully (alternative method)")
            return True
        except Exception as e2:
            print(f"❌ Alternative method also failed: {e2}")
            print("Manual database access required to apply fix")
            return False

if __name__ == "__main__":
    success = asyncio.run(apply_audit_fix())
    sys.exit(0 if success else 1)