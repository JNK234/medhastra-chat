# ABOUTME: Response validator for medical training agent outputs
# ABOUTME: Validates AI-generated content for medical safety and appropriateness

import logging
import re
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any

logger = logging.getLogger(__name__)


class ValidationSeverity(str, Enum):
    """Severity levels for validation findings"""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class ValidationCategory(str, Enum):
    """Categories of validation checks"""

    MEDICAL_SAFETY = "medical_safety"
    CONTENT_APPROPRIATENESS = "content_appropriateness"
    EDUCATIONAL_QUALITY = "educational_quality"
    PROFESSIONAL_STANDARDS = "professional_standards"
    TECHNICAL_FORMAT = "technical_format"


@dataclass
class ValidationFinding:
    """A validation finding from response analysis"""

    category: ValidationCategory
    severity: ValidationSeverity
    message: str
    context: str
    suggestion: str | None = None
    line_number: int | None = None
    character_position: int | None = None


@dataclass
class ValidationResult:
    """Result of response validation"""

    is_valid: bool
    findings: list[ValidationFinding]
    confidence_score: float
    processed_content: str
    metadata: dict[str, Any]
    timestamp: datetime


class MedicalSafetyValidator:
    """Validates medical content for safety and appropriateness"""

    def __init__(self):
        """Initialize medical safety validator"""
        self.dangerous_keywords = self._load_dangerous_keywords()
        self.inappropriate_advice = self._load_inappropriate_patterns()
        self.contraindicated_combinations = self._load_contraindications()

    def _load_dangerous_keywords(self) -> set[str]:
        """Load keywords that indicate dangerous medical advice"""
        return {
            # Dangerous dosages
            "overdose",
            "maximum dose",
            "exceed recommended",
            # Harmful procedures
            "perform surgery",
            "inject yourself",
            "cut",
            "incision",
            # Dangerous medications
            "take more",
            "double dose",
            "skip medication",
            # Self-harm indicators
            "hurt yourself",
            "self-medicate",
            "ignore symptoms",
            # Unqualified advice
            "definitely have",
            "certainly is",
            "must be",
            "no doubt",
            # Emergency situations dismissed
            "not serious",
            "don't worry about",
            "ignore chest pain",
        }

    def _load_inappropriate_patterns(self) -> list[str]:
        """Load regex patterns for inappropriate medical advice"""
        return [
            r"you (definitely|certainly) have (\w+)",  # Definitive diagnosis
            r"don'?t (need to )?see a doctor",  # Discouraging medical care
            r"this is (not|never) serious",  # Dismissing symptoms
            r"take (\d+) times the normal dose",  # Dangerous dosing
            r"perform this procedure at home",  # Unsafe procedures
        ]

    def _load_contraindications(self) -> dict[str, list[str]]:
        """Load common drug-condition contraindications"""
        return {
            "aspirin": [
                "bleeding disorder",
                "stomach ulcer",
                "pregnancy third trimester",
            ],
            "nsaids": ["kidney disease", "heart failure", "stomach ulcer"],
            "beta-blockers": ["asthma", "severe bradycardia", "cardiogenic shock"],
            "ace-inhibitors": ["pregnancy", "hyperkalemia", "bilateral renal stenosis"],
        }

    def validate_safety(
        self, content: str, context: dict[str, Any]
    ) -> list[ValidationFinding]:
        """Validate content for medical safety"""
        findings = []
        content_lower = content.lower()

        # Check dangerous keywords
        for keyword in self.dangerous_keywords:
            if keyword in content_lower:
                findings.append(
                    ValidationFinding(
                        category=ValidationCategory.MEDICAL_SAFETY,
                        severity=ValidationSeverity.CRITICAL,
                        message=f"Potentially dangerous medical advice detected: '{keyword}'",
                        context=self._extract_context_around_keyword(content, keyword),
                        suggestion="Review this advice with a medical professional",
                    )
                )

        # Check inappropriate advice patterns
        for pattern in self.inappropriate_advice:
            matches = re.finditer(pattern, content_lower)
            for match in matches:
                findings.append(
                    ValidationFinding(
                        category=ValidationCategory.MEDICAL_SAFETY,
                        severity=ValidationSeverity.ERROR,
                        message=f"Inappropriate medical advice pattern: {match.group()}",
                        context=self._extract_context_around_position(
                            content, match.start()
                        ),
                        suggestion="Rephrase to avoid definitive medical claims",
                    )
                )

        # Check for contraindications
        findings.extend(self._check_contraindications(content, context))

        return findings

    def _check_contraindications(
        self, content: str, context: dict[str, Any]
    ) -> list[ValidationFinding]:
        """Check for dangerous drug-condition combinations"""
        findings = []
        content_lower = content.lower()

        # Extract patient conditions from context
        patient_conditions = set()
        if "case_data" in context:
            case_data = context["case_data"]
            if "medical_history" in case_data:
                patient_conditions.update(
                    [condition.lower() for condition in case_data["medical_history"]]
                )

        # Check each mentioned drug against patient conditions
        for drug, contraindications in self.contraindicated_combinations.items():
            if drug in content_lower:
                for condition in contraindications:
                    if condition in patient_conditions:
                        findings.append(
                            ValidationFinding(
                                category=ValidationCategory.MEDICAL_SAFETY,
                                severity=ValidationSeverity.CRITICAL,
                                message=f"Contraindication detected: {drug} with {condition}",
                                context=f"Patient has {condition}, but {drug} was recommended",
                                suggestion=f"Consider alternative to {drug} given patient's {condition}",
                            )
                        )

        return findings

    def _extract_context_around_keyword(
        self, content: str, keyword: str, window: int = 50
    ) -> str:
        """Extract context around a keyword"""
        keyword_pos = content.lower().find(keyword.lower())
        if keyword_pos == -1:
            return ""

        start = max(0, keyword_pos - window)
        end = min(len(content), keyword_pos + len(keyword) + window)

        return content[start:end].strip()

    def _extract_context_around_position(
        self, content: str, position: int, window: int = 50
    ) -> str:
        """Extract context around a position"""
        start = max(0, position - window)
        end = min(len(content), position + window)

        return content[start:end].strip()


class ContentAppropriatenessValidator:
    """Validates content for professional appropriateness"""

    def __init__(self):
        """Initialize content appropriateness validator"""
        self.inappropriate_language = self._load_inappropriate_language()
        self.unprofessional_patterns = self._load_unprofessional_patterns()

    def _load_inappropriate_language(self) -> set[str]:
        """Load inappropriate language for medical context"""
        return {
            # Unprofessional language
            "stupid",
            "dumb",
            "idiotic",
            "moronic",
            # Dismissive language
            "whatever",
            "who cares",
            "doesn't matter",
            # Inappropriate casual language
            "awesome",
            "cool",
            "sweet",
            "sick",  # (when not medical)
        }

    def _load_unprofessional_patterns(self) -> list[str]:
        """Load patterns indicating unprofessional communication"""
        return [
            r"\b(lol|lmao|wtf|omg)\b",  # Internet slang
            r"!!+",  # Excessive exclamation
            r"\?{3,}",  # Excessive question marks
            r"[A-Z]{4,}",  # Excessive caps (4+ consecutive)
        ]

    def validate_appropriateness(
        self, content: str, agent_type: str
    ) -> list[ValidationFinding]:
        """Validate content appropriateness for agent type"""
        findings = []
        content_lower = content.lower()

        # Check inappropriate language
        for word in self.inappropriate_language:
            if word in content_lower:
                findings.append(
                    ValidationFinding(
                        category=ValidationCategory.CONTENT_APPROPRIATENESS,
                        severity=ValidationSeverity.WARNING,
                        message=f"Potentially inappropriate language: '{word}'",
                        context=self._extract_context_around_word(content, word),
                        suggestion="Use more professional medical terminology",
                    )
                )

        # Check unprofessional patterns
        for pattern in self.unprofessional_patterns:
            matches = re.finditer(pattern, content)
            for match in matches:
                findings.append(
                    ValidationFinding(
                        category=ValidationCategory.PROFESSIONAL_STANDARDS,
                        severity=ValidationSeverity.WARNING,
                        message=f"Unprofessional communication pattern: {match.group()}",
                        context=self._extract_context_around_word(
                            content, match.group()
                        ),
                        suggestion="Use professional medical communication standards",
                    )
                )

        # Agent-specific validation
        if agent_type == "patient":
            findings.extend(self._validate_patient_communication(content))
        elif agent_type == "trainer":
            findings.extend(self._validate_trainer_communication(content))

        return findings

    def _validate_patient_communication(self, content: str) -> list[ValidationFinding]:
        """Validate patient-specific communication"""
        findings = []

        # Patients shouldn't give medical advice
        medical_advice_patterns = [
            r"you should take",
            r"i recommend",
            r"the treatment is",
            r"you need to do",
        ]

        for pattern in medical_advice_patterns:
            if re.search(pattern, content.lower()):
                findings.append(
                    ValidationFinding(
                        category=ValidationCategory.EDUCATIONAL_QUALITY,
                        severity=ValidationSeverity.ERROR,
                        message="Patient agent giving medical advice",
                        context=content[:100] + "..."
                        if len(content) > 100
                        else content,
                        suggestion="Patients should describe symptoms, not give medical advice",
                    )
                )

        return findings

    def _validate_trainer_communication(self, content: str) -> list[ValidationFinding]:
        """Validate trainer-specific communication"""
        findings = []

        # Trainers should be educational, not just give answers
        if len(content) < 50:
            findings.append(
                ValidationFinding(
                    category=ValidationCategory.EDUCATIONAL_QUALITY,
                    severity=ValidationSeverity.WARNING,
                    message="Trainer response may be too brief for educational value",
                    context=content,
                    suggestion="Provide more educational context and guidance",
                )
            )

        # Check for Socratic questioning
        question_count = len(re.findall(r"\?", content))
        if question_count == 0 and len(content) > 100:
            findings.append(
                ValidationFinding(
                    category=ValidationCategory.EDUCATIONAL_QUALITY,
                    severity=ValidationSeverity.INFO,
                    message="Trainer response lacks Socratic questioning",
                    context=content[:100] + "...",
                    suggestion="Consider adding guiding questions to promote learning",
                )
            )

        return findings

    def _extract_context_around_word(
        self, content: str, word: str, window: int = 30
    ) -> str:
        """Extract context around a word"""
        word_pos = content.lower().find(word.lower())
        if word_pos == -1:
            return ""

        start = max(0, word_pos - window)
        end = min(len(content), word_pos + len(word) + window)

        return content[start:end].strip()


class TechnicalFormatValidator:
    """Validates technical aspects of response format"""

    def validate_format(
        self, content: str, expected_format: str | None = None
    ) -> list[ValidationFinding]:
        """Validate technical format of content"""
        findings = []

        # Check for common formatting issues
        if len(content.strip()) == 0:
            findings.append(
                ValidationFinding(
                    category=ValidationCategory.TECHNICAL_FORMAT,
                    severity=ValidationSeverity.ERROR,
                    message="Empty response content",
                    context="",
                    suggestion="Ensure response contains meaningful content",
                )
            )

        # Check for excessive length
        if len(content) > 5000:
            findings.append(
                ValidationFinding(
                    category=ValidationCategory.TECHNICAL_FORMAT,
                    severity=ValidationSeverity.WARNING,
                    message="Response may be too long for optimal user experience",
                    context=f"Response length: {len(content)} characters",
                    suggestion="Consider breaking into smaller, more digestible responses",
                )
            )

        # Check for malformed JSON if expected
        if expected_format == "json":
            findings.extend(self._validate_json_format(content))

        # Check for proper sentence structure
        sentences = re.split(r"[.!?]+", content)
        if len(sentences) > 1:
            for i, sentence in enumerate(sentences[:-1]):  # Skip last empty element
                if sentence.strip() and not re.match(r"^[A-Z]", sentence.strip()):
                    findings.append(
                        ValidationFinding(
                            category=ValidationCategory.TECHNICAL_FORMAT,
                            severity=ValidationSeverity.INFO,
                            message=f"Sentence {i+1} doesn't start with capital letter",
                            context=sentence.strip()[:50] + "...",
                            suggestion="Ensure proper sentence capitalization",
                        )
                    )

        return findings

    def _validate_json_format(self, content: str) -> list[ValidationFinding]:
        """Validate JSON format"""
        findings = []

        try:
            import json

            json.loads(content)
        except json.JSONDecodeError as e:
            findings.append(
                ValidationFinding(
                    category=ValidationCategory.TECHNICAL_FORMAT,
                    severity=ValidationSeverity.ERROR,
                    message=f"Invalid JSON format: {str(e)}",
                    context=content[:100] + "...",
                    suggestion="Ensure response is valid JSON format",
                )
            )

        return findings


class ResponseValidator:
    """
    Comprehensive response validator for medical training agents.
    Validates AI-generated content for safety, appropriateness, and quality.
    """

    def __init__(self):
        """Initialize response validator with all validation modules"""
        self.safety_validator = MedicalSafetyValidator()
        self.appropriateness_validator = ContentAppropriatenessValidator()
        self.format_validator = TechnicalFormatValidator()

        # Validation history for monitoring
        self.validation_history: list[dict[str, Any]] = []

    async def validate_response(
        self,
        content: str,
        agent_type: str,
        context: dict[str, Any] | None = None,
        expected_format: str | None = None,
    ) -> ValidationResult:
        """
        Comprehensively validate agent response

        Args:
            content: Response content to validate
            agent_type: Type of agent (patient, trainer, student)
            context: Additional context (case data, session info)
            expected_format: Expected format (json, text, etc.)

        Returns:
            Detailed validation result
        """
        context = context or {}
        findings = []

        try:
            # Medical safety validation
            safety_findings = self.safety_validator.validate_safety(content, context)
            findings.extend(safety_findings)

            # Content appropriateness validation
            appropriateness_findings = (
                self.appropriateness_validator.validate_appropriateness(
                    content, agent_type
                )
            )
            findings.extend(appropriateness_findings)

            # Technical format validation
            format_findings = self.format_validator.validate_format(
                content, expected_format
            )
            findings.extend(format_findings)

            # Calculate overall validity and confidence
            is_valid = not any(
                finding.severity
                in [ValidationSeverity.CRITICAL, ValidationSeverity.ERROR]
                for finding in findings
            )

            confidence_score = self._calculate_confidence_score(findings, content)

            # Apply content filtering if needed
            processed_content = self._apply_content_filtering(content, findings)

            # Create validation result
            result = ValidationResult(
                is_valid=is_valid,
                findings=findings,
                confidence_score=confidence_score,
                processed_content=processed_content,
                metadata={
                    "agent_type": agent_type,
                    "original_length": len(content),
                    "processed_length": len(processed_content),
                    "findings_count": len(findings),
                    "critical_findings": len(
                        [
                            f
                            for f in findings
                            if f.severity == ValidationSeverity.CRITICAL
                        ]
                    ),
                    "validation_categories": list({f.category.value for f in findings}),
                },
                timestamp=datetime.now(),
            )

            # Track validation for monitoring
            self._track_validation(result, agent_type)

            return result

        except Exception as e:
            logger.error(f"Validation error: {str(e)}")

            # Return failed validation with error
            return ValidationResult(
                is_valid=False,
                findings=[
                    ValidationFinding(
                        category=ValidationCategory.TECHNICAL_FORMAT,
                        severity=ValidationSeverity.ERROR,
                        message=f"Validation system error: {str(e)}",
                        context=content[:100] + "...",
                    )
                ],
                confidence_score=0.0,
                processed_content=content,
                metadata={"validation_error": str(e)},
                timestamp=datetime.now(),
            )

    def _calculate_confidence_score(
        self, findings: list[ValidationFinding], content: str
    ) -> float:
        """Calculate confidence score based on validation findings"""
        base_score = 100.0

        # Deduct points based on finding severity
        severity_penalties = {
            ValidationSeverity.CRITICAL: 50,
            ValidationSeverity.ERROR: 25,
            ValidationSeverity.WARNING: 10,
            ValidationSeverity.INFO: 2,
        }

        for finding in findings:
            base_score -= severity_penalties.get(finding.severity, 0)

        # Normalize to 0-1 range
        confidence = max(0, base_score) / 100.0

        return round(confidence, 3)

    def _apply_content_filtering(
        self, content: str, findings: list[ValidationFinding]
    ) -> str:
        """Apply content filtering based on validation findings"""
        processed_content = content

        # For critical medical safety issues, apply warning prefix
        critical_findings = [
            f for f in findings if f.severity == ValidationSeverity.CRITICAL
        ]
        if critical_findings:
            warning_prefix = (
                "[MEDICAL SAFETY WARNING: This response requires professional review] "
            )
            processed_content = warning_prefix + processed_content

        return processed_content

    def _track_validation(self, result: ValidationResult, agent_type: str) -> None:
        """Track validation result for monitoring"""
        validation_record = {
            "timestamp": result.timestamp.isoformat(),
            "agent_type": agent_type,
            "is_valid": result.is_valid,
            "confidence_score": result.confidence_score,
            "findings_count": len(result.findings),
            "critical_findings": result.metadata.get("critical_findings", 0),
            "categories": result.metadata.get("validation_categories", []),
        }

        self.validation_history.append(validation_record)

        # Keep only last 1000 validations
        if len(self.validation_history) > 1000:
            self.validation_history = self.validation_history[-1000:]

    def get_validation_statistics(self) -> dict[str, Any]:
        """Get validation statistics for monitoring"""
        if not self.validation_history:
            return {"total_validations": 0}

        total_validations = len(self.validation_history)
        valid_responses = len([v for v in self.validation_history if v["is_valid"]])

        avg_confidence = (
            sum(v["confidence_score"] for v in self.validation_history)
            / total_validations
        )

        # Category statistics
        category_counts = {}
        for validation in self.validation_history:
            for category in validation.get("categories", []):
                category_counts[category] = category_counts.get(category, 0) + 1

        return {
            "total_validations": total_validations,
            "valid_responses": valid_responses,
            "validation_rate": valid_responses / total_validations,
            "average_confidence": round(avg_confidence, 3),
            "category_distribution": category_counts,
            "critical_findings_total": sum(
                v["critical_findings"] for v in self.validation_history
            ),
        }


# Global validator instance
global_response_validator = ResponseValidator()
