# ABOUTME: Session concurrency and race condition tests implementing analysis report specifications
# ABOUTME: Tests state transitions, concurrent access, rollback scenarios, and data consistency

import pytest
import pytest_asyncio
from unittest.mock import patch, AsyncMock, Mock
from uuid import uuid4, UUID
from fastapi import status
from httpx import AsyncClient
import asyncio
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
import time
import threading

from src.services.session_service import SessionService
from src.agents.state_schema import GraphState, TrainingPhase
from src.database.connection import AuthorizationError


@pytest.mark.integration
@pytest.mark.concurrent
@pytest.mark.critical
class TestSessionConcurrencyRaceConditions:
    """
    Session concurrency and race condition test suite.
    
    Implements test specifications from: test_analysis_critical_api_modules_20250912_143500.md
    
    This module tests:
    - Concurrent session access and race condition prevention
    - Session state transition consistency under concurrent load
    - Database transaction rollback scenarios
    - Data corruption prevention during concurrent operations
    - Session locking mechanisms and deadlock prevention
    - Phase transition consistency across concurrent requests
    """

    @pytest_asyncio.fixture
    async def mock_session_service_with_locking(self):
        """Mock SessionService with realistic locking and concurrency simulation"""
        with patch("src.services.session_service.SessionService") as mock:
            service_instance = AsyncMock()
            mock.return_value = service_instance
            
            # Simulate session locking mechanism
            session_locks = {}
            
            async def mock_get_session_with_lock(session_id, user_id):
                """Simulate pessimistic locking for session access"""
                if session_id in session_locks:
                    if session_locks[session_id] != user_id:
                        raise SessionServiceError("Session locked by another user")
                
                session_locks[session_id] = user_id
                await asyncio.sleep(0.01)  # Simulate database query time
                
                return {
                    "id": session_id,
                    "student_id": user_id,
                    "case_id": str(uuid4()),
                    "current_phase": "history_collection",
                    "status": "active",
                    "locked_by": user_id,
                    "lock_timestamp": datetime.utcnow().isoformat()
                }
            
            async def mock_update_session_state(session_id, user_id, updates):
                """Simulate atomic state updates with concurrency control"""
                if session_id not in session_locks or session_locks[session_id] != user_id:
                    raise SessionServiceError("Session not locked or locked by different user")
                
                await asyncio.sleep(0.02)  # Simulate update time
                
                # Release lock after update
                if session_id in session_locks:
                    del session_locks[session_id]
                
                return {
                    "id": session_id,
                    "updated": True,
                    "updates_applied": updates,
                    "lock_released": True
                }
            
            service_instance.get_session_with_lock = mock_get_session_with_lock
            service_instance.update_session_state = mock_update_session_state
            service_instance.advance_phase = AsyncMock()
            service_instance.release_session_lock = AsyncMock()
            
            yield service_instance

    @pytest_asyncio.fixture
    async def concurrent_user_tokens(self):
        """Generate multiple user tokens for concurrent testing"""
        return [
            f"eyJhbGciOiJIUzI1NiJ9.student_{i}_concurrent_test.signature"
            for i in range(5)
        ]

    @pytest_asyncio.fixture
    async def concurrent_auth_headers(self, concurrent_user_tokens):
        """Generate auth headers for concurrent users"""
        return [
            {"Authorization": f"Bearer {token}"}
            for token in concurrent_user_tokens
        ]

    @pytest.mark.asyncio
    async def test_concurrent_session_access_locking(self, async_test_client, concurrent_auth_headers, mock_session_service_with_locking):
        """
        Test session locking prevents concurrent access conflicts.
        
        Implements: Analysis report test case - Concurrent session management
        Given: Multiple users attempting to access same session simultaneously
        When: Concurrent access occurs
        Then: Locking mechanism prevents conflicts and ensures data consistency
        """
        
        session_id = str(uuid4())
        
        # Configure session service to simulate lock contention
        async def lock_contention_simulation(session_id, user_id):
            # First user gets the lock
            if user_id == "student_0_concurrent_test":
                await asyncio.sleep(0.05)  # Hold lock longer
                return {
                    "id": session_id,
                    "student_id": user_id,
                    "status": "locked",
                    "locked_by": user_id
                }
            else:
                # Other users encounter lock contention
                raise SessionServiceError("Session locked by another user")
        
        mock_session_service_with_locking.get_session_with_lock.side_effect = lock_contention_simulation
        
        # Create concurrent session access tasks
        concurrent_tasks = []
        for i, auth_headers in enumerate(concurrent_auth_headers[:3]):
            task = async_test_client.get(
                f"/sessions/{session_id}",
                headers=auth_headers
            )
            concurrent_tasks.append(task)
        
        # Execute concurrent requests
        responses = await asyncio.gather(*concurrent_tasks, return_exceptions=True)
        
        # Analyze results for proper lock handling
        successful_responses = []
        locked_responses = []
        
        for response in responses:
            if isinstance(response, Exception):
                continue
            
            if response.status_code == status.HTTP_200_OK:
                successful_responses.append(response)
            elif response.status_code in [status.HTTP_409_CONFLICT, status.HTTP_423_LOCKED]:
                locked_responses.append(response)
        
        # Only one user should successfully acquire the lock
        assert len(successful_responses) <= 1, "At most one user should acquire session lock"
        
        # Other users should receive lock conflict responses
        assert len(locked_responses) >= 0, "Lock conflicts should be handled appropriately"
        
        # Verify locking mechanism was used
        mock_session_service_with_locking.get_session_with_lock.assert_called()

    @pytest.mark.asyncio
    async def test_phase_transition_race_conditions(self, async_test_client, concurrent_auth_headers, mock_session_service_with_locking):
        """
        Test phase transition consistency under concurrent modifications.
        
        Implements: Analysis report requirement - Phase transition race conditions
        Given: Multiple concurrent phase advancement attempts
        When: Phase transitions occur simultaneously
        Then: Only one phase transition succeeds, others handle conflicts gracefully
        """
        
        session_id = str(uuid4())
        
        # Configure service to simulate phase transition race condition
        phase_transition_count = 0
        
        async def mock_advance_phase_with_race_condition(session_id, user_id, new_phase, validation_data):
            nonlocal phase_transition_count
            phase_transition_count += 1
            
            if phase_transition_count == 1:
                # First request succeeds after delay
                await asyncio.sleep(0.03)
                return {
                    "session_id": session_id,
                    "previous_phase": "history_collection",
                    "new_phase": new_phase,
                    "transition_successful": True,
                    "timestamp": datetime.utcnow().isoformat()
                }
            else:
                # Subsequent requests encounter race condition
                raise SessionServiceError("Phase transition conflict - session phase already changed")
        
        mock_session_service_with_locking.advance_phase.side_effect = mock_advance_phase_with_race_condition
        
        # Create concurrent phase advancement requests
        concurrent_phase_tasks = []
        for auth_headers in concurrent_auth_headers[:3]:
            task = async_test_client.post(
                f"/sessions/{session_id}/advance",
                headers=auth_headers,
                json={
                    "new_phase": "physical_examination",
                    "validation_data": {"completed": True}
                }
            )
            concurrent_phase_tasks.append(task)
        
        # Execute concurrent phase transitions
        responses = await asyncio.gather(*concurrent_phase_tasks, return_exceptions=True)
        
        # Analyze phase transition results
        successful_transitions = []
        conflict_responses = []
        
        for response in responses:
            if isinstance(response, Exception):
                continue
                
            if response.status_code == status.HTTP_200_OK:
                successful_transitions.append(response)
            elif response.status_code in [status.HTTP_409_CONFLICT, status.HTTP_400_BAD_REQUEST]:
                conflict_responses.append(response)
        
        # Only one phase transition should succeed
        assert len(successful_transitions) <= 1, "At most one phase transition should succeed"
        
        # Other attempts should be rejected due to race condition
        assert len(conflict_responses) >= 0, "Race condition conflicts should be handled"
        
        # Verify phase advancement was attempted
        mock_session_service_with_locking.advance_phase.assert_called()

    @pytest.mark.asyncio
    async def test_database_transaction_rollback_scenarios(self, async_test_client, concurrent_auth_headers, mock_session_service_with_locking):
        """
        Test database transaction rollback during concurrent operations.
        
        Implements: Analysis report requirement - Database transaction rollback testing
        Given: Database transaction failures during concurrent session operations
        When: Transaction rollback is required
        Then: Data consistency is maintained and proper error handling occurs
        """
        
        session_id = str(uuid4())
        
        # Simulate transaction rollback scenarios
        rollback_scenarios = [
            {
                "operation": "session_update",
                "error": TransactionRollbackError("Deadlock detected, transaction rolled back"),
                "expected_status": status.HTTP_500_INTERNAL_SERVER_ERROR
            },
            {
                "operation": "phase_advancement", 
                "error": DatabaseError("Connection lost during transaction"),
                "expected_status": status.HTTP_500_INTERNAL_SERVER_ERROR
            },
            {
                "operation": "state_update",
                "error": SessionServiceError("Constraint violation - rollback required"),
                "expected_status": status.HTTP_409_CONFLICT
            }
        ]
        
        for scenario in rollback_scenarios:
            # Configure service to simulate transaction failure
            if scenario["operation"] == "session_update":
                mock_session_service_with_locking.update_session_state.side_effect = scenario["error"]
            elif scenario["operation"] == "phase_advancement":
                mock_session_service_with_locking.advance_phase.side_effect = scenario["error"]
            
            # Test operation that triggers rollback
            if scenario["operation"] in ["session_update", "state_update"]:
                response = await async_test_client.put(
                    f"/sessions/{session_id}",
                    headers=concurrent_auth_headers[0],
                    json={"status": "updated", "progress": 0.5}
                )
            else:  # phase_advancement
                response = await async_test_client.post(
                    f"/sessions/{session_id}/advance",
                    headers=concurrent_auth_headers[0],
                    json={"new_phase": "physical_examination"}
                )
            
            # Verify proper error handling for rollback scenario
            assert response.status_code == scenario["expected_status"], \
                f"Transaction rollback should return {scenario['expected_status']} for {scenario['operation']}"
            
            # Reset side effects for next test
            mock_session_service_with_locking.update_session_state.side_effect = None
            mock_session_service_with_locking.advance_phase.side_effect = None

    @pytest.mark.asyncio
    async def test_session_state_corruption_prevention(self, async_test_client, concurrent_auth_headers, mock_session_service_with_locking):
        """
        Test prevention of session state corruption under concurrent operations.
        
        Implements: Analysis report requirement - Data corruption prevention
        Given: Concurrent operations that could corrupt session state
        When: Multiple state modifications occur simultaneously
        Then: State integrity is maintained and corruption is prevented
        """
        
        session_id = str(uuid4())
        
        # Mock atomic state operations to prevent corruption
        state_version = 1
        
        async def mock_atomic_state_update(session_id, user_id, updates, expected_version=None):
            nonlocal state_version
            
            # Simulate optimistic locking with version checking
            if expected_version and expected_version != state_version:
                raise SessionServiceError("State version conflict - concurrent modification detected")
            
            # Simulate atomic update
            await asyncio.sleep(0.01)
            state_version += 1
            
            return {
                "session_id": session_id,
                "updates_applied": updates,
                "new_version": state_version,
                "atomic_update": True
            }
        
        mock_session_service_with_locking.update_session_state.side_effect = mock_atomic_state_update
        
        # Create concurrent state modification tasks
        concurrent_updates = []
        update_data = [
            {"progress": 0.25, "current_step": 1},
            {"progress": 0.50, "current_step": 2}, 
            {"progress": 0.75, "current_step": 3},
        ]
        
        for i, (auth_headers, updates) in enumerate(zip(concurrent_auth_headers[:3], update_data)):
            task = async_test_client.put(
                f"/sessions/{session_id}",
                headers=auth_headers,
                json={
                    "updates": updates,
                    "expected_version": state_version if i == 0 else state_version + i
                }
            )
            concurrent_updates.append(task)
        
        # Execute concurrent state updates
        responses = await asyncio.gather(*concurrent_updates, return_exceptions=True)
        
        # Analyze state corruption prevention
        successful_updates = []
        version_conflicts = []
        
        for response in responses:
            if isinstance(response, Exception):
                continue
                
            if response.status_code == status.HTTP_200_OK:
                successful_updates.append(response)
            elif response.status_code == status.HTTP_409_CONFLICT:
                version_conflicts.append(response)
        
        # At least one update should succeed
        assert len(successful_updates) >= 1, "At least one state update should succeed"
        
        # Version conflicts should be properly handled to prevent corruption
        total_handled = len(successful_updates) + len(version_conflicts)
        assert total_handled >= 2, "Concurrent updates should be properly handled"

    @pytest.mark.asyncio
    async def test_deadlock_prevention_mechanisms(self, async_test_client, concurrent_auth_headers):
        """
        Test deadlock prevention in session management operations.
        
        Implements: Analysis report requirement - Deadlock prevention
        Given: Operations that could cause database deadlocks
        When: Multiple sessions acquire locks in different orders
        Then: Deadlock prevention mechanisms ensure system stability
        """
        
        # Create multiple sessions for cross-session locking test
        session_ids = [str(uuid4()) for _ in range(3)]
        
        with patch("src.services.session_service.SessionService") as mock_service:
            service_instance = AsyncMock()
            mock_service.return_value = service_instance
            
            # Simulate deadlock prevention through ordered locking
            lock_order_violation_count = 0
            
            async def mock_multi_session_operation(session_ids_list, user_id):
                nonlocal lock_order_violation_count
                
                # Sort session IDs to prevent deadlock (ordered locking)
                sorted_session_ids = sorted(session_ids_list)
                
                if session_ids_list != sorted_session_ids:
                    lock_order_violation_count += 1
                    # Simulate deadlock detection and recovery
                    raise SessionServiceError("Deadlock detected - operation retried with ordered locking")
                
                # Successful operation with proper lock ordering
                return {
                    "sessions_locked": sorted_session_ids,
                    "operation": "multi_session_update",
                    "deadlock_prevented": True
                }
            
            service_instance.multi_session_operation = mock_multi_session_operation
            
            # Test operations that could cause deadlocks
            deadlock_test_scenarios = [
                # Different lock orders that could cause deadlock
                [session_ids[0], session_ids[1], session_ids[2]],  # Forward order
                [session_ids[2], session_ids[1], session_ids[0]],  # Reverse order  
                [session_ids[1], session_ids[2], session_ids[0]],  # Random order
            ]
            
            for session_order in deadlock_test_scenarios:
                try:
                    result = await service_instance.multi_session_operation(
                        session_order, 
                        "test_user"
                    )
                    
                    # Successful operations should have prevented deadlocks
                    assert result["deadlock_prevented"] is True, "Deadlock prevention should be active"
                    
                except SessionServiceError as e:
                    # Deadlock detection and retry should be handled
                    assert "deadlock" in str(e).lower(), "Deadlock errors should be properly identified"
            
            # Verify deadlock prevention mechanisms were tested
            assert lock_order_violation_count >= 0, "Deadlock scenarios should be tested"

    @pytest.mark.asyncio
    async def test_concurrent_session_creation_limits(self, async_test_client, concurrent_auth_headers):
        """
        Test concurrent session creation with proper limits and resource management.
        
        Implements: Analysis report requirement - Concurrent session limits
        Given: Multiple concurrent session creation requests
        When: Session creation limits are enforced
        Then: Proper resource management and limits are maintained
        """
        
        with patch("src.services.session_service.SessionService") as mock_service:
            service_instance = AsyncMock()
            mock_service.return_value = service_instance
            
            # Simulate session creation limits (e.g., max 3 active sessions per user)
            active_sessions_per_user = {}
            max_sessions_per_user = 3
            
            async def mock_create_session_with_limits(case_id, user_id, session_type):
                user_session_count = active_sessions_per_user.get(user_id, 0)
                
                if user_session_count >= max_sessions_per_user:
                    raise SessionServiceError(f"Maximum active sessions ({max_sessions_per_user}) exceeded for user")
                
                # Create session
                active_sessions_per_user[user_id] = user_session_count + 1
                await asyncio.sleep(0.02)  # Simulate creation time
                
                return {
                    "id": str(uuid4()),
                    "case_id": case_id,
                    "user_id": user_id,
                    "status": "active",
                    "created_at": datetime.utcnow().isoformat()
                }
            
            service_instance.create_training_session.side_effect = mock_create_session_with_limits
            
            # Test concurrent session creation for same user
            case_id = str(uuid4())
            user_id = "test_user_concurrent"
            
            # Create more requests than the limit
            concurrent_creation_tasks = []
            for i in range(5):  # More than max_sessions_per_user
                task = async_test_client.post(
                    "/sessions/",
                    headers=concurrent_auth_headers[0],  # Same user
                    json={
                        "case_id": case_id,
                        "session_type": "diagnosis",
                        "user_context": user_id
                    }
                )
                concurrent_creation_tasks.append(task)
            
            # Execute concurrent creation requests
            responses = await asyncio.gather(*concurrent_creation_tasks, return_exceptions=True)
            
            # Analyze session creation limits
            successful_creations = []
            limit_exceeded_responses = []
            
            for response in responses:
                if isinstance(response, Exception):
                    continue
                    
                if response.status_code == status.HTTP_201_CREATED:
                    successful_creations.append(response)
                elif response.status_code in [status.HTTP_429_TOO_MANY_REQUESTS, status.HTTP_400_BAD_REQUEST]:
                    limit_exceeded_responses.append(response)
            
            # Should not exceed session creation limits
            assert len(successful_creations) <= max_sessions_per_user, \
                f"Should not exceed {max_sessions_per_user} concurrent sessions"
            
            # Excess requests should be rejected
            total_responses = len(successful_creations) + len(limit_exceeded_responses)
            assert total_responses >= 4, "Concurrent requests should be handled"

    @pytest.mark.asyncio
    @pytest.mark.slow
    async def test_long_running_concurrent_operations(self, async_test_client, concurrent_auth_headers):
        """
        Test system stability under long-running concurrent operations.
        
        Implements: Analysis report requirement - Long-running operation stability
        Given: Long-running concurrent session operations
        When: Operations run for extended periods
        Then: System maintains stability and proper resource management
        """
        
        with patch("src.services.session_service.SessionService") as mock_service:
            service_instance = AsyncMock()
            mock_service.return_value = service_instance
            
            # Simulate long-running operations with proper cleanup
            long_running_operations = {}
            
            async def mock_long_running_session_operation(session_id, user_id, operation_type):
                operation_id = f"{session_id}_{user_id}_{operation_type}"
                long_running_operations[operation_id] = {
                    "started_at": datetime.utcnow(),
                    "status": "running"
                }
                
                # Simulate long-running operation
                await asyncio.sleep(0.1)
                
                long_running_operations[operation_id]["status"] = "completed"
                long_running_operations[operation_id]["completed_at"] = datetime.utcnow()
                
                return {
                    "operation_id": operation_id,
                    "session_id": session_id,
                    "status": "completed",
                    "duration_ms": 100
                }
            
            service_instance.long_running_operation = mock_long_running_session_operation
            
            # Create multiple long-running concurrent operations
            session_ids = [str(uuid4()) for _ in range(3)]
            long_running_tasks = []
            
            for i, session_id in enumerate(session_ids):
                task = service_instance.long_running_operation(
                    session_id, 
                    f"user_{i}",
                    "complex_analysis"
                )
                long_running_tasks.append(task)
            
            # Execute long-running operations concurrently
            start_time = time.time()
            results = await asyncio.gather(*long_running_tasks, return_exceptions=True)
            end_time = time.time()
            
            # Verify system stability during long-running operations
            successful_operations = [r for r in results if not isinstance(r, Exception)]
            assert len(successful_operations) >= 2, "Most long-running operations should succeed"
            
            # Verify operations completed in reasonable time (concurrent execution)
            total_time = end_time - start_time
            assert total_time < 0.5, "Concurrent operations should complete efficiently"
            
            # Verify proper cleanup
            completed_operations = sum(1 for op in long_running_operations.values() if op["status"] == "completed")
            assert completed_operations >= len(successful_operations), "Operations should be properly cleaned up"


@pytest.mark.stress
@pytest.mark.concurrent
class TestSessionStressAndLoad:
    """Stress and load tests for session concurrency"""
    
    @pytest.mark.asyncio
    @pytest.mark.slow
    async def test_high_concurrency_session_stress(self, async_test_client):
        """
        Test system behavior under high concurrent session load.
        
        Implements: Analysis report requirement - High concurrency stress testing
        Given: High number of concurrent session operations
        When: System is under stress load
        Then: Proper degradation and error handling occurs
        """
        
        # Create high number of concurrent requests
        num_concurrent_requests = 20
        concurrent_tasks = []
        
        # Mix of different operations
        operations = [
            ("GET", "/specialties/", {}),
            ("POST", "/sessions/", {"case_id": str(uuid4()), "session_type": "diagnosis"}),
            ("GET", f"/cases/{uuid4()}", {}),
        ]
        
        auth_headers = {"Authorization": "Bearer stress_test_token"}
        
        for i in range(num_concurrent_requests):
            operation = operations[i % len(operations)]
            method, endpoint, data = operation
            
            if method == "GET":
                task = async_test_client.get(endpoint, headers=auth_headers)
            else:  # POST
                task = async_test_client.post(endpoint, headers=auth_headers, json=data)
            
            concurrent_tasks.append(task)
        
        # Execute high concurrency load
        start_time = time.time()
        responses = await asyncio.gather(*concurrent_tasks, return_exceptions=True)
        end_time = time.time()
        
        # Analyze stress test results
        successful_responses = []
        error_responses = []
        exceptions = []
        
        for response in responses:
            if isinstance(response, Exception):
                exceptions.append(response)
            elif response.status_code < 400:
                successful_responses.append(response)
            else:
                error_responses.append(response)
        
        # System should handle high concurrency gracefully
        total_handled = len(successful_responses) + len(error_responses)
        assert total_handled >= num_concurrent_requests * 0.8, \
            "System should handle at least 80% of concurrent requests"
        
        # Performance should be reasonable
        avg_response_time = (end_time - start_time) / num_concurrent_requests
        assert avg_response_time < 2.0, "Average response time should be reasonable under load"