import ffmpeg
import os
import asyncio
import subprocess
from typing import Dict, Any, List, Optional
from PIL import Image
import tempfile

class VideoProcessor:
    def __init__(self, upload_dir: str, temp_dir: str):
        self.upload_dir = upload_dir
        self.temp_dir = temp_dir
        os.makedirs(upload_dir, exist_ok=True)
        os.makedirs(temp_dir, exist_ok=True)
    
    async def get_video_info(self, video_path: str) -> Dict[str, Any]:
        """Get video metadata using FFmpeg"""
        try:
            probe = ffmpeg.probe(video_path)
            video_stream = next((stream for stream in probe['streams'] if stream['codec_type'] == 'video'), None)
            audio_stream = next((stream for stream in probe['streams'] if stream['codec_type'] == 'audio'), None)
            
            if not video_stream:
                raise ValueError("No video stream found")
            
            duration = float(probe['format']['duration'])
            width = int(video_stream['width'])
            height = int(video_stream['height'])
            framerate = eval(video_stream['r_frame_rate'])  # e.g., "30/1" -> 30.0
            bitrate = int(probe['format']['bit_rate'])
            codec = video_stream['codec_name']
            
            return {
                "duration": duration,
                "resolution": f"{width}x{height}",
                "width": width,
                "height": height,
                "framerate": framerate,
                "bitrate": bitrate,
                "codec": codec,
                "has_audio": audio_stream is not None
            }
        except Exception as e:
            raise Exception(f"Failed to get video info: {str(e)}")
    
    async def extract_audio(self, video_path: str) -> str:
        """Extract audio from video for transcription"""
        try:
            output_path = os.path.join(self.temp_dir, f"{os.path.splitext(os.path.basename(video_path))[0]}_audio.wav")
            
            # Use FFmpeg to extract audio
            stream = ffmpeg.input(video_path)
            stream = ffmpeg.output(stream, output_path, acodec='pcm_s16le', ar=16000, ac=1)
            
            # Run FFmpeg command
            process = await asyncio.create_subprocess_exec(
                *ffmpeg.compile(stream),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                raise Exception(f"FFmpeg failed: {stderr.decode()}")
            
            return output_path
        except Exception as e:
            raise Exception(f"Failed to extract audio: {str(e)}")
    
    async def generate_thumbnail(self, video_path: str, time: float = 5.0) -> str:
        """Generate thumbnail from video at specified time"""
        try:
            output_path = os.path.join(self.upload_dir, f"{os.path.splitext(os.path.basename(video_path))[0]}_thumb.jpg")
            
            # Use FFmpeg to extract frame
            stream = ffmpeg.input(video_path, ss=time)
            stream = ffmpeg.output(stream, output_path, vframes=1, **{'q:v': 2})
            
            # Run FFmpeg command
            process = await asyncio.create_subprocess_exec(
                *ffmpeg.compile(stream),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                raise Exception(f"FFmpeg failed: {stderr.decode()}")
            
            return output_path
        except Exception as e:
            raise Exception(f"Failed to generate thumbnail: {str(e)}")
    
    async def trim_video(self, video_path: str, start_time: float, end_time: float, output_path: str) -> str:
        """Trim video to specified time range"""
        try:
            duration = end_time - start_time
            
            # Use FFmpeg to trim video
            stream = ffmpeg.input(video_path, ss=start_time, t=duration)
            stream = ffmpeg.output(stream, output_path, c='copy')
            
            # Run FFmpeg command
            process = await asyncio.create_subprocess_exec(
                *ffmpeg.compile(stream),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                raise Exception(f"FFmpeg failed: {stderr.decode()}")
            
            return output_path
        except Exception as e:
            raise Exception(f"Failed to trim video: {str(e)}")
    
    async def apply_cuts(self, video_path: str, cuts: List[Dict[str, float]], output_path: str) -> str:
        """Apply multiple cuts to video using FFmpeg filter_complex"""
        try:
            if not cuts:
                return video_path
            
            # Build filter complex for cuts
            filter_parts = []
            input_streams = []
            
            for i, cut in enumerate(cuts):
                start = cut['start']
                end = cut['end']
                duration = end - start
                
                # Add input stream
                input_streams.append(f"[{i}:v][{i}:a]")
                
                # Add trim filter
                filter_parts.append(f"[{i}:v]trim=start={start}:end={end},setpts=PTS-STARTPTS[v{i}]")
                filter_parts.append(f"[{i}:a]atrim=start={start}:end={end},asetpts=PTS-STARTPTS[a{i}]")
            
            # Concatenate all segments
            video_inputs = ''.join([f'[v{i}]' for i in range(len(cuts))])
            audio_inputs = ''.join([f'[a{i}]' for i in range(len(cuts))])
            filter_parts.append(f"{video_inputs}concat=n={len(cuts)}:v=1:a=0[outv]")
            filter_parts.append(f"{audio_inputs}concat=n={len(cuts)}:v=0:a=1[outa]")
            
            filter_complex = ';'.join(filter_parts)
            
            # Build FFmpeg command
            inputs = [ffmpeg.input(video_path) for _ in cuts]
            stream = ffmpeg.output(
                *inputs,
                output_path,
                filter_complex=filter_complex,
                **{'map': ['[outv]', '[outa]']}
            )
            
            # Run FFmpeg command
            process = await asyncio.create_subprocess_exec(
                *ffmpeg.compile(stream),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                raise Exception(f"FFmpeg failed: {stderr.decode()}")
            
            return output_path
        except Exception as e:
            raise Exception(f"Failed to apply cuts: {str(e)}")
    
    async def add_captions(self, video_path: str, srt_path: str, style: Dict[str, Any], output_path: str) -> str:
        """Add captions to video"""
        try:
            # Build subtitle filter
            subtitle_filter = f"subtitles={srt_path}"
            
            # Add styling if provided
            if style.get('fontSize'):
                subtitle_filter += f":force_style='FontSize={style['fontSize']}'"
            if style.get('color'):
                subtitle_filter += f":force_style='PrimaryColour=&H{style['color']}'"
            if style.get('position'):
                subtitle_filter += f":force_style='Alignment={style['position']}'"
            
            # Use FFmpeg to add captions
            stream = ffmpeg.input(video_path)
            stream = ffmpeg.output(stream, output_path, vf=subtitle_filter)
            
            # Run FFmpeg command
            process = await asyncio.create_subprocess_exec(
                *ffmpeg.compile(stream),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                raise Exception(f"FFmpeg failed: {stderr.decode()}")
            
            return output_path
        except Exception as e:
            raise Exception(f"Failed to add captions: {str(e)}")
    
    async def resize_video(self, video_path: str, width: int, height: int, output_path: str) -> str:
        """Resize video to specified dimensions"""
        try:
            # Use FFmpeg to resize video
            stream = ffmpeg.input(video_path)
            stream = ffmpeg.output(stream, output_path, vf=f'scale={width}:{height}')
            
            # Run FFmpeg command
            process = await asyncio.create_subprocess_exec(
                *ffmpeg.compile(stream),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                raise Exception(f"FFmpeg failed: {stderr.decode()}")
            
            return output_path
        except Exception as e:
            raise Exception(f"Failed to resize video: {str(e)}")
    
    async def export_video(self, video_path: str, format_preset: str, output_path: str) -> str:
        """Export video with specific format preset"""
        try:
            # Define export presets
            presets = {
                "tiktok": {
                    "resolution": "1080x1920",
                    "aspect_ratio": "9:16",
                    "max_duration": 60,
                    "codec": "h264",
                    "bitrate": "2M"
                },
                "youtube": {
                    "resolution": "1920x1080",
                    "aspect_ratio": "16:9",
                    "codec": "h264",
                    "bitrate": "5M"
                },
                "linkedin": {
                    "resolution": "1080x1080",
                    "aspect_ratio": "1:1",
                    "max_duration": 600,
                    "codec": "h264",
                    "bitrate": "3M"
                }
            }
            
            preset = presets.get(format_preset, presets["youtube"])
            
            # Use FFmpeg to export
            stream = ffmpeg.input(video_path)
            
            # Apply filters
            if preset.get("max_duration"):
                stream = ffmpeg.output(stream, output_path, t=preset["max_duration"])
            
            # Set codec and bitrate
            stream = ffmpeg.output(
                stream,
                output_path,
                vcodec=preset["codec"],
                acodec="aac",
                video_bitrate=preset["bitrate"],
                audio_bitrate="128k"
            )
            
            # Run FFmpeg command
            process = await asyncio.create_subprocess_exec(
                *ffmpeg.compile(stream),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                raise Exception(f"FFmpeg failed: {stderr.decode()}")
            
            return output_path
        except Exception as e:
            raise Exception(f"Failed to export video: {str(e)}")
    
    async def create_tiktok_version(self, video_path: str, max_duration: int = 60) -> str:
        """Create TikTok-optimized version of video"""
        try:
            output_path = os.path.join(self.temp_dir, f"{os.path.splitext(os.path.basename(video_path))[0]}_tiktok.mp4")
            
            # Get video info
            info = await self.get_video_info(video_path)
            
            # Crop to 9:16 aspect ratio if needed
            width, height = info["width"], info["height"]
            target_ratio = 9/16
            
            if width/height > target_ratio:
                # Video is too wide, crop horizontally
                new_width = int(height * target_ratio)
                crop_x = (width - new_width) // 2
                crop_filter = f"crop={new_width}:{height}:{crop_x}:0"
            else:
                # Video is too tall, crop vertically
                new_height = int(width / target_ratio)
                crop_y = (height - new_height) // 2
                crop_filter = f"crop={width}:{new_height}:0:{crop_y}"
            
            # Use FFmpeg to create TikTok version
            stream = ffmpeg.input(video_path)
            stream = ffmpeg.output(
                stream,
                output_path,
                vf=crop_filter,
                t=max_duration,
                vcodec="h264",
                acodec="aac",
                video_bitrate="2M",
                audio_bitrate="128k"
            )
            
            # Run FFmpeg command
            process = await asyncio.create_subprocess_exec(
                *ffmpeg.compile(stream),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                raise Exception(f"FFmpeg failed: {stderr.decode()}")
            
            return output_path
        except Exception as e:
            raise Exception(f"Failed to create TikTok version: {str(e)}")
