from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import reports, ask   # ← THIS LINE is critical

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="AI service for INVESTIQ — reads business reports and answers questions with citations.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(reports.router)   # ← THIS LINE
app.include_router(ask.router)       # ← AND THIS LINE

@app.get("/")
def root():
    ...