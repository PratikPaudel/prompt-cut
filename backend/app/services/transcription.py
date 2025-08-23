import asyncio
import os
import tempfile
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
import logging
from datetime import datetime
from openai import AsyncOpenAI

from app.database import get_db
from app.models.video import Video
from app.models.transcript import Transcript, TranscriptSegment
from app.config import settings
from app.services.convex_client import convex_client
from app.services.local_embeddings import local_embeddings_service

logger = logging.getLogger(__name__)


class TranscriptionService:
    """Service for transcribing videos using OpenAI Whisper API."""
    
    def __init__(self):
        self.client = None
        self.filler_words = [
            "um", "uh", "ah", "er", "hmm", "like", "you know", "so", 
            "well", "actually", "basically", "literally", "right", "okay"
        ]

    
    async def initialize(self):
        """Initialize OpenAI client."""
        try:
            logger.info("Initializing OpenAI Whisper API client")
            self.client = AsyncOpenAI(api_key=settings.openai_api_key)
            logger.info("OpenAI client initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize OpenAI client: {e}")
            raise
    
    async def transcribe_video(self, video_id: int, audio_path: str, filename: str = "") -> Dict[str, Any]:
        """
        Transcribe video audio using OpenAI Whisper API.
        
        Args:
            video_id: ID of the video to transcribe
            audio_path: Path to the audio file
            
        Returns:
            Dict containing transcription results
        """
        if not self.client:
            await self.initialize()
        
        try:
            logger.info(f"Starting transcription for video {video_id}")
            
            # DB writes disabled per request
            
            # Call OpenAI Whisper API
            result = await self._transcribe_audio_api(audio_path)
            
            # DB writes disabled per request; log summary instead
            words_count = len(result.get("words", []))
            lang = result.get("language", "unknown")
            duration = result.get("duration", 0)
            sample_text = (result.get("text", "") or "").strip()[:200]
            
            # Log some word-level timestamps for verification
            words = result.get("words", [])
            timestamp_sample = ""
            if words:
                for i, word in enumerate(words[:5]):  # Show first 5 words with timestamps
                    timestamp_sample += f"{word['word']}({word['start']:.1f}s) "
                timestamp_sample = timestamp_sample.strip()
            
            logger.info(
                f"Whisper result summary: words={words_count} lang={lang} duration={duration:.2f}s"
            )
            logger.info(f"Sample text: '{sample_text}'")
            if timestamp_sample:
                logger.info(f"Sample timestamps: {timestamp_sample}")
            
            # DB writes disabled per request
            
            # Store results in Convex
            # Add filename to result for Convex storage
            result['filename'] = filename
            convex_video_id = await self.store_results_in_convex(video_id, result)
            
            logger.info(f"Transcription completed for video {video_id}, stored in Convex as {convex_video_id}")
            
            return {
                "video_id": video_id,
                "convex_video_id": convex_video_id,
                "status": "completed",
                "word_count": len(result.get("words", [])),
                "duration": result.get("duration", 0),
                "language": result.get("language", "unknown")
            }
            
        except Exception as e:
            logger.error(f"Transcription failed for video {video_id}: {e}")
            
            # DB writes disabled per request
            
            raise
    
    async def _transcribe_audio_api(self, audio_path: str) -> Dict[str, Any]:
        """
        Transcribe audio using OpenAI Whisper API.
        
        Args:
            audio_path: Path to audio file
            
        Returns:
            Whisper transcription result formatted to match local model output
        """
        try:
            # Check file size
            file_size = os.path.getsize(audio_path)
            max_size = 25 * 1024 * 1024  # 25MB limit (leaving some buffer)
            
            # If file is too large, compress it first
            if file_size > max_size:
                logger.info(f"Audio file too large ({file_size / 1024 / 1024:.1f}MB), compressing for API...")
                compressed_path = await self._compress_audio(audio_path)
                audio_to_transcribe = compressed_path
            else:
                audio_to_transcribe = audio_path
            
            # Open audio file
            with open(audio_to_transcribe, "rb") as audio_file:
                # Call OpenAI Whisper API with detailed response format
                logger.info("Calling OpenAI Whisper API...")
                transcript = await self.client.audio.transcriptions.create(
                    model="whisper-1",  # OpenAI's Whisper model
                    file=audio_file,
                    response_format="verbose_json",  # Get detailed output with timestamps
                    timestamp_granularities=["segment", "word"]  # Request both segment and word timestamps
                )
            
            # Clean up compressed file if created
            if file_size > max_size and os.path.exists(compressed_path):
                os.remove(compressed_path)
            
            logger.info("OpenAI API call successful, processing response...")
            
            # Extract word-level data from API response
            words = []
            segments = []
            
            # Process segments if available
            if hasattr(transcript, 'segments'):
                for segment in transcript.segments:
                    segment_data = {
                        "id": segment.id,
                        "start": segment.start,
                        "end": segment.end,
                        "text": segment.text.strip(),
                        "words": []
                    }
                    
                    # Process words within segment if available
                    if hasattr(segment, 'words'):
                        for word in segment.words:
                            word_text = word.word.strip()
                            if word_text:
                                word_data = {
                                    "word": word_text,
                                    "start": word.start,
                                    "end": word.end,
                                    "confidence": 1.0  # API doesn't provide confidence scores
                                }
                                words.append(word_data)
                                segment_data["words"].append(word_data)
                    
                    segments.append(segment_data)
            
            # If no segments, create a single segment from the full transcript
            if not segments and hasattr(transcript, 'text'):
                # Process words if available
                if hasattr(transcript, 'words'):
                    for word in transcript.words:
                        word_text = word.word.strip()
                        if word_text:
                            words.append({
                                "word": word_text,
                                "start": word.start,
                                "end": word.end,
                                "confidence": 1.0
                            })
                
                # Create a single segment
                segments.append({
                    "id": 0,
                    "start": 0.0,
                    "end": words[-1]["end"] if words else transcript.duration,
                    "text": transcript.text,
                    "words": words
                })
            
            return {
                "text": transcript.text,
                "language": transcript.language if hasattr(transcript, 'language') else "en",
                "duration": transcript.duration if hasattr(transcript, 'duration') else (segments[-1]["end"] if segments else 0),
                "segments": segments,
                "words": words
            }
            
        except Exception as e:
            logger.error(f"OpenAI Whisper API error: {e}")
            raise
    
    async def _compress_audio(self, audio_path: str) -> str:
        """
        Compress audio file to reduce size for API upload.
        
        Args:
            audio_path: Path to original audio file
            
        Returns:
            Path to compressed audio file
        """
        import subprocess
        
        # Create compressed filename
        base_name = os.path.splitext(os.path.basename(audio_path))[0]
        compressed_path = os.path.join(os.path.dirname(audio_path), f"{base_name}_compressed.mp3")
        
        # Use ffmpeg to compress audio to MP3 with lower bitrate
        # This should significantly reduce file size while maintaining good quality for transcription
        cmd = [
            'ffmpeg', '-i', audio_path,
            '-acodec', 'mp3',
            '-ab', '64k',  # 64kbps bitrate (good enough for speech)
            '-ar', '16000',  # 16kHz sample rate (sufficient for speech)
            '-ac', '1',  # Mono channel
            '-y',  # Overwrite output file
            compressed_path
        ]
        
        logger.info(f"Compressing audio with command: {' '.join(cmd)}")
        
        # Run compression in subprocess
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, lambda: subprocess.run(cmd, check=True, capture_output=True))
        
        compressed_size = os.path.getsize(compressed_path)
        logger.info(f"Compressed audio from {os.path.getsize(audio_path) / 1024 / 1024:.1f}MB to {compressed_size / 1024 / 1024:.1f}MB")
        
        return compressed_path
    
    async def _store_transcript(self, video_id: int, result: Dict[str, Any]):
        """
        Store transcription results in database.
        
        Args:
            video_id: ID of the video
            result: Whisper transcription result
        """
        db = next(get_db())
        
        try:
            # Store segments
            for segment_data in result.get("segments", []):
                segment = TranscriptSegment(
                    video_id=video_id,
                    start_time=segment_data["start"],
                    end_time=segment_data["end"],
                    text=segment_data["text"],
                    word_count=len(segment_data.get("words", [])),
                    confidence_avg=self._calculate_avg_confidence(segment_data.get("words", [])),
                    contains_filler=self._contains_filler_words(segment_data["text"]),
                    is_question=segment_data["text"].strip().endswith("?")
                )
                db.add(segment)
            
            # Store individual words
            for word_data in result.get("words", []):
                word_text = word_data["word"]
                transcript_word = Transcript(
                    video_id=video_id,
                    word=word_text,
                    start_time=word_data["start"],
                    end_time=word_data["end"],
                    confidence=word_data["confidence"],
                    segment_id=word_data.get("segment_id"),
                    is_filler_word=self._is_filler_word(word_text)
                )
                db.add(transcript_word)
            
            db.commit()
            logger.info(f"Stored {len(result.get('words', []))} words for video {video_id}")
            
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to store transcript: {e}")
            raise
        finally:
            db.close()
    
    def _calculate_avg_confidence(self, words: List[Dict]) -> float:
        """Calculate average confidence for a list of words."""
        if not words:
            return 0.0
        
        confidences = [w.get("confidence", 0.0) for w in words]
        return sum(confidences) / len(confidences)
    
    def _contains_filler_words(self, text: str) -> bool:
        """Check if text contains filler words."""
        text_lower = text.lower()
        return any(filler in text_lower for filler in self.filler_words)
    
    def _is_filler_word(self, word: str) -> bool:
        """Check if a word is a filler word."""
        word_clean = word.lower().strip(".,!?;:")
        return word_clean in self.filler_words
    
    async def get_transcript(self, video_id: int) -> List[Dict[str, Any]]:
        """
        Get transcript for a video.
        
        Args:
            video_id: ID of the video
            
        Returns:
            List of transcript words
        """
        db = next(get_db())
        
        try:
            words = db.query(Transcript)\
                     .filter(Transcript.video_id == video_id)\
                     .order_by(Transcript.start_time)\
                     .all()
            
            return [word.to_dict() for word in words]
            
        finally:
            db.close()
    
    async def search_transcript(
        self, 
        video_id: int, 
        query: str, 
        search_type: str = "keyword"
    ) -> List[Dict[str, Any]]:
        """
        Search transcript for specific content.
        
        Args:
            video_id: ID of the video
            query: Search query
            search_type: Type of search ("keyword", "semantic", "timestamp")
            
        Returns:
            List of matching transcript segments
        """
        db = next(get_db())
        
        try:
            if search_type == "keyword":
                # Simple keyword search
                words = db.query(Transcript)\
                         .filter(Transcript.video_id == video_id)\
                         .filter(Transcript.word.ilike(f"%{query}%"))\
                         .order_by(Transcript.start_time)\
                         .all()
                
                return [word.to_dict() for word in words]
            
            elif search_type == "timestamp":
                # Search by timestamp (query should be in seconds)
                try:
                    target_time = float(query)
                    words = db.query(Transcript)\
                             .filter(Transcript.video_id == video_id)\
                             .filter(Transcript.start_time <= target_time)\
                             .filter(Transcript.end_time >= target_time)\
                             .order_by(Transcript.start_time)\
                             .all()
                    
                    return [word.to_dict() for word in words]
                except ValueError:
                    return []
            
            elif search_type == "semantic":
                # For now, fallback to keyword search
                # TODO: Implement semantic search using embeddings
                return await self.search_transcript(video_id, query, "keyword")
            
            else:
                return []
                
        finally:
            db.close()
    
    async def detect_filler_segments(self, video_id: int) -> List[Dict[str, Any]]:
        """
        Detect filler word segments for removal.
        
        Args:
            video_id: ID of the video
            
        Returns:
            List of filler segments with timing information
        """
        db = next(get_db())
        
        try:
            filler_words = db.query(Transcript)\
                            .filter(Transcript.video_id == video_id)\
                            .filter(Transcript.is_filler_word == True)\
                            .order_by(Transcript.start_time)\
                            .all()
            
            # Group consecutive filler words
            segments = []
            current_segment = None
            
            for word in filler_words:
                if current_segment is None:
                    current_segment = {
                        "start_time": word.start_time,
                        "end_time": word.end_time,
                        "words": [word.word],
                        "confidence_avg": word.confidence
                    }
                elif word.start_time - current_segment["end_time"] < 1.0:  # Within 1 second
                    # Extend current segment
                    current_segment["end_time"] = word.end_time
                    current_segment["words"].append(word.word)
                    current_segment["confidence_avg"] = (
                        current_segment["confidence_avg"] + word.confidence
                    ) / 2
                else:
                    # Start new segment
                    segments.append(current_segment)
                    current_segment = {
                        "start_time": word.start_time,
                        "end_time": word.end_time,
                        "words": [word.word],
                        "confidence_avg": word.confidence
                    }
            
            if current_segment:
                segments.append(current_segment)
            
            return segments
            
        finally:
            db.close()

    async def store_results_in_convex(self, video_id: str, transcript_result: Dict[str, Any]) -> str:
        """Store transcription and embeddings in Convex after processing"""
        try:
            # 1. Create video record in Convex  
            # Use the actual saved filename from video processing
            actual_filename = transcript_result.get('filename', f"{video_id}.mp4")
            convex_video_id = await convex_client.create_video(
                filename=actual_filename,
                status="processing"
            )
            
            # 2. Store word-level transcripts
            words = transcript_result.get('words', [])
            if words:
                await convex_client.store_transcripts(convex_video_id, words)
                logger.info(f"Stored {len(words)} words in Convex for video {convex_video_id}")
            
            # 3. Create chunks and embeddings
            chunks = self.create_chunks(transcript_result.get('segments', []))
            if chunks:
                chunk_embeddings = []
                
                logger.info(f"Processing {len(chunks)} chunks for embeddings")
                for i, chunk in enumerate(chunks):
                    # Add small delay between requests to avoid rate limits
                    if i > 0:
                        await asyncio.sleep(0.5)  # 500ms delay between requests
                    
                    logger.info(f"Generating local embedding for chunk {i+1}/{len(chunks)}")
                    # Get embedding for chunk text using local model
                    embedding = await local_embeddings_service.embed_text(chunk['text'])
                    if embedding:
                        chunk_embeddings.append({
                            'chunkIndex': i,
                            'text': chunk['text'],
                            'startTime': chunk['start'],
                            'endTime': chunk['end'],
                            'embedding': embedding
                        })
                        logger.info(f"Successfully generated embedding for chunk {i+1}")
                    else:
                        logger.error(f"Failed to generate embedding for chunk {i+1}: {chunk['text'][:100]}...")
                
                # 4. Store embeddings in Convex
                if chunk_embeddings:
                    await convex_client.store_embeddings(convex_video_id, chunk_embeddings)
                    logger.info(f"Stored {len(chunk_embeddings)} embeddings in Convex")
            
            # 5. Update video status
            await convex_client.update_video_status(
                convex_video_id, 
                "completed",
                duration=transcript_result.get('duration'),
                language=transcript_result.get('language')
            )
            
            return convex_video_id
            
        except Exception as e:
            logger.error(f"Failed to store results in Convex: {e}")
            # Try to update video status to failed if we have the ID
            try:
                if 'convex_video_id' in locals():
                    await convex_client.update_video_status(convex_video_id, "failed")
            except:
                pass
            raise

    def create_chunks(self, segments: List[Dict[str, Any]], chunk_duration: float = 30.0) -> List[Dict[str, Any]]:
        """Create overlapping chunks from transcript segments"""
        if not segments:
            return []
            
        chunks = []
        current_chunk = {'text': '', 'start': None, 'end': None}
        
        for segment in segments:
            if current_chunk['start'] is None:
                current_chunk['start'] = segment['start']
            
            # Check if adding this segment exceeds chunk duration
            if segment['start'] - current_chunk['start'] > chunk_duration:
                if current_chunk['text'].strip():
                    chunks.append(current_chunk)
                
                # Start new chunk with overlap
                overlap_text = ' '.join(current_chunk['text'].split()[-10:])  # Last 10 words
                current_chunk = {
                    'text': overlap_text + ' ' + segment['text'].strip(),
                    'start': max(0, segment['start'] - 5.0),  # 5 second overlap
                    'end': segment['end']
                }
            else:
                current_chunk['text'] += ' ' + segment['text'].strip()
                current_chunk['end'] = segment['end']
        
        # Add the last chunk
        if current_chunk['text'].strip():
            chunks.append(current_chunk)
        
        # Clean up chunks - ensure minimum length and clean text
        cleaned_chunks = []
        for chunk in chunks:
            text = chunk['text'].strip()
            if len(text) > 20:  # Minimum 20 characters
                cleaned_chunks.append({
                    'text': text,
                    'start': chunk['start'],
                    'end': chunk['end']
                })
        
        logger.info(f"Created {len(cleaned_chunks)} chunks from {len(segments)} segments")
        return cleaned_chunks


# Global transcription service instance
transcription_service = TranscriptionService()
