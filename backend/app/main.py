from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator

from . import models
from .database import engine
from .routers import incidents

# Create tables on startup (fine for a demo project; use Alembic migrations for production)
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AutoOps API",
    description="Backend for the AutoOps multi-agent incident response platform",
    version="0.1.0",
)

app.include_router(incidents.router)

# Exposes /metrics (request counts, latencies, in-progress requests) for
# Prometheus to scrape. This is what the Monitor Agent's alert rules fire on.
Instrumentator().instrument(app).expose(app)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/")
def root():
    return {"service": "autoops-backend", "docs": "/docs"}
