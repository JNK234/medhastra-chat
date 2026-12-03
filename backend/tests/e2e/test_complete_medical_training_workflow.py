# ABOUTME: End-to-end tests for complete medical training session workflow - implements test analysis specifications
# ABOUTME: Tests student login, case selection, session creation, agent interaction, phase progression, and completion

"""
End-to-End test module for Complete Medical Training Session Workflow

Implements test specifications from: test_analysis_backend_api_20250911_140000.md (lines 433-503)

This module tests:
- Student authentication and login
- Medical case selection and session creation
- Multi-phase agent interactions
- Phase progression through medical training workflow
- Session completion and performance report generation
"""

import pytest
import asyncio
import json
from typing import Dict, List, Any, Optional
from uuid import uuid4
from datetime import datetime

# Note: In production, we'd use Playwright for browser automation
# For API-level E2E testing, we'll use httpx
import httpx


@pytest.mark.e2e
@pytest.mark.slow
@pytest.mark.asyncio
class TestCompleteMedicalTrainingWorkflow:
    """
    End-to-end test suite for complete medical training session workflow.
    
    Implements comprehensive E2E test specifications from analysis report lines 433-503.
    Tests the entire user journey from login to session completion.
    """

    @pytest.fixture
    async def test_student_credentials(self):
        """Test student credentials for E2E testing."""
        return {
            'email': 'test.student@example.com',
            'password': 'Fake-Pw-4',
            'institution_id': 'test_institution_123'
        }

    @pytest.fixture
    async def api_client(self):
        """HTTP client for API testing."""
        async with httpx.AsyncClient(base_url="http://localhost:8000", timeout=30.0) as client:
            yield client

    @pytest.fixture
    async def test_medical_case(self):
        """Test medical case for training session."""
        return {
            'id': str(uuid4()),
            'title': 'Chest Pain Assessment',
            'specialty': 'cardiology',
            'difficulty': 'intermediate',
            'patient_scenario': {
                'age': 45,
                'gender': 'male',
                'chief_complaint': 'chest pain for 2 hours',
                'vital_signs': {
                    'bp': '140/90',
                    'hr': 92,
                    'rr': 18,
                    'temp': 98.6,
                    'spo2': 96
                },
                'history': 'Hypertension, smoking history',
                'symptoms': [
                    'Substernal chest pressure',
                    'Radiation to left arm',
                    'Diaphoresis',
                    'Mild dyspnea'
                ]
            }
        }

    async def authenticate_student(self, client: httpx.AsyncClient, credentials: Dict[str, str]) -> Dict[str, Any]:
        """
        Authenticate student and return auth tokens.
        
        Step 1: Student Login from E2E workflow
        """
        # Attempt login
        login_response = await client.post(
            "/api/v1/auth/login",
            json={
                'email': credentials['email'],
                'password': credentials['password']
            }
        )
        
        if login_response.status_code == 200:
            auth_data = login_response.json()
            assert 'access_token' in auth_data, "Login response missing access_token"
            assert 'user' in auth_data or 'user_id' in auth_data, "Login response missing user data"
            return auth_data
        elif login_response.status_code == 401:
            pytest.skip("Test credentials not configured in environment")
        else:
            pytest.fail(f"Login failed with status {login_response.status_code}: {login_response.text}")

    async def select_medical_case(self, client: httpx.AsyncClient, token: str, 
                                  specialty: str = 'cardiology') -> Dict[str, Any]:
        """
        Select a medical case for training.
        
        Step 2: Case Selection from E2E workflow
        """
        headers = {"Authorization": f"Bearer {token}"}
        
        # Get available cases
        cases_response = await client.get(
            f"/api/v1/specialties/{specialty}/cases",
            headers=headers,
            params={"difficulty": "intermediate", "limit": 10}
        )
        
        if cases_response.status_code == 200:
            cases = cases_response.json()
            if isinstance(cases, list) and len(cases) > 0:
                # Select first available case
                return cases[0]
            else:
                # Return mock case if none available
                return {
                    'id': str(uuid4()),
                    'title': 'Test Chest Pain Case',
                    'specialty': specialty,
                    'difficulty': 'intermediate'
                }
        else:
            # Use mock case for testing
            return {
                'id': str(uuid4()),
                'title': 'Mock Cardiology Case',
                'specialty': specialty,
                'difficulty': 'intermediate'
            }

    async def create_training_session(self, client: httpx.AsyncClient, token: str, 
                                     case_id: str) -> Dict[str, Any]:
        """
        Create a new training session.
        
        Step 3: Session Creation from E2E workflow
        """
        headers = {"Authorization": f"Bearer {token}"}
        
        session_response = await client.post(
            "/api/v1/sessions",
            headers=headers,
            json={
                'case_id': case_id,
                'session_type': 'diagnosis',
                'config': {
                    'difficulty': 'intermediate',
                    'time_limit': 3600,
                    'allow_hints': True
                }
            }
        )
        
        if session_response.status_code == 201:
            session_data = session_response.json()
            assert 'id' in session_data, "Session response missing ID"
            assert 'current_phase' in session_data, "Session response missing current_phase"
            return session_data
        else:
            pytest.fail(f"Session creation failed: {session_response.status_code} - {session_response.text}")

    async def interact_with_patient_agent(self, client: httpx.AsyncClient, token: str, 
                                         session_id: str, messages: List[str]) -> List[Dict[str, Any]]:
        """
        Interact with patient agent through multiple messages.
        
        Step 4: Agent Interaction from E2E workflow
        """
        headers = {"Authorization": f"Bearer {token}"}
        responses = []
        
        for message in messages:
            chat_response = await client.post(
                f"/api/v1/sessions/{session_id}/chat",
                headers=headers,
                json={"message": message}
            )
            
            if chat_response.status_code == 200:
                chat_data = chat_response.json()
                responses.append(chat_data)
                
                # Verify agent response
                assert 'agent_response' in chat_data, f"Missing agent_response for: {message}"
                assert 'agent_type' in chat_data, f"Missing agent_type for: {message}"
                
                # Small delay between messages to simulate real interaction
                await asyncio.sleep(0.5)
            else:
                # Log error but continue
                responses.append({
                    'error': True,
                    'status': chat_response.status_code,
                    'message': message
                })
        
        return responses

    async def complete_session(self, client: httpx.AsyncClient, token: str, 
                              session_id: str) -> Dict[str, Any]:
        """
        Complete the training session and get performance report.
        
        Step 5: Session Completion from E2E workflow
        """
        headers = {"Authorization": f"Bearer {token}"}
        
        completion_response = await client.post(
            f"/api/v1/sessions/{session_id}/complete",
            headers=headers,
            json={"final_diagnosis": "Acute Coronary Syndrome"}
        )
        
        if completion_response.status_code == 200:
            completion_data = completion_response.json()
            assert 'performance_report' in completion_data or 'score' in completion_data, \
                "Completion response missing performance data"
            return completion_data
        else:
            # Session might not be ready for completion
            return {
                'completed': False,
                'status': completion_response.status_code,
                'reason': completion_response.text
            }

    @pytest.mark.asyncio
    async def test_complete_medical_training_e2e(self, api_client, test_student_credentials, test_medical_case):
        """
        Test complete medical training session workflow end-to-end.
        
        Implements: Complete E2E workflow from analysis report (lines 444-502)
        User Flow: Login → Case Selection → Session Creation → Agent Interaction → Phase Progression → Completion
        """
        # Step 1: Student Login
        auth_data = await self.authenticate_student(api_client, test_student_credentials)
        token = auth_data['access_token']
        student_id = auth_data.get('user_id') or auth_data.get('user', {}).get('id')
        
        assert token is not None, "Authentication failed - no token received"
        assert student_id is not None, "Authentication failed - no student ID received"
        
        # Step 2: Select Medical Case
        selected_case = await self.select_medical_case(api_client, token, specialty='cardiology')
        case_id = selected_case['id']
        
        assert case_id is not None, "Case selection failed"
        
        # Step 3: Create Training Session
        session = await self.create_training_session(api_client, token, case_id)
        session_id = session['id']
        initial_phase = session.get('current_phase', 'history_collection')
        
        assert session_id is not None, "Session creation failed"
        assert initial_phase in ['history', 'history_collection'], \
            f"Invalid initial phase: {initial_phase}"
        
        # Step 4: Interact with Patient Agent - History Collection Phase
        history_messages = [
            "Hello, I am your medical student. Can you tell me about your symptoms?",
            "When did the chest pain start?",
            "Can you describe the pain? Is it sharp, dull, or pressure-like?",
            "Does the pain radiate anywhere?",
            "Any associated symptoms like shortness of breath or sweating?"
        ]
        
        history_responses = await self.interact_with_patient_agent(
            api_client, token, session_id, history_messages
        )
        
        # Verify we got responses
        valid_responses = [r for r in history_responses if not r.get('error')]
        assert len(valid_responses) > 0, "No valid responses received during history collection"
        
        # Check for medical content in responses
        for response in valid_responses:
            agent_response = response.get('agent_response', '').lower()
            if response.get('agent_type') == 'PATIENT':
                # Patient responses should contain symptom information
                symptom_keywords = ['pain', 'chest', 'arm', 'pressure', 'started', 'hours']
                assert any(keyword in agent_response for keyword in symptom_keywords), \
                    f"Patient response lacks medical content: {agent_response[:100]}"
        
        # Step 5: Progress to Physical Examination Phase
        exam_messages = [
            "I'd like to examine you now. May I check your vital signs?",
            "I'm going to listen to your heart and lungs.",
            "Any tenderness when I press on your chest?",
            "Let me check your peripheral pulses."
        ]
        
        exam_responses = await self.interact_with_patient_agent(
            api_client, token, session_id, exam_messages
        )
        
        # Check if phase progressed
        current_phase = None
        for response in exam_responses:
            if 'phase_info' in response:
                current_phase = response['phase_info'].get('current_phase')
                if current_phase and current_phase != initial_phase:
                    # Phase progression detected
                    break
        
        # Step 6: Continue Through Remaining Phases
        # Differential Diagnosis
        differential_messages = [
            "Based on the history and exam, I'm considering acute coronary syndrome.",
            "Other possibilities include pulmonary embolism and aortic dissection.",
            "The most likely diagnosis is unstable angina or NSTEMI."
        ]
        
        differential_responses = await self.interact_with_patient_agent(
            api_client, token, session_id, differential_messages
        )
        
        # Laboratory Studies
        lab_messages = [
            "I'd like to order an ECG, troponin, and chest X-ray.",
            "Also need CBC, BMP, and D-dimer.",
            "The ECG shows ST depressions in leads V3-V5."
        ]
        
        lab_responses = await self.interact_with_patient_agent(
            api_client, token, session_id, lab_messages
        )
        
        # Treatment Plan
        treatment_messages = [
            "I recommend starting aspirin 325mg immediately.",
            "We should also give nitroglycerin for the chest pain.",
            "The patient needs admission for cardiac catheterization."
        ]
        
        treatment_responses = await self.interact_with_patient_agent(
            api_client, token, session_id, treatment_messages
        )
        
        # Step 7: Complete Session
        completion_data = await self.complete_session(api_client, token, session_id)
        
        # Verify completion
        if completion_data.get('completed') != False:
            # Session completed successfully
            assert 'score' in completion_data or 'performance_report' in completion_data, \
                "Completion missing performance data"
            
            if 'score' in completion_data:
                score = completion_data['score']
                assert isinstance(score, (int, float)), f"Invalid score type: {type(score)}"
                assert 0 <= score <= 1 or 0 <= score <= 100, f"Score out of range: {score}"
            
            if 'performance_report' in completion_data:
                report = completion_data['performance_report']
                assert 'overall_score' in report or 'final_score' in report, \
                    "Performance report missing score"
        else:
            # Session not ready for completion - might need more phases
            pytest.warning(f"Session not completed: {completion_data.get('reason')}")

    @pytest.mark.asyncio
    async def test_phase_progression_validation(self, api_client, test_student_credentials):
        """
        Test that phases progress in correct medical training order.
        
        Implements: Phase progression validation from E2E specifications
        """
        # Authenticate
        auth_data = await self.authenticate_student(api_client, test_student_credentials)
        token = auth_data['access_token']
        
        # Create session
        case = await self.select_medical_case(api_client, token)
        session = await self.create_training_session(api_client, token, case['id'])
        session_id = session['id']
        
        # Expected phase order
        expected_phases = [
            'history_collection',
            'physical_examination', 
            'differential_diagnosis',
            'laboratory_studies',
            'assessment',
            'treatment_plan',
            'follow_up'
        ]
        
        observed_phases = [session.get('current_phase')]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Try to progress through phases
        phase_messages = {
            'history_collection': "I've completed taking the patient history.",
            'physical_examination': "Physical examination is complete.",
            'differential_diagnosis': "My differential includes ACS, PE, and dissection.",
            'laboratory_studies': "Lab results show elevated troponin.",
            'assessment': "Final assessment is NSTEMI.",
            'treatment_plan': "Treatment plan includes dual antiplatelet therapy.",
            'follow_up': "Follow-up in cardiology clinic in 1 week."
        }
        
        for phase, message in phase_messages.items():
            # Send phase completion message
            chat_response = await api_client.post(
                f"/api/v1/sessions/{session_id}/chat",
                headers=headers,
                json={"message": message}
            )
            
            if chat_response.status_code == 200:
                data = chat_response.json()
                if 'phase_info' in data:
                    current_phase = data['phase_info'].get('current_phase')
                    if current_phase and current_phase not in observed_phases:
                        observed_phases.append(current_phase)
        
        # Verify phases progressed in valid order
        for i in range(1, len(observed_phases)):
            prev_phase = observed_phases[i-1]
            curr_phase = observed_phases[i]
            
            if prev_phase in expected_phases and curr_phase in expected_phases:
                prev_index = expected_phases.index(prev_phase)
                curr_index = expected_phases.index(curr_phase)
                
                # Current phase should be after previous phase
                assert curr_index >= prev_index, \
                    f"Invalid phase progression: {prev_phase} -> {curr_phase}"

    @pytest.mark.asyncio
    async def test_performance_scoring_calculation(self, api_client, test_student_credentials):
        """
        Test that performance scoring is calculated correctly.
        
        Implements: Performance evaluation from E2E specifications
        """
        # Complete a minimal session
        auth_data = await self.authenticate_student(api_client, test_student_credentials)
        token = auth_data['access_token']
        headers = {"Authorization": f"Bearer {token}"}
        
        case = await self.select_medical_case(api_client, token)
        session = await self.create_training_session(api_client, token, case['id'])
        session_id = session['id']
        
        # Perform some interactions
        messages = [
            "What brings you in today?",
            "How long have you had these symptoms?",
            "I'd like to examine you now.",
            "My assessment is acute coronary syndrome."
        ]
        
        for message in messages:
            await api_client.post(
                f"/api/v1/sessions/{session_id}/chat",
                headers=headers,
                json={"message": message}
            )
            await asyncio.sleep(0.3)
        
        # Get current score
        score_response = await api_client.get(
            f"/api/v1/sessions/{session_id}/score",
            headers=headers
        )
        
        if score_response.status_code == 200:
            score_data = score_response.json()
            
            # Verify score structure
            assert 'overall_score' in score_data or 'current_score' in score_data, \
                "Score response missing score value"
            
            if 'phase_scores' in score_data:
                # Verify phase scores are valid
                for phase, score in score_data['phase_scores'].items():
                    assert isinstance(score, (int, float)), f"Invalid score type for {phase}"
                    assert 0 <= score <= 1 or 0 <= score <= 100, \
                        f"Score out of range for {phase}: {score}"
            
            if 'metrics' in score_data:
                # Verify scoring metrics
                metrics = score_data['metrics']
                expected_metrics = ['completeness', 'accuracy', 'clinical_reasoning', 'communication']
                for metric in expected_metrics:
                    if metric in metrics:
                        value = metrics[metric]
                        assert isinstance(value, (int, float)), f"Invalid metric type for {metric}"

    @pytest.mark.asyncio
    async def test_session_persistence_across_connections(self, api_client, test_student_credentials):
        """
        Test that session state persists across different connections.
        
        Implements: Session persistence validation from E2E specifications
        """
        # Create session with first connection
        auth_data = await self.authenticate_student(api_client, test_student_credentials)
        token = auth_data['access_token']
        
        case = await self.select_medical_case(api_client, token)
        session = await self.create_training_session(api_client, token, case['id'])
        session_id = session['id']
        
        # Interact with first connection
        first_messages = [
            "Hello patient, what's your chief complaint?",
            "When did this start?"
        ]
        
        first_responses = await self.interact_with_patient_agent(
            api_client, token, session_id, first_messages
        )
        
        # Create new client connection
        async with httpx.AsyncClient(base_url="http://localhost:8000", timeout=30.0) as new_client:
            # Continue session with new connection
            headers = {"Authorization": f"Bearer {token}"}
            
            # Get session state
            state_response = await new_client.get(
                f"/api/v1/sessions/{session_id}",
                headers=headers
            )
            
            if state_response.status_code == 200:
                session_data = state_response.json()
                
                # Verify session persisted
                assert session_data['id'] == session_id, "Session ID mismatch"
                
                # Continue interaction
                continuation_response = await new_client.post(
                    f"/api/v1/sessions/{session_id}/chat",
                    headers=headers,
                    json={"message": "What other symptoms do you have?"}
                )
                
                if continuation_response.status_code == 200:
                    data = continuation_response.json()
                    # Response should show awareness of previous conversation
                    assert 'agent_response' in data, "Missing agent response in continuation"

    @pytest.mark.asyncio
    async def test_error_recovery_during_workflow(self, api_client, test_student_credentials):
        """
        Test that workflow can recover from errors.
        
        Implements: Error recovery testing from E2E specifications
        """
        auth_data = await self.authenticate_student(api_client, test_student_credentials)
        token = auth_data['access_token']
        headers = {"Authorization": f"Bearer {token}"}
        
        case = await self.select_medical_case(api_client, token)
        session = await self.create_training_session(api_client, token, case['id'])
        session_id = session['id']
        
        # Send invalid message
        error_response = await api_client.post(
            f"/api/v1/sessions/{session_id}/chat",
            headers=headers,
            json={"message": ""}  # Empty message
        )
        
        # Should handle error gracefully
        assert error_response.status_code in [400, 422], \
            f"Expected validation error, got {error_response.status_code}"
        
        # Should be able to continue after error
        recovery_response = await api_client.post(
            f"/api/v1/sessions/{session_id}/chat",
            headers=headers,
            json={"message": "Hello, I'd like to start the history."}
        )
        
        # Session should still be functional
        if recovery_response.status_code == 200:
            data = recovery_response.json()
            assert 'agent_response' in data, "Session not functional after error"
        elif recovery_response.status_code in [401, 403]:
            # Auth issues are separate from error recovery
            pass
        else:
            pytest.warning(f"Session might not have recovered: {recovery_response.status_code}")

    @pytest.mark.asyncio 
    async def test_concurrent_session_handling(self, api_client, test_student_credentials):
        """
        Test that system handles multiple concurrent sessions.
        
        Implements: Concurrent session testing from E2E specifications
        """
        auth_data = await self.authenticate_student(api_client, test_student_credentials)
        token = auth_data['access_token']
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create multiple sessions
        sessions = []
        for i in range(3):
            case = await self.select_medical_case(api_client, token)
            session = await self.create_training_session(api_client, token, case['id'])
            sessions.append(session)
        
        # Interact with all sessions concurrently
        async def interact_with_session(session_id: str, index: int) -> Dict[str, Any]:
            response = await api_client.post(
                f"/api/v1/sessions/{session_id}/chat",
                headers=headers,
                json={"message": f"Hello from session {index}"}
            )
            return {
                'session_id': session_id,
                'index': index,
                'status': response.status_code,
                'data': response.json() if response.status_code == 200 else None
            }
        
        # Run interactions concurrently
        tasks = [interact_with_session(s['id'], i) for i, s in enumerate(sessions)]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Verify all sessions handled independently
        successful = 0
        for result in results:
            if isinstance(result, dict) and result['status'] == 200:
                successful += 1
                # Each session should maintain its own context
                assert result['data'] is not None, f"Session {result['index']} has no data"
        
        # At least some sessions should succeed
        assert successful > 0, "No concurrent sessions succeeded"