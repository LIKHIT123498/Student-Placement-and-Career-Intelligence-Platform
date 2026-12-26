from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import Base, engine
from app.routers import analytics, applications, auth, drives, students


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Student Placement & Career Intelligence Platform",
    description="Automated campus recruitment, eligibility verification, resume parsing, skill-gap analysis, and interview scheduling API.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(students.router)
app.include_router(drives.router)
app.include_router(applications.router)
app.include_router(analytics.router)


@app.get("/health", tags=["System"])
def health_check():
    return {"status": "ok", "service": "placement-intelligence-api"}
