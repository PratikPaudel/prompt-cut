from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import uvicorn
import os

from app.config import settings
from app.routers import upload, transcribe, edit, chat, health, test

app = FastAPI(
    title="AI Video Editor API",
    description="AI-powered video editing with natural language commands",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router, prefix="/api", tags=["health"])
app.include_router(test.router, prefix="/api", tags=["test"])
app.include_router(upload.router, prefix="/api", tags=["upload"])
app.include_router(transcribe.router, prefix="/api", tags=["transcribe"])
app.include_router(edit.router, prefix="/api", tags=["edit"])
app.include_router(chat.router, prefix="/api", tags=["chat"])

# Serve static files (uploads, thumbnails, etc.)
if os.path.exists(settings.upload_dir):
    app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")

@app.get("/")
async def root():
    return {
        "message": "AI Video Editor API",
        "version": "1.0.0",
        "docs": "/docs",
        "status": "running"
    }

@app.get("/api/status")
async def status():
    return {
        "status": "healthy",
        "demo_mode": settings.demo_mode,
        "upload_dir": settings.upload_dir,
        "max_file_size": settings.max_file_size
    }

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=True,
        workers=settings.workers
    )
