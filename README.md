# AutoOps — Multi-Agent AI Platform for Automated Incident Response

AutoOps is a self-hosted platform where multiple AI agents (built with n8n)
collaborate to detect, triage, and remediate infrastructure incidents —
running on Kubernetes with a real audit trail, scoped permissions, and
autoscaling.

Think of it as a small, transparent "AI SRE": agents watch for problems,
decide what to do, take safe scoped actions, and log everything so a human
can always see what happened and why.

More of my projects are in [my portfolio](https://liorb014.github.io/).

## Why this project

Most "AI + Kubernetes" demos are a single chatbot in a pod. AutoOps instead
demonstrates:

- **Multi-agent coordination** — a Triage Agent and a Remediation Agent with
  distinct responsibilities, communicating through a shared backend API.
- **Safety-first autonomous actions** — the remediation agent runs under a
  Kubernetes `ServiceAccount` scoped by RBAC to only `get/list/delete` pods
  and `patch` deployment scale — it cannot touch secrets, other namespaces,
  or anything cluster-wide.
- **Full audit trail** — every action an agent takes is written to Postgres
  via the backend API (`agent_actions` table), so autonomous behavior is
  always traceable.
- **Production-shaped infra** — Docker multi-stage builds, Kubernetes
  Deployments/StatefulSets/HPA/NetworkPolicies, CI/CD via GitHub Actions.

## Architecture

```
 Prometheus ──alerts──▶ Alertmanager ──webhook──▶ Monitor Agent (n8n)
 (scrapes backend                                        │
  /metrics + node)                          dedupe by alert fingerprint,
                                             create/resolve incident
                                                          │
                                                          ▼
                                             ┌────────────────────┐
                                             │  Backend (FastAPI)  │◀── audit log of
                                             │  + Postgres         │    every agent
                                             └────────────────────┘    action
                                                    ▲          ▲
                                                    │          │
                              hands off incident_id │          │
                                                    ▼          │
                                      Triage Agent (n8n) ──────┘
                                      classifies severity via LLM
                                                    │
                                                    ▼
                                      Remediation Agent (n8n, scoped RBAC)
                                      auto-fixes known patterns / escalates
                                                    │
                                                    ▼
                                      Kubernetes API (restart pod /
                                      scale deployment — scoped to the
                                      `autoops` namespace only)
```

**Flow:** a Prometheus alert fires → Alertmanager POSTs to the Monitor Agent
→ it checks the alert's fingerprint against existing incidents (so repeat
"firing" webhooks don't create duplicates, and a later "resolved" webhook
auto-closes the incident) → on a genuinely new alert it creates an incident
and hands off to the Triage Agent → which refines severity via an LLM and
hands off to the Remediation Agent → which either takes a scoped, audited
action or escalates to a human.

## Repo layout

```
autoops/
├── backend/              FastAPI service: incidents API + agent action audit log
│   ├── app/
│   │   ├── main.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   ├── database.py
│   │   └── routers/incidents.py
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
├── n8n/workflows/        Importable n8n workflow JSON for each agent
│   ├── monitor-agent.json
│   ├── triage-agent.json
│   └── remediation-agent.json
├── monitoring/           Prometheus scrape/alert config + Alertmanager routing
│   ├── prometheus/{prometheus.yml,alerts.yml}
│   └── alertmanager/alertmanager.yml
├── k8s/                  Kubernetes manifests (namespace, Postgres, backend, n8n, monitoring, RBAC, NetworkPolicy)
├── .github/workflows/    CI: test backend, build+push image, lint manifests
└── docker-compose.yml    Local dev environment
```

## Running it locally (Docker Compose)

```bash
git clone <your-repo-url>
cd autoops
cp .env.example .env   # fill in an OpenAI/Anthropic key for the n8n agents
docker compose up --build
```

- Backend API + docs: http://localhost:8000/docs
- Backend metrics (scraped by Prometheus): http://localhost:8000/metrics
- n8n editor: http://localhost:5678 (login: `admin` / `changeme`)
- Prometheus: http://localhost:9090
- Alertmanager: http://localhost:9093

Import all three workflows from `n8n/workflows/` into n8n (Monitor Agent,
Triage Agent, Remediation Agent), add your LLM credential to the Triage
Agent's AI Agent node, and activate all three so their webhooks are live.

Try it manually first, without waiting for a real alert:

```bash
curl -X POST http://localhost:8000/incidents/ \
  -H "Content-Type: application/json" \
  -d '{"source":"manual","title":"High CPU on node-3","severity":"high"}'
```

To see the full Monitor Agent path end-to-end, simulate an Alertmanager
webhook directly against n8n:

```bash
curl -X POST http://localhost:5678/webhook/alertmanager-webhook \
  -H "Content-Type: application/json" \
  -d '{
    "status": "firing",
    "alerts": [{
      "status": "firing",
      "labels": {"alertname": "HighCPUUsage", "severity": "high"},
      "annotations": {"description": "CPU usage above 80% on backend-1"},
      "fingerprint": "demo-fingerprint-123"
    }]
  }'
```

This creates an incident, logs a `monitor-agent` detection action, and hands
off to the Triage Agent. Re-sending the same payload is a no-op (same
fingerprint, still firing); sending it again with `"status": "resolved"`
auto-closes the incident.

## Running it on Kubernetes

```bash
# build the backend image so your cluster can use it (Minikube example)
eval $(minikube docker-env)
docker build -t autoops-backend:latest ./backend

kubectl apply -f k8s/
kubectl get pods -n autoops
```

This deploys:
- `postgres` — StatefulSet + PVC
- `backend` — Deployment (2 replicas) + Service + HorizontalPodAutoscaler
- `n8n` — Deployment running under a scoped `ServiceAccount`/`Role`
- `NetworkPolicy` resources default-denying all traffic except what's needed
- an `Ingress` exposing `/api` (backend) and `/` (n8n) under `autoops.local`

## Running the backend tests

```bash
cd backend
pip install -r requirements.txt
pip install pytest httpx
pytest -v
```

## Roadmap

- [x] Backend API + Postgres + audit log of agent actions
- [x] Dockerized services + Compose for local dev
- [x] Kubernetes manifests: Deployments, StatefulSet, HPA, RBAC, NetworkPolicy
- [x] n8n Triage + Remediation agent workflow templates
- [x] CI: tests, image build/push, manifest linting
- [x] Monitor Agent driven by real Prometheus alerts (Alertmanager webhook → n8n), with fingerprint-based dedup and auto-resolve
- [ ] RAG over past incident postmortems (Qdrant) so Triage Agent references history
- [ ] Grafana dashboard visualizing agent activity and incident MTTR
- [ ] Helm chart packaging the whole platform
- [ ] ArgoCD GitOps deployment

## What this project demonstrates

- Designing and deploying a multi-agent AI system with clear separation of
  responsibilities between agents
- Turning real infrastructure signals (Prometheus alerts) into automated,
  idempotent actions — with dedup logic so noisy alerts don't spam duplicate
  incidents
- Applying least-privilege RBAC to autonomous agents acting on live infra
- Building observable, auditable AI systems (not black-box automation)
- Full containerization and Kubernetes orchestration, including autoscaling
  and network segmentation
- CI/CD pipeline for a containerized, multi-service application
