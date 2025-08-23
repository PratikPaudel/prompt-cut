import logging
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings, ensure_directories, validate_settings
from app.services.convex_client import convex_client
from app.services.transcription import transcription_service
from app.routers import upload, transcribe, edit, chat, search


# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format=settings.log_format
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("🚀 Starting AI Video Editor backend...")
    
    try:
        # Validate settings
        validate_settings()
        
        # Ensure directories exist
        ensure_directories()
        
        # Initialize services
        await transcription_service.initialize()
        
        # Test Convex connection
        try:
            ping_result = await convex_client.ping()
            logger.info(f"✅ Convex connection successful: {ping_result}")
        except Exception as e:
            logger.warning(f"⚠️ Convex connection failed: {e}")
        
        logger.info("✅ Application startup complete")
        
    except Exception as e:
        logger.error(f"❌ Application startup failed: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("🔄 Shutting down AI Video Editor backend...")
    
    try:
        # Close Convex client
        await convex_client.close()
        
        logger.info("✅ Application shutdown complete")
        
    except Exception as e:
        logger.error(f"❌ Application shutdown failed: {e}")


# Create FastAPI application
app = FastAPI(
    title="AI Video Editor API",
    description="FastAPI backend for AI-powered video editing with natural language commands",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(upload.router)
app.include_router(transcribe.router)
app.include_router(edit.router)
app.include_router(chat.router)
app.include_router(search.router)


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "AI Video Editor API",
        "version": "1.0.0",
        "description": "FastAPI backend for AI-powered video editing",
        "features": [
            "Video upload and processing",
            "OpenAI Whisper transcription",
            "Natural language editing commands",
            "Smart filler word removal",
            "Caption generation",
            "Multi-format export"
        ],
        "endpoints": {
            "upload": "/api/upload",
            "transcribe": "/api/transcribe/{video_id}",
            "search": "/api/search",
            "chat": "/api/chat",
            "edit": "/api/edit/*",
            "docs": "/docs"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    try:
        # Test Convex connection
        convex_status = "healthy"
        try:
            await convex_client.ping()
        except:
            convex_status = "unhealthy"
        
        # Check disk space
        upload_dir_exists = os.path.exists(settings.upload_dir)
        temp_dir_exists = os.path.exists(settings.temp_dir)
        
        # Check Whisper model
        whisper_status = "healthy" if transcription_service.model else "not_loaded"
        
        health_status = {
            "status": "healthy",
            "services": {
                "convex": convex_status,
                "whisper": whisper_status,
                "storage": "healthy" if upload_dir_exists and temp_dir_exists else "unhealthy"
            },
            "directories": {
                "upload_dir": upload_dir_exists,
                "temp_dir": temp_dir_exists
            },
            "settings": {
                "max_file_size": settings.max_file_size,
                "whisper_model": settings.whisper_model,
                "openai_model": settings.openai_model
            }
        }
        
        # Overall status
        overall_healthy = all([
            convex_status == "healthy",
            upload_dir_exists,
            temp_dir_exists
        ])
        
        health_status["status"] = "healthy" if overall_healthy else "degraded"
        
        return health_status
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "error": str(e)
            }
        )


@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Custom HTTP exception handler."""
    logger.error(f"HTTP {exc.status_code}: {exc.detail}")
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "status_code": exc.status_code
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """General exception handler."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "message": "An unexpected error occurred"
        }
    )


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )