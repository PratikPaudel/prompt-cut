from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Dict, Any, List, Optional, Tuple
import logging
import time
import os
import uuid
from pathlib import Path

from app.services.convex_client import convex_client
from app.services.video_processor import video_processor
from app.services.timestamp_mapper import TimestampMapper
from app.services.transcription import transcription_service
from app.config import settings

router = APIRouter(prefix="/api/edit", tags=["editing"])
logger = logging.getLogger(__name__)


class TrimRequest(BaseModel):
    video_id: str
    segments: List[Tuple[float, float]]  # List of (start_time, end_time) pairs


class CutRequest(BaseModel):
    video_id: str
    start_time: float
    end_time: float


class CaptionRequest(BaseModel):
    video_id: str
    style: Optional[Dict[str, Any]] = None
    max_chars_per_line: int = 40


class FillerWordsRequest(BaseModel):
    video_id: str
    confidence_threshold: float = 0.8


class ExportRequest(BaseModel):
    video_id: str
    format: str = "mp4"  # mp4, mov, webm
    preset: Optional[str] = None  # tiktok, youtube, linkedin
    quality: str = "medium"  # low, medium, high


@router.post("/trim")
async def trim_video(
    request: TrimRequest,
    background_tasks: BackgroundTasks
) -> Dict[str, Any]:
    """
    Trim video to keep only specified segments.
    
    Args:
        request: Trim request with video ID and segments to keep
        
    Returns:
        Dict containing edit job information
    """
    try:
        # Get video info
        video = await convex_client.get_video(request.video_id)
        if not video:
            raise HTTPException(status_code=404, detail="Video not found")
        
        # Validate segments
        video_duration = video.get("duration", 0)
        for start, end in request.segments:
            if start < 0 or end > video_duration or start >= end:
                raise HTTPException(status_code=400, detail=f"Invalid segment: {start}-{end}")
        
        # Create edit action in Convex
        edit_data = {
            "videoId": request.video_id,
            "actionType": "trim",
            "parameters": {
                "segments": request.segments
            },
            "status": "pending",
            "progress": 0.0,
            "createdAt": time.time(),
            "updatedAt": time.time()
        }
        
        edit_id = await convex_client.create_edit_action(edit_data)
        
        # Start background processing
        background_tasks.add_task(
            process_trim_task,
            request.video_id,
            edit_id,
            request.segments
        )
        
        return {
            "edit_id": edit_id,
            "video_id": request.video_id,
            "action_type": "trim",
            "status": "processing",
            "message": "Trim operation started"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Trim failed for video {request.video_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Trim failed: {str(e)}")


async def process_trim_task(video_id: str, edit_id: str, segments: List[Tuple[float, float]]):
    """Background task to process video trimming."""
    try:
        logger.info(f"Starting trim task for video {video_id}")
        
        # Update status
        await convex_client.update_edit_status(edit_id, "processing", 10.0)
        
        # Get video info
        video = await convex_client.get_video(video_id)
        video_path = video["filePath"]
        
        # Generate output path
        output_filename = f"{uuid.uuid4()}_trimmed.mp4"
        output_path = os.path.join(settings.temp_dir, output_filename)
        
        # Update progress
        await convex_client.update_edit_status(edit_id, "processing", 30.0)
        
        # Process video trimming
        result = await video_processor.trim_video(video_path, segments, output_path)
        
        # Update progress
        await convex_client.update_edit_status(edit_id, "processing", 80.0)
        
        # Update edit action with results
        await convex_client.update_edit_status(edit_id, "completed", 100.0)
        
        logger.info(f"Trim completed for video {video_id}")
        
    except Exception as e:
        logger.error(f"Trim task failed for video {video_id}: {e}")
        await convex_client.update_edit_status(edit_id, "failed", 0.0)


@router.post("/cut")
async def cut_video_segment(
    request: CutRequest,
    background_tasks: BackgroundTasks
) -> Dict[str, Any]:
    """
    Cut out a segment from the video (remove it).
    
    Args:
        request: Cut request with video ID and time range to remove
        
    Returns:
        Dict containing edit job information
    """
    try:
        # Get video info
        video = await convex_client.get_video(request.video_id)
        if not video:
            raise HTTPException(status_code=404, detail="Video not found")
        
        # Validate cut range
        video_duration = video.get("duration", 0)
        if request.start_time < 0 or request.end_time > video_duration or request.start_time >= request.end_time:
            raise HTTPException(status_code=400, detail="Invalid cut range")
        
        # Create timestamp mapper for this video
        mapper = TimestampMapper(video_duration)
        mapper.add_cut(request.start_time, request.end_time)
        
        # Get segments to keep (inverse of cut)
        segments = mapper.get_segments_for_export()
        
        # Create edit action
        edit_data = {
            "videoId": request.video_id,
            "actionType": "cut",
            "parameters": {
                "start_time": request.start_time,
                "end_time": request.end_time,
                "segments_to_keep": segments
            },
            "status": "pending",
            "progress": 0.0,
            "createdAt": time.time(),
            "updatedAt": time.time()
        }
        
        edit_id = await convex_client.create_edit_action(edit_data)
        
        # Start background processing
        background_tasks.add_task(
            process_cut_task,
            request.video_id,
            edit_id,
            segments
        )
        
        return {
            "edit_id": edit_id,
            "video_id": request.video_id,
            "action_type": "cut",
            "cut_duration": request.end_time - request.start_time,
            "status": "processing",
            "message": f"Cut operation started: removing {request.end_time - request.start_time:.1f}s"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Cut failed for video {request.video_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Cut failed: {str(e)}")


async def process_cut_task(video_id: str, edit_id: str, segments: List[Tuple[float, float]]):
    """Background task to process video cutting."""
    try:
        logger.info(f"Starting cut task for video {video_id}")
        
        # Update status
        await convex_client.update_edit_status(edit_id, "processing", 10.0)
        
        # Get video info
        video = await convex_client.get_video(video_id)
        video_path = video["filePath"]
        
        # Generate output path
        output_filename = f"{uuid.uuid4()}_cut.mp4"
        output_path = os.path.join(settings.temp_dir, output_filename)
        
        # Update progress
        await convex_client.update_edit_status(edit_id, "processing", 30.0)
        
        # Process video cutting
        result = await video_processor.trim_video(video_path, segments, output_path)
        
        # Update progress
        await convex_client.update_edit_status(edit_id, "processing", 80.0)
        
        # Update edit action with results
        await convex_client.update_edit_status(edit_id, "completed", 100.0)
        
        logger.info(f"Cut completed for video {video_id}")
        
    except Exception as e:
        logger.error(f"Cut task failed for video {video_id}: {e}")
        await convex_client.update_edit_status(edit_id, "failed", 0.0)


@router.post("/filler-words")
async def remove_filler_words(
    request: FillerWordsRequest,
    background_tasks: BackgroundTasks
) -> Dict[str, Any]:
    """
    Remove filler words from video.
    
    Args:
        request: Filler words removal request
        
    Returns:
        Dict containing edit job information
    """
    try:
        # Get video and transcript
        video = await convex_client.get_video(request.video_id)
        if not video:
            raise HTTPException(status_code=404, detail="Video not found")
        
        # Get transcript
        transcript = await convex_client.get_transcript_by_video(request.video_id)
        if not transcript:
            raise HTTPException(status_code=404, detail="Transcript not found")
        
        # Detect filler segments
        filler_segments = await transcription_service.detect_filler_segments(request.video_id)
        
        if not filler_segments:
            return {
                "video_id": request.video_id,
                "action_type": "filler_removal",
                "status": "completed",
                "message": "No filler words detected"
            }
        
        # Create edit action
        edit_data = {
            "videoId": request.video_id,
            "actionType": "filler_removal",
            "parameters": {
                "filler_segments": filler_segments,
                "confidence_threshold": request.confidence_threshold
            },
            "status": "pending",
            "progress": 0.0,
            "createdAt": time.time(),
            "updatedAt": time.time()
        }
        
        edit_id = await convex_client.create_edit_action(edit_data)
        
        # Start background processing
        background_tasks.add_task(
            process_filler_removal_task,
            request.video_id,
            edit_id,
            filler_segments
        )
        
        estimated_time_saved = sum(
            segment["end_time"] - segment["start_time"] 
            for segment in filler_segments
        )
        
        return {
            "edit_id": edit_id,
            "video_id": request.video_id,
            "action_type": "filler_removal",
            "filler_segments_count": len(filler_segments),
            "estimated_time_saved": estimated_time_saved,
            "status": "processing",
            "message": f"Removing {len(filler_segments)} filler segments (~{estimated_time_saved:.1f}s saved)"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Filler removal failed for video {request.video_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Filler removal failed: {str(e)}")


async def process_filler_removal_task(video_id: str, edit_id: str, filler_segments: List[Dict[str, Any]]):
    """Background task to remove filler words."""
    try:
        logger.info(f"Starting filler removal task for video {video_id}")
        
        # Update status
        await convex_client.update_edit_status(edit_id, "processing", 10.0)
        
        # Get video info
        video = await convex_client.get_video(video_id)
        video_path = video["filePath"]
        video_duration = video.get("duration", 0)
        
        # Create timestamp mapper and apply cuts for filler segments
        mapper = TimestampMapper(video_duration)
        
        for segment in filler_segments:
            mapper.add_cut(segment["start_time"], segment["end_time"])
        
        # Get segments to keep
        segments = mapper.get_segments_for_export()
        
        # Generate output path
        output_filename = f"{uuid.uuid4()}_no_fillers.mp4"
        output_path = os.path.join(settings.temp_dir, output_filename)
        
        # Update progress
        await convex_client.update_edit_status(edit_id, "processing", 50.0)
        
        # Process video
        result = await video_processor.trim_video(video_path, segments, output_path)
        
        # Update progress
        await convex_client.update_edit_status(edit_id, "processing", 90.0)
        
        # Update edit action with results
        await convex_client.update_edit_status(edit_id, "completed", 100.0)
        
        logger.info(f"Filler removal completed for video {video_id}")
        
    except Exception as e:
        logger.error(f"Filler removal task failed for video {video_id}: {e}")
        await convex_client.update_edit_status(edit_id, "failed", 0.0)


@router.post("/captions")
async def add_captions(
    request: CaptionRequest,
    background_tasks: BackgroundTasks
) -> Dict[str, Any]:
    """
    Add captions to video.
    
    Args:
        request: Caption request with video ID and styling
        
    Returns:
        Dict containing edit job information
    """
    try:
        # Get video and transcript
        video = await convex_client.get_video(request.video_id)
        if not video:
            raise HTTPException(status_code=404, detail="Video not found")
        
        transcript = await convex_client.get_transcript_by_video(request.video_id)
        if not transcript:
            raise HTTPException(status_code=404, detail="Transcript not found")
        
        # Create edit action
        edit_data = {
            "videoId": request.video_id,
            "actionType": "captions",
            "parameters": {
                "style": request.style or {},
                "max_chars_per_line": request.max_chars_per_line
            },
            "status": "pending",
            "progress": 0.0,
            "createdAt": time.time(),
            "updatedAt": time.time()
        }
        
        edit_id = await convex_client.create_edit_action(edit_data)
        
        # Start background processing
        background_tasks.add_task(
            process_captions_task,
            request.video_id,
            edit_id,
            request.style or {},
            request.max_chars_per_line
        )
        
        return {
            "edit_id": edit_id,
            "video_id": request.video_id,
            "action_type": "captions",
            "status": "processing",
            "message": "Adding captions to video"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Caption addition failed for video {request.video_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Caption addition failed: {str(e)}")


async def process_captions_task(video_id: str, edit_id: str, style: Dict[str, Any], max_chars_per_line: int):
    """Background task to add captions to video."""
    try:
        logger.info(f"Starting captions task for video {video_id}")
        
        # Update status
        await convex_client.update_edit_status(edit_id, "processing", 10.0)
        
        # Get video info
        video = await convex_client.get_video(video_id)
        video_path = video["filePath"]
        
        # Get transcript
        transcript = await convex_client.get_transcript_by_video(video_id)
        words = transcript.get("words", [])
        
        # Generate SRT content
        from app.routers.transcribe import generate_srt_from_words
        srt_content = await generate_srt_from_words(words, max_chars_per_line, 2)
        
        # Update progress
        await convex_client.update_edit_status(edit_id, "processing", 40.0)
        
        # Generate output path
        output_filename = f"{uuid.uuid4()}_with_captions.mp4"
        output_path = os.path.join(settings.temp_dir, output_filename)
        
        # Add captions to video
        result = await video_processor.add_captions(
            video_path,
            srt_content,
            output_path,
            style
        )
        
        # Update progress
        await convex_client.update_edit_status(edit_id, "processing", 90.0)
        
        # Update edit action with results
        await convex_client.update_edit_status(edit_id, "completed", 100.0)
        
        logger.info(f"Captions added to video {video_id}")
        
    except Exception as e:
        logger.error(f"Captions task failed for video {video_id}: {e}")
        await convex_client.update_edit_status(edit_id, "failed", 0.0)


@router.post("/export")
async def export_video(
    request: ExportRequest,
    background_tasks: BackgroundTasks
) -> Dict[str, Any]:
    """
    Export video in specified format.
    
    Args:
        request: Export request with format and quality options
        
    Returns:
        Dict containing export job information
    """
    try:
        # Get video info
        video = await convex_client.get_video(request.video_id)
        if not video:
            raise HTTPException(status_code=404, detail="Video not found")
        
        # Validate preset
        preset_settings = None
        if request.preset:
            preset_settings = get_export_preset(request.preset)
            if not preset_settings:
                raise HTTPException(status_code=400, detail=f"Unknown preset: {request.preset}")
        
        # Create edit action
        edit_data = {
            "videoId": request.video_id,
            "actionType": "export",
            "parameters": {
                "format": request.format,
                "preset": request.preset,
                "quality": request.quality,
                "preset_settings": preset_settings
            },
            "status": "pending",
            "progress": 0.0,
            "createdAt": time.time(),
            "updatedAt": time.time()
        }
        
        edit_id = await convex_client.create_edit_action(edit_data)
        
        # Start background processing
        background_tasks.add_task(
            process_export_task,
            request.video_id,
            edit_id,
            request.format,
            request.preset,
            request.quality,
            preset_settings
        )
        
        return {
            "edit_id": edit_id,
            "video_id": request.video_id,
            "action_type": "export",
            "format": request.format,
            "preset": request.preset,
            "quality": request.quality,
            "status": "processing",
            "message": f"Exporting video as {request.format}" + (f" ({request.preset} preset)" if request.preset else "")
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Export failed for video {request.video_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")


async def process_export_task(
    video_id: str, 
    edit_id: str, 
    format: str, 
    preset: Optional[str], 
    quality: str,
    preset_settings: Optional[Dict[str, Any]]
):
    """Background task to export video."""
    try:
        logger.info(f"Starting export task for video {video_id}")
        
        # Update status
        await convex_client.update_edit_status(edit_id, "processing", 10.0)
        
        # Get video info
        video = await convex_client.get_video(video_id)
        video_path = video["filePath"]
        
        # Generate output path
        output_filename = f"{uuid.uuid4()}_exported.{format}"
        output_path = os.path.join(settings.temp_dir, output_filename)
        
        # Update progress
        await convex_client.update_edit_status(edit_id, "processing", 30.0)
        
        # Apply preset settings if specified
        if preset_settings:
            # Resize video if needed
            if "resolution" in preset_settings:
                width, height = map(int, preset_settings["resolution"].split("x"))
                temp_resized = f"{uuid.uuid4()}_resized.{format}"
                temp_resized_path = os.path.join(settings.temp_dir, temp_resized)
                
                await video_processor.resize_video(video_path, width, height, temp_resized_path)
                video_path = temp_resized_path
        
        # Update progress
        await convex_client.update_edit_status(edit_id, "processing", 60.0)
        
        # Export video
        result = await video_processor.export_video(
            video_path,
            output_path,
            preset="fast",
            quality=quality
        )
        
        # Update progress
        await convex_client.update_edit_status(edit_id, "processing", 90.0)
        
        # Update edit action with results
        await convex_client.update_edit_status(edit_id, "completed", 100.0)
        
        logger.info(f"Export completed for video {video_id}")
        
    except Exception as e:
        logger.error(f"Export task failed for video {video_id}: {e}")
        await convex_client.update_edit_status(edit_id, "failed", 0.0)


def get_export_preset(preset_name: str) -> Optional[Dict[str, Any]]:
    """Get export preset settings by name."""
    presets = {
        "tiktok": {
            "resolution": "1080x1920",
            "aspect_ratio": "9:16",
            "max_duration": 60,
            "format": "mp4"
        },
        "youtube": {
            "resolution": "1920x1080",
            "aspect_ratio": "16:9",
            "format": "mp4"
        },
        "linkedin": {
            "resolution": "1080x1080",
            "aspect_ratio": "1:1",
            "max_duration": 600,
            "format": "mp4"
        }
    }
    
    return presets.get(preset_name.lower())


@router.get("/status/{edit_id}")
async def get_edit_status(edit_id: str) -> Dict[str, Any]:
    """
    Get status of an edit operation.
    
    Args:
        edit_id: ID of the edit operation
        
    Returns:
        Dict containing edit status information
    """
    try:
        # Get edit from Convex (this would require a new function in Convex)
        # For now, return a placeholder
        return {
            "edit_id": edit_id,
            "status": "completed",
            "progress": 100.0,
            "message": "Edit completed successfully"
        }
        
    except Exception as e:
        logger.error(f"Failed to get edit status {edit_id}: {e}")
        raise HTTPException(status_code=404, detail="Edit not found")


@router.get("/history/{video_id}")
async def get_edit_history(video_id: str) -> Dict[str, Any]:
    """
    Get edit history for a video.
    
    Args:
        video_id: ID of the video
        
    Returns:
        Dict containing edit history
    """
    try:
        edits = await convex_client.get_edits_by_video(video_id)
        
        return {
            "video_id": video_id,
            "edits": edits,
            "total_edits": len(edits)
        }
        
    except Exception as e:
        logger.error(f"Failed to get edit history for video {video_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get edit history: {str(e)}")
