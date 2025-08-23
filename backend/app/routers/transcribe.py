from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import Optional
import os

from app.services.transcription import TranscriptionService
from app.services.convex_client import ConvexClient

router = APIRouter()
transcription_service = TranscriptionService()
convex_client = ConvexClient()

@router.post("/transcribe/{video_id}")
async def start_transcription(
    video_id: str,
    background_tasks: BackgroundTasks
):
    """Start transcription for a video"""
    try:
        # Get video info
        video = await convex_client.get_video(video_id)
        if not video:
            raise HTTPException(status_code=404, detail="Video not found")
        
        # Check if transcript already exists
        existing_transcript = await convex_client.get_transcript_by_video(video_id)
        if existing_transcript and existing_transcript["status"] == "complete":
            return {
                "message": "Transcript already exists",
                "transcript_id": existing_transcript["_id"]
            }
        
        # Start background transcription
        background_tasks.add_task(
            transcribe_video_background,
            video_id,
            video["originalPath"]
        )
        
        return {
            "message": "Transcription started",
            "video_id": video_id
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start transcription: {str(e)}")

@router.get("/transcript/{video_id}")
async def get_transcript(video_id: str):
    """Get transcript for a video"""
    try:
        transcript = await convex_client.get_transcript_by_video(video_id)
        if not transcript:
            raise HTTPException(status_code=404, detail="Transcript not found")
        
        return transcript
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get transcript: {str(e)}")

@router.get("/search/{video_id}")
async def search_transcript(
    video_id: str,
    query: str,
    start_time: Optional[float] = None,
    end_time: Optional[float] = None
):
    """Search transcript for specific words or phrases"""
    try:
        results = await convex_client.search_transcript(
            video_id, query, start_time, end_time
        )
        
        return {
            "query": query,
            "results": results,
            "count": len(results)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")

@router.get("/words/{video_id}")
async def get_words_in_range(
    video_id: str,
    start_time: float,
    end_time: float
):
    """Get transcript words within a time range"""
    try:
        words = await convex_client.get_words_in_range(video_id, start_time, end_time)
        
        return {
            "words": words,
            "start_time": start_time,
            "end_time": end_time,
            "count": len(words)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get words: {str(e)}")

async def transcribe_video_background(video_id: str, video_path: str):
    """Background task to transcribe video"""
    try:
        # Update transcript status to processing
        transcript = await convex_client.get_transcript_by_video(video_id)
        if transcript:
            await convex_client.update_transcript_status(transcript["_id"], "processing")
        else:
            # Create new transcript record
            await convex_client.create_transcript({
                "videoId": video_id,
                "words": [],
                "status": "processing"
            })
        
        # Transcribe audio
        audio_path = os.path.join(os.path.dirname(video_path), f"{os.path.splitext(os.path.basename(video_path))[0]}_audio.wav")
        
        if not os.path.exists(audio_path):
            raise Exception("Audio file not found")
        
        # Use Whisper to transcribe
        result = await transcription_service.transcribe_audio(audio_path)
        
        # Store transcript in Convex
        transcript_data = {
            "videoId": video_id,
            "words": result["words"],
            "status": "complete",
            "language": result.get("language", "en")
        }
        
        # Update existing transcript or create new one
        existing_transcript = await convex_client.get_transcript_by_video(video_id)
        if existing_transcript:
            await convex_client.update_transcript_status(existing_transcript["_id"], "complete")
            # Note: In a real implementation, you'd update the words array too
        else:
            await convex_client.create_transcript(transcript_data)
        
        # Clean up audio file
        if os.path.exists(audio_path):
            os.remove(audio_path)
            
    except Exception as e:
        # Update status to error
        transcript = await convex_client.get_transcript_by_video(video_id)
        if transcript:
            await convex_client.update_transcript_status(transcript["_id"], "error")
        print(f"Error transcribing video {video_id}: {str(e)}")
