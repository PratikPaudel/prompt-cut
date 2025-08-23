import openai
import re
from typing import Dict, Any, List, Optional
from enum import Enum
from dataclasses import dataclass
from app.config import settings
import json

class CommandType(Enum):
    SEARCH = "SEARCH"
    EDIT_CUT = "EDIT_CUT"
    EDIT_TRIM = "EDIT_TRIM"
    EDIT_FILLER = "EDIT_FILLER"
    STYLE_CAPTIONS = "STYLE_CAPTIONS"
    EXPORT = "EXPORT"
    UNKNOWN = "UNKNOWN"

@dataclass
class ParsedCommand:
    command_type: CommandType
    parameters: Dict[str, Any]
    confidence: float
    description: str
    raw_query: str

class NLPParser:
    def __init__(self):
        self.openai_client = openai.AsyncOpenAI(api_key=settings.openai_api_key)
        
        # Common patterns for command detection
        self.patterns = {
            "search": [
                r"find.*(?:where|when).*(?:talk|speak|mention|discuss).*(?:about|regarding)\s+(.+)",
                r"search.*for\s+(.+)",
                r"where.*(?:do|does).*(?:talk|speak|mention)\s+(.+)",
                r"jump.*to.*(\d+:\d+|\d+\s*(?:min|sec|second|minute))",
            ],
            "cut": [
                r"cut.*from\s+(\d+:\d+|\d+)\s*to\s+(\d+:\d+|\d+)",
                r"remove.*(\d+:\d+|\d+)\s*to\s+(\d+:\d+|\d+)",
                r"delete.*(\d+:\d+|\d+)\s*to\s+(\d+:\d+|\d+)",
            ],
            "trim": [
                r"trim.*(\d+:\d+|\d+)\s*to\s+(\d+:\d+|\d+)",
                r"keep.*only.*(\d+:\d+|\d+)\s*to\s+(\d+:\d+|\d+)",
            ],
            "filler": [
                r"remove.*(?:all\s+)?(?:filler\s+words?|ums?|uhs?|ahs?)",
                r"clean.*up.*(?:filler|ums?|uhs?|ahs?)",
                r"delete.*(?:filler|ums?|uhs?|ahs?)",
            ],
            "captions": [
                r"add.*(?:captions?|subtitles?)",
                r"put.*(?:captions?|subtitles?)",
                r"include.*(?:captions?|subtitles?)",
            ],
            "export": [
                r"export.*(?:as|to)\s+(tiktok|youtube|linkedin|instagram)",
                r"make.*(?:a\s+)?(tiktok|youtube|linkedin|instagram)\s+(?:video|version)",
                r"format.*for\s+(tiktok|youtube|linkedin|instagram)",
            ]
        }
    
    async def parse_command(self, user_input: str, video_context: Dict[str, Any] = None) -> ParsedCommand:
        """Parse natural language command into structured format"""
        try:
            # Try pattern matching first
            pattern_result = self._pattern_match(user_input)
            if pattern_result and pattern_result.confidence > 0.8:
                return pattern_result
            
            # Fall back to OpenAI for complex commands
            return await self._openai_parse(user_input, video_context)
            
        except Exception as e:
            # Return unknown command if parsing fails
            return ParsedCommand(
                command_type=CommandType.UNKNOWN,
                parameters={},
                confidence=0.0,
                description="Could not understand command",
                raw_query=user_input
            )
    
    def _pattern_match(self, user_input: str) -> Optional[ParsedCommand]:
        """Use regex patterns to match common commands"""
        user_input_lower = user_input.lower()
        
        # Search patterns
        for pattern in self.patterns["search"]:
            match = re.search(pattern, user_input_lower)
            if match:
                query = match.group(1).strip()
                return ParsedCommand(
                    command_type=CommandType.SEARCH,
                    parameters={"query": query, "search_type": "semantic"},
                    confidence=0.9,
                    description=f"Search for '{query}' in transcript",
                    raw_query=user_input
                )
        
        # Cut patterns
        for pattern in self.patterns["cut"]:
            match = re.search(pattern, user_input_lower)
            if match:
                start_time = self._parse_time(match.group(1))
                end_time = self._parse_time(match.group(2))
                return ParsedCommand(
                    command_type=CommandType.EDIT_CUT,
                    parameters={"start": start_time, "end": end_time},
                    confidence=0.9,
                    description=f"Cut video from {start_time}s to {end_time}s",
                    raw_query=user_input
                )
        
        # Trim patterns
        for pattern in self.patterns["trim"]:
            match = re.search(pattern, user_input_lower)
            if match:
                start_time = self._parse_time(match.group(1))
                end_time = self._parse_time(match.group(2))
                return ParsedCommand(
                    command_type=CommandType.EDIT_TRIM,
                    parameters={"start": start_time, "end": end_time},
                    confidence=0.9,
                    description=f"Trim video to {start_time}s - {end_time}s",
                    raw_query=user_input
                )
        
        # Filler word patterns
        for pattern in self.patterns["filler"]:
            if re.search(pattern, user_input_lower):
                return ParsedCommand(
                    command_type=CommandType.EDIT_FILLER,
                    parameters={"filler_words": ["um", "uh", "ah", "like", "you know"]},
                    confidence=0.8,
                    description="Remove filler words and pauses",
                    raw_query=user_input
                )
        
        # Caption patterns
        for pattern in self.patterns["captions"]:
            if re.search(pattern, user_input_lower):
                return ParsedCommand(
                    command_type=CommandType.STYLE_CAPTIONS,
                    parameters={"style": {"enabled": True}},
                    confidence=0.8,
                    description="Add captions to video",
                    raw_query=user_input
                )
        
        # Export patterns
        for pattern in self.patterns["export"]:
            match = re.search(pattern, user_input_lower)
            if match:
                platform = match.group(1)
                return ParsedCommand(
                    command_type=CommandType.EXPORT,
                    parameters={"format": platform},
                    confidence=0.9,
                    description=f"Export video for {platform}",
                    raw_query=user_input
                )
        
        return None
    
    async def _openai_parse(self, user_input: str, video_context: Dict[str, Any] = None) -> ParsedCommand:
        """Use OpenAI to parse complex commands"""
        try:
            system_prompt = """
            You are a video editing assistant that parses natural language commands.
            
            Available Actions:
            - SEARCH: Find content in transcript
            - EDIT_CUT: Remove video segments
            - EDIT_TRIM: Trim video to specific time range
            - EDIT_FILLER: Remove filler words and pauses
            - STYLE_CAPTIONS: Add/modify captions
            - EXPORT: Export in different formats
            
            Parse the user command and return structured JSON with:
            - type: Command type
            - parameters: Relevant parameters
            - confidence: Confidence score (0-1)
            - description: Human-readable description
            """
            
            response = await self.openai_client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_input}
                ],
                temperature=0.1,
                max_tokens=200
            )
            
            # Parse response
            content = response.choices[0].message.content
            try:
                # Try to extract JSON from response
                json_match = re.search(r'\{.*\}', content, re.DOTALL)
                if json_match:
                    parsed = json.loads(json_match.group())
                    
                    command_type = CommandType(parsed.get("type", "UNKNOWN"))
                    parameters = parsed.get("parameters", {})
                    confidence = parsed.get("confidence", 0.7)
                    description = parsed.get("description", "Process command")
                    
                    return ParsedCommand(
                        command_type=command_type,
                        parameters=parameters,
                        confidence=confidence,
                        description=description,
                        raw_query=user_input
                    )
            except:
                pass
            
            # Fallback: try to classify based on keywords
            return self._keyword_classify(user_input)
            
        except Exception as e:
            print(f"OpenAI parsing failed: {str(e)}")
            return self._keyword_classify(user_input)
    
    def _keyword_classify(self, user_input: str) -> ParsedCommand:
        """Classify command based on keywords"""
        user_input_lower = user_input.lower()
        
        if any(word in user_input_lower for word in ["find", "search", "where", "jump"]):
            return ParsedCommand(
                command_type=CommandType.SEARCH,
                parameters={"query": user_input, "search_type": "semantic"},
                confidence=0.6,
                description="Search transcript",
                raw_query=user_input
            )
        
        elif any(word in user_input_lower for word in ["cut", "remove", "delete"]):
            return ParsedCommand(
                command_type=CommandType.EDIT_CUT,
                parameters={},
                confidence=0.5,
                description="Cut video segment",
                raw_query=user_input
            )
        
        elif any(word in user_input_lower for word in ["caption", "subtitle"]):
            return ParsedCommand(
                command_type=CommandType.STYLE_CAPTIONS,
                parameters={"style": {"enabled": True}},
                confidence=0.7,
                description="Add captions",
                raw_query=user_input
            )
        
        elif any(word in user_input_lower for word in ["export", "tiktok", "youtube", "linkedin"]):
            return ParsedCommand(
                command_type=CommandType.EXPORT,
                parameters={"format": "mp4"},
                confidence=0.6,
                description="Export video",
                raw_query=user_input
            )
        
        else:
            return ParsedCommand(
                command_type=CommandType.UNKNOWN,
                parameters={},
                confidence=0.3,
                description="Unknown command",
                raw_query=user_input
            )
    
    def _parse_time(self, time_str: str) -> float:
        """Parse time string to seconds"""
        time_str = time_str.strip()
        
        # Handle MM:SS format
        if ":" in time_str:
            parts = time_str.split(":")
            if len(parts) == 2:
                minutes = int(parts[0])
                seconds = int(parts[1])
                return minutes * 60 + seconds
            elif len(parts) == 3:
                hours = int(parts[0])
                minutes = int(parts[1])
                seconds = int(parts[2])
                return hours * 3600 + minutes * 60 + seconds
        
        # Handle number + unit format
        time_str_lower = time_str.lower()
        if "min" in time_str_lower:
            return float(time_str.replace("min", "").replace("minute", "").strip()) * 60
        elif "sec" in time_str_lower:
            return float(time_str.replace("sec", "").replace("second", "").strip())
        else:
            # Assume seconds
            return float(time_str)
    
    def extract_parameters(self, user_input: str, command_type: CommandType) -> Dict[str, Any]:
        """Extract parameters from user input for specific command type"""
        if command_type == CommandType.SEARCH:
            # Extract search query
            query = user_input.lower()
            # Remove common search words
            for word in ["find", "search", "where", "when", "talk", "speak", "mention", "discuss", "about"]:
                query = query.replace(word, "").strip()
            return {"query": query}
        
        elif command_type == CommandType.EDIT_CUT:
            # Extract time ranges
            time_pattern = r"(\d+:\d+|\d+)\s*to\s+(\d+:\d+|\d+)"
            match = re.search(time_pattern, user_input)
            if match:
                start_time = self._parse_time(match.group(1))
                end_time = self._parse_time(match.group(2))
                return {"start": start_time, "end": end_time}
            return {}
        
        elif command_type == CommandType.EXPORT:
            # Extract platform
            platforms = ["tiktok", "youtube", "linkedin", "instagram"]
            for platform in platforms:
                if platform in user_input.lower():
                    return {"format": platform}
            return {"format": "mp4"}
        
        return {}
    
    def calculate_confidence(self, classification: Dict[str, Any]) -> float:
        """Calculate confidence score for classification"""
        base_confidence = 0.5
        
        # Boost confidence based on pattern matches
        if classification.get("pattern_match"):
            base_confidence += 0.3
        
        # Boost confidence based on keyword matches
        keyword_matches = classification.get("keyword_matches", 0)
        base_confidence += min(keyword_matches * 0.1, 0.2)
        
        # Reduce confidence for ambiguous commands
        if classification.get("ambiguous"):
            base_confidence -= 0.2
        
        return min(max(base_confidence, 0.0), 1.0)
