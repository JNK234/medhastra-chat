# ABOUTME: Prompt templates module for medical training AI agents
# ABOUTME: Exports prompt templates and context formatters for agent interactions

from .context_formatter import MedicalContextFormatter
from .patient_prompts import PatientPromptTemplates
from .trainer_prompts import TrainerPromptTemplates

__all__ = [
    "PatientPromptTemplates",
    "TrainerPromptTemplates",
    "MedicalContextFormatter",
]
