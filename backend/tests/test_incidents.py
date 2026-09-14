import os

os.environ["DATABASE_URL"] = "sqlite:///./test.db"

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_create_and_get_incident():
    r = client.post(
        "/incidents/",
        json={"source": "prometheus", "title": "High CPU", "severity": "high"},
    )
    assert r.status_code == 201
    incident = r.json()
    assert incident["status"] == "open"

    r = client.get(f"/incidents/{incident['id']}")
    assert r.status_code == 200
    assert r.json()["title"] == "High CPU"


def test_agent_action_audit_trail():
    r = client.post(
        "/incidents/",
        json={"source": "manual", "title": "Disk full", "severity": "critical"},
    )
    incident_id = r.json()["id"]

    r = client.post(
        f"/incidents/{incident_id}/actions",
        json={
            "agent_name": "remediation-agent",
            "action_type": "restart_pod",
            "details": "restarted pod web-7f8d",
        },
    )
    assert r.status_code == 201

    r = client.get(f"/incidents/{incident_id}")
    assert len(r.json()["actions"]) == 1


def test_fingerprint_lookup_for_dedup():
    r = client.post(
        "/incidents/",
        json={
            "source": "prometheus",
            "title": "HighCPUUsage",
            "severity": "high",
            "fingerprint": "abc123",
        },
    )
    assert r.status_code == 201

    r = client.get("/incidents/by-fingerprint/abc123")
    assert r.status_code == 200
    assert r.json()["title"] == "HighCPUUsage"

    r = client.get("/incidents/by-fingerprint/does-not-exist")
    assert r.status_code == 404


def test_update_incident_status():
    r = client.post(
        "/incidents/", json={"source": "manual", "title": "Test", "severity": "low"}
    )
    incident_id = r.json()["id"]

    r = client.patch(f"/incidents/{incident_id}", json={"status": "resolved"})
    assert r.status_code == 200
    assert r.json()["status"] == "resolved"
