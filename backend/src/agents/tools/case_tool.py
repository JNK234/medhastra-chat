# ABOUTME: Medical case retrieval tool for LangGraph agents
# ABOUTME: Loads medical cases from Supabase and formats for agent consumption

import logging
from typing import Any

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from ...services.case_loader import (
    CaseLoaderError,
    CaseLoaderService,
    CaseNotFoundError,
)

logger = logging.getLogger(__name__)


class CaseRetrievalInput(BaseModel):
    """Input schema for medical case retrieval"""

    case_id: str = Field(..., description="Medical case ID to retrieve")
    session_id: str = Field(..., description="Training session ID")
    include_solutions: bool = Field(
        default=False, description="Include solution data (trainer only)"
    )


class MedicalCaseTool:
    """
    Tool for retrieving and formatting medical cases for agent use.
    Uses CaseLoaderService for database interactions.
    """

    def __init__(self):
        """Initialize the medical case tool"""
        self.name = "retrieve_medical_case"
        self.description = (
            "Retrieve medical case data including patient scenario, "
            "symptoms, and clinical information for training session"
        )
        self.case_loader = CaseLoaderService()

    async def _retrieve_case(
        self, case_id: str, session_id: str, include_solutions: bool = False
    ) -> dict[str, Any]:
        """
        Retrieve medical case using service layer.

        Args:
            case_id: ID of the medical case
            session_id: Training session ID
            include_solutions: Whether to include solution data

        Returns:
            Formatted case data for agent use
        """
        try:
            return await self.case_loader.load_case(
                case_id, session_id, include_solutions
            )
        except (CaseNotFoundError, CaseLoaderError) as e:
            logger.error(f"Service error retrieving case {case_id}: {str(e)}")
            return {"error": str(e)}

    def run(
        self, case_id: str, session_id: str, include_solutions: bool = False
    ) -> dict[str, Any]:
        """
        Synchronous wrapper for case retrieval.

        Args:
            case_id: Medical case ID
            session_id: Training session ID
            include_solutions: Include solution data

        Returns:
            Formatted case data
        """
        import asyncio

        return asyncio.run(self._retrieve_case(case_id, session_id, include_solutions))

    def as_langchain_tool(self) -> StructuredTool:
        """
        Convert to LangChain StructuredTool.

        Returns:
            LangChain tool for use in agents
        """
        return StructuredTool(
            name=self.name,
            description=self.description,
            func=self.run,
            args_schema=CaseRetrievalInput,
            return_direct=False,
        )

    @staticmethod
    def format_for_state(case_data: dict[str, Any]) -> dict[str, Any]:
        """
        Format case data for GraphState.

        Args:
            case_data: Raw case data from tool

        Returns:
            Data formatted for GraphState.case_data field
        """
        if "error" in case_data:
            return {}

        return CaseLoaderService.format_for_graph_state(case_data)
