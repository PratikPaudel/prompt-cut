import asyncio
import os
import tempfile
import whisper
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
import logging
from datetime import datetime

from app.database import get_db
from app.models.video import Video
from app.models.transcript import Transcript, TranscriptSegment
from app.config import settings
from app.services.convex_client import convex_client
from app.services.local_embeddings import local_embeddings_service

logger = logging.getLogger(__name__)


class TranscriptionService:
    """Service for transcribing videos using OpenAI Whisper."""
    
    def __init__(self):
        self.model = None
        self.filler_words = [
            "um", "uh", "ah", "er", "hmm", "like", "you know", "so", 
            "well", "actually", "basically", "literally", "right", "okay"
        ]
        # Resolve ffmpeg binary for Whisper subprocesses
        self.ffmpeg_path = self._resolve_ffmpeg_path()

    def _resolve_ffmpeg_path(self) -> str | None:
        """Ensure an ffmpeg binary is discoverable for Whisper.

        - Prefer system ffmpeg on PATH
        - Fallback to imageio-ffmpeg bundled binary
        - If found, prepend its directory to PATH
        """
        from shutil import which
        try:
            import imageio_ffmpeg  # type: ignore
        except Exception:
            imageio_ffmpeg = None  # type: ignore

        ffmpeg_path = which("ffmpeg")
        if not ffmpeg_path and imageio_ffmpeg:
            try:
                ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()  # type: ignore
            except Exception:
                ffmpeg_path = None

        if ffmpeg_path:
            bin_dir = os.path.dirname(ffmpeg_path)
            if bin_dir and bin_dir not in os.environ.get("PATH", ""):
                os.environ["PATH"] = f"{bin_dir}:{os.environ.get('PATH','')}"
            logger.info(f"Whisper ffmpeg binary: {ffmpeg_path}")
        else:
            logger.warning("ffmpeg not found; Whisper transcription will fail until available")
        return ffmpeg_path
    
    async def initialize(self):
        """Initialize Whisper model."""
        try:
            # Ensure ffmpeg is reachable for Whisper
            if not self.ffmpeg_path:
                self.ffmpeg_path = self._resolve_ffmpeg_path()
            logger.info(f"Loading Whisper model: {settings.whisper_model}")
            # Load model in a thread to avoid blocking
            loop = asyncio.get_event_loop()
            self.model = await loop.run_in_executor(
                None, whisper.load_model, settings.whisper_model
            )
            logger.info("Whisper model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load Whisper model: {e}")
            raise
    
    async def transcribe_video(self, video_id: int, audio_path: str, filename: str = "") -> Dict[str, Any]:
        """
        Transcribe video audio using Whisper.
        
        Args:
            video_id: ID of the video to transcribe
            audio_path: Path to the audio file
            
        Returns:
            Dict containing transcription results
        """
        if not self.model:
            await self.initialize()
        
        try:
            logger.info(f"Starting transcription for video {video_id}")
            
            # DB writes disabled per request
            
            # Run Whisper transcription in thread
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None, self._transcribe_audio, audio_path
            )
            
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
    
    def _transcribe_audio(self, audio_path: str) -> Dict[str, Any]:
        """
        Run Whisper transcription (blocking operation).
        
        Args:
            audio_path: Path to audio file
            
        Returns:
            Whisper transcription result
        """
        try:
            # Transcribe with word-level timestamps
            result = self.model.transcribe(
                audio_path,
                word_timestamps=True,
                verbose=False
            )
            
            # Extract word-level data
            words = []
            segments = []
            
            for segment in result["segments"]:
                segments.append({
                    "id": segment["id"],
                    "start": segment["start"],
                    "end": segment["end"],
                    "text": segment["text"].strip(),
                    "words": segment.get("words", [])
                })
                
                # Extract individual words
                if "words" in segment:
                    for word_data in segment["words"]:
                        word_text = word_data["word"].strip()
                        if word_text:  # Skip empty words
                            words.append({
                                "word": word_text,
                                "start": word_data["start"],
                                "end": word_data["end"],
                                "confidence": word_data.get("probability", 0.0)
                            })
            
            return {
                "text": result["text"],
                "language": result["language"],
                "duration": max([seg["end"] for seg in segments]) if segments else 0,
                "segments": segments,
                "words": words
            }
            
        except Exception as e:
            logger.error(f"Whisper transcription error: {e}")
            raise
    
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
