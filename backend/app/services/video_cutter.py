import asyncio
import os
import uuid
from typing import List, Dict, Any, Optional
import logging
import ffmpeg

# Set tokenizers parallelism to avoid warnings during subprocess calls
os.environ['TOKENIZERS_PARALLELISM'] = 'false'

from app.config import settings
from app.services.convex_client import convex_client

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
        try:
            logger.info(f"🔪 FFMPEG_CUT_SEGMENT")
            logger.info(f"   Input: {video_path}")
            logger.info(f"   Output: {output_path}")
            logger.info(f"   Start Time: {start_time:.3f}s")
            logger.info(f"   Duration: {duration:.3f}s")
            logger.info(f"   End Time: {start_time + duration:.3f}s")
            
            # Check if input file exists
            if not os.path.exists(video_path):
                logger.error(f"❌ Input video file not found: {video_path}")
                raise FileNotFoundError(f"Input video file not found: {video_path}")
            
            # Get input file info
            input_size = os.path.getsize(video_path)
            logger.info(f"   Input file size: {input_size / (1024*1024):.1f} MB")
            
            # Build and log FFmpeg command
            # Create temporary paths for separate video and audio
            temp_video_path = output_path.replace('.mp4', '_video_temp.mp4')
            temp_audio_path = output_path.replace('.mp4', '_audio_temp.wav')
            
            try:
                # Step 1: Cut video with precise frame seeking (slower but accurate)
                logger.info(f"   🎥 Cutting video with precise frame seeking...")
                video_cmd = (
                    ffmpeg
                    .input(video_path)
                    .output(
                        temp_video_path,
                        ss=start_time,
                        t=duration,
                        vcodec='libx264',
                        preset='fast',
                        crf=23,
                        an=None,  # Remove audio
                        avoid_negative_ts='make_zero'
                    )
                    .overwrite_output()
                )
                
                cmd_args = video_cmd.compile()
                logger.info(f"   Video FFmpeg command: {' '.join(cmd_args)}")
                video_cmd.run(quiet=True)
                
                # Step 2: Cut audio with precise timing
                logger.info(f"   🔊 Cutting audio with precise timing...")
                audio_cmd = (
                    ffmpeg
                    .input(video_path)
                    .output(
                        temp_audio_path,
                        ss=start_time,
                        t=duration,
                        acodec='pcm_s16le',  # Uncompressed for precision
                        vn=None,  # Remove video
                        avoid_negative_ts='make_zero'
                    )
                    .overwrite_output()
                )
                
                cmd_args = audio_cmd.compile()
                logger.info(f"   Audio FFmpeg command: {' '.join(cmd_args)}")
                audio_cmd.run(quiet=True)
                
                # Step 3: Combine video and audio
                logger.info(f"   🔗 Combining video and audio...")
                video_input = ffmpeg.input(temp_video_path)
                audio_input = ffmpeg.input(temp_audio_path)
                
                combine_cmd = (
                    ffmpeg
                    .output(
                        video_input,
                        audio_input,
                        output_path,
                        vcodec='copy',  # Copy video stream (already encoded)
                        acodec='aac',   # Re-encode audio to AAC
                        shortest=None,  # Match shortest stream
                        avoid_negative_ts='make_zero'
                    )
                    .overwrite_output()
                )
                
                cmd_args = combine_cmd.compile()
                logger.info(f"   Combine FFmpeg command: {' '.join(cmd_args)}")
                
                # Check that temp files exist before combining
                if not os.path.exists(temp_video_path):
                    raise RuntimeError(f"Temp video file not found: {temp_video_path}")
                if not os.path.exists(temp_audio_path):
                    raise RuntimeError(f"Temp audio file not found: {temp_audio_path}")
                
                combine_cmd.run(quiet=True)
                
            finally:
                # Clean up temporary files
                for temp_file in [temp_video_path, temp_audio_path]:
                    if os.path.exists(temp_file):
                        try:
                            os.remove(temp_file)
                            logger.info(f"   🗑️ Cleaned up temp file: {os.path.basename(temp_file)}")
                        except Exception as e:
                            logger.warning(f"   ⚠️ Could not remove temp file {temp_file}: {e}")
            
            logger.info(f"🎬 Three-step FFmpeg process completed")
            
            # Check if output was created
            if os.path.exists(output_path):
                output_size = os.path.getsize(output_path)
                logger.info(f"✅ Segment cut successfully")
                logger.info(f"   Output file size: {output_size / (1024*1024):.1f} MB")
                logger.info(f"   Size ratio: {(output_size/input_size)*100:.1f}%")
            else:
                logger.error(f"❌ Output file was not created: {output_path}")
                raise RuntimeError(f"FFmpeg did not create output file: {output_path}")
                
        except Exception as e:
            logger.error(f"💥 FFmpeg segment cutting failed: {e}")
            logger.error(f"   Input: {video_path}")
            logger.error(f"   Output: {output_path}")
            logger.error(f"   Start: {start_time:.3f}s, Duration: {duration:.3f}s")
            raise
    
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
        """Concatenate multiple video segments using concat demuxer."""
        import tempfile
        
        # Create a temporary file list for concat demuxer
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            concat_file = f.name
            for path in segment_paths:
                # Use absolute paths and escape single quotes
                abs_path = os.path.abspath(path)
                f.write(f"file '{abs_path}'\n")
        
        try:
            # Use concat demuxer (more reliable for complete video files)
            (
                ffmpeg
                .input(concat_file, format='concat', safe=0)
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
        finally:
            # Clean up the temporary concat file
            try:
                os.remove(concat_file)
            except OSError:
                pass
    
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
            logger.info(f"🎬 CREATE_HIGHLIGHT_REEL START")
            logger.info(f"   Video Path: {video_path}")
            logger.info(f"   Query: '{query}'")
            logger.info(f"   Search Results: {len(search_results)}")
            logger.info(f"   Buffer Seconds: {buffer_seconds}")
            
            if not search_results:
                logger.error(f"❌ No search results provided")
                raise ValueError("No search results provided")
            
            # Prepare segments with buffers and metadata
            segments = []
            total_duration = 0
            
            logger.info(f"🔧 Processing search results into segments...")
            logger.info(f"   Total search results received: {len(search_results)}")
            
            for i, result in enumerate(search_results):
                logger.info(f"   Processing result {i+1}:")
                logger.info(f"     Keys: {list(result.keys())}")
                logger.info(f"     Full result: {result}")
                
                # Handle both field naming conventions (be careful with 0 values!)
                start_time_raw = result.get('startTime') if result.get('startTime') is not None else result.get('start_time')
                end_time_raw = result.get('endTime') if result.get('endTime') is not None else result.get('end_time')
                
                logger.info(f"     start_time_raw: {start_time_raw}")
                logger.info(f"     end_time_raw: {end_time_raw}")
                
                # If standard fields don't work, try alternative approaches
                if start_time_raw is None or end_time_raw is None:
                    # Try other possible field names (careful with 0 values!)
                    if start_time_raw is None:
                        start_time_raw = result.get('start') if result.get('start') is not None else (
                            result.get('startTime') if result.get('startTime') is not None else result.get('start_time')
                        )
                    if end_time_raw is None:
                        end_time_raw = result.get('end') if result.get('end') is not None else (
                            result.get('endTime') if result.get('endTime') is not None else result.get('end_time')
                        )
                    
                    logger.info(f"     Trying alternative fields - start_time_raw: {start_time_raw}, end_time_raw: {end_time_raw}")
                
                if start_time_raw is None or end_time_raw is None:
                    logger.error(f"❌ Missing timestamp data in result {i+1}")
                    logger.error(f"   Result keys: {list(result.keys())}")
                    logger.error(f"   Result: {result}")
                    continue
                
                # Ensure they are numbers
                try:
                    start_time_raw = float(start_time_raw)
                    end_time_raw = float(end_time_raw)
                except (ValueError, TypeError) as e:
                    logger.error(f"❌ Invalid timestamp format in result {i+1}: {e}")
                    logger.error(f"   start_time_raw: {start_time_raw} (type: {type(start_time_raw)})")
                    logger.error(f"   end_time_raw: {end_time_raw} (type: {type(end_time_raw)})")
                    continue
                
                # Calculate buffered times
                start_time = max(0, start_time_raw - buffer_seconds)
                end_time = end_time_raw + buffer_seconds
                duration = end_time - start_time
                
                segment = {
                    'start_time': start_time,
                    'end_time': end_time,
                    'duration': duration,
                    'similarity': result.get('similarity', 0),
                    'text': result.get('text', ''),
                    'chunk_index': result.get('chunkIndex') or result.get('chunk_index', i)
                }
                segments.append(segment)
                total_duration += duration
                
                # Detailed logging for each segment
                logger.info(f"   Segment {i+1}:")
                logger.info(f"     Original: {start_time_raw:.3f}s - {end_time_raw:.3f}s ({end_time_raw - start_time_raw:.3f}s)")
                logger.info(f"     Buffered: {start_time:.3f}s - {end_time:.3f}s ({duration:.3f}s)")
                logger.info(f"     Similarity: {segment['similarity']:.4f}")
                logger.info(f"     Text: {segment['text'][:60]}...")
            
            if not segments:
                logger.error(f"❌ No valid segments created from search results")
                raise ValueError("No valid segments could be created from search results")
            
            logger.info(f"✅ Created {len(segments)} segments, total duration: {total_duration:.1f}s")
            
            # Create compilation
            logger.info(f"🎬 Creating video compilation...")
            compilation_path = await self.create_compilation(video_path, segments, query)
            
            # Get relative path for serving
            relative_path = os.path.relpath(compilation_path, settings.upload_dir)
            
            result_info = {
                'compilation_path': compilation_path,
                'relative_path': relative_path,
                'url': f"/api/files/compilation/{os.path.basename(compilation_path)}",
                'query': query,
                'segments': segments,
                'total_segments': len(segments),
                'total_duration': total_duration,
                'average_similarity': sum(s['similarity'] for s in segments) / len(segments)
            }
            
            logger.info(f"✅ HIGHLIGHT_REEL_COMPLETE")
            logger.info(f"   Compilation Path: {compilation_path}")
            logger.info(f"   URL: {result_info['url']}")
            logger.info(f"   Total Segments: {result_info['total_segments']}")
            
            # Store compilation in Convex for history tracking
            try:
                logger.info(f"💾 Storing compilation in Convex database...")
                
                # Extract original video ID from the video path
                # Assume format: /path/to/uploads/{video_id}.mp4
                video_filename = os.path.basename(video_path)
                original_video_id = os.path.splitext(video_filename)[0]
                
                # Find the Convex video ID for this local video ID
                try:
                    from app.services.video_id_mapper import video_id_mapper
                    video_info = await video_id_mapper.get_video_info_by_any_id(original_video_id)
                    if video_info:
                        convex_video_id = video_info['convex_id']
                    else:
                        logger.warning(f"Could not find Convex video ID for {original_video_id}")
                        convex_video_id = original_video_id  # Fallback
                except Exception as e:
                    logger.warning(f"Error getting Convex video ID: {e}")
                    convex_video_id = original_video_id  # Fallback
                
                # Upload the compilation video to Convex storage first
                storage_id = None
                try:
                    logger.info(f"☁️ Uploading compilation video to Convex storage...")
                    file_upload_result = await convex_client.upload_file(
                        file_path=compilation_path,
                        video_id=convex_video_id
                    )
                    
                    storage_id = file_upload_result['storageId']
                    result_info['convex_storage_id'] = storage_id
                    result_info['convex_file_id'] = file_upload_result['fileId']
                    result_info['convex_storage_url'] = file_upload_result['url']
                    
                    logger.info(f"✅ Compilation video uploaded to Convex storage")
                    logger.info(f"   Storage ID: {storage_id}")
                    logger.info(f"   Public URL: {file_upload_result['url']}")
                    
                except Exception as e:
                    logger.error(f"⚠️ Failed to upload compilation to Convex storage: {e}")
                    # Continue without failing - the local file is still available
                    logger.error(f"   The compilation is still available locally at: {compilation_path}")
                
                # Create compilation record with storage ID if available
                compilation_data = {
                    "originalVideoId": convex_video_id,
                    "query": query,
                    "filename": os.path.basename(compilation_path),
                    "filePath": compilation_path,
                    "url": result_info['url'],
                    "duration": total_duration,
                    "totalSegments": len(segments),
                    "averageSimilarity": result_info['average_similarity'],
                    "segments": [
                        {
                            "startTime": s['start_time'],
                            "endTime": s['end_time'],
                            "text": s['text'],
                            "similarity": s['similarity']
                        } for s in segments
                    ]
                }
                
                # Add storage ID if upload was successful
                if storage_id:
                    compilation_data["storageId"] = storage_id
                
                compilation_id = await convex_client.create_compilation(compilation_data)
                result_info['convex_compilation_id'] = compilation_id
                logger.info(f"✅ Compilation stored in Convex with ID: {compilation_id}")
                
            except Exception as e:
                logger.error(f"❌ Failed to store compilation in Convex: {e}")
                # Continue without failing the whole process
                logger.error(f"   This doesn't affect the video compilation, just history tracking")
            logger.info(f"   Total Duration: {result_info['total_duration']:.1f}s")
            logger.info(f"   Average Similarity: {result_info['average_similarity']:.4f}")
            
            return result_info
            
        except Exception as e:
            logger.error(f"💥 Failed to create highlight reel: {e}")
            logger.error(f"   Error type: {type(e).__name__}")
            import traceback
            logger.error(f"   Traceback: {traceback.format_exc()}")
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
