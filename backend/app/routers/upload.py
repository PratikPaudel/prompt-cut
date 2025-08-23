from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
import aiofiles
import os
import uuid
from datetime import datetime
from typing import Optional

from app.config import settings
from app.services.video_processor import VideoProcessor
from app.services.convex_client import ConvexClient

router = APIRouter()
video_processor = VideoProcessor(settings.upload_dir, settings.temp_dir)
convex_client = ConvexClient()

@router.post("/upload")
async def upload_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    """Upload a video file and start processing"""
    
    # Validate file
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")
    
    if not file.filename.lower().endswith(('.mp4', '.mov', '.avi', '.mkv')):
        raise HTTPException(status_code=400, detail="Invalid video format")
    
    # Generate unique filename
    file_id = str(uuid.uuid4())
    file_extension = os.path.splitext(file.filename)[1]
    filename = f"{file_id}{file_extension}"
    file_path = os.path.join(settings.upload_dir, filename)
    
    try:
        # Save file
        async with aiofiles.open(file_path, 'wb') as f:
            content = await file.read()
            if len(content) > settings.max_file_size:
                raise HTTPException(status_code=413, detail="File too large")
            await f.write(content)
        
        # Create video record in Convex
        video_info = await video_processor.get_video_info(file_path)
        video_id = await convex_client.create_video({
            "filename": file.filename,
            "originalPath": file_path,
            "duration": video_info["duration"],
            "metadata": {
                "resolution": video_info["resolution"],
                "framerate": video_info["framerate"],
                "bitrate": video_info["bitrate"],
                "codec": video_info["codec"]
            }
        })
        
        # Start background processing
        background_tasks.add_task(
            process_video_background,
            video_id,
            file_path,
            file.filename
        )
        
        return {
            "video_id": video_id,
            "filename": file.filename,
            "status": "uploading",
            "message": "Video uploaded successfully, processing started"
        }
        
    except Exception as e:
        # Clean up file if error occurs
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@router.get("/videos")
async def list_videos():
    """List all uploaded videos"""
    try:
        videos = await convex_client.list_videos()
        return {"videos": videos}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list videos: {str(e)}")

@router.get("/videos/{video_id}")
async def get_video(video_id: str):
    """Get video details"""
    try:
        video = await convex_client.get_video(video_id)
        if not video:
            raise HTTPException(status_code=404, detail="Video not found")
        return video
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get video: {str(e)}")

@router.delete("/videos/{video_id}")
async def delete_video(video_id: str):
    """Delete a video and all associated data"""
    try:
        # Get video info first
        video = await convex_client.get_video(video_id)
        if not video:
            raise HTTPException(status_code=404, detail="Video not found")
        
        # Delete file from disk
        if os.path.exists(video["originalPath"]):
            os.remove(video["originalPath"])
        
        # Delete from Convex
        await convex_client.delete_video(video_id)
        
        return {"message": "Video deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete video: {str(e)}")

async def process_video_background(video_id: str, file_path: str, filename: str):
    """Background task to process uploaded video"""
    try:
        # Update status to processing
        await convex_client.update_video_status(video_id, "processing")
        
        # Generate thumbnail
        thumbnail_path = await video_processor.generate_thumbnail(file_path)
        
        # Update video with thumbnail
        await convex_client.update_video_metadata(video_id, {
            "thumbnail": thumbnail_path
        })
        
        # Extract audio for transcription
        audio_path = await video_processor.extract_audio(file_path)
        
        # Start transcription
        await convex_client.create_transcript_job(video_id, audio_path)
        
        # Update status to ready
        await convex_client.update_video_status(video_id, "ready")
        
    except Exception as e:
        # Update status to error
        await convex_client.update_video_status(video_id, "error")
        print(f"Error processing video {video_id}: {str(e)}")
