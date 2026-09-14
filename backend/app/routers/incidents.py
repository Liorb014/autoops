import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db

router = APIRouter(prefix="/incidents", tags=["incidents"])


@router.post("/", response_model=schemas.IncidentOut, status_code=201)
def create_incident(payload: schemas.IncidentCreate, db: Session = Depends(get_db)):
    incident = models.Incident(**payload.model_dump())
    db.add(incident)
    db.commit()
    db.refresh(incident)
    return incident


@router.get("/", response_model=list[schemas.IncidentOut])
def list_incidents(
    status: models.Status | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(models.Incident)
    if status:
        query = query.filter(models.Incident.status == status)
    return query.order_by(models.Incident.created_at.desc()).all()


@router.get("/by-fingerprint/{fingerprint}", response_model=schemas.IncidentOut)
def get_incident_by_fingerprint(fingerprint: str, db: Session = Depends(get_db)):
    """
    Used by the Monitor Agent to check whether an incoming Prometheus alert
    already has an open incident before creating a duplicate.
    """
    incident = (
        db.query(models.Incident).filter(models.Incident.fingerprint == fingerprint).first()
    )
    if not incident:
        raise HTTPException(status_code=404, detail="No incident with that fingerprint")
    return incident


@router.get("/{incident_id}", response_model=schemas.IncidentOut)
def get_incident(incident_id: uuid.UUID, db: Session = Depends(get_db)):
    incident = db.query(models.Incident).filter(models.Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    return incident


@router.patch("/{incident_id}", response_model=schemas.IncidentOut)
def update_incident(
    incident_id: uuid.UUID, payload: schemas.IncidentUpdate, db: Session = Depends(get_db)
):
    incident = db.query(models.Incident).filter(models.Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(incident, field, value)
    db.commit()
    db.refresh(incident)
    return incident


@router.post("/{incident_id}/actions", response_model=schemas.AgentActionOut, status_code=201)
def log_agent_action(
    incident_id: uuid.UUID, payload: schemas.AgentActionCreate, db: Session = Depends(get_db)
):
    """
    Called by n8n agents to record every action they take.
    This is the audit trail that makes autonomous agent behavior traceable.
    """
    incident = db.query(models.Incident).filter(models.Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")

    action = models.AgentAction(incident_id=incident_id, **payload.model_dump())
    db.add(action)
    db.commit()
    db.refresh(action)
    return action
