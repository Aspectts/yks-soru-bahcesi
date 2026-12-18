"""FastAPI application entry point for YKS Study System."""

import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from backend.database.init_db import init_and_seed
from backend.services.question_loader import load_questions_from_json
from backend.routers import questions, quizzes, analytics, pdf_upload

# Project root directory
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

app = FastAPI(title="YKS Study System", version="1.0.0")

# CORS middleware - allow all origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(questions.router)
app.include_router(quizzes.router)
app.include_router(analytics.router)
app.include_router(pdf_upload.router)

# Static file mounts
frontend_dir = os.path.join(PROJECT_DIR, "frontend")
uploads_dir = os.path.join(PROJECT_DIR, "uploads")
data_dir = os.path.join(PROJECT_DIR, "data")

# Create directories if they don't exist
os.makedirs(frontend_dir, exist_ok=True)
os.makedirs(uploads_dir, exist_ok=True)
os.makedirs(data_dir, exist_ok=True)

app.mount("/uploads", StaticFiles(directory=uploads_dir), name="uploads")
app.mount("/data", StaticFiles(directory=data_dir), name="data")


@app.on_event("startup")
def on_startup():
    """Initialize database and load questions on startup."""
    init_and_seed()
    result = load_questions_from_json()
    print(f"Question loader: loaded={result['loaded']}, skipped={result['skipped']}")
    if result['errors']:
        for err in result['errors'][:5]:
            print(f"  Warning: {err}")


@app.get("/")
def root():
    """Serve frontend index.html."""
    index_path = os.path.join(frontend_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"success": True, "data": {"message": "YKS Study System API", "version": "1.0.0"}}


# Mount static frontend LAST so it doesn't shadow API routes
if os.path.exists(frontend_dir):
    app.mount("/static", StaticFiles(directory=frontend_dir), name="static")
