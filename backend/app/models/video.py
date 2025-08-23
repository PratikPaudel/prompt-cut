from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
from datetime import datetime
from typing import Optional

Base = declarative_base()


class Video(Base):
    """Video model for storing uploaded video metadata."""
    
    __tablename__ = "videos"
    
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer, nullable=False)  # in bytes
    duration = Column(Float, nullable=True)  # in seconds
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    fps = Column(Float, nullable=True)
    format = Column(String(50), nullable=True)
    codec = Column(String(50), nullable=True)
    
    # Processing status
    upload_status = Column(String(50), default="completed")  # uploading, completed, failed
    transcription_status = Column(String(50), default="pending")  # pending, processing, completed, failed
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Optional metadata
    thumbnail_path = Column(String(500), nullable=True)
    audio_path = Column(String(500), nullable=True)  # extracted audio for transcription
    
    def __repr__(self):
        return f"<Video(id={self.id}, filename='{self.filename}', duration={self.duration})>"
    
    def to_dict(self):
        """Convert model to dictionary for API responses."""
        return {
            "id": self.id,
            "filename": self.filename,
            "original_filename": self.original_filename,
            "file_size": self.file_size,
            "duration": self.duration,
            "width": self.width,
            "height": self.height,
            "fps": self.fps,
            "format": self.format,
            "codec": self.codec,
            "upload_status": self.upload_status,
            "transcription_status": self.transcription_status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "thumbnail_path": self.thumbnail_path,
            "audio_path": self.audio_path
        }
