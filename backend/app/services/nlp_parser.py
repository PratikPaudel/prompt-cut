import json
import re
import logging
from enum import Enum
from dataclasses import dataclass
from typing import Dict, Any, List, Optional
import asyncio
from openai import AsyncOpenAI

from app.config import settings

logger = logging.getLogger(__name__)


class CommandType(str, Enum):
    """Types of video editing commands."""
    SEARCH = "search"
    EDIT_CUT = "edit_cut"
    EDIT_TRIM = "edit_trim"
    EDIT_FILLER = "edit_filler"
    STYLE_CAPTIONS = "style_captions"
    EXPORT = "export"
    UNKNOWN = "unknown"


@dataclass
class ParsedCommand:
    """Parsed natural language command."""
    command_type: CommandType
    parameters: Dict[str, Any]
    confidence: float
    raw_query: str
    description: str = ""


class NLPParser:
    """Natural language parser for video editing commands using OpenAI."""
    
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        
        # Command patterns for fallback matching
        self.patterns = {
            CommandType.SEARCH: [
                r"find.*(?:where|when).*(?:talk|mention|discuss|say).*about\s+(.+)",
                r"jump\s+to\s+(\d+):(\d+)",
                r"go\s+to\s+(.+)",
                r"search\s+(?:for\s+)?(.+)",
                r"locate\s+(.+)"
            ],
            CommandType.EDIT_CUT: [
                r"cut\s+(?:from\s+)?(\d+):(\d+)\s+(?:to\s+)?(\d+):(\d+)",
                r"remove\s+(?:from\s+)?(\d+):(\d+)\s+(?:to\s+)?(\d+):(\d+)",
                r"delete\s+(?:the\s+)?segment\s+(?:from\s+)?(.+)\s+(?:to\s+)?(.+)"
            ],
            CommandType.EDIT_FILLER: [
                r"remove\s+(?:all\s+)?(?:filler\s+words?|ums?|uhs?|ahs?)",
                r"clean\s+up\s+(?:the\s+)?audio",
                r"(?:delete|remove)\s+(?:all\s+)?(?:ums?|uhs?|ahs?|likes?)"
            ],
            CommandType.STYLE_CAPTIONS: [
                r"add\s+captions?",
                r"(?:add|create)\s+subtitles?",
                r"captions?\s+(?:with|in)\s+(.+)",
                r"subtitles?\s+(?:with|in)\s+(.+)"
            ],
            CommandType.EXPORT: [
                r"export\s+(?:as\s+)?(.+)",
                r"save\s+(?:as\s+)?(.+)",
                r"download\s+(?:as\s+)?(.+)",
                r"create\s+(.+)\s+version"
            ]
        }
    
    async def parse_command(self, user_input: str, video_context: Dict[str, Any] = None) -> ParsedCommand:
        """
        Parse natural language command into structured format.
        
        Args:
            user_input: Raw user input
            video_context: Context about the current video
            
        Returns:
            ParsedCommand with parsed information
        """
        if not user_input.strip():
            return ParsedCommand(
                command_type=CommandType.UNKNOWN,
                parameters={},
                confidence=0.0,
                raw_query=user_input
            )
        
        try:
            # Try OpenAI parsing first
            openai_result = await self._parse_with_openai(user_input, video_context)
            
            if openai_result.confidence > 0.7:
                return openai_result
            
            # Fallback to pattern matching
            pattern_result = self._parse_with_patterns(user_input)
            
            # Return the result with higher confidence
            if pattern_result.confidence > openai_result.confidence:
                return pattern_result
            else:
                return openai_result
                
        except Exception as e:
            logger.error(f"Failed to parse command '{user_input}': {e}")
            
            # Final fallback
            return ParsedCommand(
                command_type=CommandType.UNKNOWN,
                parameters={"error": str(e)},
                confidence=0.0,
                raw_query=user_input,
                description="Failed to parse command"
            )
    
    async def _parse_with_openai(self, user_input: str, video_context: Dict[str, Any] = None) -> ParsedCommand:
        """Parse command using OpenAI function calling."""
        
        # Build system prompt with context
        system_prompt = self._build_system_prompt(video_context)
        
        # Define functions for OpenAI
        functions = [
            {
                "name": "search_video",
                "description": "Search for content in video transcript",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Search query"},
                        "search_type": {"type": "string", "enum": ["keyword", "semantic", "timestamp"]},
                        "timestamp": {"type": "number", "description": "Timestamp in seconds (for timestamp search)"}
                    },
                    "required": ["query", "search_type"]
                }
            },
            {
                "name": "cut_video",
                "description": "Cut/remove a segment from video",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "start_time": {"type": "number", "description": "Start time in seconds"},
                        "end_time": {"type": "number", "description": "End time in seconds"}
                    },
                    "required": ["start_time", "end_time"]
                }
            },
            {
                "name": "remove_filler_words",
                "description": "Remove filler words from video",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "filler_words": {"type": "array", "items": {"type": "string"}},
                        "confidence_threshold": {"type": "number", "minimum": 0, "maximum": 1}
                    }
                }
            },
            {
                "name": "add_captions",
                "description": "Add captions/subtitles to video",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "style": {"type": "string", "description": "Caption style (e.g., 'professional', 'tiktok', 'creative')"},
                        "color": {"type": "string"},
                        "size": {"type": "number"},
                        "position": {"type": "string", "enum": ["top", "center", "bottom"]}
                    }
                }
            },
            {
                "name": "export_video",
                "description": "Export video in specific format",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "format": {"type": "string", "enum": ["mp4", "mov", "webm"]},
                        "preset": {"type": "string", "enum": ["tiktok", "youtube", "linkedin"]},
                        "quality": {"type": "string", "enum": ["low", "medium", "high"]},
                        "aspect_ratio": {"type": "string"},
                        "max_duration": {"type": "number"}
                    },
                    "required": ["format"]
                }
            }
        ]
        
        try:
            response = await self.client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_input}
                ],
                functions=functions,
                function_call="auto",
                temperature=0.1
            )
            
            message = response.choices[0].message
            
            if message.function_call:
                function_name = message.function_call.name
                function_args = json.loads(message.function_call.arguments)
                
                # Map function calls to command types
                command_mapping = {
                    "search_video": CommandType.SEARCH,
                    "cut_video": CommandType.EDIT_CUT,
                    "remove_filler_words": CommandType.EDIT_FILLER,
                    "add_captions": CommandType.STYLE_CAPTIONS,
                    "export_video": CommandType.EXPORT
                }
                
                command_type = command_mapping.get(function_name, CommandType.UNKNOWN)
                
                return ParsedCommand(
                    command_type=command_type,
                    parameters=function_args,
                    confidence=0.9,
                    raw_query=user_input,
                    description=self._generate_description(command_type, function_args)
                )
            
            else:
                # No function call, try to extract intent from response
                return self._parse_response_text(message.content, user_input)
                
        except Exception as e:
            logger.error(f"OpenAI parsing failed: {e}")
            raise
    
    def _parse_with_patterns(self, user_input: str) -> ParsedCommand:
        """Parse command using regex patterns."""
        user_input_lower = user_input.lower().strip()
        
        for command_type, patterns in self.patterns.items():
            for pattern in patterns:
                match = re.search(pattern, user_input_lower)
                if match:
                    parameters = self._extract_parameters_from_match(command_type, match, user_input)
                    
                    return ParsedCommand(
                        command_type=command_type,
                        parameters=parameters,
                        confidence=0.8,
                        raw_query=user_input,
                        description=self._generate_description(command_type, parameters)
                    )
        
        return ParsedCommand(
            command_type=CommandType.UNKNOWN,
            parameters={},
            confidence=0.0,
            raw_query=user_input
        )
    
    def _extract_parameters_from_match(self, command_type: CommandType, match, original_input: str) -> Dict[str, Any]:
        """Extract parameters from regex match."""
        params = {}
        
        if command_type == CommandType.SEARCH:
            if len(match.groups()) >= 1:
                params["query"] = match.group(1).strip()
                params["search_type"] = "semantic"
            
            # Check for timestamp pattern
            timestamp_match = re.search(r"(\d+):(\d+)", original_input)
            if timestamp_match:
                minutes = int(timestamp_match.group(1))
                seconds = int(timestamp_match.group(2))
                params["timestamp"] = minutes * 60 + seconds
                params["search_type"] = "timestamp"
        
        elif command_type == CommandType.EDIT_CUT:
            # Extract timestamps
            time_matches = re.findall(r"(\d+):(\d+)", original_input)
            if len(time_matches) >= 2:
                start_min, start_sec = map(int, time_matches[0])
                end_min, end_sec = map(int, time_matches[1])
                params["start_time"] = start_min * 60 + start_sec
                params["end_time"] = end_min * 60 + end_sec
        
        elif command_type == CommandType.EDIT_FILLER:
            params["filler_words"] = ["um", "uh", "ah", "like", "you know"]
            params["confidence_threshold"] = 0.8
        
        elif command_type == CommandType.STYLE_CAPTIONS:
            params["style"] = "professional"
            
            # Extract style details
            if "yellow" in original_input.lower():
                params["color"] = "yellow"
            if "impact" in original_input.lower():
                params["font"] = "Impact"
            
            # Extract size
            size_match = re.search(r"size\s+(\d+)", original_input.lower())
            if size_match:
                params["size"] = int(size_match.group(1))
        
        elif command_type == CommandType.EXPORT:
            if len(match.groups()) >= 1:
                format_hint = match.group(1).lower()
                
                if "tiktok" in format_hint:
                    params["preset"] = "tiktok"
                    params["format"] = "mp4"
                    params["aspect_ratio"] = "9:16"
                    params["max_duration"] = 60
                elif "youtube" in format_hint:
                    params["preset"] = "youtube"
                    params["format"] = "mp4"
                    params["aspect_ratio"] = "16:9"
                elif "linkedin" in format_hint:
                    params["preset"] = "linkedin"
                    params["format"] = "mp4"
                    params["aspect_ratio"] = "1:1"
                else:
                    params["format"] = "mp4"
        
        return params
    
    def _parse_response_text(self, response_text: str, user_input: str) -> ParsedCommand:
        """Parse OpenAI response text when no function call is made."""
        response_lower = response_text.lower()
        
        # Simple keyword matching on response
        if any(word in response_lower for word in ["search", "find", "locate"]):
            return ParsedCommand(
                command_type=CommandType.SEARCH,
                parameters={"query": user_input, "search_type": "semantic"},
                confidence=0.6,
                raw_query=user_input
            )
        
        return ParsedCommand(
            command_type=CommandType.UNKNOWN,
            parameters={"response": response_text},
            confidence=0.3,
            raw_query=user_input
        )
    
    def _build_system_prompt(self, video_context: Dict[str, Any] = None) -> str:
        """Build system prompt with video context."""
        base_prompt = """
You are a video editing assistant that parses natural language commands into specific video editing actions.

Available Actions:
- SEARCH: Find content in transcript (keyword, semantic, or timestamp search)
- EDIT_CUT: Remove video segments by specifying start and end times
- EDIT_FILLER: Remove filler words like "um", "uh", "ah", "like"
- STYLE_CAPTIONS: Add or modify captions with styling options
- EXPORT: Export video in different formats (TikTok, YouTube, LinkedIn, etc.)

Parse the user's command and call the appropriate function with the correct parameters.
For time references, convert to seconds (e.g., "2:30" = 150 seconds).
Be precise with parameter extraction and provide reasonable defaults when needed.
"""
        
        if video_context:
            context_info = f"""
Video Context:
- Duration: {video_context.get('duration', 'unknown')} seconds
- Has transcript: {'yes' if video_context.get('has_transcript') else 'no'}
- Format: {video_context.get('format', 'unknown')}
"""
            base_prompt += context_info
        
        return base_prompt
    
    def _generate_description(self, command_type: CommandType, parameters: Dict[str, Any]) -> str:
        """Generate human-readable description of the command."""
        if command_type == CommandType.SEARCH:
            query = parameters.get("query", "content")
            search_type = parameters.get("search_type", "semantic")
            
            if search_type == "timestamp":
                timestamp = parameters.get("timestamp", 0)
                minutes = int(timestamp // 60)
                seconds = int(timestamp % 60)
                return f"Jump to {minutes}:{seconds:02d}"
            else:
                return f"Search for '{query}'"
        
        elif command_type == CommandType.EDIT_CUT:
            start = parameters.get("start_time", 0)
            end = parameters.get("end_time", 0)
            return f"Cut segment from {start}s to {end}s"
        
        elif command_type == CommandType.EDIT_FILLER:
            return "Remove filler words (um, uh, ah, etc.)"
        
        elif command_type == CommandType.STYLE_CAPTIONS:
            style = parameters.get("style", "default")
            return f"Add {style} captions"
        
        elif command_type == CommandType.EXPORT:
            preset = parameters.get("preset")
            format_type = parameters.get("format", "mp4")
            
            if preset:
                return f"Export as {preset} video ({format_type})"
            else:
                return f"Export as {format_type}"
        
        else:
            return "Unknown command"


# Global NLP parser instance
nlp_parser = NLPParser()
