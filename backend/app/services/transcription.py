import whisper
import asyncio
from typing import Dict, Any, List, Optional
import os

class TranscriptionService:
    def __init__(self, model_size: str = "small"):
        self.model_size = model_size
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """Load Whisper model"""
        try:
            self.model = whisper.load_model(self.model_size)
        except Exception as e:
            print(f"Failed to load Whisper model: {str(e)}")
            raise
    
    async def transcribe_audio(self, audio_path: str) -> Dict[str, Any]:
        """Transcribe audio file using Whisper"""
        try:
            if not self.model:
                self._load_model()
            
            # Run transcription in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None, 
                self.model.transcribe, 
                audio_path,
                {"word_timestamps": True}
            )
            
            # Process word-level timestamps
            words = []
            if "segments" in result:
                for segment in result["segments"]:
                    if "words" in segment:
                        for word_info in segment["words"]:
                            words.append({
                                "word": word_info["word"].strip(),
                                "start": word_info["start"],
                                "end": word_info["end"],
                                "confidence": word_info.get("confidence", 0.0)
                            })
            
            return {
                "words": words,
                "language": result.get("language", "en"),
                "segments": result.get("segments", []),
                "text": result.get("text", "")
            }
            
        except Exception as e:
            raise Exception(f"Transcription failed: {str(e)}")
    
    async def get_transcript(self, video_id: str) -> List[Dict[str, Any]]:
        """Get transcript for a video (placeholder - would use database)"""
        # This would typically fetch from database
        return []
    
    async def search_transcript(self, video_id: str, query: str, search_type: str = "keyword") -> List[Dict[str, Any]]:
        """Search transcript for specific content"""
        try:
            # This would typically search the database
            # For now, return empty results
            return []
        except Exception as e:
            raise Exception(f"Search failed: {str(e)}")
    
    def detect_filler_words(self, transcript: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Detect filler words in transcript"""
        filler_words = ["um", "uh", "ah", "er", "hmm", "like", "you know", "so", "well", "actually"]
        
        filler_segments = []
        for word in transcript:
            if word["word"].lower() in filler_words:
                filler_segments.append(word)
        
        return filler_segments
    
    def calculate_speaking_rate(self, transcript: List[Dict[str, Any]]) -> float:
        """Calculate speaking rate (words per minute)"""
        if not transcript:
            return 0.0
        
        total_duration = transcript[-1]["end"] - transcript[0]["start"]
        word_count = len(transcript)
        
        if total_duration <= 0:
            return 0.0
        
        # Convert to words per minute
        words_per_minute = (word_count / total_duration) * 60
        return words_per_minute
    
    def generate_srt(self, transcript: List[Dict[str, Any]], max_chars_per_line: int = 40) -> str:
        """Generate SRT subtitle file from transcript"""
        srt_content = []
        subtitle_index = 1
        
        current_line = ""
        current_start = None
        current_end = None
        
        for word in transcript:
            if current_start is None:
                current_start = word["start"]
            
            # Add word to current line
            if current_line:
                current_line += " " + word["word"]
            else:
                current_line = word["word"]
            
            current_end = word["end"]
            
            # Check if line is too long or we should break
            if len(current_line) > max_chars_per_line or word["word"].endswith(('.', '!', '?')):
                # Write subtitle
                srt_content.append(str(subtitle_index))
                srt_content.append(f"{self._format_time(current_start)} --> {self._format_time(current_end)}")
                srt_content.append(current_line)
                srt_content.append("")
                
                # Reset for next line
                subtitle_index += 1
                current_line = ""
                current_start = None
                current_end = None
        
        # Add any remaining content
        if current_line and current_start is not None and current_end is not None:
            srt_content.append(str(subtitle_index))
            srt_content.append(f"{self._format_time(current_start)} --> {self._format_time(current_end)}")
            srt_content.append(current_line)
            srt_content.append("")
        
        return "\n".join(srt_content)
    
    def _format_time(self, seconds: float) -> str:
        """Format time in SRT format (HH:MM:SS,mmm)"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millisecs = int((seconds % 1) * 1000)
        
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millisecs:03d}"
    
    def generate_vtt(self, transcript: List[Dict[str, Any]], style_options: Dict[str, Any] = None) -> str:
        """Generate WebVTT file with styling"""
        vtt_content = ["WEBVTT", ""]
        
        subtitle_index = 1
        current_line = ""
        current_start = None
        current_end = None
        
        for word in transcript:
            if current_start is None:
                current_start = word["start"]
            
            # Add word to current line
            if current_line:
                current_line += " " + word["word"]
            else:
                current_line = word["word"]
            
            current_end = word["end"]
            
            # Check if line is too long or we should break
            if len(current_line) > 40 or word["word"].endswith(('.', '!', '?')):
                # Write subtitle
                vtt_content.append(f"{self._format_vtt_time(current_start)} --> {self._format_vtt_time(current_end)}")
                
                # Add styling if provided
                if style_options:
                    style_attrs = []
                    if style_options.get("color"):
                        style_attrs.append(f"color: {style_options['color']}")
                    if style_options.get("fontSize"):
                        style_attrs.append(f"font-size: {style_options['fontSize']}px")
                    
                    if style_attrs:
                        vtt_content.append(f"<c.{'.'.join(style_attrs)}>{current_line}</c>")
                    else:
                        vtt_content.append(current_line)
                else:
                    vtt_content.append(current_line)
                
                vtt_content.append("")
                
                # Reset for next line
                current_line = ""
                current_start = None
                current_end = None
        
        # Add any remaining content
        if current_line and current_start is not None and current_end is not None:
            vtt_content.append(f"{self._format_vtt_time(current_start)} --> {self._format_vtt_time(current_end)}")
            vtt_content.append(current_line)
            vtt_content.append("")
        
        return "\n".join(vtt_content)
    
    def _format_vtt_time(self, seconds: float) -> str:
        """Format time in VTT format (HH:MM:SS.mmm)"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millisecs = int((seconds % 1) * 1000)
        
        return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millisecs:03d}"
