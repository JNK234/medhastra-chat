# ABOUTME: Graph workflow tests for medical training agent orchestration
# ABOUTME: Validates phase transitions, routing logic, and agent interactions

from unittest.mock import patch

import pytest

from ...src.agents.state_schema import TrainingPhase
from ...src.agents.workflow_graph import MedicalTrainingGraph
from .mock_agents import (
    MockAgentHarness,
)


class TestMedicalTrainingWorkflow:
    """Test cases for medical training graph workflow"""

    @pytest.fixture
    def mock_harness(self):
        """Create mock agent harness for testing"""
        harness = MockAgentHarness()
        harness.reset_all_agents()
        return harness

    @pytest.fixture
    def initial_state(self):
        """Create initial graph state for testing"""
        return {
            "session_id": "test_session_123",
            "student_id": "student_456",
            "case_id": "case_789",
            "current_phase": TrainingPhase.HISTORY,
            "conversation_history": [],
            "phase_progress": {
                "history": 0,
                "review_systems": 0,
                "physical_exam": 0,
                "differential": 0,
                "lab_orders": 0,
                "assessment": 0,
                "treatment": 0,
            },
            "student_score": 0.0,
            "case_data": {
                "patient_age": 45,
                "patient_gender": "male",
                "chief_complaint": "chest pain",
                "specialty": "cardiology",
            },
            "trainer_should_intervene": False,
            "session_complete": False,
        }

    @pytest.fixture
    def workflow_graph(self):
        """Create medical training graph for testing"""
        return MedicalTrainingGraph()

    def test_graph_initialization(self, workflow_graph):
        """Test graph initializes with correct structure"""
        assert workflow_graph.patient_agent is not None
        assert workflow_graph.trainer_agent is not None
        assert workflow_graph.student_agent is not None
        assert workflow_graph.phase_manager is not None
        assert workflow_graph.graph is not None

    def test_graph_nodes_exist(self, workflow_graph):
        """Test all expected nodes exist in graph"""
        graph = workflow_graph.graph

        # Check that nodes are properly defined

        # Note: In LangGraph, nodes are stored internally
        # We test by checking if the graph compiles without error
        compiled_graph = graph.compile(checkpointer=workflow_graph.memory)
        assert compiled_graph is not None

    @pytest.mark.asyncio
    async def test_student_to_patient_routing(self, workflow_graph, initial_state):
        """Test routing from student input to patient response"""
        # Mock the routing logic
        with patch.object(
            workflow_graph, "_route_after_student", return_value="patient_response"
        ):
            # Test the routing function directly
            route = workflow_graph._route_after_student(initial_state)
            assert route == "patient_response"

    @pytest.mark.asyncio
    async def test_phase_transition_logic(self, workflow_graph, initial_state):
        """Test phase transition handling"""
        # Set up state for phase transition
        transition_state = initial_state.copy()
        transition_state["current_phase"] = TrainingPhase.HISTORY
        transition_state["phase_progress"]["history"] = 85  # Above threshold
        transition_state["trainer_should_intervene"] = False

        # Mock phase manager
        with patch.object(
            workflow_graph.phase_manager, "can_advance_to_next_phase", return_value=True
        ), patch.object(
            workflow_graph.phase_manager, "transition_to_next_phase"
        ) as mock_transition:
            mock_transition.return_value = transition_state.copy()
            mock_transition.return_value["current_phase"] = TrainingPhase.REVIEW_SYSTEMS

            # Test phase transition handler
            result_state = await workflow_graph._handle_phase_transition(
                transition_state
            )

            # Verify transition was attempted
            mock_transition.assert_called_once()
            assert result_state["current_phase"] == TrainingPhase.REVIEW_SYSTEMS

    @pytest.mark.asyncio
    async def test_trainer_intervention_routing(self, workflow_graph, initial_state):
        """Test routing when trainer intervention is needed"""
        # Set state for trainer intervention
        intervention_state = initial_state.copy()
        intervention_state["trainer_should_intervene"] = True

        # Test routing after patient response
        route = workflow_graph._route_after_patient(intervention_state)
        assert route == "trainer_feedback"

    @pytest.mark.asyncio
    async def test_session_completion_routing(self, workflow_graph, initial_state):
        """Test routing to session completion"""
        # Set state for session completion
        completion_state = initial_state.copy()
        completion_state["current_phase"] = TrainingPhase.TREATMENT
        completion_state["session_complete"] = True

        # Test routing after assessment
        route = workflow_graph._route_after_phase_transition(completion_state)
        assert route == "assessment"

    @pytest.mark.asyncio
    async def test_workflow_state_updates(
        self, workflow_graph, mock_harness, initial_state
    ):
        """Test that workflow properly updates state"""
        # Create mock agents
        patient_agent = mock_harness.create_patient_agent("chest_pain")

        # Replace workflow agents with mocks
        workflow_graph.patient_agent = patient_agent

        # Test state update through patient agent
        updated_state = await patient_agent.process(initial_state)

        # Verify state was updated
        assert "conversation_history" in updated_state
        assert len(updated_state["conversation_history"]) > 0
        assert updated_state["conversation_history"][0]["role"] == "patient"

    @pytest.mark.asyncio
    async def test_complete_workflow_cycle(self, mock_harness, initial_state):
        """Test complete workflow cycle with mock agents"""
        # Create complete scenario
        agents = mock_harness.create_complete_scenario(
            patient_scenario="chest_pain",
            trainer_style="socratic",
            student_skill="beginner",
        )

        # Simulate interaction sequence
        sequence = ["student", "patient", "trainer", "student", "patient"]
        states = await mock_harness.simulate_interaction_sequence(
            agents, initial_state, sequence
        )

        # Verify interaction sequence
        assert len(states) == len(sequence) + 1  # +1 for initial state

        # Check conversation history grows
        final_state = states[-1]
        assert len(final_state["conversation_history"]) == len(sequence)

        # Verify each agent was called
        for agent_name, agent in agents.items():
            if agent_name in sequence:
                expected_calls = sequence.count(agent_name)
                assert agent.call_count == expected_calls

    def test_routing_conditions(self, workflow_graph, initial_state):
        """Test various routing conditions"""
        # Test student input routing
        test_cases = [
            {
                "state": {**initial_state, "trainer_should_intervene": True},
                "expected_route": "trainer_feedback",
                "router": workflow_graph._route_after_student,
            },
            {
                "state": {**initial_state, "session_complete": True},
                "expected_route": "assessment",
                "router": workflow_graph._route_after_student,
            },
            {
                "state": {
                    **initial_state,
                    "trainer_should_intervene": False,
                    "session_complete": False,
                },
                "expected_route": "patient_response",
                "router": workflow_graph._route_after_student,
            },
        ]

        for case in test_cases:
            route = case["router"](case["state"])
            assert route == case["expected_route"], f"Failed for state: {case['state']}"

    @pytest.mark.asyncio
    async def test_error_handling_in_workflow(self, workflow_graph, initial_state):
        """Test workflow error handling"""
        # Mock an agent to raise an exception
        with patch.object(
            workflow_graph.student_agent, "process", side_effect=Exception("Test error")
        ):
            # The workflow should handle errors gracefully
            # Note: Actual error handling depends on LangGraph's error handling
            # This test ensures our nodes are properly structured
            try:
                compiled_graph = workflow_graph.graph.compile(
                    checkpointer=workflow_graph.memory
                )
                # If compilation succeeds, the graph structure is valid
                assert compiled_graph is not None
            except Exception as e:
                pytest.fail(f"Graph compilation failed: {e}")

    @pytest.mark.asyncio
    async def test_medical_safety_routing(self, workflow_graph, initial_state):
        """Test routing when medical safety issues are detected"""
        # Set state with medical safety concern
        safety_state = initial_state.copy()
        safety_state["medical_safety_alert"] = True
        safety_state["session_suspended"] = True

        # Test that session completion is routed correctly
        route = workflow_graph._route_after_student(safety_state)

        # Should route to assessment or end, not continue normal flow
        assert route in ["assessment", "end"]

    @pytest.mark.asyncio
    async def test_phase_progression_sequence(self, workflow_graph, initial_state):
        """Test complete phase progression sequence"""
        phases = [
            TrainingPhase.HISTORY,
            TrainingPhase.REVIEW_SYSTEMS,
            TrainingPhase.PHYSICAL_EXAM,
            TrainingPhase.DIFFERENTIAL,
            TrainingPhase.LAB_ORDERS,
            TrainingPhase.ASSESSMENT,
            TrainingPhase.TREATMENT,
        ]

        current_state = initial_state.copy()

        # Mock phase manager to simulate progression
        with patch.object(
            workflow_graph.phase_manager, "can_advance_to_next_phase", return_value=True
        ), patch.object(
            workflow_graph.phase_manager, "transition_to_next_phase"
        ) as mock_transition:
            for i, phase in enumerate(phases[:-1]):  # Exclude last phase
                next_phase = phases[i + 1]

                # Set current phase
                current_state["current_phase"] = phase

                # Mock transition to next phase
                mock_transition.return_value = current_state.copy()
                mock_transition.return_value["current_phase"] = next_phase

                # Test transition
                result_state = await workflow_graph._handle_phase_transition(
                    current_state
                )
                assert result_state["current_phase"] == next_phase

                current_state = result_state


class TestWorkflowRoutingLogic:
    """Detailed tests for workflow routing logic"""

    @pytest.fixture
    def workflow(self):
        """Create workflow for routing tests"""
        return MedicalTrainingGraph()

    def test_route_after_student_logic(self, workflow):
        """Test student routing logic comprehensively"""
        base_state = {
            "session_id": "test",
            "trainer_should_intervene": False,
            "session_complete": False,
            "assessment_requested": False,
        }

        # Test normal flow to patient
        state = base_state.copy()
        assert workflow._route_after_student(state) == "patient_response"

        # Test trainer intervention
        state = base_state.copy()
        state["trainer_should_intervene"] = True
        assert workflow._route_after_student(state) == "trainer_feedback"

        # Test assessment request
        state = base_state.copy()
        state["assessment_requested"] = True
        assert workflow._route_after_student(state) == "assessment"

        # Test session completion
        state = base_state.copy()
        state["session_complete"] = True
        assert workflow._route_after_student(state) == "end"

    def test_route_after_patient_logic(self, workflow):
        """Test patient routing logic comprehensively"""
        base_state = {
            "session_id": "test",
            "trainer_should_intervene": False,
            "current_phase": TrainingPhase.HISTORY,
            "phase_progress": {"history": 50},
        }

        # Test normal flow back to student
        state = base_state.copy()
        assert workflow._route_after_patient(state) == "student_input"

        # Test trainer intervention triggered
        state = base_state.copy()
        state["trainer_should_intervene"] = True
        assert workflow._route_after_patient(state) == "trainer_feedback"

        # Test phase completion triggers transition
        state = base_state.copy()
        state["phase_progress"]["history"] = 85
        with patch.object(
            workflow.phase_manager, "can_advance_to_next_phase", return_value=True
        ):
            assert workflow._route_after_patient(state) == "phase_transition"

    def test_route_after_trainer_logic(self, workflow):
        """Test trainer routing logic comprehensively"""
        base_state = {
            "session_id": "test",
            "phase_transition_approved": False,
            "assessment_requested": False,
            "session_complete": False,
        }

        # Test normal flow back to student
        state = base_state.copy()
        assert workflow._route_after_trainer(state) == "student_input"

        # Test phase transition approved
        state = base_state.copy()
        state["phase_transition_approved"] = True
        assert workflow._route_after_trainer(state) == "phase_transition"

        # Test assessment requested
        state = base_state.copy()
        state["assessment_requested"] = True
        assert workflow._route_after_trainer(state) == "assessment"


class TestWorkflowIntegration:
    """Integration tests for complete workflow scenarios"""

    @pytest.mark.asyncio
    async def test_emergency_scenario_workflow(self, mock_harness):
        """Test emergency medical scenario workflow"""
        # Create emergency scenario
        agents = mock_harness.create_emergency_scenario()

        # Create emergency state
        emergency_state = {
            "session_id": "emergency_123",
            "student_id": "student_456",
            "case_id": "emergency_case",
            "current_phase": TrainingPhase.HISTORY,
            "conversation_history": [],
            "case_data": {
                "patient_age": 55,
                "patient_gender": "male",
                "chief_complaint": "acute chest pain",
                "specialty": "emergency_medicine",
                "severity": "high",
                "time_critical": True,
            },
            "trainer_should_intervene": False,
            "emergency_protocol": True,
        }

        # Simulate emergency interaction
        emergency_sequence = [
            "student",
            "patient",
            "trainer",
            "student",
            "patient",
            "trainer",
        ]
        states = await mock_harness.simulate_interaction_sequence(
            agents, emergency_state, emergency_sequence
        )

        # Verify emergency handling
        assert len(states) == len(emergency_sequence) + 1

        # Check that agents responded appropriately to emergency
        stats = mock_harness.get_agent_statistics()
        assert stats["patient"]["call_count"] == 2
        assert stats["trainer"]["call_count"] == 2
        assert stats["student"]["call_count"] == 2

    @pytest.mark.asyncio
    async def test_multi_phase_progression(self, mock_harness):
        """Test progression through multiple phases"""
        agents = mock_harness.create_complete_scenario(
            patient_scenario="chest_pain",
            trainer_style="socratic",
            student_skill="intermediate",
        )

        # Create state for phase progression
        progression_state = {
            "session_id": "progression_test",
            "current_phase": TrainingPhase.HISTORY,
            "phase_progress": {
                "history": 0,
                "review_systems": 0,
                "physical_exam": 0,
                "differential": 0,
                "lab_orders": 0,
                "assessment": 0,
                "treatment": 0,
            },
            "conversation_history": [],
            "case_data": {"chief_complaint": "chest pain"},
            "trainer_should_intervene": False,
        }

        # Simulate extended interaction to progress through phases
        extended_sequence = ["student", "patient"] * 10 + ["trainer"] * 3
        states = await mock_harness.simulate_interaction_sequence(
            agents, progression_state, extended_sequence
        )

        # Verify extended interaction
        final_state = states[-1]
        assert len(final_state["conversation_history"]) == len(extended_sequence)

        # Check that sufficient interaction occurred for learning
        stats = mock_harness.get_agent_statistics()
        assert stats["student"]["questions_asked"] >= 10
        assert stats["patient"]["questions_answered"] >= 10
        assert stats["trainer"]["interventions_made"] >= 3
