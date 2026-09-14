import uuid
from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, ConfigDict

from .models import Severity, Status


class IncidentCreate(BaseModel):
    source: str
    title: str
    description: Optional[str] = None
    severity: Severity = Severity.low
    fingerprint: Optional[str] = None


class IncidentUpdate(BaseModel):
    severity: Optional[Severity] = None
    status: Optional[Status] = None
    description: Optional[str] = None


class AgentActionCreate(BaseModel):
    agent_name: str
    action_type: str
    details: Optional[str] = None


class AgentActionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    agent_name: str
    action_type: str
    details: Optional[str]
    created_at: datetime


class IncidentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source: str
    title: str
    description: Optional[str]
    severity: Severity
    status: Status
    fingerprint: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    actions: List[AgentActionOut] = []
