import enum
import uuid
from datetime import datetime

from sqlalchemy import Column, String, DateTime, Text, Enum, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from .database import Base


class Severity(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class Status(str, enum.Enum):
    open = "open"
    triaged = "triaged"
    remediating = "remediating"
    resolved = "resolved"
    escalated = "escalated"


class Incident(Base):
    __tablename__ = "incidents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source = Column(String, nullable=False)  # e.g. "prometheus", "manual"
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    severity = Column(Enum(Severity), default=Severity.low, nullable=False)
    status = Column(Enum(Status), default=Status.open, nullable=False)
    # Alertmanager's alert fingerprint. Lets the Monitor Agent dedupe: a
    # repeated "firing" webhook for the same alert updates one incident
    # instead of creating a new one each time, and a "resolved" webhook
    # can look the incident back up to close it.
    fingerprint = Column(String, nullable=True, unique=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    actions = relationship(
        "AgentAction", back_populates="incident", cascade="all, delete-orphan"
    )


class AgentAction(Base):
    """
    Audit log of every action an AI agent takes on an incident.
    Critical for showing safe, traceable autonomous behavior.
    """

    __tablename__ = "agent_actions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    incident_id = Column(UUID(as_uuid=True), ForeignKey("incidents.id"), nullable=False)
    agent_name = Column(String, nullable=False)  # e.g. "triage-agent", "remediation-agent"
    action_type = Column(String, nullable=False)  # e.g. "classify", "restart_pod", "notify"
    details = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    incident = relationship("Incident", back_populates="actions")
