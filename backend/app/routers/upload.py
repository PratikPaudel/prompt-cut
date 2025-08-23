from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse, FileResponse
from typing import Dict, Any
import json
import os
import uuid
import time
import logging

from app.services.video_processor import video_processor
from app.services.transcription import transcription_service
from app.services.embeddings import embeddings_service
from app.services.convex_client import convex_client
from app.config import settings

router = APIRouter(prefix="/api", tags=["upload"])
logger = logging.getLogger(__name__)


@router.post("/upload")
async def upload_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
) -> Dict[str, Any]:
    """
    Upload video file and start processing pipeline.
    
    This endpoint:
    1. Validates the uploaded file
    2. Saves it to disk
    3. Extracts metadata using FFmpeg
    4. Creates video record in Convex
    5. Starts background transcription
    
    Returns:
        Dict containing video ID and metadata
    """
    try:
        # Validate file
        if not file.filename:
            raise HTTPException(status_code=400, detail="No filename provided")
        
        # Check file extension
        file_extension = os.path.splitext(file.filename)[1].lower()
        if file_extension not in ['.mp4', '.mov', '.avi', '.mkv', '.webm']:
            raise HTTPException(
                status_code=400, 
                detail=f"Unsupported file format: {file_extension}"
            )
        
        # Check file size
        file_content = await file.read()
        if len(file_content) > settings.max_file_size:
            raise HTTPException(
                status_code=413, 
                detail=f"File too large. Max size: {settings.max_file_size} bytes"
            )
        
        logger.info(f"Processing upload: {file.filename} ({len(file_content)} bytes)")
        
        # Process the uploaded file
        video_data = await video_processor.process_upload(file_content, file.filename)
        
        # Use the filename UUID as the video ID for consistency
        filename_without_ext = os.path.splitext(video_data["filename"])[0]
        video_id = filename_without_ext
        logger.info(f"Using filename UUID as video_id: {video_id}")
        
        # Start background transcription
        background_tasks.add_task(
            start_transcription_task,
            video_id,
            video_data.get("audio_path", ""),
            video_data.get("filename", "")  # Pass the actual saved filename
        )
        
        # Return response (include direct file URL for playback)
        return {
            "video_id": video_id,
            "filename": video_data["original_filename"],
            "duration": video_data.get("duration", 0),
            "width": video_data.get("width", 0),
            "height": video_data.get("height", 0),
            "fps": video_data.get("fps", 0),
            "format": video_data.get("format", "unknown"),
            "file_size": video_data["file_size"],
            "upload_status": "completed",
            "transcription_status": "pending",
            "thumbnail_url": None,
            "file_url": f"/api/files/video/{video_data['filename']}",
            "message": "Video uploaded successfully. Transcription started."
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


async def start_transcription_task(video_id: str, audio_path: str, filename: str = ""):
    """Background task to start video transcription."""
    try:
        logger.info(f"Starting transcription for video {video_id}")
        
        # Update status would go to DB; skipping while Convex is disabled
        
        # Start transcription using Whisper (local model for now)
        result = await transcription_service.transcribe_video(video_id, audio_path, filename)

        # Generate an embedding for the full transcript text (log-only for now)
        transcript_text = result.get("text", "") if isinstance(result, dict) else ""
        if transcript_text:
            vector = await embeddings_service.embed_text(transcript_text)
            if vector:
                logger.info(
                    f"Embedding generated for video {video_id}: dim={len(vector)}"
                )
            else:
                logger.warning(f"Embedding generation returned None for video {video_id}")
        else:
            logger.warning(f"No transcript text available for video {video_id} to embed")

        # Persist a summary JSON with timestamp under logs/transcriptions
        try:
            os.makedirs(os.path.join("./", "logs", "transcriptions"), exist_ok=True)
            # Gather audio header info
            audio_info = {}
            try:
                import wave
                with wave.open(audio_path, 'rb') as w:
                    ch = w.getnchannels(); sr = w.getframerate(); n = w.getnframes()
                    audio_info = {
                        "channels": ch,
                        "sample_rate": sr,
                        "frames": n,
                        "duration_sec": n/float(sr) if sr else 0.0
                    }
            except Exception as wav_e:
                audio_info = {"error": str(wav_e)}

            summary = {
                "timestamp": time.time(),
                "video_id": video_id,
                "audio_path": audio_path,
                "audio_info": audio_info,
                "whisper": {
                    "language": result.get("language") if isinstance(result, dict) else None,
                    "duration": result.get("duration") if isinstance(result, dict) else None,
                    "words_count": len(result.get("words", [])) if isinstance(result, dict) else None,
                    "text_sample": (transcript_text or "")[:500]
                },
                "embedding": {
                    "dim": len(vector) if 'vector' in locals() and isinstance(vector, list) else None
                }
            }
            out_path = os.path.join("./", "logs", "transcriptions", f"{video_id}-{int(summary['timestamp'])}.json")
            with open(out_path, 'w', encoding='utf-8') as f:
                json.dump(summary, f, ensure_ascii=False, indent=2)
            logger.info(f"Saved transcription summary: {out_path}")
        except Exception as write_e:
            logger.warning(f"Failed to write transcription summary: {write_e}")

        # For now, just log completion. We'll persist elsewhere next.
        logger.info(f"Transcription + embedding pipeline completed for video {video_id}")
        
    except Exception as e:
        logger.error(f"Transcription failed for video {video_id}: {e}")
        
        # Skipping status update while Convex is disabled


@router.get("/upload/status/{video_id}")
async def get_upload_status(video_id: str) -> Dict[str, Any]:
    """
    Get upload and processing status for a video.
    
    Args:
        video_id: ID of the video
        
    Returns:
        Dict containing current status information
    """
    try:
        video = await convex_client.get_video(video_id)
        
        return {
            "video_id": video_id,
            "upload_status": video.get("uploadStatus", "unknown"),
            "transcription_status": video.get("transcriptionStatus", "unknown"),
            "filename": video.get("originalFilename", ""),
            "duration": video.get("duration", 0),
            "created_at": video.get("createdAt", 0),
            "updated_at": video.get("updatedAt", 0)
        }
        
    except Exception as e:
        logger.error(f"Failed to get status for video {video_id}: {e}")
        raise HTTPException(status_code=404, detail="Video not found")


@router.delete("/upload/{video_id}")
async def delete_video(video_id: str) -> Dict[str, str]:
    """
    Delete uploaded video and all associated data.
    
    Args:
        video_id: ID of the video to delete
        
    Returns:
        Success message
    """
    try:
        # Get video info first
        video = await convex_client.get_video(video_id)
        
        # Delete physical files
        if video.get("filePath") and os.path.exists(video["filePath"]):
            os.remove(video["filePath"])
        
        if video.get("audioPath") and os.path.exists(video["audioPath"]):
            os.remove(video["audioPath"])
        
        if video.get("thumbnailPath") and os.path.exists(video["thumbnailPath"]):
            os.remove(video["thumbnailPath"])
        
        # Delete from Convex
        await convex_client.delete_video(video_id)
        
        logger.info(f"Deleted video {video_id}")
        
        return {"message": "Video deleted successfully"}
        
    except Exception as e:
        logger.error(f"Failed to delete video {video_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Delete failed: {str(e)}")


@router.get("/videos")
async def list_videos() -> Dict[str, Any]:
    """
    List all uploaded videos.
    
    Returns:
        Dict containing list of videos
    """
    try:
        videos = await convex_client.list_videos()
        
        # Format response
        formatted_videos = []
        for video in videos:
            formatted_videos.append({
                "id": video["_id"],
                "filename": video.get("originalFilename", ""),
                "duration": video.get("duration", 0),
                "upload_status": video.get("uploadStatus", "unknown"),
                "transcription_status": video.get("transcriptionStatus", "unknown"),
                "created_at": video.get("createdAt", 0),
                "file_size": video.get("fileSize", 0),
                "format": video.get("format", "unknown"),
                "thumbnail_url": f"/api/files/thumbnail/{video['_id']}" if video.get("thumbnailPath") else None
            })
        
        return {
            "videos": formatted_videos,
            "total": len(formatted_videos)
        }
        
    except Exception as e:
        logger.error(f"Failed to list videos: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to list videos: {str(e)}")


@router.get("/video/{local_video_id}/convex-id")
async def get_convex_video_id(local_video_id: str) -> Dict[str, Any]:
    """
    Get the Convex video ID from a local video ID.
    
    Args:
        local_video_id: Local UUID of the video
        
    Returns:
        Dict containing the Convex video ID
    """
    try:
        # Look for the video in Convex by checking the filename pattern
        videos = await convex_client.list_videos()
        
        # The filename should contain the local video ID
        for video in videos:
            if local_video_id in video.get('filename', ''):
                return {
                    "local_video_id": local_video_id,
                    "convex_video_id": video['_id'],
                    "filename": video.get('filename', ''),
                    "status": video.get('status', 'unknown')
                }
        
        raise HTTPException(status_code=404, detail="Video not found in Convex")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get Convex video ID for {local_video_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get Convex video ID: {str(e)}")


@router.get("/files/video/{filename}")
async def get_video_file(filename: str):
    """
    Stream served video file by saved unique filename.
    """
    try:
        file_path = os.path.join(settings.upload_dir, filename)
        if not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail="Video file not found")
        # Best-effort media type
        import mimetypes
        media_type, _ = mimetypes.guess_type(file_path)
        return FileResponse(file_path, media_type=media_type or "application/octet-stream")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get video file {filename}: {e}")
        raise HTTPException(status_code=500, detail="Failed to get video file")


@router.get("/files/thumbnail/{video_id}")
async def get_thumbnail(video_id: str):
    """
    Get video thumbnail.
    
    Args:
        video_id: ID of the video
        
    Returns:
        Thumbnail image file
    """
    try:
        video = await convex_client.get_video(video_id)
        thumbnail_path = video.get("thumbnailPath")
        
        if not thumbnail_path or not os.path.exists(thumbnail_path):
            raise HTTPException(status_code=404, detail="Thumbnail not found")
        
        from fastapi.responses import FileResponse
        return FileResponse(thumbnail_path, media_type="image/jpeg")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get thumbnail for video {video_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to get thumbnail")
