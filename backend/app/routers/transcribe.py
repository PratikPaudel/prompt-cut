from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import Dict, Any, List, Optional
import logging
import time

from app.services.convex_client import convex_client
from app.services.transcription import transcription_service
from app.config import settings

router = APIRouter(prefix="/api", tags=["transcription"])
logger = logging.getLogger(__name__)


@router.post("/transcribe/{video_id}")
async def transcribe_video(
    video_id: str,
    background_tasks: BackgroundTasks
) -> Dict[str, Any]:
    """
    Start transcription for a video.
    
    Args:
        video_id: ID of the video to transcribe
        
    Returns:
        Dict containing transcription job information
    """
    try:
        # Get video info
        video = await convex_client.get_video(video_id)
        
        if not video:
            raise HTTPException(status_code=404, detail="Video not found")
        
        # Check if already transcribing or completed
        current_status = video.get("transcriptionStatus", "pending")
        if current_status == "processing":
            raise HTTPException(status_code=409, detail="Transcription already in progress")
        
        if current_status == "completed":
            return {
                "video_id": video_id,
                "status": "completed",
                "message": "Video already transcribed"
            }
        
        # Get audio path
        audio_path = video.get("audioPath")
        if not audio_path:
            raise HTTPException(status_code=400, detail="No audio file found for video")
        
        # Update status and start background task
        await convex_client.update_video_status(video_id, "processing")
        
        background_tasks.add_task(
            transcribe_video_task,
            video_id,
            audio_path
        )
        
        return {
            "video_id": video_id,
            "status": "processing",
            "message": "Transcription started"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to start transcription for video {video_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Transcription failed: {str(e)}")


async def transcribe_video_task(video_id: str, audio_path: str):
    """Background task for video transcription."""
    try:
        logger.info(f"Starting transcription task for video {video_id}")
        
        # Run transcription
        result = await transcription_service.transcribe_video(video_id, audio_path)
        
        # Get transcript words
        transcript_words = await transcription_service.get_transcript(video_id)
        
        # Update Convex with transcript data
        transcript_data = {
            "videoId": video_id,
            "words": transcript_words,
            "status": "completed",
            "wordCount": len(transcript_words),
            "duration": result.get("duration", 0),
            "language": result.get("language", "unknown"),
            "createdAt": time.time(),
            "updatedAt": time.time()
        }
        
        # Try to get existing transcript first
        try:
            existing_transcript = await convex_client.get_transcript_by_video(video_id)
            if existing_transcript:
                await convex_client.update_transcript_status(existing_transcript["_id"], "completed")
            else:
                await convex_client.create_transcript(transcript_data)
        except:
            # Create new if not exists
            await convex_client.create_transcript(transcript_data)
        
        # Update video status
        await convex_client.update_video_status(video_id, "completed")
        
        logger.info(f"Transcription completed for video {video_id}")
        
    except Exception as e:
        logger.error(f"Transcription task failed for video {video_id}: {e}")
        
        # Update status to failed
        try:
            await convex_client.update_video_status(video_id, "failed")
        except:
            pass


@router.get("/transcript/{video_id}")
async def get_transcript(video_id: str) -> Dict[str, Any]:
    """
    Get transcript for a video with word-level timestamps.
    
    Args:
        video_id: ID of the video
        
    Returns:
        Dict containing transcript data
    """
    try:
        # Get transcript from Convex
        transcript = await convex_client.get_transcript_by_video(video_id)
        
        if not transcript:
            raise HTTPException(status_code=404, detail="Transcript not found")
        
        return {
            "video_id": video_id,
            "transcript_id": transcript["_id"],
            "words": transcript.get("words", []),
            "word_count": transcript.get("wordCount", 0),
            "duration": transcript.get("duration", 0),
            "language": transcript.get("language", "unknown"),
            "status": transcript.get("status", "unknown"),
            "created_at": transcript.get("createdAt", 0),
            "updated_at": transcript.get("updatedAt", 0)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get transcript for video {video_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get transcript: {str(e)}")


@router.post("/search")
async def search_transcript(
    video_id: str,
    query: str,
    search_type: str = "keyword"
) -> Dict[str, Any]:
    """
    Search transcript for specific content.
    
    Args:
        video_id: ID of the video
        query: Search query
        search_type: Type of search ("keyword", "semantic", "timestamp")
        
    Returns:
        Dict containing search results
    """
    try:
        if search_type == "timestamp":
            # Parse timestamp search
            try:
                target_time = float(query)
                results = await convex_client.get_words_in_range(
                    video_id, 
                    max(0, target_time - 2),  # 2 seconds before
                    target_time + 2           # 2 seconds after
                )
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid timestamp format")
        
        elif search_type == "keyword":
            # Keyword search
            results = await convex_client.search_transcript_words(video_id, query)
        
        elif search_type == "semantic":
            # For now, fallback to keyword search
            # TODO: Implement semantic search with embeddings
            results = await convex_client.search_transcript_words(video_id, query)
        
        else:
            raise HTTPException(status_code=400, detail="Invalid search type")
        
        return {
            "video_id": video_id,
            "query": query,
            "search_type": search_type,
            "results": results,
            "total_results": len(results)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Search failed for video {video_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@router.get("/transcript/{video_id}/words")
async def get_words_in_range(
    video_id: str,
    start_time: float,
    end_time: float
) -> Dict[str, Any]:
    """
    Get transcript words within a specific time range.
    
    Args:
        video_id: ID of the video
        start_time: Start time in seconds
        end_time: End time in seconds
        
    Returns:
        Dict containing words in the specified range
    """
    try:
        if start_time < 0 or end_time < start_time:
            raise HTTPException(status_code=400, detail="Invalid time range")
        
        words = await convex_client.get_words_in_range(video_id, start_time, end_time)
        
        return {
            "video_id": video_id,
            "start_time": start_time,
            "end_time": end_time,
            "words": words,
            "word_count": len(words)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get words in range for video {video_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get words: {str(e)}")


@router.get("/transcript/{video_id}/filler-words")
async def detect_filler_words(video_id: str) -> Dict[str, Any]:
    """
    Detect filler words in transcript for removal.
    
    Args:
        video_id: ID of the video
        
    Returns:
        Dict containing filler word segments
    """
    try:
        # Get transcript
        transcript_words = await transcription_service.get_transcript(video_id)
        
        if not transcript_words:
            raise HTTPException(status_code=404, detail="Transcript not found")
        
        # Detect filler segments
        filler_segments = await transcription_service.detect_filler_segments(video_id)
        
        return {
            "video_id": video_id,
            "filler_segments": filler_segments,
            "total_segments": len(filler_segments),
            "estimated_time_saved": sum(
                segment["end_time"] - segment["start_time"] 
                for segment in filler_segments
            )
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to detect filler words for video {video_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Filler detection failed: {str(e)}")


@router.post("/transcript/{video_id}/generate-srt")
async def generate_srt_file(
    video_id: str,
    max_chars_per_line: int = 40,
    max_lines_per_subtitle: int = 2
) -> Dict[str, Any]:
    """
    Generate SRT subtitle file from transcript.
    
    Args:
        video_id: ID of the video
        max_chars_per_line: Maximum characters per line
        max_lines_per_subtitle: Maximum lines per subtitle
        
    Returns:
        Dict containing SRT content
    """
    try:
        # Get transcript
        transcript = await convex_client.get_transcript_by_video(video_id)
        
        if not transcript:
            raise HTTPException(status_code=404, detail="Transcript not found")
        
        words = transcript.get("words", [])
        
        # Generate SRT content
        srt_content = await generate_srt_from_words(
            words, 
            max_chars_per_line, 
            max_lines_per_subtitle
        )
        
        return {
            "video_id": video_id,
            "srt_content": srt_content,
            "subtitle_count": srt_content.count('\n\n') + 1 if srt_content else 0
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to generate SRT for video {video_id}: {e}")
        raise HTTPException(status_code=500, detail=f"SRT generation failed: {str(e)}")


async def generate_srt_from_words(
    words: List[Dict[str, Any]], 
    max_chars_per_line: int,
    max_lines_per_subtitle: int
) -> str:
    """Generate SRT subtitle content from transcript words."""
    if not words:
        return ""
    
    subtitles = []
    current_subtitle = []
    current_line = ""
    subtitle_start = words[0]["start_time"]
    
    for word_data in words:
        word = word_data["word"].strip()
        
        # Check if adding this word would exceed line length
        if len(current_line + " " + word) > max_chars_per_line:
            if current_line:
                current_subtitle.append(current_line)
                current_line = word
            else:
                current_line = word
        else:
            current_line = current_line + " " + word if current_line else word
        
        # Check if we have enough lines for a subtitle
        if len(current_subtitle) >= max_lines_per_subtitle:
            if current_line:
                current_subtitle.append(current_line)
                current_line = ""
            
            # Create subtitle
            subtitle_end = word_data["end_time"]
            subtitle_text = "\n".join(current_subtitle)
            
            subtitles.append({
                "index": len(subtitles) + 1,
                "start": subtitle_start,
                "end": subtitle_end,
                "text": subtitle_text
            })
            
            # Reset for next subtitle
            current_subtitle = []
            subtitle_start = word_data["end_time"]
    
    # Add remaining content
    if current_line:
        current_subtitle.append(current_line)
    
    if current_subtitle:
        subtitle_end = words[-1]["end_time"]
        subtitle_text = "\n".join(current_subtitle)
        
        subtitles.append({
            "index": len(subtitles) + 1,
            "start": subtitle_start,
            "end": subtitle_end,
            "text": subtitle_text
        })
    
    # Format as SRT
    srt_content = ""
    for subtitle in subtitles:
        start_time = format_srt_time(subtitle["start"])
        end_time = format_srt_time(subtitle["end"])
        
        srt_content += f"{subtitle['index']}\n"
        srt_content += f"{start_time} --> {end_time}\n"
        srt_content += f"{subtitle['text']}\n\n"
    
    return srt_content.strip()


def format_srt_time(seconds: float) -> str:
    """Format seconds as SRT time format (HH:MM:SS,mmm)."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millisecs = int((seconds % 1) * 1000)
    
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millisecs:03d}"
