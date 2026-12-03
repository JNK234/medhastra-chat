#!/usr/bin/env python3
"""
Route validation script to check current endpoint availability
"""
import sys
import os
sys.path.append(os.path.dirname(__file__))

from src.main import app

def check_routes():
    """Check available routes in the FastAPI app"""
    print("=== MEDHASTRA ROUTE ANALYSIS ===\n")
    
    routes = []
    for route in app.routes:
        if hasattr(route, 'methods') and hasattr(route, 'path'):
            methods = list(route.methods) if route.methods else ['Unknown']
            routes.append((route.path, methods, getattr(route, 'name', 'unnamed')))
    
    # Sort by path for easier analysis
    routes.sort(key=lambda x: x[0])
    
    print("All Routes:")
    print("-" * 60)
    for path, methods, name in routes:
        method_str = ', '.join(methods)
        print(f"{method_str:<15} {path:<40} ({name})")
    
    print(f"\nTotal routes: {len(routes)}")
    
    # Check specific endpoints mentioned in tasks
    print("\n=== TASK VERIFICATION ===\n")
    
    # T054a: Students router endpoints
    students_routes = [r for r in routes if '/students' in r[0]]
    print("T054a - Students Router Registration:")
    if students_routes:
        print("  ✅ Students router IS registered:")
        for path, methods, name in students_routes:
            print(f"    {', '.join(methods)} {path}")
    else:
        print("  ❌ Students router NOT found")
    
    # T055: Chat endpoint
    chat_routes = [r for r in routes if '/chat' in r[0]]
    print("\nT055 - Chat Endpoint:")
    if chat_routes:
        print("  ✅ Chat endpoint IS available:")
        for path, methods, name in chat_routes:
            print(f"    {', '.join(methods)} {path}")
    else:
        print("  ❌ Chat endpoint NOT found")
    
    # T056: Streaming consolidation
    streaming_routes = [r for r in routes if '/stream' in r[0]]
    duplicate_stream_routes = [r for r in routes if '/sessions/' in r[0] and 'stream' in r[0]]
    
    print("\nT056 - SSE Streaming Consolidation:")
    if streaming_routes:
        print("  ✅ Consolidated streaming endpoints found:")
        for path, methods, name in streaming_routes:
            print(f"    {', '.join(methods)} {path}")
    else:
        print("  ❌ Consolidated streaming endpoints NOT found")
    
    if duplicate_stream_routes:
        print("  ⚠️  Duplicate streaming endpoints still exist:")
        for path, methods, name in duplicate_stream_routes:
            if '/stream' in path and '/sessions/' in path:
                print(f"    {', '.join(methods)} {path}")
    else:
        print("  ✅ No duplicate streaming endpoints found")

if __name__ == "__main__":
    check_routes()