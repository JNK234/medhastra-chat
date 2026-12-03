# ABOUTME: Trainer agent node for evaluating student performance and providing feedback
# ABOUTME: Controls phase advancement and guides learning through structured medical training

import logging

from langchain_core.messages import HumanMessage
from langchain_core.prompts import ChatPromptTemplate

from .base_agent import BaseAgentNode
from .state_schema import GraphState

logger = logging.getLogger(__name__)


class TrainerAgentNode(BaseAgentNode):
    """
    Trainer agent that evaluates student performance and provides educational feedback
    Controls phase transitions and ensures learning objectives are met
    """

    def __init__(self):
        """Initialize Trainer agent (model settings read from environment)"""
        super().__init__(name="trainer")

    async def process(self, state: GraphState) -> GraphState:
        """
        Evaluate student performance and provide feedback

        Args:
            state: Current graph state

        Returns:
            Updated state with trainer feedback and phase management
        """
        try:
            # Analyze recent conversation for feedback
            feedback = await self._generate_trainer_feedback(state)

            # Add feedback to conversation
            state = self.add_message_to_history(
                state, feedback, "trainer", {"feedback_type": "phase_evaluation"}
            )

            # Update phase progress and scoring
            state = self._update_phase_progress(state)

            # Determine if phase transition should occur
            state = self._evaluate_phase_transition(state)

            # Reset trainer intervention flag
            state["trainer_should_intervene"] = False

            return state

        except Exception as e:
            logger.error(f"Error in Trainer agent: {str(e)}")
            state["error"] = f"Trainer agent error: {str(e)}"
            return state

    def get_prompt_template(self) -> ChatPromptTemplate:
        """Get prompt template for trainer feedback"""
        return ChatPromptTemplate.from_messages(
            [("system", self._get_system_prompt()), ("human", "{conversation_context}")]
        )

    async def _generate_trainer_feedback(self, state: GraphState) -> str:
        """
        Generate educational feedback based on student performance

        Args:
            state: Current graph state

        Returns:
            Trainer feedback text
        """
        # Build feedback context
        context = self._build_feedback_context(state)

        # Generate feedback using specialized prompt
        system_prompt = self._build_trainer_prompt(state)

        feedback = await self.generate_response(state, system_prompt, context)

        return feedback

    def _build_feedback_context(self, state: GraphState) -> str:
        """
        Build context for trainer feedback generation

        Args:
            state: Current graph state

        Returns:
            Formatted context string
        """
        current_phase = state["current_phase"]

        # Get recent student-patient interactions in current phase using BaseMessage format
        recent_exchanges = []
        for msg in state["messages"]:
            msg_phase = msg.additional_kwargs.get("phase")
            msg_agent = msg.additional_kwargs.get("agent")
            if msg_phase == current_phase and msg_agent in ["student", "patient"]:
                role_title = (
                    "Student" if isinstance(msg, HumanMessage) else msg_agent.title()
                )
                recent_exchanges.append(f"{role_title}: {msg.content}")

        # Get last 6 exchanges for focused feedback
        recent_text = (
            "\n".join(recent_exchanges[-6:])
            if recent_exchanges
            else "No recent exchanges"
        )

        context = f"""CURRENT PHASE: {current_phase.replace("_", " ").title()}

RECENT STUDENT-PATIENT EXCHANGES:
{recent_text}

PHASE PROGRESS:
{self._format_phase_progress(state)}

Please provide educational feedback focusing on the student's performance in this phase.
"""

        return context

    def _build_trainer_prompt(self, state: GraphState) -> str:
        """
        Build system prompt for trainer feedback

        Args:
            state: Current graph state

        Returns:
            System prompt for trainer
        """
        current_phase = state["current_phase"]
        case_data = state["case_data"]

        prompt = f"""You are an experienced medical educator supervising a student's clinical case examination.

CASE OVERVIEW:
- Patient: {case_data["patient_name"]}, {case_data["age"]}-year-old {case_data["gender"]}
- Chief complaint: {case_data["chief_complaint"]}
- Correct diagnoses: {", ".join(case_data["correct_diagnoses"])}

CURRENT PHASE: {current_phase.replace("_", " ").title()}
"""

        # Add phase-specific evaluation criteria
        if current_phase == "history_collection":
            prompt += """
EVALUATION FOCUS:
- Did student ask appropriate open-ended questions about chief complaint?
- Did they explore timeline, onset, triggers, alleviating factors?
- Did they gather relevant past medical history?
- Are they following logical questioning sequence?
- Did they show empathy and communication skills?

FEEDBACK STYLE:
- Acknowledge good questioning techniques
- Guide toward missed important questions
- Teach interviewing strategies
- Suggest better phrasing if needed
"""

        elif current_phase == "review_of_systems":
            prompt += """
EVALUATION FOCUS:
- Did student systematically review major organ systems?
- Did they ask about constitutional symptoms?
- Are they being thorough without being excessive?
- Did they identify positive findings relevant to case?

FEEDBACK STYLE:
- Praise systematic approach
- Point out missed systems if important
- Help prioritize based on chief complaint
- Teach efficiency in ROS questioning
"""

        elif current_phase == "physical_examination":
            prompt += """
EVALUATION FOCUS:
- Did student explain examination procedures to patient?
- Are they following logical examination sequence?
- Did they focus on systems relevant to chief complaint?
- Are they being professional and gentle?

FEEDBACK STYLE:
- Reinforce good examination technique
- Guide examination focus and sequence
- Teach clinical correlation between history and exam
- Emphasize patient comfort and professionalism
"""

        elif current_phase == "differential_diagnosis":
            prompt += """
EVALUATION FOCUS:
- Did student develop appropriate differential diagnosis?
- Are they thinking through pathophysiology?
- Did they consider common causes first?
- Are diagnoses consistent with case findings?

FEEDBACK STYLE:
- Evaluate clinical reasoning process
- Guide through diagnostic thinking
- Ask probing questions to test understanding
- Help organize differential by likelihood
"""

        elif current_phase in ["lab_work_imaging", "assessment", "treatment_planning"]:
            prompt += """
EVALUATION FOCUS:
- Are diagnostic plans appropriate and targeted?
- Is treatment plan safe and evidence-based?
- Did student consider patient preferences/contraindications?
- Are they communicating clearly with patient?

FEEDBACK STYLE:
- Focus on clinical decision making
- Ensure safety considerations
- Guide evidence-based choices
- Emphasize patient-centered care
"""

        prompt += """

FEEDBACK PRINCIPLES:
1. Start with what the student did well
2. Provide specific, actionable guidance
3. Ask questions to promote thinking rather than just giving answers
4. Keep feedback concise but educational
5. Maintain encouraging but professional tone
6. Focus on 1-2 key learning points per feedback

RESPONSE FORMAT:
Provide direct feedback as if speaking to the student. Be supportive but constructive.
"""

        return prompt

    def _update_phase_progress(self, state: GraphState) -> GraphState:
        """
        Update progress tracking for current phase

        Args:
            state: Current graph state

        Returns:
            Updated state with phase progress
        """
        current_phase = state["current_phase"]

        if current_phase not in state["phase_progress"]:
            state["phase_progress"][current_phase] = {
                "phase": current_phase,
                "started_at": state["updated_at"],
                "completed_at": None,
                "score": None,
                "feedback_given": True,
                "key_points_covered": [],
                "missed_points": [],
            }
        else:
            state["phase_progress"][current_phase]["feedback_given"] = True

        # Analyze performance and update key points
        key_points, missed_points = self._analyze_student_performance(state)

        state["phase_progress"][current_phase]["key_points_covered"] = key_points
        state["phase_progress"][current_phase]["missed_points"] = missed_points

        # Calculate phase score
        score = self.calculate_phase_score(key_points, missed_points)
        state["phase_progress"][current_phase]["score"] = score

        return state

    def _evaluate_phase_transition(self, state: GraphState) -> GraphState:
        """
        Evaluate whether to transition to next phase

        Args:
            state: Current graph state

        Returns:
            Updated state with transition flags
        """
        current_phase = state["current_phase"]
        phase_progress = state["phase_progress"].get(current_phase, {})

        # Get score and key points covered
        score = phase_progress.get("score", 0.0)
        key_points = len(phase_progress.get("key_points_covered", []))

        # Decision logic for phase transition
        should_transition = False

        # Minimum requirements for each phase
        min_requirements = {
            "history_collection": {"min_score": 0.6, "min_points": 4},
            "review_of_systems": {"min_score": 0.7, "min_points": 6},
            "physical_examination": {"min_score": 0.6, "min_points": 5},
            "differential_diagnosis": {"min_score": 0.5, "min_points": 3},
            "lab_work_imaging": {"min_score": 0.6, "min_points": 3},
            "assessment": {"min_score": 0.7, "min_points": 4},
            "treatment_planning": {"min_score": 0.6, "min_points": 3},
        }

        requirements = min_requirements.get(
            current_phase, {"min_score": 0.6, "min_points": 3}
        )

        if (
            score >= requirements["min_score"]
            and key_points >= requirements["min_points"]
        ):
            should_transition = True

        # Set transition flag
        state["phase_transition_pending"] = should_transition

        return state

    def _analyze_student_performance(
        self, state: GraphState
    ) -> tuple[list[str], list[str]]:
        """
        Analyze student performance to identify covered and missed key points

        Args:
            state: Current graph state

        Returns:
            Tuple of (key_points_covered, missed_points)
        """
        current_phase = state["current_phase"]

        # Get student messages (HumanMessage) in current phase from BaseMessage format
        student_messages = [
            msg.content
            for msg in state["messages"]
            if (
                isinstance(msg, HumanMessage)
                and msg.additional_kwargs.get("phase") == current_phase
            )
        ]

        # Simple keyword-based analysis (would be more sophisticated in production)
        all_student_text = " ".join(student_messages).lower()

        # Define key points for each phase
        # Define key points for medical training phases (production would use more sophisticated NLP)
        key_point_mapping = {
            "history_collection": {
                "onset": ["when", "started", "began", "onset"],
                "severity": ["pain", "severe", "mild", "scale"],
                "triggers": ["trigger", "cause", "worsen", "better"],
                "timeline": ["timeline", "progression", "course"],
                "associated_symptoms": ["other", "associated", "accompany"],
                "past_history": ["history", "previous", "before", "past"],
            },
            "review_of_systems": {
                "constitutional": ["fever", "weight", "fatigue", "appetite"],
                "cardiovascular": ["chest", "heart", "palpitation", "shortness"],
                "respiratory": ["cough", "breathing", "wheeze"],
                "gastrointestinal": ["nausea", "vomit", "bowel", "stomach"],
                "neurological": ["headache", "dizzy", "weakness"],
                "musculoskeletal": ["joint", "muscle", "pain"],
            },
            "physical_examination": {
                "vital_signs": ["vital", "blood pressure", "temperature", "pulse"],
                "inspection": ["look", "inspect", "appearance"],
                "palpation": ["feel", "palpate", "tender"],
                "auscultation": ["listen", "heart sounds", "lung sounds"],
                "systematic": ["examine", "check", "assess"],
            },
        }

        phase_keywords = key_point_mapping.get(current_phase, {})

        covered_points = []
        missed_points = []

        for point, keywords in phase_keywords.items():
            if any(keyword in all_student_text for keyword in keywords):
                covered_points.append(point)
            else:
                missed_points.append(point)

        return covered_points, missed_points

    def _format_phase_progress(self, state: GraphState) -> str:
        """Format phase progress for display"""
        current_phase = state["current_phase"]
        progress = state["phase_progress"].get(current_phase, {})

        key_points = progress.get("key_points_covered", [])
        missed_points = progress.get("missed_points", [])
        score = progress.get("score", 0.0)

        return f"""
Key points covered: {len(key_points)} ({", ".join(key_points) if key_points else "None"})
Points to improve: {len(missed_points)} ({", ".join(missed_points) if missed_points else "None"})
Current phase score: {score:.2f}
"""

    def _get_system_prompt(self) -> str:
        """Get base system prompt for trainer agent"""
        return """You are a skilled medical educator providing feedback to medical students during clinical case training. Your role is to:

1. Evaluate student performance objectively
2. Provide constructive, educational feedback
3. Guide learning without giving away answers
4. Maintain professional but supportive tone
5. Focus on teaching clinical reasoning and communication skills

Provide feedback that helps students improve while building their confidence."""

# Provide a default export instance for tests that import `trainer_agent`
trainer_agent = TrainerAgentNode()
