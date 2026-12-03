#!/usr/bin/env python3
"""
Implementation validation for T054a, T055, T056
"""
import os
import sys
import importlib.util
from pathlib import Path

def validate_students_router():
    """Validate T054a - Students router registration"""
    print("=== T054a: Students Router Registration ===")
    
    try:
        # Check if students router import exists in __init__.py
        init_path = Path("src/api/__init__.py")
        if not init_path.exists():
            print("❌ API __init__.py not found")
            return False
            
        with open(init_path, 'r') as f:
            content = f.read()
            
        students_import = "from .students import router as students_router" in content
        students_include = "api_router.include_router(students_router)" in content
        
        print(f"  Students import present: {'✅' if students_import else '❌'}")
        print(f"  Students router included: {'✅' if students_include else '❌'}")
        
        # Check if students.py exists
        students_path = Path("src/api/students.py")
        students_exists = students_path.exists()
        print(f"  Students module exists: {'✅' if students_exists else '❌'}")
        
        result = students_import and students_include and students_exists
        print(f"  T054a Status: {'✅ COMPLETED' if result else '❌ INCOMPLETE'}")
        return result
        
    except Exception as e:
        print(f"❌ Error validating students router: {e}")
        return False

def validate_chat_endpoint():
    """Validate T055 - Chat endpoint agent integration"""
    print("\n=== T055: Chat Endpoint Agent Integration ===")
    
    try:
        # Check sessions.py for chat endpoint
        sessions_path = Path("src/api/sessions.py")
        if not sessions_path.exists():
            print("❌ Sessions API not found")
            return False
            
        with open(sessions_path, 'r') as f:
            content = f.read()
        
        # Check for chat endpoint
        has_chat_endpoint = "/chat" in content and "@router.post" in content
        print(f"  Chat endpoint exists: {'✅' if has_chat_endpoint else '❌'}")
        
        # Check if it uses agent_integration_service (not mock)
        uses_agent_integration = "agent_integration_service" in content
        uses_mock = "mock" in content.lower()
        
        print(f"  Uses agent integration service: {'✅' if uses_agent_integration else '❌'}")
        print(f"  Contains mock references: {'⚠️' if uses_mock else '✅'}")
        
        # Check if agent_integration.py exists
        agent_integration_path = Path("src/services/agent_integration.py")
        agent_integration_exists = agent_integration_path.exists()
        print(f"  Agent integration service exists: {'✅' if agent_integration_exists else '❌'}")
        
        result = has_chat_endpoint and uses_agent_integration and agent_integration_exists
        print(f"  T055 Status: {'✅ COMPLETED' if result else '❌ INCOMPLETE'}")
        return result
        
    except Exception as e:
        print(f"❌ Error validating chat endpoint: {e}")
        return False

def validate_streaming_consolidation():
    """Validate T056 - SSE streaming consolidation"""  
    print("\n=== T056: SSE Streaming Consolidation ===")
    
    try:
        # Check streaming.py exists
        streaming_path = Path("src/api/streaming.py")
        streaming_exists = streaming_path.exists()
        print(f"  Streaming module exists: {'✅' if streaming_exists else '❌'}")
        
        if streaming_exists:
            with open(streaming_path, 'r') as f:
                streaming_content = f.read()
            
            # Check for SSE endpoint
            has_sse_endpoint = "/sse" in streaming_content and "EventSourceResponse" in streaming_content
            print(f"  SSE endpoint exists: {'✅' if has_sse_endpoint else '❌'}")
            
            # Check for streaming service integration
            uses_streaming_service = "streaming_service" in streaming_content
            print(f"  Uses streaming service: {'✅' if uses_streaming_service else '❌'}")
        else:
            has_sse_endpoint = uses_streaming_service = False
        
        # Check sessions.py for duplicate removal
        sessions_path = Path("src/api/sessions.py")
        duplicate_removed = True
        if sessions_path.exists():
            with open(sessions_path, 'r') as f:
                sessions_content = f.read()
            
            # Look for evidence of duplicate removal
            duplicate_removed = "REMOVED: Duplicate streaming endpoint" in sessions_content
            print(f"  Duplicate endpoint removed: {'✅' if duplicate_removed else '❌'}")
        
        # Check streaming service exists
        streaming_service_path = Path("src/services/streaming_service.py")
        streaming_service_exists = streaming_service_path.exists()
        print(f"  Streaming service exists: {'✅' if streaming_service_exists else '❌'}")
        
        # Check if streaming router is registered
        init_path = Path("src/api/__init__.py")
        streaming_registered = False
        if init_path.exists():
            with open(init_path, 'r') as f:
                init_content = f.read()
            streaming_registered = "streaming_router" in init_content
            print(f"  Streaming router registered: {'✅' if streaming_registered else '❌'}")
        
        result = (streaming_exists and has_sse_endpoint and uses_streaming_service and 
                 duplicate_removed and streaming_service_exists and streaming_registered)
        print(f"  T056 Status: {'✅ COMPLETED' if result else '❌ INCOMPLETE'}")
        return result
        
    except Exception as e:
        print(f"❌ Error validating streaming consolidation: {e}")
        return False

def main():
    """Main validation function"""
    print("MEDHASTRA IMPLEMENTATION VALIDATION")
    print("=" * 50)
    
    # Change to backend directory  
    os.chdir('/workspace/medhastra/backend')
    
    # Validate each task
    t054a_ok = validate_students_router()
    t055_ok = validate_chat_endpoint()
    t056_ok = validate_streaming_consolidation()
    
    # Summary
    print("\n" + "=" * 50)
    print("VALIDATION SUMMARY:")
    print(f"T054a (Students Router): {'✅ PASS' if t054a_ok else '❌ FAIL'}")
    print(f"T055 (Chat Endpoint): {'✅ PASS' if t055_ok else '❌ FAIL'}")
    print(f"T056 (Streaming Consolidation): {'✅ PASS' if t056_ok else '❌ FAIL'}")
    
    overall_status = t054a_ok and t055_ok and t056_ok
    print(f"\nOVERALL STATUS: {'✅ ALL TASKS COMPLETED' if overall_status else '❌ SOME TASKS INCOMPLETE'}")
    
    return overall_status

if __name__ == "__main__":
    main()