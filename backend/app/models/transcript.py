from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
from typing import Optional, List, Dict, Any

Base = declarative_base()


class Transcript(Base):
    """Transcript model for storing word-level transcription data."""
    
    __tablename__ = "transcripts"
    
    id = Column(Integer, primary_key=True, index=True)
    video_id = Column(Integer, ForeignKey("videos.id"), nullable=False, index=True)
    
    # Word-level data
    word = Column(String(255), nullable=False, index=True)
    start_time = Column(Float, nullable=False, index=True)  # seconds
    end_time = Column(Float, nullable=False, index=True)    # seconds
    confidence = Column(Float, nullable=False)  # 0.0 to 1.0
    
    # Segment information
    segment_id = Column(Integer, nullable=True)  # groups words into sentences/phrases
    speaker_id = Column(Integer, nullable=True)  # if speaker diarization is available
    
    # Processing metadata
    is_filler_word = Column(Boolean, default=False)
    is_edited = Column(Boolean, default=False)  # marked for removal/editing
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    def __repr__(self):
        return f"<Transcript(id={self.id}, word='{self.word}', start={self.start_time}, end={self.end_time})>"
    
    def to_dict(self):
        """Convert model to dictionary for API responses."""
        return {
            "id": self.id,
            "video_id": self.video_id,
            "word": self.word,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "confidence": self.confidence,
            "segment_id": self.segment_id,
            "speaker_id": self.speaker_id,
            "is_filler_word": self.is_filler_word,
            "is_edited": self.is_edited,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class TranscriptSegment(Base):
    """Transcript segments for grouping words into sentences/phrases."""
    
    __tablename__ = "transcript_segments"
    
    id = Column(Integer, primary_key=True, index=True)
    video_id = Column(Integer, ForeignKey("videos.id"), nullable=False, index=True)
    
    # Segment timing
    start_time = Column(Float, nullable=False, index=True)
    end_time = Column(Float, nullable=False, index=True)
    
    # Segment content
    text = Column(Text, nullable=False)
    word_count = Column(Integer, nullable=False)
    
    # Metadata
    confidence_avg = Column(Float, nullable=False)  # average confidence of words
    speaker_id = Column(Integer, nullable=True)
    
    # Processing flags
    contains_filler = Column(Boolean, default=False)
    is_question = Column(Boolean, default=False)
    emotion = Column(String(50), nullable=True)  # detected emotion
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    def __repr__(self):
        return f"<TranscriptSegment(id={self.id}, start={self.start_time}, text='{self.text[:50]}...')>"
    
    def to_dict(self):
        """Convert model to dictionary for API responses."""
        return {
            "id": self.id,
            "video_id": self.video_id,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "text": self.text,
            "word_count": self.word_count,
            "confidence_avg": self.confidence_avg,
            "speaker_id": self.speaker_id,
            "contains_filler": self.contains_filler,
            "is_question": self.is_question,
            "emotion": self.emotion,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
