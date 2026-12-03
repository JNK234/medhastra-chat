# ABOUTME: Mock agent harness for deterministic medical training testing
# ABOUTME: Provides configurable mock agents for reproducible test scenarios

import logging
from datetime import datetime
from typing import Any
from unittest.mock import AsyncMock

from ...src.agents.base_agent import BaseAgentNode
from ...src.agents.state_schema import GraphState, TrainingPhase

logger = logging.getLogger(__name__)


class MockBaseAgent(BaseAgentNode):
    """Base mock agent with configurable responses"""

    def __init__(self, name: str, responses: list[str] | None = None, **kwargs):
        """
        Initialize mock agent

        Args:
            name: Agent name
            responses: List of canned responses to cycle through
        """
        # Don't call super().__init__ to avoid LLM initialization
        self.name = name
        self.responses = responses or [f"Mock {name} response"]
        self.response_index = 0
        self.call_count = 0
        self.last_state = None
        self.call_history: list[dict[str, Any]] = []

        # Mock LLM attributes
        self.llm = AsyncMock()
        self.temperature = kwargs.get("temperature", 0.7)
        self.streaming = kwargs.get("streaming", True)

    async def process(self, state: GraphState) -> GraphState:
        """Mock process method with configurable behavior"""
        self.call_count += 1
        self.last_state = state.copy()

        # Record call for analysis
        self.call_history.append(
            {
                "timestamp": datetime.now(),
                "state_snapshot": state.copy(),
                "response_index": self.response_index,
            }
        )

        # Get current response
        response = self.responses[self.response_index % len(self.responses)]
        self.response_index += 1

        # Add response to conversation
        state = self.add_message_to_history(
            state, response, self.name, {"mock": True, "call_count": self.call_count}
        )

        return state

    def add_message_to_history(
        self, state: GraphState, content: str, role: str, metadata: dict[str, Any]
    ) -> GraphState:
        """Add mock message to conversation history"""
        if "conversation_history" not in state:
            state["conversation_history"] = []

        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata,
        }

        state["conversation_history"].append(message)
        return state

    def reset(self):
        """Reset mock agent state"""
        self.response_index = 0
        self.call_count = 0
        self.last_state = None
        self.call_history.clear()


class MockPatientAgent(MockBaseAgent):
    """Mock patient agent with medical scenario responses"""

    def __init__(self, case_scenario: str | None = None, **kwargs):
        """Initialize mock patient with medical case"""
        self.case_scenario = case_scenario or "chest_pain"

        # Default patient responses by scenario
        default_responses = self._get_scenario_responses(self.case_scenario)
        responses = kwargs.pop("responses", default_responses)

        super().__init__("patient", responses, **kwargs)

        # Patient-specific attributes
        self.symptoms_disclosed = set()
        self.questions_answered = 0

    def _get_scenario_responses(self, scenario: str) -> list[str]:
        """Get default responses for medical scenario"""
        scenario_responses = {
            "chest_pain": [
                "I've been having chest pain for the past 2 hours. It started suddenly.",
                "The pain is sharp and feels like someone is squeezing my chest.",
                "It's about 8 out of 10 in intensity. I'm really worried.",
                "No, I haven't taken any medications. Should I be concerned?",
                "I have a history of high blood pressure, but I take medication for it.",
            ],
            "shortness_of_breath": [
                "I've been short of breath for the past few days.",
                "It's worse when I try to climb stairs or do any activity.",
                "I also have some swelling in my ankles.",
                "No chest pain, but I feel very tired all the time.",
                "I have diabetes and heart disease in my family.",
            ],
            "abdominal_pain": [
                "I have severe pain in my stomach area.",
                "It started this morning after I ate breakfast.",
                "The pain is crampy and comes in waves.",
                "I feel nauseous and haven't been able to eat since.",
                "No fever, but the pain is getting worse.",
            ],
        }

        return scenario_responses.get(scenario, [f"Patient response for {scenario}"])

    async def process(self, state: GraphState) -> GraphState:
        """Process patient interaction with symptom tracking"""
        # Track what symptoms have been disclosed
        if self.call_count < len(self.responses):
            response = self.responses[self.call_count]

            # Extract disclosed symptoms (simple keyword matching)
            symptom_keywords = {
                "chest pain",
                "shortness of breath",
                "nausea",
                "fever",
                "headache",
                "dizziness",
                "fatigue",
                "swelling",
            }

            for symptom in symptom_keywords:
                if symptom.lower() in response.lower():
                    self.symptoms_disclosed.add(symptom)

        self.questions_answered += 1

        # Call parent process method
        state = await super().process(state)

        # Update state with patient-specific info
        state["patient_symptoms_disclosed"] = list(self.symptoms_disclosed)
        state["patient_questions_answered"] = self.questions_answered

        return state


class MockTrainerAgent(MockBaseAgent):
    """Mock trainer agent with educational feedback patterns"""

    def __init__(self, feedback_style: str = "socratic", **kwargs):
        """Initialize mock trainer with feedback style"""
        self.feedback_style = feedback_style

        # Default trainer responses by style
        default_responses = self._get_feedback_responses(feedback_style)
        responses = kwargs.pop("responses", default_responses)

        super().__init__("trainer", responses, **kwargs)

        # Trainer-specific tracking
        self.interventions_made = 0
        self.phase_transitions_approved = 0
        self.feedback_given = []

    def _get_feedback_responses(self, style: str) -> list[str]:
        """Get default responses for feedback style"""
        feedback_responses = {
            "socratic": [
                "Good start. What other questions might help you understand the patient's condition better?",
                "You've gathered some important information. What patterns are you noticing in the symptoms?",
                "That's a good observation. How would you prioritize your next steps in the examination?",
                "You're on the right track. What differential diagnoses are you considering?",
                "Excellent reasoning. How confident are you in your assessment?",
            ],
            "direct": [
                "You need to ask more specific questions about the onset of symptoms.",
                "Your examination technique is good, but you missed checking vital signs.",
                "Your differential diagnosis is incomplete. Consider cardiac causes.",
                "Good job gathering history. Now focus on the physical examination.",
                "Your assessment is mostly correct, but consider additional testing.",
            ],
            "supportive": [
                "You're doing well! Keep asking those detailed questions.",
                "Great approach to the patient. Your bedside manner is excellent.",
                "You're showing good clinical thinking. Trust your instincts.",
                "Nice work on the examination. You're being very thorough.",
                "Excellent differential diagnosis. You've considered all major causes.",
            ],
        }

        return feedback_responses.get(style, ["Trainer feedback"])

    async def process(self, state: GraphState) -> GraphState:
        """Process trainer interaction with educational tracking"""
        self.interventions_made += 1

        # Analyze if this is a phase transition scenario
        current_phase = state.get("current_phase", TrainingPhase.HISTORY)
        if (
            "phase_transition_requested" in state
            and state["phase_transition_requested"]
        ):
            self.phase_transitions_approved += 1
            state["phase_transition_approved"] = True

        # Call parent process method
        state = await super().process(state)

        # Track feedback given
        if self.call_count <= len(self.responses):
            feedback = self.responses[(self.call_count - 1) % len(self.responses)]
            self.feedback_given.append(
                {
                    "phase": current_phase,
                    "feedback": feedback,
                    "timestamp": datetime.now(),
                }
            )

        # Update state with trainer-specific info
        state["trainer_interventions"] = self.interventions_made
        state["trainer_phase_approvals"] = self.phase_transitions_approved

        return state


class MockStudentAgent(MockBaseAgent):
    """Mock student agent representing student input processing"""

    def __init__(self, skill_level: str = "beginner", **kwargs):
        """Initialize mock student with skill level"""
        self.skill_level = skill_level

        # Default student responses by skill level
        default_responses = self._get_skill_responses(skill_level)
        responses = kwargs.pop("responses", default_responses)

        super().__init__("student", responses, **kwargs)

        # Student-specific tracking
        self.questions_asked = 0
        self.mistakes_made = []
        self.learning_progress = {}

    def _get_skill_responses(self, skill_level: str) -> list[str]:
        """Get default responses for skill level"""
        skill_responses = {
            "beginner": [
                "Can you tell me what brought you to the hospital today?",
                "When did this pain start?",
                "Can you describe what the pain feels like?",
                "Are you taking any medications?",
                "Do you have any other medical problems?",
            ],
            "intermediate": [
                "I'd like to start with your chief complaint. Can you describe your symptoms?",
                "Can you tell me about the onset, duration, and character of your pain?",
                "What makes the pain better or worse?",
                "Do you have any associated symptoms like nausea or sweating?",
                "What's your past medical history and current medications?",
            ],
            "advanced": [
                "I'd like to get a detailed history. Can you describe your presenting symptoms including onset, quality, radiation, and associated factors?",
                "Let's review your systems. Any cardiac symptoms like palpitations, orthopnea, or PND?",
                "Based on your symptoms, I'd like to examine your cardiovascular system. Is that okay?",
                "Given your presentation, I'm considering several differential diagnoses including ACS, PE, and aortic dissection.",
                "I'd like to order some tests including an ECG, chest X-ray, and cardiac enzymes.",
            ],
        }

        return skill_responses.get(skill_level, ["Student question"])

    async def process(self, state: GraphState) -> GraphState:
        """Process student input with learning tracking"""
        self.questions_asked += 1

        # Simulate learning progress
        current_phase = state.get("current_phase", TrainingPhase.HISTORY)
        if current_phase not in self.learning_progress:
            self.learning_progress[current_phase] = 0

        self.learning_progress[current_phase] += 1

        # Call parent process method
        state = await super().process(state)

        # Update state with student-specific info
        state["student_questions_asked"] = self.questions_asked
        state["student_learning_progress"] = self.learning_progress

        return state

    def make_mistake(self, mistake_type: str, description: str):
        """Simulate student making a mistake"""
        self.mistakes_made.append(
            {
                "type": mistake_type,
                "description": description,
                "timestamp": datetime.now(),
            }
        )


class MockAgentHarness:
    """Harness for managing mock agents in testing scenarios"""

    def __init__(self):
        """Initialize mock agent harness"""
        self.agents = {}
        self.scenarios = {}
        self.interaction_log = []

    def create_patient_agent(
        self,
        scenario: str = "chest_pain",
        responses: list[str] | None = None,
        **kwargs,
    ) -> MockPatientAgent:
        """Create and register mock patient agent"""
        agent = MockPatientAgent(case_scenario=scenario, responses=responses, **kwargs)
        self.agents["patient"] = agent
        return agent

    def create_trainer_agent(
        self, style: str = "socratic", responses: list[str] | None = None, **kwargs
    ) -> MockTrainerAgent:
        """Create and register mock trainer agent"""
        agent = MockTrainerAgent(feedback_style=style, responses=responses, **kwargs)
        self.agents["trainer"] = agent
        return agent

    def create_student_agent(
        self,
        skill_level: str = "beginner",
        responses: list[str] | None = None,
        **kwargs,
    ) -> MockStudentAgent:
        """Create and register mock student agent"""
        agent = MockStudentAgent(skill_level=skill_level, responses=responses, **kwargs)
        self.agents["student"] = agent
        return agent

    def create_complete_scenario(
        self,
        patient_scenario: str = "chest_pain",
        trainer_style: str = "socratic",
        student_skill: str = "beginner",
    ) -> dict[str, MockBaseAgent]:
        """Create complete set of mock agents for scenario"""
        agents = {
            "patient": self.create_patient_agent(patient_scenario),
            "trainer": self.create_trainer_agent(trainer_style),
            "student": self.create_student_agent(student_skill),
        }

        self.scenarios[f"{patient_scenario}_{trainer_style}_{student_skill}"] = agents
        return agents

    def simulate_interaction_sequence(
        self,
        agents: dict[str, MockBaseAgent],
        initial_state: GraphState,
        sequence: list[str],
    ) -> list[GraphState]:
        """Simulate sequence of agent interactions"""
        states = [initial_state.copy()]
        current_state = initial_state.copy()

        for agent_name in sequence:
            if agent_name in agents:
                # Simulate agent processing
                agent = agents[agent_name]
                current_state = await agent.process(current_state)
                states.append(current_state.copy())

                # Log interaction
                self.interaction_log.append(
                    {
                        "agent": agent_name,
                        "timestamp": datetime.now(),
                        "call_count": agent.call_count,
                        "state_size": len(str(current_state)),
                    }
                )

        return states

    def get_agent_statistics(self) -> dict[str, Any]:
        """Get statistics from all registered agents"""
        stats = {}

        for name, agent in self.agents.items():
            if isinstance(agent, MockPatientAgent):
                stats[name] = {
                    "call_count": agent.call_count,
                    "symptoms_disclosed": list(agent.symptoms_disclosed),
                    "questions_answered": agent.questions_answered,
                }
            elif isinstance(agent, MockTrainerAgent):
                stats[name] = {
                    "call_count": agent.call_count,
                    "interventions_made": agent.interventions_made,
                    "phase_transitions_approved": agent.phase_transitions_approved,
                    "feedback_style": agent.feedback_style,
                }
            elif isinstance(agent, MockStudentAgent):
                stats[name] = {
                    "call_count": agent.call_count,
                    "questions_asked": agent.questions_asked,
                    "skill_level": agent.skill_level,
                    "learning_progress": agent.learning_progress,
                    "mistakes_count": len(agent.mistakes_made),
                }
            else:
                stats[name] = {
                    "call_count": agent.call_count,
                    "responses_available": len(agent.responses),
                }

        return stats

    def reset_all_agents(self):
        """Reset all registered agents"""
        for agent in self.agents.values():
            agent.reset()

        self.interaction_log.clear()

    def create_emergency_scenario(self) -> dict[str, MockBaseAgent]:
        """Create emergency medical scenario for testing"""
        patient_responses = [
            "I have severe chest pain that started 30 minutes ago!",
            "It feels like an elephant is sitting on my chest!",
            "The pain is 10 out of 10! I'm scared I'm having a heart attack!",
            "It radiates to my left arm and jaw!",
            "I'm sweating and feel nauseous!",
        ]

        trainer_responses = [
            "This sounds like a potential acute coronary syndrome. What's your immediate assessment?",
            "Good recognition of ACS symptoms. What are your next priority actions?",
            "Excellent. Don't forget to get a quick ECG and establish IV access.",
            "You're managing this emergency well. What medications are you considering?",
            "Good work under pressure. Your systematic approach is appropriate.",
        ]

        student_responses = [
            "This patient appears to be having acute chest pain. I need to assess quickly.",
            "Sir, I need to get your vital signs and an ECG right away.",
            "Given your symptoms, this could be a heart attack. We need to act fast.",
            "I'm going to give you some aspirin and nitroglycerin if your blood pressure allows.",
            "I'm calling for the cardiology team to evaluate you immediately.",
        ]

        return {
            "patient": self.create_patient_agent("chest_pain", patient_responses),
            "trainer": self.create_trainer_agent("direct", trainer_responses),
            "student": self.create_student_agent("intermediate", student_responses),
        }


# Global harness instance for testing
mock_harness = MockAgentHarness()
