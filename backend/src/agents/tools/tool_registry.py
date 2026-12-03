# ABOUTME: Tool registry for LangGraph agents in medical training system
# ABOUTME: Centralizes tool registration and access for all agent nodes

import logging
from typing import Any

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class ToolRegistry:
    """
    Registry for agent tools used in medical training workflow.
    Provides centralized access to tools for case retrieval, scoring, and phase management.
    """

    def __init__(self):
        """Initialize empty tool registry"""
        self._tools: dict[str, StructuredTool] = {}
        self._tool_metadata: dict[str, dict[str, Any]] = {}
        logger.info("Initialized ToolRegistry")

    def register_tool(
        self,
        tool: StructuredTool,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """
        Register a tool in the registry.

        Args:
            tool: The LangChain tool to register
            metadata: Optional metadata about the tool (e.g., agent restrictions)
        """
        tool_name = tool.name
        if tool_name in self._tools:
            logger.warning(f"Tool {tool_name} already registered, overwriting")

        self._tools[tool_name] = tool
        self._tool_metadata[tool_name] = metadata or {}
        logger.info(f"Registered tool: {tool_name}")

    def get_tool(self, name: str) -> StructuredTool | None:
        """
        Get a tool by name.

        Args:
            name: Name of the tool to retrieve

        Returns:
            The tool if found, None otherwise
        """
        return self._tools.get(name)

    def get_tools_for_agent(self, agent_type: str) -> list[StructuredTool]:
        """
        Get all tools available for a specific agent type.

        Args:
            agent_type: Type of agent (patient, trainer, student)

        Returns:
            List of tools available for the agent
        """
        available_tools = []
        for tool_name, tool in self._tools.items():
            metadata = self._tool_metadata.get(tool_name, {})

            # Check if tool is restricted to specific agents
            allowed_agents = metadata.get("allowed_agents", ["all"])
            if "all" in allowed_agents or agent_type in allowed_agents:
                available_tools.append(tool)

        logger.debug(f"Agent {agent_type} has access to {len(available_tools)} tools")
        return available_tools

    def list_tools(self) -> list[str]:
        """
        List all registered tool names.

        Returns:
            List of tool names
        """
        return list(self._tools.keys())

    def clear_registry(self) -> None:
        """Clear all registered tools"""
        self._tools.clear()
        self._tool_metadata.clear()
        logger.info("Cleared tool registry")


# Global registry instance
_global_registry = ToolRegistry()


def get_agent_tools(agent_type: str) -> list[StructuredTool]:
    """
    Get tools for a specific agent type from the global registry.

    Args:
        agent_type: Type of agent (patient, trainer, student)

    Returns:
        List of tools available for the agent
    """
    # Import and register tools if not already done
    if not _global_registry.list_tools():
        _initialize_tools()

    return _global_registry.get_tools_for_agent(agent_type)


def _initialize_tools() -> None:
    """Initialize and register all agent tools"""
    from .case_tool import MedicalCaseTool
    from .phase_tool import PhaseCompletionTool
    from .scoring_tool import AssessmentScoringTool

    # Create tool instances
    case_tool = MedicalCaseTool()
    scoring_tool = AssessmentScoringTool()
    phase_tool = PhaseCompletionTool()

    # Register tools with metadata
    _global_registry.register_tool(
        case_tool.as_langchain_tool(),
        metadata={"allowed_agents": ["trainer", "patient"]},
    )

    _global_registry.register_tool(
        scoring_tool.as_langchain_tool(), metadata={"allowed_agents": ["trainer"]}
    )

    _global_registry.register_tool(
        phase_tool.as_langchain_tool(), metadata={"allowed_agents": ["trainer"]}
    )

    logger.info(f"Initialized {len(_global_registry.list_tools())} tools")


class ToolInput(BaseModel):
    """Base class for tool inputs with common fields"""

    session_id: str = Field(..., description="Training session ID")


class CaseRetrievalInput(ToolInput):
    """Input for medical case retrieval tool"""

    case_id: str = Field(..., description="Medical case ID to retrieve")
    include_solutions: bool = Field(
        default=False, description="Whether to include solution data (trainer only)"
    )


class ScoringInput(ToolInput):
    """Input for assessment scoring tool"""

    student_response: str = Field(..., description="Student's response to evaluate")
    expected_criteria: list[str] = Field(
        ..., description="Evaluation criteria for the response"
    )
    phase: str = Field(..., description="Current training phase")
    max_score: int = Field(default=100, description="Maximum possible score")


class PhaseCompletionInput(ToolInput):
    """Input for phase completion checker tool"""

    current_phase: str = Field(..., description="Current training phase")
    phase_scores: dict[str, float] = Field(
        ..., description="Scores for completed phase tasks"
    )
    minimum_score: float = Field(
        default=70.0, description="Minimum score required for phase completion"
    )
