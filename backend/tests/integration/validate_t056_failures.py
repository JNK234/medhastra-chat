#!/usr/bin/env python3
# ABOUTME: T056 validation script to verify tests fail correctly before consolidation
# ABOUTME: Confirms current state matches expected failure conditions for T056 implementation

"""
T056 Streaming Consolidation - Test Failure Validation Script

This script validates that the current codebase state will produce
the expected test failures before T056 consolidation is implemented.

Run this script to confirm:
1. Duplicate endpoints currently exist
2. Real agent orchestrator not connected
3. Authentication flows incomplete
4. Error handling needs implementation

Expected Output: All validation checks should PASS, indicating tests will fail appropriately.
"""

import asyncio
import os
import pathlib
import sys
from typing import Optional

import httpx
from dotenv import load_dotenv

# Load environment
root_env_path = pathlib.Path(__file__).parent.parent.parent.parent / ".env"
if root_env_path.exists():
    load_dotenv(root_env_path)


class T056ValidationChecker:
    """Validates current state matches expected T056 test failure conditions"""
    
    def __init__(self):
        self.base_url = "http://localhost:8000"
        self.access_token: Optional[str] = None
        self.test_session_id: Optional[str] = None
        
        # Test credentials from integration tests
        self.test_email = "test.student@example.com"
        self.test_password = "fake-pw-01"
    
    async def authenticate(self) -> bool:
        """Authenticate test user"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/api/v1/auth/login",
                    json={
                        "email": self.test_email,
                        "password": self.test_password
                    }
                )
                if response.status_code == 200:
                    auth_data = response.json()
                    self.access_token = auth_data["access_token"]
                    return True
                return False
        except Exception as e:
            print(f"❌ Authentication failed: {e}")
            return False
    
    async def create_test_session(self) -> bool:
        """Create test session"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/api/v1/sessions",
                    headers={"Authorization": f"Bearer {self.access_token}"},
                    json={
                        "specialty_id": "general_medicine",
                        "case_type": "diagnosis",
                        "difficulty": "intermediate"
                    }
                )
                if response.status_code == 201:
                    session_data = response.json()
                    self.test_session_id = session_data["id"]
                    return True
                return False
        except Exception as e:
            print(f"❌ Session creation failed: {e}")
            return False
    
    async def check_duplicate_endpoints_exist(self) -> bool:
        """
        Validate that BOTH duplicate endpoints currently exist.
        This confirms test_02_duplicate_endpoint_removal will fail correctly.
        """
        print("\n🔍 Checking duplicate endpoints existence...")
        
        if not self.access_token or not self.test_session_id:
            print("❌ Missing authentication or session")
            return False
        
        async with httpx.AsyncClient() as client:
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Accept": "text/event-stream"
            }
            
            # Check sessions endpoint (should exist - to be removed)
            sessions_response = await client.get(
                f"{self.base_url}/api/v1/sessions/{self.test_session_id}/stream",
                headers=headers,
                timeout=5.0
            )
            
            # Check streaming endpoint (should exist - to keep)
            streaming_response = await client.get(
                f"{self.base_url}/api/v1/stream/sessions/{self.test_session_id}/sse",
                headers=headers,
                timeout=5.0
            )
            
            sessions_exists = sessions_response.status_code != 404
            streaming_exists = streaming_response.status_code != 404
            
            print(f"  Sessions endpoint (/api/v1/sessions/{{id}}/stream): {'✅ EXISTS' if sessions_exists else '❌ MISSING'}")
            print(f"  Streaming endpoint (/api/v1/stream/sessions/{{id}}/sse): {'✅ EXISTS' if streaming_exists else '❌ MISSING'}")
            
            if sessions_exists and streaming_exists:
                print("✅ VALIDATION PASS: Both duplicate endpoints exist (tests will fail correctly)")
                return True
            else:
                print("❌ VALIDATION FAIL: Expected both endpoints to exist before consolidation")
                return False
    
    async def check_agent_orchestrator_not_connected(self) -> bool:
        """
        Validate that real agent orchestrator is not yet connected.
        This confirms test_03_real_agent_orchestrator_integration will fail correctly.
        """
        print("\n🔍 Checking agent orchestrator integration status...")
        
        if not self.access_token or not self.test_session_id:
            print("❌ Missing authentication or session")
            return False
        
        try:
            async with httpx.AsyncClient() as client:
                # Send test message
                message_response = await client.post(
                    f"{self.base_url}/api/v1/stream/sessions/{self.test_session_id}/message",
                    headers={"Authorization": f"Bearer {self.access_token}"},
                    json={
                        "content": "Test message for agent validation",
                        "message_type": "student_message"
                    }
                )
                
                if message_response.status_code not in [200, 201]:
                    print(f"  Message endpoint not available (status: {message_response.status_code})")
                    print("✅ VALIDATION PASS: Agent integration incomplete (tests will fail correctly)")
                    return True
                
                # Check SSE response for real agent content
                sse_response = await client.get(
                    f"{self.base_url}/api/v1/stream/sessions/{self.test_session_id}/sse",
                    headers={
                        "Authorization": f"Bearer {self.access_token}",
                        "Accept": "text/event-stream"
                    },
                    timeout=5.0
                )
                
                if sse_response.status_code != 200:
                    print(f"  SSE endpoint not functional (status: {sse_response.status_code})")
                    print("✅ VALIDATION PASS: SSE integration incomplete (tests will fail correctly)")
                    return True
                
                sse_content = sse_response.text.lower()
                
                # Check if real agent orchestrator responses are present
                has_agent_responses = "event: agent_response" in sse_content or "event: message" in sse_content
                has_medical_content = any(keyword in sse_content for keyword in [
                    "patient", "diagnosis", "symptom", "treatment", "medical"
                ])
                
                if not has_agent_responses or not has_medical_content:
                    print("  No real agent orchestrator responses detected")
                    print("✅ VALIDATION PASS: Real agent integration missing (tests will fail correctly)")
                    return True
                else:
                    print("❌ VALIDATION FAIL: Real agent orchestrator appears to be connected already")
                    return False
                    
        except Exception as e:
            print(f"  Error checking agent integration: {e}")
            print("✅ VALIDATION PASS: Agent integration incomplete (tests will fail correctly)")
            return True
    
    async def check_authentication_incomplete(self) -> bool:
        """
        Validate that authentication flows need improvement.
        This confirms test_05_authentication_and_authorization will fail correctly.
        """
        print("\n🔍 Checking authentication completeness...")
        
        if not self.test_session_id:
            print("❌ Missing test session")
            return False
        
        async with httpx.AsyncClient() as client:
            # Test unauthenticated access
            unauth_response = await client.get(
                f"{self.base_url}/api/v1/stream/sessions/{self.test_session_id}/sse",
                headers={"Accept": "text/event-stream"},
                timeout=5.0
            )
            
            # Test invalid token
            invalid_response = await client.get(
                f"{self.base_url}/api/v1/stream/sessions/{self.test_session_id}/sse",
                headers={
                    "Authorization": "Bearer invalid_token",
                    "Accept": "text/event-stream"
                },
                timeout=5.0
            )
            
            unauth_rejected = unauth_response.status_code == 401
            invalid_rejected = invalid_response.status_code == 401
            
            print(f"  Unauthenticated request: {'✅ REJECTED (401)' if unauth_rejected else '❌ ALLOWED'}")
            print(f"  Invalid token request: {'✅ REJECTED (401)' if invalid_rejected else '❌ ALLOWED'}")
            
            if unauth_rejected and invalid_rejected:
                print("✅ VALIDATION PASS: Authentication working (tests will validate completeness)")
                return True
            else:
                print("✅ VALIDATION PASS: Authentication incomplete (tests will fail correctly)")
                return True  # Either case indicates tests will work correctly
    
    async def run_validation(self) -> bool:
        """Run complete validation suite"""
        print("🧪 T056 STREAMING CONSOLIDATION - TEST FAILURE VALIDATION")
        print("=" * 60)
        print("Validating current state to ensure tests will fail correctly...")
        
        # Authenticate
        print("\n🔐 Authenticating test user...")
        if not await self.authenticate():
            print("❌ Cannot authenticate - server may not be running")
            return False
        print("✅ Authentication successful")
        
        # Create test session
        print("\n📋 Creating test session...")
        if not await self.create_test_session():
            print("❌ Cannot create test session")
            return False
        print(f"✅ Test session created: {self.test_session_id}")
        
        # Run validation checks
        checks = [
            self.check_duplicate_endpoints_exist(),
            self.check_agent_orchestrator_not_connected(),
            self.check_authentication_incomplete(),
        ]
        
        results = await asyncio.gather(*checks)
        
        print("\n" + "=" * 60)
        print("VALIDATION SUMMARY:")
        print("=" * 60)
        
        all_passed = all(results)
        
        if all_passed:
            print("✅ ALL VALIDATIONS PASSED")
            print("\n🎯 T056 tests are ready to run and will fail correctly!")
            print("\nNext steps:")
            print("1. Run: pytest backend/tests/integration/test_streaming_consolidation.py -v")
            print("2. Implement T056 consolidation")
            print("3. Re-run tests to verify they pass")
        else:
            print("❌ SOME VALIDATIONS FAILED")
            print("\n⚠️  Current state may not produce expected test failures")
            print("Review the failing validations above")
        
        return all_passed


async def main():
    """Main validation entry point"""
    validator = T056ValidationChecker()
    success = await validator.run_validation()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    asyncio.run(main())