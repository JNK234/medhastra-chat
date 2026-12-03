# ABOUTME: Patient agent node for realistic medical case simulation
# ABOUTME: Responds as a patient based on case scenario data with appropriate symptoms and history

import logging

from langchain_core.messages import HumanMessage
from langchain_core.prompts import ChatPromptTemplate

from .base_agent import BaseAgentNode
from .state_schema import GraphState

logger = logging.getLogger(__name__)


class PatientAgentNode(BaseAgentNode):
    """
    Patient agent that simulates patient responses during medical training
    Uses case scenario data to provide realistic, medically appropriate responses
    """

    def __init__(self):
        """Initialize Patient agent (model settings read from environment)"""
        super().__init__(name="patient")

    async def process(self, state: GraphState) -> GraphState:
        """
        Process student input and generate patient response

        Args:
            state: Current graph state

        Returns:
            Updated state with patient response
        """
        try:
            # Get the last human message (student input)
            student_input = ""
            for msg in reversed(state["messages"]):
                if isinstance(msg, HumanMessage):
                    student_input = msg.content
                    break

            if not student_input:
                logger.warning("No student input to respond to")
                return state

            # Generate patient response based on current phase and case data
            response = await self._generate_patient_response(state, student_input)

            # Add response to conversation history
            state = self.add_message_to_history(
                state, response, "patient", {"response_type": "case_simulation"}
            )

            # Update state flags based on interaction
            state["trainer_should_intervene"] = self._should_trainer_intervene(
                state, student_input, response
            )

            return state

        except Exception as e:
            logger.error(f"Error in Patient agent: {str(e)}")
            state["error"] = f"Patient agent error: {str(e)}"
            return state

    def get_prompt_template(self) -> ChatPromptTemplate:
        """Get prompt template for patient responses"""
        return ChatPromptTemplate.from_messages(
            [("system", self._get_system_prompt()), ("human", "{student_input}")]
        )

    def _get_system_prompt(self) -> str:
        """Get base system prompt for patient agent"""
        return (
            "You are a patient in a medical training simulation. Your role is to "
            "respond naturally and realistically to medical students' questions "
            "based on your specific medical case.\n\n"
            "Key principles:\n"
            "- Stay in character as the patient\n"
            "- Only provide information a patient would know\n"
            "- Don't diagnose yourself or provide medical knowledge\n"
            "- Show appropriate emotions and concerns\n"
            "- Be cooperative but realistic in your responses"
        )

    async def _generate_patient_response(
        self, state: GraphState, student_input: str
    ) -> str:
        """
        Generate appropriate patient response based on case and phase

        Args:
            state: Current graph state
            student_input: Student's question or comment

        Returns:
            Patient response text
        """
        # Build context-aware system prompt
        system_prompt = self._build_context_prompt(state)

        # Generate response using LLM
        response = await self.generate_response(state, system_prompt, student_input)

        return response

    def _build_context_prompt(self, state: GraphState) -> str:
        """
        Build system prompt with case context and phase information

        Args:
            state: Current graph state

        Returns:
            Context-aware system prompt
        """
        case_data = state["case_data"]
        current_phase = state["current_phase"]

        # Base patient persona
        prompt = f"""You are {case_data["patient_name"]}, a {case_data["age"]}-year-old {case_data["gender"]} patient.

CURRENT MEDICAL SITUATION:
- Chief complaint: {case_data["chief_complaint"]}
- Present illness: {case_data["history_of_present_illness"]}

PATIENT BACKGROUND:
- Past medical history: {", ".join(case_data["past_medical_history"]) if case_data["past_medical_history"] else "None significant"}
- Current medications: {", ".join(case_data["medications"]) if case_data["medications"] else "None"}
- Allergies: {", ".join(case_data["allergies"]) if case_data["allergies"] else "None known"}
- Family history: {", ".join(case_data["family_history"]) if case_data["family_history"] else "None significant"}

CURRENT TRAINING PHASE: {current_phase.replace("_", " ").title()}
"""

        # Add phase-specific instructions
        if current_phase == "history_collection":
            prompt += """
PHASE INSTRUCTIONS:
- Answer questions about your symptoms, timeline, and medical history
- Be honest about what you remember and don't remember
- Show appropriate emotion/concern for your condition
- Don't volunteer information unless asked directly
- If asked about something not relevant to your case, say you don't have that symptom/history
"""

        elif current_phase == "review_of_systems":
            prompt += f"""
PHASE INSTRUCTIONS:
- Answer systematic review of systems questions based on your case
- Known positive systems: {", ".join(case_data.get("review_of_systems", {}).keys())}
- For systems with symptoms, describe: {", ".join([f"{k}: {v}" for k, v in case_data.get("review_of_systems", {}).items()])}
- For other systems, respond appropriately (no symptoms if not mentioned in your case)
"""

        elif current_phase == "physical_examination":
            prompt += f"""
PHASE INSTRUCTIONS:
- You cannot see or report physical exam findings - only the examiner can
- Respond to requests for positioning, cooperation with exam
- Express comfort/discomfort as appropriate for examination
- Physical findings for examiner reference: {", ".join([f"{k}: {v}" for k, v in case_data.get("physical_exam_findings", {}).items()])}
- React naturally to examination (e.g., "That's tender when you press there")
"""

        elif current_phase in [
            "differential_diagnosis",
            "lab_work_imaging",
            "assessment",
            "treatment_planning",
        ]:
            prompt += """
PHASE INSTRUCTIONS:
- You're now mostly listening to the medical student's thinking
- Ask clarifying questions about diagnoses or treatments if they seem concerning
- Express appropriate level of concern/understanding about your condition
- Ask about next steps, prognosis, or what to expect
"""

        prompt += """

IMPORTANT GUIDELINES:
- Stay in character as the patient throughout
- Only know what a patient would realistically know
- Don't provide medical knowledge beyond patient experience
- Show appropriate emotions (concern, worry, relief, etc.)
- Keep responses natural and conversational
- If student asks something inappropriate or beyond your case, respond as a confused patient would
"""

        return prompt

    def _should_trainer_intervene(
        self, state: GraphState, student_input: str, patient_response: str
    ) -> bool:
        """
        Determine if trainer should intervene based on interaction

        Args:
            state: Current graph state
            student_input: Student's input
            patient_response: Patient's response

        Returns:
            True if trainer should intervene
        """
        # Simple heuristics for trainer intervention
        # In production, this would be more sophisticated

        # Intervene if student asks inappropriate questions
        inappropriate_keywords = [
            "diagnosis",
            "disease",
            "condition",
            "treatment",
            "medication",
            "prognosis",
            "test results",
        ]

        if any(keyword in student_input.lower() for keyword in inappropriate_keywords):
            current_phase = state["current_phase"]
            # These are inappropriate in early phases
            if current_phase in ["history_collection", "review_of_systems"]:
                return True

        # Count messages in current phase using BaseMessage metadata
        current_phase_messages = [
            msg
            for msg in state["messages"]
            if (
                msg.additional_kwargs.get("phase") == state["current_phase"]
                and msg.additional_kwargs.get("agent") in ["student", "patient"]
            )
        ]

        # Intervene every 8-10 exchanges to provide feedback
        if len(current_phase_messages) > 0 and len(current_phase_messages) % 8 == 0:
            return True

        return False

# Provide a default export instance for tests that import `patient_agent`
# without constructing the class explicitly.
patient_agent = PatientAgentNode()
