import asyncio
import os
import tempfile
import uuid
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
import ffmpeg
import logging
from datetime import datetime
from shutil import which

try:
    import imageio_ffmpeg  # type: ignore
except Exception:
    imageio_ffmpeg = None  # type: ignore

from app.config import settings
from app.models.video import Video

logger = logging.getLogger(__name__)


class VideoProcessor:
    """Service for processing videos using FFmpeg."""
    
    def __init__(self):
        self.upload_dir = Path(settings.upload_dir)
        self.temp_dir = Path(settings.temp_dir)
        
        # Ensure directories exist
        self.upload_dir.mkdir(exist_ok=True)
        self.temp_dir.mkdir(exist_ok=True)
        
        # Resolve ffmpeg/ffprobe executables
        self.ffmpeg_cmd, self.ffprobe_cmd = self._resolve_ffmpeg_binaries()
        logger.info(
            f"FFmpeg configured: ffmpeg='{self.ffmpeg_cmd or 'ffmpeg'}' ffprobe='{self.ffprobe_cmd or 'ffprobe'}'"
        )

    def _resolve_ffmpeg_binaries(self) -> Tuple[Optional[str], Optional[str]]:
        """Try to resolve ffmpeg and ffprobe executables.

        - Prefer system binaries on PATH
        - Fallback to imageio-ffmpeg if available (ffmpeg only)
        - Return tuple of absolute paths or None
        """
        ffmpeg_path = which("ffmpeg")
        ffprobe_path = which("ffprobe")

        if not ffmpeg_path and imageio_ffmpeg:
            try:
                ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()  # type: ignore
            except Exception:
                ffmpeg_path = None

        return ffmpeg_path, ffprobe_path
    
    async def process_upload(self, file_content: bytes, filename: str) -> Dict[str, Any]:
        """
        Process uploaded video file.
        
        Args:
            file_content: Video file content
            filename: Original filename
            
        Returns:
            Dict containing video metadata and file paths
        """
        try:
            # Generate unique filename
            file_extension = Path(filename).suffix.lower()
            unique_filename = f"{uuid.uuid4()}{file_extension}"
            file_path = self.upload_dir / unique_filename
            
            # Save file
            with open(file_path, "wb") as f:
                f.write(file_content)
            
            logger.info(f"Saved uploaded file: {file_path}")
            logger.info(f"Uploaded file size (bytes): {len(file_content)}")
            
            # Extract video metadata
            metadata = await self.get_video_info(str(file_path))
            
            # Extract audio for transcription
            audio_path = await self.extract_audio(str(file_path))
            try:
                import wave
                with wave.open(audio_path, 'rb') as w:
                    ch = w.getnchannels(); sr = w.getframerate(); n = w.getnframes()
                    logger.info(
                        f"Audio WAV info: channels={ch} sample_rate={sr} frames={n} duration_sec={n/float(sr) if sr else 0:.2f}"
                    )
            except Exception as wav_e:
                logger.warning(f"Could not inspect WAV header: {wav_e}")
            
            # Generate thumbnail
            thumbnail_path = await self.generate_thumbnail(str(file_path))
            
            return {
                "filename": unique_filename,
                "original_filename": filename,
                "file_path": str(file_path),
                "file_size": len(file_content),
                "audio_path": audio_path,
                "thumbnail_path": thumbnail_path,
                **metadata
            }
            
        except Exception as e:
            logger.error(f"Failed to process upload: {e}")
            # Cleanup on error
            if 'file_path' in locals() and os.path.exists(file_path):
                os.remove(file_path)
            raise
    
    async def get_video_info(self, video_path: str) -> Dict[str, Any]:
        """
        Extract video metadata using FFmpeg.
        
        Args:
            video_path: Path to video file
            
        Returns:
            Dict containing video metadata
        """
        try:
            # Run ffprobe in executor to avoid blocking
            loop = asyncio.get_event_loop()
            probe = await loop.run_in_executor(
                None,
                lambda: ffmpeg.probe(video_path, cmd=self.ffprobe_cmd or "ffprobe"),
            )
            
            video_stream = next(
                (stream for stream in probe['streams'] if stream['codec_type'] == 'video'), 
                None
            )
            
            if not video_stream:
                raise ValueError("No video stream found")
            
            # Extract metadata
            duration = float(probe['format'].get('duration', 0))
            width = int(video_stream.get('width', 0))
            height = int(video_stream.get('height', 0))
            fps = eval(video_stream.get('r_frame_rate', '0/1'))  # Convert fraction to float
            format_name = probe['format'].get('format_name', 'unknown')
            codec = video_stream.get('codec_name', 'unknown')
            
            return {
                "duration": duration,
                "width": width,
                "height": height,
                "fps": fps,
                "format": format_name,
                "codec": codec
            }
            
        except Exception as e:
            logger.error(f"Failed to get video info: {e}")
            return {
                "duration": 0,
                "width": 0,
                "height": 0,
                "fps": 0,
                "format": "unknown",
                "codec": "unknown"
            }
    
    async def extract_audio(self, video_path: str) -> str:
        """
        Extract audio from video for transcription.
        
        Args:
            video_path: Path to video file
            
        Returns:
            Path to extracted audio file
        """
        try:
            # Generate audio filename
            video_name = Path(video_path).stem
            audio_filename = f"{video_name}_audio.wav"
            audio_path = self.temp_dir / audio_filename
            
            # Extract audio using ffmpeg
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None, self._extract_audio_sync, video_path, str(audio_path)
            )
            
            logger.info(f"Extracted audio: {audio_path}")
            return str(audio_path)
            
        except Exception as e:
            logger.error(f"Failed to extract audio: {e}")
            raise
    
    def _extract_audio_sync(self, video_path: str, audio_path: str):
        """Synchronous audio extraction using ffmpeg."""
        stream = (
            ffmpeg
            .input(video_path)
            .output(
                audio_path,
                acodec='pcm_s16le',  # 16-bit PCM for Whisper
                ac=1,                # Mono
                ar=16000             # 16kHz sample rate
            )
            .overwrite_output()
        )
        ffmpeg.run(stream, quiet=True, cmd=self.ffmpeg_cmd or "ffmpeg")
    
    async def generate_thumbnail(self, video_path: str, time_offset: float = 1.0) -> str:
        """
        Generate thumbnail from video.
        
        Args:
            video_path: Path to video file
            time_offset: Time in seconds to capture thumbnail
            
        Returns:
            Path to generated thumbnail
        """
        try:
            # Generate thumbnail filename
            video_name = Path(video_path).stem
            thumbnail_filename = f"{video_name}_thumb.jpg"
            thumbnail_path = self.upload_dir / thumbnail_filename
            
            # Generate thumbnail using ffmpeg
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None, self._generate_thumbnail_sync, video_path, str(thumbnail_path), time_offset
            )
            
            logger.info(f"Generated thumbnail: {thumbnail_path}")
            return str(thumbnail_path)
            
        except Exception as e:
            logger.error(f"Failed to generate thumbnail: {e}")
            return ""
    
    def _generate_thumbnail_sync(self, video_path: str, thumbnail_path: str, time_offset: float):
        """Synchronous thumbnail generation using ffmpeg."""
        stream = (
            ffmpeg
            .input(video_path, ss=time_offset)
            .output(
                thumbnail_path,
                vframes=1,
                vf='scale=320:240'  # Standard thumbnail size
            )
            .overwrite_output()
        )
        ffmpeg.run(stream, quiet=True, cmd=self.ffmpeg_cmd or "ffmpeg")
    
    async def trim_video(
        self, 
        video_path: str, 
        segments: List[Tuple[float, float]], 
        output_path: str
    ) -> Dict[str, Any]:
        """
        Trim video by keeping only specified segments.
        
        Args:
            video_path: Path to input video
            segments: List of (start_time, end_time) tuples to keep
            output_path: Path for output video
            
        Returns:
            Dict containing operation results
        """
        try:
            if not segments:
                raise ValueError("No segments specified for trimming")
            
            # Create filter complex for multiple segments
            inputs = []
            filters = []
            
            for i, (start, end) in enumerate(segments):
                # Create input for each segment
                input_stream = ffmpeg.input(video_path, ss=start, t=end-start)
                inputs.append(input_stream)
                filters.append(f'[{i}:v][{i}:a]')
            
            # Concatenate all segments
            if len(segments) == 1:
                # Single segment - no concatenation needed
                output = inputs[0].output(output_path)
            else:
                # Multiple segments - concatenate
                filter_complex = ''.join(filters) + f'concat=n={len(segments)}:v=1:a=1[outv][outa]'
                
                # Create the output with proper mapping
                input_args = {}
                for i, input_stream in enumerate(inputs):
                    input_args[f'input_{i}'] = input_stream
                
                output = ffmpeg.output(
                    *inputs,
                    output_path,
                    filter_complex=filter_complex,
                    vcodec='libx264',
                    acodec='aac'
                )
            
            # Run ffmpeg
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, output.overwrite_output().run, {"quiet": True})
            
            # Get output file info
            output_info = await self.get_video_info(output_path)
            output_size = os.path.getsize(output_path)
            
            logger.info(f"Video trimmed successfully: {output_path}")
            
            return {
                "status": "completed",
                "output_path": output_path,
                "output_size": output_size,
                "segments_count": len(segments),
                **output_info
            }
            
        except Exception as e:
            logger.error(f"Failed to trim video: {e}")
            raise
    
    async def add_captions(
        self, 
        video_path: str, 
        srt_content: str, 
        output_path: str,
        style: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Add captions to video.
        
        Args:
            video_path: Path to input video
            srt_content: SRT subtitle content
            output_path: Path for output video
            style: Caption styling options
            
        Returns:
            Dict containing operation results
        """
        try:
            # Create temporary SRT file
            srt_filename = f"{uuid.uuid4()}.srt"
            srt_path = self.temp_dir / srt_filename
            
            with open(srt_path, 'w', encoding='utf-8') as f:
                f.write(srt_content)
            
            # Default caption style
            default_style = {
                "fontsize": 24,
                "fontcolor": "white",
                "box": 1,
                "boxcolor": "black@0.5",
                "boxborderw": 5
            }
            
            if style:
                default_style.update(style)
            
            # Create subtitle filter
            subtitle_filter = f"subtitles={srt_path}:force_style='FontSize={default_style['fontsize']},PrimaryColour={default_style['fontcolor']}'"
            
            # Apply captions using ffmpeg
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None, self._add_captions_sync, video_path, output_path, subtitle_filter
            )
            
            # Cleanup temporary SRT file
            os.remove(srt_path)
            
            # Get output file info
            output_info = await self.get_video_info(output_path)
            output_size = os.path.getsize(output_path)
            
            logger.info(f"Captions added successfully: {output_path}")
            
            return {
                "status": "completed",
                "output_path": output_path,
                "output_size": output_size,
                **output_info
            }
            
        except Exception as e:
            logger.error(f"Failed to add captions: {e}")
            # Cleanup on error
            if 'srt_path' in locals() and os.path.exists(srt_path):
                os.remove(srt_path)
            raise
    
    def _add_captions_sync(self, video_path: str, output_path: str, subtitle_filter: str):
        """Synchronous caption addition using ffmpeg."""
        (
            ffmpeg
            .input(video_path)
            .output(output_path, vf=subtitle_filter)
            .overwrite_output()
            .run(quiet=True)
        )
    
    async def resize_video(
        self, 
        video_path: str, 
        width: int, 
        height: int, 
        output_path: str
    ) -> Dict[str, Any]:
        """
        Resize video to specified dimensions.
        
        Args:
            video_path: Path to input video
            width: Target width
            height: Target height
            output_path: Path for output video
            
        Returns:
            Dict containing operation results
        """
        try:
            # Create scale filter
            scale_filter = f"scale={width}:{height}"
            
            # Resize using ffmpeg
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None, self._resize_video_sync, video_path, output_path, scale_filter
            )
            
            # Get output file info
            output_info = await self.get_video_info(output_path)
            output_size = os.path.getsize(output_path)
            
            logger.info(f"Video resized successfully: {output_path}")
            
            return {
                "status": "completed",
                "output_path": output_path,
                "output_size": output_size,
                **output_info
            }
            
        except Exception as e:
            logger.error(f"Failed to resize video: {e}")
            raise
    
    def _resize_video_sync(self, video_path: str, output_path: str, scale_filter: str):
        """Synchronous video resizing using ffmpeg."""
        (
            ffmpeg
            .input(video_path)
            .output(output_path, vf=scale_filter)
            .overwrite_output()
            .run(quiet=True)
        )
    
    async def export_video(
        self, 
        video_path: str, 
        output_path: str, 
        preset: str = "fast",
        quality: str = "medium"
    ) -> Dict[str, Any]:
        """
        Export video with specified quality and format.
        
        Args:
            video_path: Path to input video
            output_path: Path for output video
            preset: Encoding preset (ultrafast, fast, medium, slow)
            quality: Quality level (low, medium, high)
            
        Returns:
            Dict containing operation results
        """
        try:
            # Quality settings
            quality_settings = {
                "low": {"crf": 28, "maxrate": "1M", "bufsize": "2M"},
                "medium": {"crf": 23, "maxrate": "2M", "bufsize": "4M"},
                "high": {"crf": 18, "maxrate": "5M", "bufsize": "10M"}
            }
            
            settings_dict = quality_settings.get(quality, quality_settings["medium"])
            
            # Export using ffmpeg
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None, self._export_video_sync, video_path, output_path, preset, settings_dict
            )
            
            # Get output file info
            output_info = await self.get_video_info(output_path)
            output_size = os.path.getsize(output_path)
            
            logger.info(f"Video exported successfully: {output_path}")
            
            return {
                "status": "completed",
                "output_path": output_path,
                "output_size": output_size,
                "preset": preset,
                "quality": quality,
                **output_info
            }
            
        except Exception as e:
            logger.error(f"Failed to export video: {e}")
            raise
    
    def _export_video_sync(
        self, 
        video_path: str, 
        output_path: str, 
        preset: str, 
        settings: Dict[str, str]
    ):
        """Synchronous video export using ffmpeg."""
        (
            ffmpeg
            .input(video_path)
            .output(
                output_path,
                vcodec='libx264',
                preset=preset,
                crf=settings["crf"],
                maxrate=settings["maxrate"],
                bufsize=settings["bufsize"],
                acodec='aac',
                audio_bitrate='128k'
            )
            .overwrite_output()
            .run(quiet=True)
        )
    
    def cleanup_temp_files(self, max_age_hours: int = 24):
        """
        Clean up temporary files older than specified hours.
        
        Args:
            max_age_hours: Maximum age in hours for temp files
        """
        try:
            current_time = datetime.now().timestamp()
            max_age_seconds = max_age_hours * 3600
            
            for file_path in self.temp_dir.glob("*"):
                if file_path.is_file():
                    file_age = current_time - file_path.stat().st_mtime
                    if file_age > max_age_seconds:
                        file_path.unlink()
                        logger.info(f"Cleaned up temp file: {file_path}")
            
        except Exception as e:
            logger.error(f"Failed to cleanup temp files: {e}")


# Global video processor instance
video_processor = VideoProcessor()
