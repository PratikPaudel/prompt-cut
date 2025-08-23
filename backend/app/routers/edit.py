from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import os

from app.services.video_processor import VideoProcessor
from app.services.convex_client import ConvexClient
from app.services.timestamp_mapper import TimestampMapper

router = APIRouter()
video_processor = VideoProcessor("./uploads", "./temp")
convex_client = ConvexClient()

class TrimRequest(BaseModel):
    start_time: float
    end_time: float

class CutRequest(BaseModel):
    segments: List[Dict[str, float]]  # List of {start, end} segments to keep

class CaptionRequest(BaseModel):
    style: Dict[str, Any]
    enabled: bool = True

class ExportRequest(BaseModel):
    format: str  # "tiktok", "youtube", "linkedin"
    settings: Optional[Dict[str, Any]] = None

@router.post("/trim/{video_id}")
async def trim_video(
    video_id: str,
    request: TrimRequest,
    background_tasks: BackgroundTasks
):
    """Trim video to specified time range"""
    try:
        # Get video info
        video = await convex_client.get_video(video_id)
        if not video:
            raise HTTPException(status_code=404, detail="Video not found")
        
        # Create edit action
        edit_id = await convex_client.create_edit_action({
            "videoId": video_id,
            "actionType": "trim",
            "parameters": {
                "startTime": request.start_time,
                "endTime": request.end_time
            }
        })
        
        # Start background processing
        background_tasks.add_task(
            process_trim_background,
            edit_id,
            video_id,
            video["originalPath"],
            request.start_time,
            request.end_time
        )
        
        return {
            "edit_id": edit_id,
            "message": "Trim operation started"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start trim: {str(e)}")

@router.post("/cut/{video_id}")
async def cut_video(
    video_id: str,
    request: CutRequest,
    background_tasks: BackgroundTasks
):
    """Cut video to keep only specified segments"""
    try:
        # Get video info
        video = await convex_client.get_video(video_id)
        if not video:
            raise HTTPException(status_code=404, detail="Video not found")
        
        # Create edit action
        edit_id = await convex_client.create_edit_action({
            "videoId": video_id,
            "actionType": "cut",
            "parameters": {
                "segments": request.segments
            }
        })
        
        # Start background processing
        background_tasks.add_task(
            process_cut_background,
            edit_id,
            video_id,
            video["originalPath"],
            request.segments
        )
        
        return {
            "edit_id": edit_id,
            "message": "Cut operation started"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start cut: {str(e)}")

@router.post("/captions/{video_id}")
async def add_captions(
    video_id: str,
    request: CaptionRequest,
    background_tasks: BackgroundTasks
):
    """Add captions to video"""
    try:
        # Get video info
        video = await convex_client.get_video(video_id)
        if not video:
            raise HTTPException(status_code=404, detail="Video not found")
        
        # Get transcript
        transcript = await convex_client.get_transcript_by_video(video_id)
        if not transcript:
            raise HTTPException(status_code=404, detail="Transcript not found")
        
        # Create edit action
        edit_id = await convex_client.create_edit_action({
            "videoId": video_id,
            "actionType": "caption_add",
            "parameters": {
                "style": request.style
            }
        })
        
        # Start background processing
        background_tasks.add_task(
            process_captions_background,
            edit_id,
            video_id,
            video["originalPath"],
            transcript,
            request.style
        )
        
        return {
            "edit_id": edit_id,
            "message": "Caption operation started"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to add captions: {str(e)}")

@router.post("/export/{video_id}")
async def export_video(
    video_id: str,
    request: ExportRequest,
    background_tasks: BackgroundTasks
):
    """Export video in specific format"""
    try:
        # Get video info
        video = await convex_client.get_video(video_id)
        if not video:
            raise HTTPException(status_code=404, detail="Video not found")
        
        # Create edit action
        edit_id = await convex_client.create_edit_action({
            "videoId": video_id,
            "actionType": "export",
            "parameters": {
                "exportFormat": request.format,
                "targetDuration": request.settings.get("max_duration") if request.settings else None
            }
        })
        
        # Start background processing
        background_tasks.add_task(
            process_export_background,
            edit_id,
            video_id,
            video["originalPath"],
            request.format,
            request.settings or {}
        )
        
        return {
            "edit_id": edit_id,
            "message": "Export operation started"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start export: {str(e)}")

@router.get("/edits/{video_id}")
async def get_edit_actions(video_id: str):
    """Get all edit actions for a video"""
    try:
        edits = await convex_client.get_edit_actions_by_video(video_id)
        return {"edits": edits}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get edits: {str(e)}")

@router.get("/edits/status/{edit_id}")
async def get_edit_status(edit_id: str):
    """Get status of an edit action"""
    try:
        # This would typically get from database
        # For now, return placeholder
        return {
            "edit_id": edit_id,
            "status": "processing",
            "progress": 50
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get edit status: {str(e)}")

# Background processing functions
async def process_trim_background(edit_id: str, video_id: str, video_path: str, start_time: float, end_time: float):
    """Background task to trim video"""
    try:
        # Update status to processing
        await convex_client.update_edit_action_status(edit_id, "processing")
        
        # Generate output path
        output_path = os.path.join("./uploads", f"{video_id}_trimmed.mp4")
        
        # Trim video
        result_path = await video_processor.trim_video(video_path, start_time, end_time, output_path)
        
        # Update status to complete
        await convex_client.update_edit_action_status(edit_id, "complete", {
            "outputPath": result_path,
            "duration": end_time - start_time,
            "message": "Video trimmed successfully"
        })
        
    except Exception as e:
        # Update status to error
        await convex_client.update_edit_action_status(edit_id, "error", {
            "message": f"Trim failed: {str(e)}"
        })

async def process_cut_background(edit_id: str, video_id: str, video_path: str, segments: List[Dict[str, float]]):
    """Background task to cut video"""
    try:
        # Update status to processing
        await convex_client.update_edit_action_status(edit_id, "processing")
        
        # Generate output path
        output_path = os.path.join("./uploads", f"{video_id}_cut.mp4")
        
        # Apply cuts
        result_path = await video_processor.apply_cuts(video_path, segments, output_path)
        
        # Calculate total duration
        total_duration = sum(seg["end"] - seg["start"] for seg in segments)
        
        # Update status to complete
        await convex_client.update_edit_action_status(edit_id, "complete", {
            "outputPath": result_path,
            "duration": total_duration,
            "message": "Video cut successfully"
        })
        
    except Exception as e:
        # Update status to error
        await convex_client.update_edit_action_status(edit_id, "error", {
            "message": f"Cut failed: {str(e)}"
        })

async def process_captions_background(edit_id: str, video_id: str, video_path: str, transcript: Dict[str, Any], style: Dict[str, Any]):
    """Background task to add captions"""
    try:
        # Update status to processing
        await convex_client.update_edit_action_status(edit_id, "processing")
        
        # Generate SRT file
        from app.services.transcription import TranscriptionService
        transcription_service = TranscriptionService()
        srt_content = transcription_service.generate_srt(transcript["words"])
        
        # Save SRT file
        srt_path = os.path.join("./temp", f"{video_id}_captions.srt")
        with open(srt_path, 'w') as f:
            f.write(srt_content)
        
        # Generate output path
        output_path = os.path.join("./uploads", f"{video_id}_captioned.mp4")
        
        # Add captions
        result_path = await video_processor.add_captions(video_path, srt_path, style, output_path)
        
        # Update status to complete
        await convex_client.update_edit_action_status(edit_id, "complete", {
            "outputPath": result_path,
            "message": "Captions added successfully"
        })
        
        # Clean up SRT file
        if os.path.exists(srt_path):
            os.remove(srt_path)
        
    except Exception as e:
        # Update status to error
        await convex_client.update_edit_action_status(edit_id, "error", {
            "message": f"Caption addition failed: {str(e)}"
        })

async def process_export_background(edit_id: str, video_id: str, video_path: str, format_name: str, settings: Dict[str, Any]):
    """Background task to export video"""
    try:
        # Update status to processing
        await convex_client.update_edit_action_status(edit_id, "processing")
        
        # Generate output path
        output_path = os.path.join("./uploads", f"{video_id}_{format_name}.mp4")
        
        # Export video
        result_path = await video_processor.export_video(video_path, format_name, output_path)
        
        # Update status to complete
        await convex_client.update_edit_action_status(edit_id, "complete", {
            "outputPath": result_path,
            "message": f"Video exported as {format_name} successfully"
        })
        
    except Exception as e:
        # Update status to error
        await convex_client.update_edit_action_status(edit_id, "error", {
            "message": f"Export failed: {str(e)}"
        })
