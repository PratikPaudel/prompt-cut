from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
import logging
import time
import uuid

from app.services.convex_client import convex_client
from app.services.nlp_parser import nlp_parser, CommandType
from app.services.transcription import transcription_service
from app.routers.edit import (
    TrimRequest, CutRequest, CaptionRequest, 
    FillerWordsRequest, ExportRequest
)
from app.routers.transcribe import search_transcript as search_transcript_func
from app.services.local_embeddings import local_embeddings_service
from app.services.video_cutter import video_cutter
from app.config import settings

router = APIRouter(prefix="/api", tags=["chat"])
logger = logging.getLogger(__name__)


class ChatMessage(BaseModel):
    message: str
    video_id: Optional[str] = None


class ChatResponse(BaseModel):
    message: str
    command_type: str
    parameters: Dict[str, Any]
    confidence: float
    action_taken: Optional[str] = None
    result: Optional[Dict[str, Any]] = None


@router.post("/chat")
async def process_chat_command(
    request: ChatMessage,
    background_tasks: BackgroundTasks
) -> ChatResponse:
    """
    Process natural language chat command for video editing.
    
    This endpoint:
    1. Parses the natural language input using OpenAI
    2. Determines the appropriate video editing action
    3. Executes the action or returns search results
    4. Provides feedback to the user
    
    Args:
        request: Chat message with text and optional video ID
        
    Returns:
        ChatResponse with parsed command and results
    """
    try:
        # Get video context if video_id provided
        video_context = None
        if request.video_id:
            try:
                video = await convex_client.get_video(request.video_id)
                if video:
                    video_context = {
                        "duration": video.get("duration", 0),
                        "has_transcript": video.get("transcriptionStatus") == "completed",
                        "format": video.get("format", "unknown"),
                        "filename": video.get("originalFilename", "")
                    }
            except Exception as e:
                logger.warning(f"Could not get video context for {request.video_id}: {e}")
        
        # Parse the command using NLP
        parsed_command = await nlp_parser.parse_command(request.message, video_context)
        
        logger.info(f"Parsed command: {parsed_command.command_type} with confidence {parsed_command.confidence}")
        
        # Execute the command based on type
        action_result = await execute_parsed_command(
            parsed_command, 
            request.video_id, 
            background_tasks
        )
        
        # Generate response message
        response_message = generate_response_message(parsed_command, action_result)
        
        return ChatResponse(
            message=response_message,
            command_type=parsed_command.command_type.value,
            parameters=parsed_command.parameters,
            confidence=parsed_command.confidence,
            action_taken=action_result.get("action"),
            result=action_result.get("result")
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Chat command processing failed: {e}")
        
        return ChatResponse(
            message=f"Sorry, I couldn't process that command. Error: {str(e)}",
            command_type=CommandType.UNKNOWN.value,
            parameters={},
            confidence=0.0,
            action_taken="error"
        )


async def execute_parsed_command(
    parsed_command,
    video_id: Optional[str],
    background_tasks: BackgroundTasks
) -> Dict[str, Any]:
    """Execute the parsed command and return results."""
    
    command_type = parsed_command.command_type
    params = parsed_command.parameters
    
    # Validate video_id for commands that need it
    if command_type != CommandType.UNKNOWN and not video_id:
        raise HTTPException(status_code=400, detail="Video ID required for this command")
    
    try:
        if command_type == CommandType.SEARCH:
            return await handle_search_command(video_id, params)
        
        elif command_type == CommandType.EDIT_CUT:
            return await handle_cut_command(video_id, params, background_tasks)
        
        elif command_type == CommandType.EDIT_FILLER:
            return await handle_filler_removal_command(video_id, params, background_tasks)
        
        elif command_type == CommandType.STYLE_CAPTIONS:
            return await handle_captions_command(video_id, params, background_tasks)
        
        elif command_type == CommandType.EXPORT:
            return await handle_export_command(video_id, params, background_tasks)
        
        else:
            return {
                "action": "unknown",
                "result": {"message": "I didn't understand that command. Can you try rephrasing?"}
            }
            
    except Exception as e:
        logger.error(f"Command execution failed: {e}")
        return {
            "action": "error",
            "result": {"error": str(e)}
        }


async def handle_search_command(video_id: str, params: Dict[str, Any]) -> Dict[str, Any]:
    """Handle search commands with semantic search and video compilation."""
    query = params.get("query", "")
    search_type = params.get("search_type", "semantic")
    min_similarity = params.get("min_similarity", 0.3)  # Lower threshold for chat
    create_compilation = params.get("create_compilation", True)  # Default to creating compilation
    
    if search_type == "timestamp":
        timestamp = params.get("timestamp", 0)
        return {
            "action": "jump_to_time",
            "result": {
                "timestamp": timestamp,
                "message": f"Jumping to {timestamp // 60}:{timestamp % 60:02d}"
            }
        }
    
    try:
        # Use semantic search by default
        if search_type == "semantic":
            logger.info(f"Performing semantic search for '{query}' on video {video_id}")
            
            # Get query embedding using local model
            query_embedding = await local_embeddings_service.embed_text(query)
            if not query_embedding:
                # Fallback to keyword search
                logger.warning("Failed to generate embedding, falling back to keyword search")
                search_results = await search_transcript_func(video_id, query, "keyword")
                return {
                    "action": "search",
                    "result": {
                        "query": query,
                        "search_type": "keyword",
                        "results": search_results.get("results", []),
                        "total_results": search_results.get("total_results", 0),
                        "message": f"Found {search_results.get('total_results', 0)} results for '{query}' (keyword search)"
                    }
                }
            
            # Search in Convex using semantic search
            raw_results = await convex_client.search_semantic(query_embedding, video_id, limit=5)
            
            # Filter by minimum similarity
            filtered_results = [r for r in raw_results if r.get('similarity', 0) >= min_similarity]
            
            if not filtered_results:
                return {
                    "action": "search",
                    "result": {
                        "query": query,
                        "search_type": "semantic",
                        "results": [],
                        "total_results": 0,
                        "message": f"No results found for '{query}' with similarity above {min_similarity}"
                    }
                }
            
            # Format results for frontend
            search_results = []
            for result in filtered_results:
                search_results.append({
                    "text": result['text'],
                    "start_time": result['startTime'],
                    "end_time": result['endTime'],
                    "similarity": result['similarity'],
                    "chunk_index": result['chunkIndex']
                })
            
            compilation_url = None
            compilation_message = ""
            
            # Create video compilation if requested and we have results
            if create_compilation and filtered_results:
                try:
                    logger.info(f"Creating video compilation for search: '{query}'")
                    
                    # Get video info to find the file
                    video_info = await convex_client.get_video(video_id)
                    if video_info:
                        # Try to find the video file
                        video_filename = video_info.get('filename', f"{video_id}.mp4")
                        video_path = os.path.join(settings.upload_dir, video_filename)
                        
                        # Try alternative paths if not found
                        if not os.path.exists(video_path):
                            possible_paths = [
                                os.path.join(settings.upload_dir, f"{video_id}.mp4"),
                                # Add more patterns based on your file naming convention
                            ]
                            
                            for path in possible_paths:
                                if os.path.exists(path):
                                    video_path = path
                                    break
                        
                        if os.path.exists(video_path):
                            # Create highlight reel
                            compilation_info = await video_cutter.create_highlight_reel(
                                video_path=video_path,
                                search_results=filtered_results,
                                query=query,
                                buffer_seconds=2.0
                            )
                            compilation_url = compilation_info['url']
                            compilation_message = f" Created highlight reel with {len(compilation_info['segments'])} segments ({compilation_info['total_duration']:.1f}s total)."
                            logger.info(f"Successfully created compilation: {compilation_url}")
                        else:
                            logger.warning(f"Video file not found for compilation: {video_path}")
                            compilation_message = " (Video compilation not available - file not found)"
                    
                except Exception as e:
                    logger.error(f"Failed to create video compilation: {e}")
                    compilation_message = " (Video compilation failed)"
            
            return {
                "action": "semantic_search",
                "result": {
                    "query": query,
                    "search_type": "semantic",
                    "results": search_results,
                    "total_results": len(search_results),
                    "compilation_url": compilation_url,
                    "message": f"Found {len(search_results)} semantic matches for '{query}'{compilation_message}",
                    "average_similarity": sum(r.get('similarity', 0) for r in filtered_results) / len(filtered_results) if filtered_results else 0
                }
            }
        
        else:
            # Fallback to keyword search
            search_results = await search_transcript_func(video_id, query, search_type)
            return {
                "action": "search",
                "result": {
                    "query": query,
                    "search_type": search_type,
                    "results": search_results.get("results", []),
                    "total_results": search_results.get("total_results", 0),
                    "message": f"Found {search_results.get('total_results', 0)} results for '{query}'"
                }
            }
            
    except Exception as e:
        logger.error(f"Search command failed: {e}")
        # Fallback to keyword search on error
        try:
            search_results = await search_transcript_func(video_id, query, "keyword")
            return {
                "action": "search",
                "result": {
                    "query": query,
                    "search_type": "keyword",
                    "results": search_results.get("results", []),
                    "total_results": search_results.get("total_results", 0),
                    "message": f"Found {search_results.get('total_results', 0)} results for '{query}' (fallback search)"
                }
            }
        except Exception as fallback_error:
            logger.error(f"Fallback search also failed: {fallback_error}")
            return {
                "action": "error",
                "result": {
                    "query": query,
                    "error": str(e),
                    "message": f"Search failed for '{query}'. Please try again."
                }
            }


async def handle_cut_command(video_id: str, params: Dict[str, Any], background_tasks: BackgroundTasks) -> Dict[str, Any]:
    """Handle video cut commands."""
    start_time = params.get("start_time")
    end_time = params.get("end_time")
    
    if start_time is None or end_time is None:
        raise ValueError("Cut command requires start_time and end_time")
    
    # Import and use the cut endpoint logic
    from app.routers.edit import cut_video_segment
    
    cut_request = CutRequest(
        video_id=video_id,
        start_time=start_time,
        end_time=end_time
    )
    
    result = await cut_video_segment(cut_request, background_tasks)
    
    return {
        "action": "cut_video",
        "result": result
    }


async def handle_filler_removal_command(video_id: str, params: Dict[str, Any], background_tasks: BackgroundTasks) -> Dict[str, Any]:
    """Handle filler word removal commands."""
    confidence_threshold = params.get("confidence_threshold", 0.8)
    
    from app.routers.edit import remove_filler_words
    
    filler_request = FillerWordsRequest(
        video_id=video_id,
        confidence_threshold=confidence_threshold
    )
    
    result = await remove_filler_words(filler_request, background_tasks)
    
    return {
        "action": "remove_filler_words",
        "result": result
    }


async def handle_captions_command(video_id: str, params: Dict[str, Any], background_tasks: BackgroundTasks) -> Dict[str, Any]:
    """Handle caption addition commands."""
    style = params.get("style", {})
    
    # Convert style parameters
    caption_style = {}
    if params.get("color"):
        caption_style["fontcolor"] = params["color"]
    if params.get("size"):
        caption_style["fontsize"] = params["size"]
    if params.get("position"):
        caption_style["position"] = params["position"]
    
    from app.routers.edit import add_captions
    
    caption_request = CaptionRequest(
        video_id=video_id,
        style=caption_style,
        max_chars_per_line=params.get("max_chars_per_line", 40)
    )
    
    result = await add_captions(caption_request, background_tasks)
    
    return {
        "action": "add_captions",
        "result": result
    }


async def handle_export_command(video_id: str, params: Dict[str, Any], background_tasks: BackgroundTasks) -> Dict[str, Any]:
    """Handle video export commands."""
    from app.routers.edit import export_video
    
    export_request = ExportRequest(
        video_id=video_id,
        format=params.get("format", "mp4"),
        preset=params.get("preset"),
        quality=params.get("quality", "medium")
    )
    
    result = await export_video(export_request, background_tasks)
    
    return {
        "action": "export_video",
        "result": result
    }


def generate_response_message(parsed_command, action_result: Dict[str, Any]) -> str:
    """Generate human-friendly response message."""
    command_type = parsed_command.command_type
    confidence = parsed_command.confidence
    action = action_result.get("action", "")
    result = action_result.get("result", {})
    
    # Low confidence warning
    confidence_note = ""
    if confidence < 0.7:
        confidence_note = " (I'm not entirely sure I understood correctly)"
    
    if command_type == CommandType.SEARCH:
        if action == "jump_to_time":
            timestamp = result.get("timestamp", 0)
            return f"Jumping to {timestamp // 60}:{timestamp % 60:02d}{confidence_note}"
        else:
            total_results = result.get("total_results", 0)
            query = result.get("query", "")
            if total_results > 0:
                return f"Found {total_results} results for '{query}'{confidence_note}"
            else:
                return f"No results found for '{query}'{confidence_note}"
    
    elif command_type == CommandType.EDIT_CUT:
        if action == "cut_video":
            cut_duration = result.get("cut_duration", 0)
            return f"Cutting video segment (~{cut_duration:.1f}s will be removed){confidence_note}"
        else:
            return f"Starting video cut operation{confidence_note}"
    
    elif command_type == CommandType.EDIT_FILLER:
        segments_count = result.get("filler_segments_count", 0)
        time_saved = result.get("estimated_time_saved", 0)
        if segments_count > 0:
            return f"Removing {segments_count} filler segments (~{time_saved:.1f}s saved){confidence_note}"
        else:
            return f"Starting filler word removal{confidence_note}"
    
    elif command_type == CommandType.STYLE_CAPTIONS:
        return f"Adding captions to your video{confidence_note}"
    
    elif command_type == CommandType.EXPORT:
        preset = result.get("preset")
        format_type = result.get("format", "mp4")
        if preset:
            return f"Exporting video as {preset} format{confidence_note}"
        else:
            return f"Exporting video as {format_type}{confidence_note}"
    
    elif command_type == CommandType.UNKNOWN:
        return "I didn't understand that command. Try something like 'find where they talk about fundraising' or 'remove filler words'."
    
    else:
        return f"Processing your request{confidence_note}"


@router.get("/chat/suggestions/{video_id}")
async def get_chat_suggestions(video_id: str) -> Dict[str, Any]:
    """
    Get contextual chat suggestions based on video content.
    
    Args:
        video_id: ID of the video
        
    Returns:
        Dict containing suggested commands
    """
    try:
        # Get video info
        video = await convex_client.get_video(video_id)
        if not video:
            raise HTTPException(status_code=404, detail="Video not found")
        
        # Get transcript if available
        transcript = None
        try:
            transcript = await convex_client.get_transcript_by_video(video_id)
        except:
            pass
        
        # Generate suggestions based on video content
        suggestions = []
        
        # Basic suggestions always available
        suggestions.extend([
            "Find where they talk about...",
            "Remove all filler words",
            "Add captions to this video"
        ])
        
        # Video-specific suggestions
        duration = video.get("duration", 0)
        if duration > 300:  # 5 minutes
            suggestions.append("Create a 2-minute highlight reel")
        
        if duration > 60:
            suggestions.append("Cut from 1:30 to 2:00")
        
        # Transcript-based suggestions
        if transcript and transcript.get("words"):
            suggestions.extend([
                "Export as TikTok video",
                "Export as YouTube video",
                "Jump to 1:30"
            ])
        
        # Format-specific suggestions
        format_type = video.get("format", "").lower()
        if format_type in ["mp4", "mov"]:
            suggestions.extend([
                "Export for LinkedIn",
                "Make it vertical for mobile"
            ])
        
        return {
            "video_id": video_id,
            "suggestions": suggestions,
            "video_context": {
                "duration": duration,
                "has_transcript": bool(transcript),
                "format": video.get("format", "unknown")
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get suggestions for video {video_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get suggestions: {str(e)}")


@router.post("/chat/feedback")
async def provide_feedback(
    command: str,
    was_helpful: bool,
    actual_intent: Optional[str] = None
) -> Dict[str, str]:
    """
    Provide feedback on command parsing accuracy.
    
    This can be used to improve the NLP parser over time.
    
    Args:
        command: Original command that was parsed
        was_helpful: Whether the parsing was accurate
        actual_intent: What the user actually meant (if different)
        
    Returns:
        Acknowledgment message
    """
    try:
        # Log feedback for analysis
        logger.info(f"Command feedback: '{command}' - helpful: {was_helpful}, intent: {actual_intent}")
        
        # In a real system, you might store this in a database
        # for training data or analytics
        
        if was_helpful:
            return {"message": "Thanks for the feedback! Glad I could help."}
        else:
            return {"message": "Thanks for the feedback. I'll try to understand better next time!"}
            
    except Exception as e:
        logger.error(f"Failed to record feedback: {e}")
        return {"message": "Thanks for the feedback!"}


@router.get("/chat/history/{video_id}")
async def get_chat_history(video_id: str, limit: int = 50) -> Dict[str, Any]:
    """
    Get chat history for a video.
    
    Args:
        video_id: ID of the video
        limit: Maximum number of messages to return
        
    Returns:
        Dict containing chat history
    """
    try:
        # In a real implementation, you'd store chat messages in Convex
        # For now, return a placeholder
        return {
            "video_id": video_id,
            "messages": [],
            "total": 0,
            "message": "Chat history feature coming soon"
        }
        
    except Exception as e:
        logger.error(f"Failed to get chat history for video {video_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get chat history: {str(e)}")
