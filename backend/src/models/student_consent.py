# ABOUTME: Student consent management model for FERPA compliance
# ABOUTME: Tracks educational data usage consent and data retention policies

from datetime import datetime
from enum import Enum
from uuid import UUID

from ..database.connection import Base
from pydantic import BaseModel, Field
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import relationship


class ConsentType(str, Enum):
    """Types of consent for educational data processing."""

    EDUCATIONAL_RECORDS = "educational_records"
    PERFORMANCE_ANALYTICS = "performance_analytics"
    TRAINING_DATA = "training_data"
    RESEARCH_PARTICIPATION = "research_participation"


class DataClassification(str, Enum):
    """FERPA data classification levels."""

    PUBLIC = "public"  # Non-sensitive information
    INTERNAL = "internal"  # Institution-specific data
    CONFIDENTIAL = "confidential"  # Student educational records
    RESTRICTED = "restricted"  # Sensitive medical training data


class StudentConsent(Base):
    """Student consent records for FERPA compliance."""

    __tablename__ = "student_consents"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=UUID)
    student_id = Column(
        PGUUID(as_uuid=True),
        ForeignKey("students.id", ondelete="CASCADE"),
        nullable=False,
    )
    institution_id = Column(
        PGUUID(as_uuid=True),
        ForeignKey("institutions.id", ondelete="CASCADE"),
        nullable=False,
    )

    consent_type = Column(String(50), nullable=False)  # ConsentType enum
    is_granted = Column(Boolean, default=False, nullable=False)
    granted_at = Column(DateTime(timezone=True), nullable=True)
    revoked_at = Column(DateTime(timezone=True), nullable=True)

    # Data retention and deletion tracking
    data_retention_days = Column(Integer, default=2555)  # 7 years for FERPA
    scheduled_deletion_date = Column(DateTime(timezone=True), nullable=True)
    is_deleted = Column(Boolean, default=False, nullable=False)
    deletion_completed_at = Column(DateTime(timezone=True), nullable=True)

    # Consent context and metadata
    consent_context = Column(JSONB, default=dict)  # Purpose, scope, third parties
    legal_basis = Column(String(100), default="educational_interest")

    # Audit trail
    created_at = Column(
        DateTime(timezone=True), default=datetime.utcnow, nullable=False
    )
    updated_at = Column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    student = relationship("Student", back_populates="consents")


class DataRetentionPolicy(Base):
    """Data retention policies for FERPA compliance."""

    __tablename__ = "data_retention_policies"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=UUID)
    institution_id = Column(
        PGUUID(as_uuid=True),
        ForeignKey("institutions.id", ondelete="CASCADE"),
        nullable=False,
    )

    data_type = Column(
        String(100), nullable=False
    )  # training_sessions, performance_reports, etc
    data_classification = Column(String(50), nullable=False)  # DataClassification enum

    # Retention periods
    retention_days = Column(Integer, nullable=False)
    deletion_grace_period_days = Column(Integer, default=30)

    # Policy metadata
    policy_name = Column(String(200), nullable=False)
    policy_description = Column(Text, nullable=True)
    legal_basis = Column(String(100), nullable=False)

    # Policy status
    is_active = Column(Boolean, default=True, nullable=False)
    effective_date = Column(DateTime(timezone=True), nullable=False)
    expiration_date = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )


# Pydantic models for API
class StudentConsentCreate(BaseModel):
    """Schema for creating student consent records."""

    consent_type: ConsentType
    is_granted: bool
    consent_context: dict = Field(default_factory=dict)
    legal_basis: str = "educational_interest"
    data_retention_days: int = 2555  # 7 years


class StudentConsentResponse(BaseModel):
    """Schema for student consent API responses."""

    id: UUID
    student_id: UUID
    consent_type: ConsentType
    is_granted: bool
    granted_at: datetime | None
    revoked_at: datetime | None
    data_retention_days: int
    scheduled_deletion_date: datetime | None
    consent_context: dict
    created_at: datetime

    class Config:
        from_attributes = True


class DataRetentionPolicyCreate(BaseModel):
    """Schema for creating data retention policies."""

    data_type: str
    data_classification: DataClassification
    retention_days: int
    policy_name: str
    policy_description: str | None = None
    legal_basis: str = "educational_records_act"


class DataRetentionPolicyResponse(BaseModel):
    """Schema for data retention policy API responses."""

    id: UUID
    institution_id: UUID
    data_type: str
    data_classification: DataClassification
    retention_days: int
    policy_name: str
    is_active: bool
    effective_date: datetime

    class Config:
        from_attributes = True
