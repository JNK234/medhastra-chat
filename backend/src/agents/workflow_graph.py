# ABOUTME: LangGraph workflow definition for medical training agent system
# ABOUTME: Defines nodes, edges, and conditional routing logic for Patient-Student-Trainer interaction

import logging
from datetime import datetime

from langchain_core.messages import SystemMessage
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from ..services.phase_manager import PhaseManager
from .patient_agent import PatientAgentNode
from .state_schema import GraphState
from .student_agent import StudentAgentNode
from .trainer_agent import TrainerAgentNode

logger = logging.getLogger(__name__)


class MedicalTrainingGraph:
    """
    Main workflow graph for medical training system
    Orchestrates Patient, Student, and Trainer agents through training phases
    """

    def __init__(self, checkpointer: BaseCheckpointSaver | None = None):
        """
        Initialize the medical training graph

        Args:
            checkpointer: Checkpoint saver for state persistence.
                         Defaults to MemorySaver for development.
        """
        self.patient_agent = PatientAgentNode()
        self.trainer_agent = TrainerAgentNode()
        self.student_agent = StudentAgentNode()

        # Initialize phase manager service
        self.phase_manager = PhaseManager()

        # Use provided checkpointer or default to MemorySaver for development
        self.memory = checkpointer or MemorySaver()

        # Build the graph
        self.graph = self._build_graph()

    def _build_graph(self) -> StateGraph:
        """
        Build the LangGraph workflow

        Returns:
            Compiled StateGraph
        """
        # Initialize graph with state schema
        graph = StateGraph(GraphState)

        # Add agent nodes
        graph.add_node("student_input", self.student_agent.process)
        graph.add_node("patient_response", self.patient_agent.process)
        graph.add_node("trainer_feedback", self.trainer_agent.process)
        graph.add_node("phase_transition", self._handle_phase_transition)
        graph.add_node("assessment", self._handle_assessment)

        # Set entry point using START
        graph.add_edge(START, "student_input")

        # Add edges with conditional routing using modern pattern
        graph.add_conditional_edges(
            "student_input",
            self._route_after_student,
            {
                "patient_response": "patient_response",
                "trainer_feedback": "trainer_feedback",
                "assessment": "assessment",
                "end": END,
            },
        )

        graph.add_conditional_edges(
            "patient_response",
            self._route_after_patient,
            {
                "student_input": "student_input",
                "trainer_feedback": "trainer_feedback",
                "phase_transition": "phase_transition",
            },
        )

        graph.add_conditional_edges(
            "trainer_feedback",
            self._route_after_trainer,
            {
                "student_input": "student_input",
                "patient_response": "patient_response",
                "phase_transition": "phase_transition",
                "assessment": "assessment",
            },
        )

        graph.add_conditional_edges(
            "phase_transition",
            self._route_after_phase_transition,
            {"student_input": "student_input", "assessment": "assessment", "end": END},
        )

        graph.add_edge("assessment", END)

        # Compile with checkpointing
        return graph.compile(checkpointer=self.memory)

    def _route_after_student(self, state: GraphState) -> str:
        """
        Route after student input based on current state

        Args:
            state: Current graph state

        Returns:
            Next node to execute
        """
        # Check for session completion
        if state.get("session_complete", False):
            return "end"

        # Check if assessment should happen (e.g., all phases complete)
        if len(state["phases_completed"]) >= 7:  # All 7 phases done
            return "assessment"

        # Check if trainer should intervene
        if state.get("trainer_should_intervene", False):
            return "trainer_feedback"

        # Default: patient responds to student
        return "patient_response"

    def _route_after_patient(self, state: GraphState) -> str:
        """
        Route after patient response

        Args:
            state: Current graph state

        Returns:
            Next node to execute
        """
        # Check if trainer intervention is needed
        if state.get("trainer_should_intervene", False):
            return "trainer_feedback"

        # Check if phase should transition
        if state.get("phase_transition_pending", False):
            return "phase_transition"

        # Continue conversation with student
        return "student_input"

    def _route_after_trainer(self, state: GraphState) -> str:
        """
        Route after trainer feedback

        Args:
            state: Current graph state

        Returns:
            Next node to execute
        """
        # If trainer approved phase transition
        if state.get("phase_transition_pending", False):
            return "phase_transition"

        # If all phases complete, do assessment
        if len(state["phases_completed"]) >= 7:
            return "assessment"

        # Continue with patient-student interaction
        current_phase = state["current_phase"]

        # In certain phases, trainer talks directly to student more
        if current_phase in [
            "differential_diagnosis",
            "assessment",
            "treatment_planning",
        ]:
            return "student_input"
        else:
            return "patient_response"

    def _route_after_phase_transition(self, state: GraphState) -> str:
        """
        Route after phase transition

        Args:
            state: Current graph state

        Returns:
            Next node to execute
        """
        # If all phases complete, do final assessment
        if len(state["phases_completed"]) >= 7:
            return "assessment"

        # Continue with new phase
        return "student_input"

    def _handle_phase_transition(self, state: GraphState) -> GraphState:
        """
        Handle phase transition logic using PhaseManager service

        Args:
            state: Current graph state

        Returns:
            Updated graph state
        """
        # Use PhaseManager service for phase transition logic
        transition_result = self.phase_manager.transition_to_next_phase(state)

        # Add transition message to conversation history
        self._add_system_message(state, transition_result.message)

        # Log any errors
        if not transition_result.success and transition_result.error:
            logger.error(f"Phase transition error: {transition_result.error}")
            state["error"] = transition_result.error

        return state

    def _handle_assessment(self, state: GraphState) -> GraphState:
        """
        Handle final assessment and scoring

        Args:
            state: Current graph state

        Returns:
            Updated graph state with final scores
        """
        # Calculate overall score
        total_score = 0.0
        completed_phases = len(state["phases_completed"])

        if completed_phases > 0:
            for phase_progress in state["phase_progress"].values():
                if phase_progress.get("score"):
                    total_score += phase_progress["score"]

            state["overall_score"] = total_score / completed_phases

        # Mark session as complete
        state["session_complete"] = True

        # Add final assessment message
        assessment_msg = (
            f"Training session complete. Overall score: {state['overall_score']:.2f}"
        )
        self._add_system_message(state, assessment_msg)

        return state

    def _add_system_message(self, state: GraphState, content: str) -> None:
        """Add a system message to conversation history using BaseMessage"""
        system_message = SystemMessage(
            content=content,
            additional_kwargs={
                "phase": state["current_phase"],
                "timestamp": datetime.now().isoformat(),
                "agent": "system",
            },
        )

        state["messages"].append(system_message)
        state["updated_at"] = datetime.now()

    async def astream(
        self,
        initial_state: GraphState,
        config: dict | None = None,
        stream_mode: str = "values",
    ):
        """
        Stream graph execution asynchronously using latest patterns

        Args:
            initial_state: Initial graph state
            config: Optional config (for checkpointing with thread_id)
            stream_mode: Stream mode (values, updates, etc.)

        Yields:
            State updates from graph execution
        """
        async for chunk in self.graph.astream(
            initial_state, config=config, stream_mode=stream_mode
        ):
            yield chunk

    def invoke(
        self, initial_state: GraphState, config: dict | None = None
    ) -> GraphState:
        """
        Synchronous graph execution

        Args:
            initial_state: Initial graph state
            config: Optional config with thread_id for checkpointing

        Returns:
            Final graph state
        """
        return self.graph.invoke(initial_state, config=config)

    def stream(
        self,
        initial_state: GraphState,
        config: dict | None = None,
        stream_mode: str = "values",
    ):
        """
        Synchronous streaming using latest patterns

        Args:
            initial_state: Initial graph state
            config: Optional config with thread_id
            stream_mode: Stream mode (values, updates, etc.)

        Yields:
            State updates from graph execution
        """
        yield from self.graph.stream(
            initial_state, config=config, stream_mode=stream_mode
        )
