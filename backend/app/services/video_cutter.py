import asyncio
import os
import uuid
from typing import List, Dict, Any, Optional
import logging
import ffmpeg

from app.config import settings

logger = logging.getLogger(__name__)


class VideoCutter:
    """Service for cutting and compiling video segments using FFmpeg."""
    
    def __init__(self):
        self.output_dir = os.path.join(settings.upload_dir, "compilations")
        os.makedirs(self.output_dir, exist_ok=True)
    
    async def cut_single_segment(self, 
                               video_path: str, 
                               start_time: float, 
                               end_time: float,
                               output_filename: str = None) -> str:
        """
        Cut a single video segment using FFmpeg.
        
        Args:
            video_path: Path to source video
            start_time: Start time in seconds
            end_time: End time in seconds
            output_filename: Optional custom filename
            
        Returns:
            Path to cut video segment
        """
        try:
            if not output_filename:
                output_filename = f"segment_{uuid.uuid4().hex[:8]}_{start_time:.1f}s-{end_time:.1f}s.mp4"
            
            output_path = os.path.join(self.output_dir, output_filename)
            duration = end_time - start_time
            
            logger.info(f"Cutting segment: {start_time:.1f}s - {end_time:.1f}s ({duration:.1f}s)")
            
            # Use FFmpeg to cut the segment
            await asyncio.get_event_loop().run_in_executor(
                None, self._cut_segment_sync, video_path, start_time, duration, output_path
            )
            
            logger.info(f"Segment cut successfully: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Failed to cut video segment: {e}")
            raise
    
    def _cut_segment_sync(self, video_path: str, start_time: float, duration: float, output_path: str):
        """Synchronous FFmpeg cutting operation."""
        (
            ffmpeg
            .input(video_path, ss=start_time, t=duration)
            .output(
                output_path,
                vcodec='libx264',
                acodec='aac',
                preset='fast',
                crf=23,
                avoid_negative_ts='make_zero'
            )
            .overwrite_output()
            .run(quiet=True)
        )
    
    async def create_compilation(self, 
                               video_path: str, 
                               segments: List[Dict[str, Any]], 
                               query: str = "search_results") -> str:
        """
        Create a compilation video from multiple segments.
        
        Args:
            video_path: Path to source video
            segments: List of segments with start/end times and optional metadata
            query: Search query for filename
            
        Returns:
            Path to compilation video
        """
        try:
            if not segments:
                raise ValueError("No segments provided for compilation")
            
            # Clean query for filename
            safe_query = "".join(c for c in query if c.isalnum() or c in (' ', '-', '_')).rstrip()
            safe_query = safe_query.replace(' ', '_')[:30]
            
            compilation_filename = f"compilation_{safe_query}_{uuid.uuid4().hex[:8]}.mp4"
            compilation_path = os.path.join(self.output_dir, compilation_filename)
            
            logger.info(f"Creating compilation with {len(segments)} segments")
            
            if len(segments) == 1:
                # Single segment - just cut it
                segment = segments[0]
                return await self.cut_single_segment(
                    video_path, 
                    segment['start_time'], 
                    segment['end_time'],
                    compilation_filename
                )
            else:
                # Multiple segments - create compilation
                return await self._create_multi_segment_compilation(
                    video_path, segments, compilation_path
                )
                
        except Exception as e:
            logger.error(f"Failed to create compilation: {e}")
            raise
    
    async def _create_multi_segment_compilation(self, 
                                             video_path: str, 
                                             segments: List[Dict[str, Any]], 
                                             output_path: str) -> str:
        """Create compilation from multiple segments."""
        try:
            # Create temporary segment files
            temp_segments = []
            temp_files = []
            
            for i, segment in enumerate(segments):
                start_time = segment['start_time']
                end_time = segment['end_time']
                temp_filename = f"temp_segment_{i}_{uuid.uuid4().hex[:8]}.mp4"
                temp_path = os.path.join(self.output_dir, temp_filename)
                
                # Cut individual segment
                await asyncio.get_event_loop().run_in_executor(
                    None, self._cut_segment_sync, video_path, start_time, end_time - start_time, temp_path
                )
                
                temp_segments.append(temp_path)
                temp_files.append(temp_path)
            
            # Concatenate segments
            await asyncio.get_event_loop().run_in_executor(
                None, self._concatenate_segments, temp_segments, output_path
            )
            
            # Clean up temporary files
            for temp_file in temp_files:
                try:
                    os.remove(temp_file)
                except OSError:
                    pass
            
            logger.info(f"Compilation created successfully: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Failed to create multi-segment compilation: {e}")
            raise
    
    def _concatenate_segments(self, segment_paths: List[str], output_path: str):
        """Concatenate multiple video segments."""
        # Create input streams
        inputs = [ffmpeg.input(path) for path in segment_paths]
        
        # Concatenate
        (
            ffmpeg
            .concat(*inputs, v=1, a=1)
            .output(
                output_path,
                vcodec='libx264',
                acodec='aac',
                preset='fast',
                crf=23
            )
            .overwrite_output()
            .run(quiet=True)
        )
    
    async def create_highlight_reel(self, 
                                  video_path: str, 
                                  search_results: List[Dict[str, Any]], 
                                  query: str,
                                  buffer_seconds: float = 2.0) -> Dict[str, Any]:
        """
        Create a highlight reel from search results with metadata.
        
        Args:
            video_path: Path to source video
            search_results: Search results with similarity scores
            query: Original search query
            buffer_seconds: Extra seconds to add before/after each segment
            
        Returns:
            Dict with compilation info and metadata
        """
        try:
            if not search_results:
                raise ValueError("No search results provided")
            
            # Prepare segments with buffers and metadata
            segments = []
            total_duration = 0
            
            for i, result in enumerate(search_results):
                start_time = max(0, result['startTime'] - buffer_seconds)
                end_time = result['endTime'] + buffer_seconds
                duration = end_time - start_time
                
                segments.append({
                    'start_time': start_time,
                    'end_time': end_time,
                    'duration': duration,
                    'similarity': result.get('similarity', 0),
                    'text': result.get('text', ''),
                    'chunk_index': result.get('chunkIndex', i)
                })
                
                total_duration += duration
            
            # Create compilation
            compilation_path = await self.create_compilation(video_path, segments, query)
            
            # Get relative path for serving
            relative_path = os.path.relpath(compilation_path, settings.upload_dir)
            
            return {
                'compilation_path': compilation_path,
                'relative_path': relative_path,
                'url': f"/api/files/compilation/{os.path.basename(compilation_path)}",
                'query': query,
                'segments': segments,
                'total_segments': len(segments),
                'total_duration': total_duration,
                'average_similarity': sum(s['similarity'] for s in segments) / len(segments)
            }
            
        except Exception as e:
            logger.error(f"Failed to create highlight reel: {e}")
            raise
    
    def get_compilation_info(self, compilation_path: str) -> Dict[str, Any]:
        """Get information about a compilation video."""
        try:
            if not os.path.exists(compilation_path):
                raise FileNotFoundError(f"Compilation not found: {compilation_path}")
            
            # Get video info using ffprobe
            probe = ffmpeg.probe(compilation_path)
            video_info = next(s for s in probe['streams'] if s['codec_type'] == 'video')
            
            return {
                'path': compilation_path,
                'duration': float(probe['format']['duration']),
                'size': int(probe['format']['size']),
                'width': int(video_info['width']),
                'height': int(video_info['height']),
                'fps': eval(video_info['r_frame_rate']),
                'format': probe['format']['format_name']
            }
            
        except Exception as e:
            logger.error(f"Failed to get compilation info: {e}")
            return {}


# Global video cutter instance
video_cutter = VideoCutter()
