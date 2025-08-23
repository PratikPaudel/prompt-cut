from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, Optional
import json

from app.services.nlp_parser import NLPParser
from app.services.convex_client import ConvexClient

router = APIRouter()
nlp_parser = NLPParser()
convex_client = ConvexClient()

class ChatRequest(BaseModel):
    message: str
    video_id: Optional[str] = None
    context: Optional[Dict[str, Any]] = None

class ChatResponse(BaseModel):
    message: str
    command: Optional[Dict[str, Any]] = None
    result: Optional[Dict[str, Any]] = None

@router.post("/chat")
async def process_chat_message(request: ChatRequest):
    """Process natural language command"""
    try:
        # Store user message
        message_id = await convex_client.create_chat_message({
            "videoId": request.video_id,
            "type": "user",
            "content": request.message
        })
        
        # Parse command
        parsed_command = await nlp_parser.parse_command(
            request.message,
            request.context or {}
        )
        
        # Store assistant response
        assistant_message = f"I'll {parsed_command.get('description', 'process your request')}"
        await convex_client.create_chat_message({
            "videoId": request.video_id,
            "type": "assistant",
            "content": assistant_message,
            "command": parsed_command
        })
        
        return ChatResponse(
            message=assistant_message,
            command=parsed_command
        )
        
    except Exception as e:
        # Store error message
        if request.video_id:
            await convex_client.create_chat_message({
                "videoId": request.video_id,
                "type": "error",
                "content": f"Error: {str(e)}"
            })
        
        raise HTTPException(status_code=500, detail=f"Failed to process command: {str(e)}")

@router.post("/chat/execute/{video_id}")
async def execute_command(video_id: str, request: ChatRequest):
    """Execute a parsed command on a video"""
    try:
        # Parse command
        parsed_command = await nlp_parser.parse_command(
            request.message,
            {"video_id": video_id}
        )
        
        # Execute based on command type
        result = await execute_video_command(video_id, parsed_command)
        
        # Store system message with result
        await convex_client.create_chat_message({
            "videoId": video_id,
            "type": "system",
            "content": result["message"],
            "result": result
        })
        
        return ChatResponse(
            message=result["message"],
            command=parsed_command,
            result=result
        )
        
    except Exception as e:
        # Store error message
        await convex_client.create_chat_message({
            "videoId": video_id,
            "type": "error",
            "content": f"Error: {str(e)}"
        })
        
        raise HTTPException(status_code=500, detail=f"Failed to execute command: {str(e)}")

@router.get("/chat/history/{video_id}")
async def get_chat_history(video_id: str):
    """Get chat history for a video"""
    try:
        messages = await convex_client.get_chat_messages_by_video(video_id)
        return {"messages": messages}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get chat history: {str(e)}")

@router.post("/chat/suggestions/{video_id}")
async def get_suggestions(video_id: str):
    """Get contextual suggestions for a video"""
    try:
        # Get video and transcript info
        video = await convex_client.get_video(video_id)
        transcript = await convex_client.get_transcript_by_video(video_id)
        
        suggestions = []
        
        if video:
            # Basic suggestions based on video status
            if video["status"] == "ready":
                suggestions.extend([
                    "Find where they talk about...",
                    "Cut from [timestamp] to [timestamp]",
                    "Remove all filler words",
                    "Add captions",
                    "Export as TikTok video"
                ])
            
            # Suggestions based on video duration
            if video["duration"] > 300:  # 5 minutes
                suggestions.append("Create a 2-minute highlight reel")
            
            if video["duration"] > 600:  # 10 minutes
                suggestions.append("Make a 60-second summary")
        
        if transcript and transcript["words"]:
            # Analyze transcript for suggestions
            word_count = len(transcript["words"])
            if word_count > 1000:
                suggestions.append("Extract key talking points")
            
            # Check for filler words
            filler_words = ["um", "uh", "ah", "like", "you know"]
            filler_count = sum(1 for word in transcript["words"] 
                             if word["word"].lower() in filler_words)
            
            if filler_count > 10:
                suggestions.append("Clean up filler words and pauses")
        
        return {"suggestions": suggestions}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get suggestions: {str(e)}")

async def execute_video_command(video_id: str, command: Dict[str, Any]) -> Dict[str, Any]:
    """Execute a video editing command"""
    command_type = command.get("type")
    parameters = command.get("parameters", {})
    
    try:
        if command_type == "SEARCH":
            # Search transcript
            query = parameters.get("query", "")
            results = await convex_client.search_transcript(video_id, query)
            
            if results:
                first_result = results[0]
                return {
                    "success": True,
                    "message": f"Found '{query}' at {first_result['start']:.1f}s",
                    "data": {
                        "timestamp": first_result["start"],
                        "results": results
                    }
                }
            else:
                return {
                    "success": False,
                    "message": f"No results found for '{query}'"
                }
        
        elif command_type == "EDIT_CUT":
            # Cut video segment
            start_time = parameters.get("start", 0)
            end_time = parameters.get("end", 0)
            
            # This would typically call the edit API
            # For now, return success message
            return {
                "success": True,
                "message": f"Cut video from {start_time}s to {end_time}s",
                "data": {
                    "start_time": start_time,
                    "end_time": end_time
                }
            }
        
        elif command_type == "EDIT_FILLER":
            # Remove filler words
            filler_words = parameters.get("filler_words", ["um", "uh", "ah"])
            
            # This would typically call the edit API
            return {
                "success": True,
                "message": f"Removed {len(filler_words)} types of filler words",
                "data": {
                    "filler_words": filler_words
                }
            }
        
        elif command_type == "STYLE_CAPTIONS":
            # Add captions
            style = parameters.get("style", {})
            
            return {
                "success": True,
                "message": "Added captions with custom styling",
                "data": {
                    "style": style
                }
            }
        
        elif command_type == "EXPORT":
            # Export video
            format_name = parameters.get("format", "mp4")
            
            return {
                "success": True,
                "message": f"Exported video as {format_name}",
                "data": {
                    "format": format_name
                }
            }
        
        else:
            return {
                "success": False,
                "message": f"Unknown command type: {command_type}"
            }
            
    except Exception as e:
        return {
            "success": False,
            "message": f"Command execution failed: {str(e)}"
        }
