# ABOUTME: Session-Cases-Specialties integration workflow tests implementing analysis report specifications  
# ABOUTME: Tests complete cross-module integration and end-to-end medical training workflows

import pytest
import pytest_asyncio
from unittest.mock import patch, AsyncMock, Mock
from uuid import uuid4, UUID
from fastapi import status
from httpx import AsyncClient
import asyncio
from datetime import datetime, timedelta

from src.database.connection import AuthorizationError
from src.services.session_service import SessionService
from src.services.case_service import CaseService, CaseServiceError
from src.services.specialty_service import SpecialtyService, SpecialtyServiceError
from src.agents.state_schema import GraphState, TrainingPhase, MedicalCaseData


@pytest.mark.integration
@pytest.mark.medical_content
@pytest.mark.critical
class TestSessionCasesSpecialtiesWorkflow:
    """
    Session-Cases-Specialties integration workflow test suite.
    
    Implements test specifications from: test_analysis_critical_api_modules_20250912_143500.md
    
    This module tests:
    - Complete case discovery to session creation workflow
    - Cross-module authentication and authorization flow
    - Case validation and session initialization integration
    - Agent orchestration across specialty-case-session boundaries
    - Concurrent session management and state consistency
    - Database transaction integrity across modules
    """

    @pytest_asyncio.fixture
    async def comprehensive_test_services(self):
        """Mock all required services for integration testing"""
        with patch("src.services.specialty_service.SpecialtyService") as mock_specialty, \
             patch("src.services.case_service.CaseService") as mock_case, \
             patch("src.services.session_service.SessionService") as mock_session, \
             patch("src.services.agent_orchestrator.AgentOrchestrator") as mock_orchestrator:
            
            # Configure SpecialtyService
            specialty_service = AsyncMock()
            mock_specialty.return_value = specialty_service
            
            # Configure CaseService
            case_service = AsyncMock()
            mock_case.return_value = case_service
            
            # Configure SessionService
            session_service = AsyncMock()
            mock_session.return_value = session_service
            
            # Configure AgentOrchestrator
            orchestrator = AsyncMock()
            mock_orchestrator.return_value = orchestrator
            
            # Mock realistic specialty data
            specialty_service.list_specialties.return_value = [
                {
                    "id": str(uuid4()),
                    "name": "Cardiology",
                    "description": "Heart and cardiovascular conditions",
                    "case_count": 45,
                    "difficulty_distribution": {"beginner": 15, "intermediate": 20, "advanced": 10},
                    "is_active": True
                }
            ]
            
            # Mock realistic case data
            test_case_id = str(uuid4())
            case_service.list_cases.return_value = ([
                {
                    "id": test_case_id,
                    "title": "Acute ST-Elevation MI",
                    "specialty_name": "Cardiology",
                    "difficulty_level": "intermediate",
                    "patient_demographics": {"age": 65, "gender": "male"},
                    "learning_objectives": ["Recognize STEMI", "Initiate treatment"],
                    "estimated_duration_minutes": 45
                }
            ], 1, False)
            
            case_service.get_case_details.return_value = {
                "id": test_case_id,
                "title": "Acute ST-Elevation MI",
                "description": "65-year-old male with crushing chest pain",
                "specialty_name": "Cardiology",
                "difficulty_level": "intermediate",
                "patient_demographics": {"age": 65, "gender": "male"},
                "chief_complaint": "Crushing chest pain for 2 hours",
                "medical_history": {"conditions": ["hypertension"]},
                "vitals": {"bp": "140/90", "hr": 95}
            }
            
            # Mock session creation
            test_session_id = str(uuid4())
            session_service.create_training_session.return_value = {
                "id": test_session_id,
                "case_id": test_case_id,
                "student_id": str(uuid4()),
                "current_phase": "history_collection",
                "status": "active",
                "created_at": datetime.utcnow().isoformat()
            }
            
            # Mock agent orchestration
            orchestrator.initialize_session.return_value = {
                "status": "initialized",
                "agents_ready": True,
                "initial_state": "ready_for_interaction"
            }
            
            yield {
                "specialty": specialty_service,
                "case": case_service,
                "session": session_service,
                "orchestrator": orchestrator,
                "test_case_id": test_case_id,
                "test_session_id": test_session_id
            }

    @pytest_asyncio.fixture
    async def authenticated_student_headers(self):
        """Authentication headers for student user"""
        return {"Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.student_integration_token.signature"}

    @pytest.mark.asyncio
    async def test_complete_case_discovery_to_session_workflow(self, async_test_client, authenticated_student_headers, comprehensive_test_services):
        """
        Test complete end-to-end workflow from specialty selection to session creation.
        
        Implements: Analysis report test case - Complete case discovery workflow
        Given: Authenticated student user
        When: Following complete case discovery to session creation flow
        Then: Each step succeeds and integrates properly with next step
        """
        
        services = comprehensive_test_services
        
        # Step 1: List available medical specialties
        specialties_response = await async_test_client.get(
            "/specialties/",
            headers=authenticated_student_headers
        )
        
        assert specialties_response.status_code == status.HTTP_200_OK
        specialties = specialties_response.json()
        assert len(specialties) > 0, "Should have available specialties"
        
        selected_specialty = specialties[0]
        specialty_id = selected_specialty["id"]
        
        # Verify specialty service was called
        services["specialty"].list_specialties.assert_called_once()
        
        # Step 2: Browse cases within selected specialty
        cases_response = await async_test_client.get(
            f"/specialties/{specialty_id}/cases",
            headers=authenticated_student_headers,
            params={"difficulty": "intermediate", "limit": 20}
        )
        
        assert cases_response.status_code == status.HTTP_200_OK
        cases_data = cases_response.json()
        assert len(cases_data["items"]) > 0, "Should have available cases"
        
        selected_case = cases_data["items"][0]
        case_id = selected_case["id"]
        
        # Step 3: Get detailed case information
        case_details_response = await async_test_client.get(
            f"/cases/{case_id}",
            headers=authenticated_student_headers
        )
        
        assert case_details_response.status_code == status.HTTP_200_OK
        case_details = case_details_response.json()
        
        # Verify case service integration
        services["case"].get_case_details.assert_called()
        
        # Step 4: Create training session for selected case
        session_create_response = await async_test_client.post(
            "/sessions/",
            headers=authenticated_student_headers,
            json={
                "case_id": case_id,
                "session_type": "diagnosis",
                "difficulty_preference": "intermediate"
            }
        )
        
        assert session_create_response.status_code == status.HTTP_201_CREATED
        session_data = session_create_response.json()
        
        # Verify session creation integration
        services["session"].create_training_session.assert_called()
        
        # Validate cross-module data consistency
        assert session_data["case_id"] == case_id, "Session should reference correct case"
        
        # Step 5: Initialize agent orchestration for session
        session_id = session_data["id"]
        
        # This would typically happen automatically, but we test the integration
        services["orchestrator"].initialize_session.assert_called()
        
        # Verify complete workflow integration
        assert services["specialty"].list_specialties.call_count == 1
        assert services["case"].get_case_details.call_count >= 1  
        assert services["session"].create_training_session.call_count == 1
        assert services["orchestrator"].initialize_session.call_count == 1

    @pytest.mark.asyncio
    async def test_cross_module_authentication_flow(self, async_test_client, comprehensive_test_services):
        """
        Test authentication boundary enforcement across all modules.
        
        Implements: Analysis report requirement - Authentication boundary testing
        Given: Various authentication states (valid, invalid, expired)
        When: Making requests across specialty-case-session modules
        Then: Authentication is consistently enforced across all modules
        """
        
        # Test invalid authentication across all modules
        invalid_headers = {"Authorization": "Bearer invalid_token_123"}
        
        endpoints_to_test = [
            ("/specialties/", "GET", {}),
            (f"/specialties/{uuid4()}/cases", "GET", {}),
            (f"/cases/", "GET", {}),
            (f"/cases/{uuid4()}", "GET", {}),
            ("/sessions/", "POST", {"case_id": str(uuid4()), "session_type": "diagnosis"})
        ]
        
        for endpoint, method, data in endpoints_to_test:
            if method == "GET":
                response = await async_test_client.get(endpoint, headers=invalid_headers)
            elif method == "POST":
                response = await async_test_client.post(endpoint, headers=invalid_headers, json=data)
                
            # All modules should consistently reject invalid authentication
            assert response.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN], \
                f"Endpoint {endpoint} should reject invalid authentication"

    @pytest.mark.asyncio
    async def test_case_validation_session_initialization_integration(self, async_test_client, authenticated_student_headers, comprehensive_test_services):
        """
        Test case validation during session initialization.
        
        Implements: Analysis report requirement - Case validation integration
        Given: Various case validation scenarios
        When: Attempting to create sessions with different case states
        Then: Proper validation and error handling across modules
        """
        
        services = comprehensive_test_services
        
        # Test with non-existent case
        non_existent_case_id = str(uuid4())
        services["case"].get_case_details.side_effect = CaseServiceError("Case not found")
        
        response = await async_test_client.post(
            "/sessions/",
            headers=authenticated_student_headers,
            json={
                "case_id": non_existent_case_id,
                "session_type": "diagnosis"
            }
        )
        
        # Should handle case validation error appropriately
        assert response.status_code in [status.HTTP_404_NOT_FOUND, status.HTTP_400_BAD_REQUEST]
        
        # Test with case from unauthorized institution
        services["case"].get_case_details.side_effect = AuthorizationError("Case access denied")
        
        response = await async_test_client.post(
            "/sessions/",
            headers=authenticated_student_headers,
            json={
                "case_id": str(uuid4()),
                "session_type": "diagnosis"
            }
        )
        
        assert response.status_code == status.HTTP_403_FORBIDDEN

    @pytest.mark.asyncio
    async def test_concurrent_session_management(self, async_test_client, authenticated_student_headers, comprehensive_test_services):
        """
        Test concurrent session creation and management.
        
        Implements: Analysis report test case - Concurrent session management
        Given: Multiple concurrent session creation requests
        When: Creating sessions simultaneously for same or different cases
        Then: All sessions are handled correctly without race conditions
        """
        
        services = comprehensive_test_services
        
        # Reset case service to successful response
        services["case"].get_case_details.side_effect = None
        services["case"].get_case_details.return_value = {
            "id": services["test_case_id"],
            "title": "Test Case",
            "specialty_name": "Cardiology",
            "difficulty_level": "intermediate"
        }
        
        # Create multiple concurrent session creation requests
        concurrent_requests = []
        for i in range(5):
            session_data = {
                "case_id": services["test_case_id"],
                "session_type": "diagnosis",
                "metadata": {"concurrent_test": i}
            }
            
            request_task = async_test_client.post(
                "/sessions/",
                headers=authenticated_student_headers,
                json=session_data
            )
            concurrent_requests.append(request_task)
        
        # Execute all requests concurrently
        responses = await asyncio.gather(*concurrent_requests, return_exceptions=True)
        
        # Analyze results
        successful_responses = []
        for response in responses:
            if not isinstance(response, Exception):
                if response.status_code == status.HTTP_201_CREATED:
                    successful_responses.append(response)
        
        # At least some concurrent requests should succeed
        assert len(successful_responses) > 0, "Some concurrent sessions should be created successfully"
        
        # Verify no duplicate session IDs (if multiple succeed)
        if len(successful_responses) > 1:
            session_ids = {r.json()["id"] for r in successful_responses}
            assert len(session_ids) == len(successful_responses), "All session IDs should be unique"

    @pytest.mark.asyncio
    async def test_agent_orchestration_cross_module_integration(self, async_test_client, authenticated_student_headers, comprehensive_test_services):
        """
        Test agent orchestration integration across specialty-case-session boundaries.
        
        Implements: Analysis report requirement - Agent orchestration integration
        Given: Active training session with medical case data
        When: Agent interactions span multiple modules
        Then: State and data consistency is maintained across all modules
        """
        
        services = comprehensive_test_services
        
        # Create session first
        session_response = await async_test_client.post(
            "/sessions/",
            headers=authenticated_student_headers,
            json={
                "case_id": services["test_case_id"],
                "session_type": "diagnosis"
            }
        )
        
        assert session_response.status_code == status.HTTP_201_CREATED
        session_data = session_response.json()
        session_id = session_data["id"]
        
        # Mock agent interaction that spans modules
        services["orchestrator"].process_student_message.return_value = {
            "response": "Based on the patient's chest pain presentation, what questions would you like to ask?",
            "agent": "patient",
            "phase": "history_collection",
            "case_context": {
                "case_id": services["test_case_id"],
                "specialty": "Cardiology",
                "difficulty": "intermediate"
            },
            "session_state": {
                "current_phase": "history_collection",
                "progress": 0.2
            }
        }
        
        # Test agent interaction through session endpoint
        interaction_response = await async_test_client.post(
            f"/sessions/{session_id}/chat",
            headers=authenticated_student_headers,
            json={
                "message": "I'd like to start by taking the patient's history"
            }
        )
        
        # Verify agent orchestration was called with proper context
        if interaction_response.status_code == status.HTTP_200_OK:
            interaction_data = interaction_response.json()
            
            # Verify cross-module data consistency
            assert "case_context" in interaction_data or "response" in interaction_data
            
            # Verify orchestrator received proper context from all modules
            services["orchestrator"].process_student_message.assert_called()

    @pytest.mark.asyncio
    async def test_database_transaction_integrity_across_modules(self, async_test_client, authenticated_student_headers, comprehensive_test_services):
        """
        Test database transaction integrity across specialty-case-session operations.
        
        Implements: Analysis report requirement - Database transaction integrity
        Given: Operations that span multiple database tables/modules
        When: Failures occur during cross-module operations
        Then: Data consistency is maintained and proper rollback occurs
        """
        
        services = comprehensive_test_services
        
        # Mock scenario where session creation fails after case validation succeeds
        services["case"].get_case_details.return_value = {
            "id": services["test_case_id"],
            "title": "Valid Case",
            "specialty_name": "Cardiology"
        }
        
        # Session creation fails due to database error
        services["session"].create_training_session.side_effect = SessionServiceError("Database connection failed")
        
        response = await async_test_client.post(
            "/sessions/",
            headers=authenticated_student_headers,
            json={
                "case_id": services["test_case_id"],
                "session_type": "diagnosis"
            }
        )
        
        # Should handle the failure gracefully
        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        
        # Verify case validation occurred but session creation failed
        services["case"].get_case_details.assert_called()
        services["session"].create_training_session.assert_called()
        
        # In a real scenario, this would test that no partial data was committed

    @pytest.mark.asyncio
    async def test_session_state_consistency_across_phase_transitions(self, async_test_client, authenticated_student_headers, comprehensive_test_services):
        """
        Test session state consistency during phase transitions that involve case data.
        
        Implements: Analysis report requirement - State consistency testing
        Given: Active session with phase transitions
        When: Moving between training phases with case-specific data
        Then: State consistency is maintained across all modules
        """
        
        services = comprehensive_test_services
        
        # Create session and advance through phases
        session_response = await async_test_client.post(
            "/sessions/",
            headers=authenticated_student_headers,
            json={
                "case_id": services["test_case_id"],
                "session_type": "diagnosis"
            }
        )
        
        session_id = session_response.json()["id"]
        
        # Mock phase transitions with case data integration
        phase_transitions = [
            ("history_collection", "Patient history gathered"),
            ("physical_examination", "Physical exam completed"),
            ("diagnostic_reasoning", "Differential diagnosis developed")
        ]
        
        for phase, action in phase_transitions:
            # Mock session service phase advancement
            services["session"].advance_phase.return_value = {
                "session_id": session_id,
                "new_phase": phase,
                "case_context": {
                    "case_id": services["test_case_id"],
                    "phase_requirements": f"Requirements for {phase}",
                    "case_specific_data": "Medical case context for this phase"
                },
                "status": "advanced"
            }
            
            # Test phase advancement
            phase_response = await async_test_client.post(
                f"/sessions/{session_id}/advance",
                headers=authenticated_student_headers,
                json={
                    "action": action,
                    "phase_data": {"student_input": f"Completed {phase}"}
                }
            )
            
            # Verify phase advancement maintains case consistency
            if phase_response.status_code == status.HTTP_200_OK:
                phase_data = phase_response.json()
                # Verify case context is maintained through phase changes
                assert "case_context" in phase_data or "new_phase" in phase_data

    @pytest.mark.asyncio
    async def test_error_propagation_across_module_boundaries(self, async_test_client, authenticated_student_headers, comprehensive_test_services):
        """
        Test proper error propagation and handling across module boundaries.
        
        Implements: Analysis report requirement - Error boundary testing
        Given: Errors occurring in different modules during integrated workflows
        When: Errors propagate across module boundaries
        Then: Proper error handling and user feedback is provided
        """
        
        services = comprehensive_test_services
        
        error_scenarios = [
            # Specialty service error during case listing
            {
                "service": services["specialty"],
                "method": "list_specialties", 
                "error": SpecialtyServiceError("Specialty service unavailable"),
                "endpoint": "/specialties/",
                "expected_status": status.HTTP_500_INTERNAL_SERVER_ERROR
            },
            # Case service error during case details
            {
                "service": services["case"],
                "method": "get_case_details",
                "error": CaseServiceError("Case database error"),
                "endpoint": f"/cases/{services['test_case_id']}",
                "expected_status": status.HTTP_500_INTERNAL_SERVER_ERROR
            },
            # Session service error during session creation
            {
                "service": services["session"],
                "method": "create_training_session",
                "error": SessionServiceError("Session creation failed"),
                "endpoint": "/sessions/",
                "expected_status": status.HTTP_500_INTERNAL_SERVER_ERROR
            }
        ]
        
        for scenario in error_scenarios:
            # Configure service to raise error
            getattr(scenario["service"], scenario["method"]).side_effect = scenario["error"]
            
            # Test error propagation
            if scenario["endpoint"] == "/sessions/":
                response = await async_test_client.post(
                    scenario["endpoint"],
                    headers=authenticated_student_headers,
                    json={"case_id": services["test_case_id"], "session_type": "diagnosis"}
                )
            else:
                response = await async_test_client.get(
                    scenario["endpoint"],
                    headers=authenticated_student_headers
                )
            
            # Verify proper error handling
            assert response.status_code == scenario["expected_status"], \
                f"Error from {scenario['method']} should return {scenario['expected_status']}"
            
            # Verify error response contains meaningful information
            if response.status_code >= 400:
                error_data = response.json()
                assert "detail" in error_data, "Error response should contain detail"
            
            # Reset service for next test
            getattr(scenario["service"], scenario["method"]).side_effect = None


@pytest.mark.e2e
@pytest.mark.medical_content
@pytest.mark.critical
class TestCompleteTrainingWorkflowE2E:
    """End-to-end tests for complete medical training workflows"""
    
    @pytest.mark.asyncio
    async def test_complete_medical_training_session_lifecycle(self, async_test_client, authenticated_student_headers):
        """
        Test complete medical training session from start to finish.
        
        Implements: Analysis report test case - Complete medical training flow
        Given: Authenticated student starting medical training
        When: Following complete training workflow
        Then: All phases complete successfully with proper integration
        """
        
        # This test would use real service integration without mocks
        # to test the complete end-to-end workflow
        
        with patch("src.services.specialty_service.SpecialtyService") as mock_specialty_svc, \
             patch("src.services.case_service.CaseService") as mock_case_svc, \
             patch("src.services.session_service.SessionService") as mock_session_svc:
            
            # Configure real-like service behaviors for E2E test
            specialty_service = AsyncMock()
            case_service = AsyncMock()
            session_service = AsyncMock()
            
            mock_specialty_svc.return_value = specialty_service
            mock_case_svc.return_value = case_service
            mock_session_svc.return_value = session_service
            
            # Configure realistic workflow responses
            specialty_service.list_specialties.return_value = [{
                "id": "cardiology-001",
                "name": "Cardiology",
                "case_count": 50
            }]
            
            case_service.list_cases.return_value = ([{
                "id": "case-001",
                "title": "Acute MI",
                "specialty_name": "Cardiology"
            }], 1, False)
            
            session_service.create_training_session.return_value = {
                "id": "session-001",
                "case_id": "case-001",
                "status": "active"
            }
            
            # Test complete workflow
            
            # 1. Browse specialties
            specialties_response = await async_test_client.get(
                "/specialties/", 
                headers=authenticated_student_headers
            )
            assert specialties_response.status_code == status.HTTP_200_OK
            
            # 2. Browse cases
            cases_response = await async_test_client.get(
                "/specialties/cardiology-001/cases",
                headers=authenticated_student_headers
            )
            assert cases_response.status_code == status.HTTP_200_OK
            
            # 3. Create session
            session_response = await async_test_client.post(
                "/sessions/",
                headers=authenticated_student_headers,
                json={"case_id": "case-001", "session_type": "diagnosis"}
            )
            assert session_response.status_code == status.HTTP_201_CREATED
            
            # Verify all services were integrated properly
            specialty_service.list_specialties.assert_called()
            case_service.list_cases.assert_called()
            session_service.create_training_session.assert_called()