# ABOUTME: Example FastAPI integration using latest LangGraph patterns
# ABOUTME: Demonstrates streaming, checkpointing, and state management for medical training

import uuid
from collections.abc import AsyncGenerator
from datetime import datetime

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from langchain_core.messages import HumanMessage

from .state_schema import GraphState, MedicalCaseData
from .workflow_graph import MedicalTrainingGraph


class MedicalTrainingService:
    """Service class for managing medical training sessions"""

    def __init__(self):
        """Initialize the training service with LangGraph"""
        self.graph = MedicalTrainingGraph()

    async def create_session(
        self, student_id: str, case_data: MedicalCaseData
    ) -> dict[str, str]:
        """
        Create a new training session

        Args:
            student_id: Student identifier
            case_data: Medical case scenario data

        Returns:
            Session information with thread_id
        """
        session_id = str(uuid.uuid4())
        thread_id = f"session_{session_id}"

        # Initialize session state
        initial_state: GraphState = {
            "messages": [],
            "session_id": session_id,
            "student_id": student_id,
            "current_phase": "history_collection",
            "phase_progress": {},
            "phases_completed": [],
            "case_data": case_data,
            "overall_score": 0.0,
            "student_responses": {},
            "trainer_should_intervene": False,
            "phase_transition_pending": False,
            "session_complete": False,
            "error": None,
            "retry_count": 0,
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
            "session_metadata": {},
        }

        # Save initial state with checkpointer
        config = {"configurable": {"thread_id": thread_id}}
        await self.graph.graph.ainvoke(initial_state, config=config)

        return {
            "session_id": session_id,
            "thread_id": thread_id,
            "status": "created",
            "current_phase": "history_collection",
        }

    async def stream_interaction(
        self, thread_id: str, user_input: str
    ) -> AsyncGenerator[dict, None]:
        """
        Stream agent interactions using latest LangGraph patterns

        Args:
            thread_id: Thread identifier for session
            user_input: Student's input message

        Yields:
            Streaming updates from the graph execution
        """
        try:
            config = {"configurable": {"thread_id": thread_id}}

            # Get current state
            current_state = await self.graph.graph.aget_state(config)
            if not current_state.values:
                raise HTTPException(status_code=404, detail="Session not found")

            # Add student message to state
            state_update = {
                "messages": [
                    HumanMessage(
                        content=user_input,
                        additional_kwargs={
                            "agent": "student",
                            "timestamp": datetime.now().isoformat(),
                            "phase": current_state.values.get(
                                "current_phase", "history_collection"
                            ),
                        },
                    )
                ]
            }

            # Stream the graph execution with latest patterns
            async for chunk in self.graph.astream(
                state_update,
                config=config,
                stream_mode="updates",  # Use updates mode for better real-time feedback
            ):
                # Format chunk for frontend consumption
                for node_name, node_update in chunk.items():
                    if "messages" in node_update and node_update["messages"]:
                        latest_message = node_update["messages"][-1]

                        yield {
                            "type": "agent_response",
                            "node": node_name,
                            "content": latest_message.content,
                            "agent": latest_message.additional_kwargs.get(
                                "agent", node_name
                            ),
                            "phase": node_update.get("current_phase", "unknown"),
                            "timestamp": datetime.now().isoformat(),
                            "metadata": {
                                "session_complete": node_update.get(
                                    "session_complete", False
                                ),
                                "phase_transition": node_update.get(
                                    "phase_transition_pending", False
                                ),
                                "trainer_intervention": node_update.get(
                                    "trainer_should_intervene", False
                                ),
                            },
                        }

                    # Send state updates
                    if any(
                        key in node_update
                        for key in [
                            "current_phase",
                            "overall_score",
                            "session_complete",
                        ]
                    ):
                        yield {
                            "type": "state_update",
                            "node": node_name,
                            "current_phase": node_update.get("current_phase"),
                            "overall_score": node_update.get("overall_score", 0.0),
                            "session_complete": node_update.get(
                                "session_complete", False
                            ),
                            "timestamp": datetime.now().isoformat(),
                        }

        except Exception as e:
            yield {
                "type": "error",
                "message": f"Streaming error: {str(e)}",
                "timestamp": datetime.now().isoformat(),
            }

    async def get_session_state(self, thread_id: str) -> dict:
        """
        Get current session state using LangGraph checkpointing

        Args:
            thread_id: Thread identifier

        Returns:
            Current session state
        """
        config = {"configurable": {"thread_id": thread_id}}

        try:
            state_snapshot = await self.graph.graph.aget_state(config)

            if not state_snapshot.values:
                raise HTTPException(status_code=404, detail="Session not found")

            return {
                "session_id": state_snapshot.values.get("session_id"),
                "student_id": state_snapshot.values.get("student_id"),
                "current_phase": state_snapshot.values.get("current_phase"),
                "phases_completed": state_snapshot.values.get("phases_completed", []),
                "overall_score": state_snapshot.values.get("overall_score", 0.0),
                "session_complete": state_snapshot.values.get(
                    "session_complete", False
                ),
                "message_count": len(state_snapshot.values.get("messages", [])),
                "last_updated": state_snapshot.values.get("updated_at"),
                "checkpoint_id": state_snapshot.config.get("configurable", {}).get(
                    "checkpoint_id"
                ),
            }

        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"Failed to get session state: {str(e)}"
            )


# FastAPI integration example
def create_medical_training_app() -> FastAPI:
    """Create FastAPI app with medical training endpoints"""

    app = FastAPI(title="Medical Training API", version="1.0.0")
    service = MedicalTrainingService()

    @app.post("/sessions")
    async def create_session(student_id: str, case_data: dict):
        """Create a new training session"""
        # Convert dict to MedicalCaseData (add validation in production)
        case = MedicalCaseData(**case_data)
        return await service.create_session(student_id, case)

    @app.post("/sessions/{thread_id}/chat")
    async def chat_stream(thread_id: str, user_input: str):
        """Stream chat interaction"""

        async def generate():
            async for chunk in service.stream_interaction(thread_id, user_input):
                yield f"data: {chunk}\n\n"

        return StreamingResponse(
            generate(),
            media_type="text/plain",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Content-Type": "text/event-stream",
            },
        )

    @app.get("/sessions/{thread_id}/state")
    async def get_session_state(thread_id: str):
        """Get current session state"""
        return await service.get_session_state(thread_id)

    return app


# Example usage for testing
if __name__ == "__main__":
    import uvicorn

    # Create sample case data
    sample_case = MedicalCaseData(
        case_id="case_001",
        specialty="Internal Medicine",
        patient_name="John Doe",
        age=45,
        gender="Male",
        chief_complaint="Chest pain for 2 hours",
        history_of_present_illness="45-year-old male presents with acute onset chest pain...",
        past_medical_history=["Hypertension", "Diabetes Type 2"],
        medications=["Metformin", "Lisinopril"],
        allergies=["Penicillin"],
        social_history={"smoking": "1 pack/day for 20 years", "alcohol": "social"},
        family_history=["Father: MI at 55", "Mother: Diabetes"],
        review_of_systems={"cardiovascular": "chest pain, no palpitations"},
        physical_exam_findings={
            "vitals": "BP 150/90, HR 95",
            "cardiac": "regular rhythm",
        },
        lab_results={"troponin": 0.8, "CK-MB": "elevated"},
        imaging_results={"ECG": "ST elevation in leads II, III, aVF"},
        correct_diagnoses=["Acute ST elevation myocardial infarction"],
        differential_diagnoses=["Unstable angina", "Pulmonary embolism"],
        treatment_plan=["Emergency PCI", "Dual antiplatelet therapy", "Statin"],
    )

    app = create_medical_training_app()
    uvicorn.run(app, host="0.0.0.0", port=8000)
